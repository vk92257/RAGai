#!/usr/bin/env python3
import sys, os, json, hashlib, concurrent.futures
import chromadb, requests

OLLAMA_CHAT  = "http://localhost:11434/api/generate"
OLLAMA_EMBED = "http://localhost:11434/api/embeddings"
EMBED_MODEL  = "nomic-embed-text"
CHAT_MODEL   = "qwen2.5-coder:7b"
EMBED_CACHE  = ".embed_cache.json"
MAX_EMBED_CHARS = 4000
VERBOSE = os.environ.get("AI_VERBOSE", "") == "1"

client = chromadb.PersistentClient(path="./chroma_db")

# ── Embedding cache ──────────────────────────────────────────────────────────
_cache: dict = {}

def _load_cache():
    global _cache
    if os.path.exists(EMBED_CACHE):
        with open(EMBED_CACHE) as f:
            _cache = json.load(f)

def _save_cache():
    with open(EMBED_CACHE, "w") as f:
        json.dump(_cache, f)

def embed(text: str) -> list | None:
    """Return embedding vector, or None on failure."""
    text = text[:MAX_EMBED_CHARS]
    key = hashlib.md5(text.encode()).hexdigest()
    if key in _cache:
        return _cache[key]

    try:
        res = requests.post(
            OLLAMA_EMBED,
            json={"model": EMBED_MODEL, "prompt": text},
            timeout=60,
        )
        data = res.json()
    except Exception as e:
        print(f"\n⚠ Embed request failed: {e}")
        return None

    if "embedding" not in data:
        print(f"\n⚠ Embed error response: {data}")
        return None

    vec = data["embedding"]
    _cache[key] = vec
    return vec

def embed_batch(texts: list, workers: int = 4) -> list:
    """Embed many texts in parallel."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(embed, texts))

# ── Smart chunking ───────────────────────────────────────────────────────────
def _split_oversized(text: str, max_size: int, overlap: int) -> list:
    """Hard-split a single block that exceeds max_size by lines, with overlap."""
    lines = text.split("\n")
    chunks, buf = [], []
    buf_len = 0
    for line in lines:
        if buf_len + len(line) + 1 > max_size and buf:
            chunks.append("\n".join(buf))
            keep = []
            kept = 0
            for prev in reversed(buf):
                if kept + len(prev) + 1 > overlap:
                    break
                keep.insert(0, prev)
                kept += len(prev) + 1
            buf = keep
            buf_len = kept
        buf.append(line)
        buf_len += len(line) + 1
    if buf:
        chunks.append("\n".join(buf))
    return chunks


def chunk_code(content: str, max_size: int = 1000, overlap: int = 100) -> list:
    """
    Split on blank lines (natural boundaries between functions/classes).
    Oversized blocks are further split by lines with overlap.
    """
    blocks = [b.strip() for b in content.split("\n\n") if b.strip()]
    chunks, current = [], ""
    for block in blocks:
        if len(block) > max_size:
            if current.strip():
                chunks.append(current.strip())
                current = ""
            chunks.extend(_split_oversized(block, max_size, overlap))
            continue
        if len(current) + len(block) + 2 <= max_size:
            current += "\n\n" + block
        else:
            if current.strip():
                chunks.append(current.strip())
            current = block
    if current.strip():
        chunks.append(current.strip())
    return chunks or [content[:max_size]]

# ── Indexing ─────────────────────────────────────────────────────────────────
def index_repo(path="."):
    _load_cache()
    collection = client.get_or_create_collection(
        "repo",
        metadata={"hnsw:space": "cosine"},
    )

    EXTS = {".py", ".java", ".kt", ".swift", ".js", ".ts", ".cfg", ".sql"}
    SKIP = {".git", "node_modules", "build", "venv", "chroma_db", "__pycache__", ".mypy_cache", ".embed_cache.json"}

    all_chunks, all_ids, all_meta = [], [], []

    print("🔍 Scanning files…")
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for file in files:
            if not any(file.endswith(e) for e in EXTS):
                continue
            fp = os.path.join(root, file)
            try:
                with open(fp, errors="ignore") as f:
                    content = f.read()
                if not content.strip():
                    continue
                for i, chunk in enumerate(chunk_code(content)):
                    cid = f"{fp}_{i}"
                    existing = collection.get(ids=[cid])
                    if existing["ids"]:
                        continue   # already indexed
                    all_chunks.append(chunk)
                    all_ids.append(cid)
                    all_meta.append({"file": fp, "chunk": i})
            except Exception as e:
                print(f"  skip {fp}: {e}")

    if not all_chunks:
        print("✅ Nothing new to index.")
        return

    print(f"⚙ Embedding {len(all_chunks)} chunks (parallel, workers=4)…")
    embeddings = embed_batch(all_chunks, workers=4)

    # Filter out chunks whose embedding failed (None)
    ok_chunks, ok_embeds, ok_ids, ok_meta = [], [], [], []
    skipped = 0
    for ch, emb, cid, meta in zip(all_chunks, embeddings, all_ids, all_meta):
        if emb is None:
            skipped += 1
            continue
        ok_chunks.append(ch)
        ok_embeds.append(emb)
        ok_ids.append(cid)
        ok_meta.append(meta)
    if skipped:
        print(f"  ⚠ Skipped {skipped} chunks with failed embeddings")

    if not ok_chunks:
        print("⚠ All embeddings failed. Check your Ollama server.")
        return

    BATCH = 100
    for i in range(0, len(ok_chunks), BATCH):
        s, e = i, i + BATCH
        collection.upsert(
            documents=ok_chunks[s:e],
            embeddings=ok_embeds[s:e],
            ids=ok_ids[s:e],
            metadatas=ok_meta[s:e],
        )
        print(f"  saved {min(e, len(ok_chunks))}/{len(ok_chunks)}")

    _save_cache()
    print("✅ Indexing complete.")

# ── Retrieval ─────────────────────────────────────────────────────────────────
def _retrieve(question: str, n_fetch: int = 10, n_use: int = 4):
    _load_cache()
    collection = client.get_collection("repo")
    q_emb = embed(question)

    if q_emb is None:
        print("⚠ Failed to embed your question. Is Ollama running?")
        return "", []

    results = collection.query(
        query_embeddings=[q_emb],
        n_results=n_fetch,
        include=["documents", "distances", "metadatas"],
    )

    docs      = results["documents"][0]
    distances = results["distances"][0]
    metas     = results["metadatas"][0]

    if VERBOSE:
        print("  [debug] Top distances:")
        for d, m in zip(distances, metas):
            print(f"    {d:.4f}  {m['file']} chunk {m['chunk']}")

    # Cosine distance: 0 = identical, 2 = opposite.
    # NL→code queries typically land 0.3–1.0; use 1.0 as a generous cutoff.
    threshold = 1.0
    pairs = [
        (doc, dist, meta)
        for doc, dist, meta in zip(docs, distances, metas)
        if dist < threshold
    ]
    pairs.sort(key=lambda x: x[1])
    top = pairs[:n_use]

    if not top:
        return "", []

    context = "\n\n---\n\n".join(
        f"# {p[2]['file']} (chunk {p[2]['chunk']})\n{p[0]}" for p in top
    )
    sources = list({p[2]["file"] for p in top})
    return context, sources

# ── Ask ───────────────────────────────────────────────────────────────────────
def ask(question: str):
    context, sources = _retrieve(question)

    if not context.strip():
        print("⚠ No relevant code found. Try re-indexing or rephrasing your question.")
        return

    prompt = f"""You are a senior software engineer reviewing a codebase.
Answer the question using ONLY the code context provided.
If the context is insufficient, say so explicitly — do not guess.

Code context:
{context}

Question: {question}

Answer:"""

    print(f"\n📎 Sources: {', '.join(sources)}\n")
    print("AI:\n")

    try:
        res = requests.post(
            OLLAMA_CHAT,
            json={
                "model": CHAT_MODEL,
                "prompt": prompt,
                "stream": True,
                "options": {"temperature": 0.1, "num_predict": 1024},
            },
            stream=True,
            timeout=120,
        )
        for line in res.iter_lines():
            if line:
                data = json.loads(line)
                print(data.get("response", ""), end="", flush=True)
                if data.get("done"):
                    break
        print()
    except Exception as e:
        print(f"\n⚠ Chat error: {e}")

# ── Search ────────────────────────────────────────────────────────────────────
def search(query: str):
    context, sources = _retrieve(query, n_fetch=8, n_use=5)

    if not context.strip():
        print("⚠ No results found.")
        return

    print(f"\n📎 Files: {', '.join(sources)}\n")
    for i, block in enumerate(context.split("\n\n---\n\n"), 1):
        print(f"── Result {i} ──")
        print(block[:600])
        print()

# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  ai index")
        print("  ai ask \"question\"")
        print("  ai search \"query\"")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "index":
        index_repo()
    elif cmd == "ask":
        if len(sys.argv) < 3:
            print("Usage: ai ask \"your question\"")
            sys.exit(1)
        ask(" ".join(sys.argv[2:]))
    elif cmd == "search":
        if len(sys.argv) < 3:
            print("Usage: ai search \"your query\"")
            sys.exit(1)
        search(" ".join(sys.argv[2:]))
    else:
        print(f"Unknown command: {cmd}")
        print("Commands: index, ask, search")

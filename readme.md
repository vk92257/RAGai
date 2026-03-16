# ai — Local RAG CLI for Codebases

A local, privacy-first CLI that indexes your codebase into a vector store and lets you ask questions about it using a local LLM. No data leaves your machine.

**Stack:** Python 3 · Ollama · nomic-embed-text · qwen2.5-coder:7b · ChromaDB

---

## Prerequisites

| Requirement | Check |
|-------------|-------|
| macOS / Linux | — |
| Python 3.10+ | `python3 --version` |
| [Ollama](https://ollama.com) installed | `ollama --version` |

---

## Quick Start

```bash
# 1. Clone the repo
git clone <repo-url> && cd aiLLM

# 2. Run full setup (venv + deps + models + shell alias)
make setup

# 3. Reload your shell
source ~/.zshrc   # or ~/.bashrc

# 4. cd into any project and index it
cd ~/my-project
ai index

# 5. Ask questions
ai ask "what does this repo do?"
```

Or do it step by step — see below.

---

## Step-by-Step Setup

### 1. Clone and enter the directory

```bash
git clone <repo-url>
cd aiLLM
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

### 3. Activate it and install dependencies

```bash
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Pull the Ollama models

```bash
ollama pull nomic-embed-text
ollama pull qwen2.5-coder:7b
```

### 5. Add the shell alias

Add this line to your `~/.zshrc` (or `~/.bashrc`):

```bash
alias ai="$(pwd)/venv/bin/python3 $(pwd)/ai.py"
```

Then reload:

```bash
source ~/.zshrc
```

### 6. Verify

```bash
ai index    # should scan and index the current directory
ai ask "explain this code"
```

---

## Usage

Run these commands from inside any project directory you want to query.

### Index the current repo

```bash
ai index
```

Scans for source files (`.py`, `.java`, `.kt`, `.swift`, `.js`, `.ts`, `.cfg`, `.sql`), chunks them, embeds with `nomic-embed-text`, and stores in a local ChromaDB vector database.

Indexing is **incremental** — re-running skips already-indexed chunks.

### Ask a question

```bash
ai ask "where is the database connection pool configured?"
```

Retrieves the most relevant code chunks, builds a context-grounded prompt, and streams an answer from the local LLM.

### Search for code

```bash
ai search "authentication middleware"
```

Returns the top matching code chunks without sending them to the LLM — useful for quick lookups.

### Verbose / debug mode

```bash
AI_VERBOSE=1 ai ask "how does auth work?"
```

Prints cosine distances for all retrieved chunks so you can tune relevance.

---

## Re-indexing from Scratch

If you change branches or want a fresh index, delete the generated data and re-index:

```bash
# from inside the project directory
rm -rf chroma_db .embed_cache.json
ai index
```

Or use the Makefile:

```bash
make clean    # removes chroma_db and embed cache
ai index
```

---

## Configuration

These are the defaults in `ai.py`. Edit them to tune behavior.

| Parameter | Default | Description |
|-----------|---------|-------------|
| `EMBED_MODEL` | `nomic-embed-text` | Ollama embedding model |
| `CHAT_MODEL` | `qwen2.5-coder:7b` | Ollama chat model (use `:14b` for better accuracy) |
| `MAX_EMBED_CHARS` | `4000` | Max characters sent to the embedding API |
| `chunk max_size` | `1000` | Target chunk size in characters |
| `chunk overlap` | `100` | Overlap between chunks to preserve context |
| `n_fetch` | `10` | Candidates retrieved from vector DB |
| `n_use` | `4` | Best chunks passed to the LLM |
| `threshold` | `1.0` | Cosine distance cutoff (0 = identical, 2 = opposite) |
| `temperature` | `0.1` | LLM temperature — keep low for factual code Q&A |
| `workers` | `4` | Concurrent embedding threads |

---

## Project Structure

```
aiLLM/
├── ai.py                 # main CLI script
├── requirements.txt      # Python dependencies
├── Makefile              # setup / clean / alias helpers
├── readme.md             # this file
├── v1.md                 # optimization guide (reference)
├── chroma_db/            # vector store (auto-created, gitignored)
└── .embed_cache.json     # embedding cache (auto-created, gitignored)
```

---

## Troubleshooting

### "No relevant code found"

- **Re-index from scratch:** `rm -rf chroma_db .embed_cache.json && ai index`
- **Check Ollama is running:** `ollama list` should show your models
- **Use verbose mode:** `AI_VERBOSE=1 ai ask "your question"` to inspect distances

### ModuleNotFoundError: chromadb

Your alias is pointing to the system Python instead of the venv Python.

```bash
# Verify chromadb is installed in the venv
./venv/bin/pip list | grep chroma

# Fix the alias — it must use the venv python
grep "alias ai" ~/.zshrc
```

### SSL / TLS certificate errors (corporate VPN)

```bash
# Option 1: disconnect VPN and retry
pip install -r requirements.txt

# Option 2: point pip to system certs
export SSL_CERT_FILE=/etc/ssl/cert.pem
export REQUESTS_CA_BUNDLE=/etc/ssl/cert.pem
pip install -r requirements.txt
```

### Embedding errors: "input length exceeds context length"

A few oversized chunks may fail — this is expected and those chunks are skipped. If many chunks fail, try reducing `MAX_EMBED_CHARS` in `ai.py`.

---

## Supported File Types

`.py` · `.java` · `.kt` · `.swift` · `.js` · `.ts` · `.cfg` · `.sql`

To add more, edit the `EXTS` set in the `index_repo()` function.

---

## License

Internal tool — not for redistribution.

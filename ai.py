#!/usr/bin/env python3

import sys
import os
import chromadb
import requests
from tqdm import tqdm

OLLAMA_CHAT = "http://localhost:11434/api/generate"
OLLAMA_EMBED = "http://localhost:11434/api/embeddings"
EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "qwen2.5-coder:7b"

client = chromadb.PersistentClient(path="./chroma_db")

def embed(text):
    res = requests.post(OLLAMA_EMBED, json={
        "model": EMBED_MODEL,
        "prompt": text
    })
    return res.json()["embedding"]

def index_repo(path="."):
    collection = client.get_or_create_collection("repo")

    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in [".git", "node_modules", "build", "venv", "chroma_db"]]

        for file in files:
            if file.endswith((".py", ".java", ".kt", ".swift", ".js", ".ts", ".cfg", ".sql")):
                file_path = os.path.join(root, file)

                try:
                    with open(file_path, "r", errors="ignore") as f:
                        content = f.read()

                        chunks = [content[i:i+800] for i in range(0, len(content), 800)]

                        for i, chunk in enumerate(chunks):
                            embedding = embed(chunk)
                            collection.add(
                                documents=[chunk],
                                embeddings=[embedding],
                                ids=[f"{file_path}_{i}"],
                                metadatas=[{"file": file_path}]
                            )
                except:
                    pass

    print("✅ Indexing complete.")

def ask(question):
    collection = client.get_collection("repo")

    query_embedding = embed(question)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=5
    )

    context = "\n\n".join(results["documents"][0])

    prompt = f"""
You are a senior software engineer.

Use ONLY the context below.

Context:
{context}

Question:
{question}
"""

    res = requests.post(OLLAMA_CHAT, json={
        "model": CHAT_MODEL,
        "prompt": prompt,
        "stream": False
    })

    print("\nAI:\n")
    print(res.json()["response"])


def search(query):
    collection = client.get_collection("repo")
    query_embedding = embed(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=5
    )

    for i, doc in enumerate(results["documents"][0]):
        print(f"\nResult {i+1}:")
        print(doc[:500])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  ai index")
        print("  ai ask \"question\"")
        print("  ai search \"query\"")
        sys.exit(1)

    command = sys.argv[1]

    if command == "index":
        index_repo()
    elif command == "ask":
        ask(" ".join(sys.argv[2:]))
    elif command == "search":
        search(" ".join(sys.argv[2:]))
    else:
        print("Unknown command.")


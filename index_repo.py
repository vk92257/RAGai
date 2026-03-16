import requests

res = requests.post("http://localhost:11434/api/embeddings", json={
    "model": "nomic-embed-text",
    "prompt": "hello world"
})

print(len(res.json()["embedding"]))


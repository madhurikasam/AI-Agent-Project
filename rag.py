import sys
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding
from groq import Groq
from dotenv import load_dotenv
load_dotenv()
client = Groq()
MODEL = "openai/gpt-oss-20b"
embedder = TextEmbedding("BAAI/bge-small-en-v1.5")


def load_chunks(folder="docs", size=500, overlap=100):
    chunks = []
    for path in Path(folder).glob("*.txt"):
        text = path.read_text(encoding="utf-8")
        start = 0
        while start < len(text):
            piece = text[start:start + size].strip()
            if piece:
                chunks.append({"source": path.name, "text": piece})
            start += size - overlap
    return chunks


def embed(texts):
    vectors = np.array(list(embedder.embed(texts)))
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


CHUNKS = load_chunks()
if not CHUNKS:
    sys.exit("No .txt files found in the docs folder.")
VECTORS = embed([f"{c['source']}: {c['text']}" for c in CHUNKS])

def search(question, k=3):
    q = embed([question])[0]
    scores = VECTORS @ q

    named = {
        c["source"]
        for c in CHUNKS
        if Path(c["source"]).stem.lower() in question.lower()
    }

    if named:
        hits = []
        for source in named:
            idx = [i for i, c in enumerate(CHUNKS) if c["source"] == source]
            idx.sort(key=lambda i: scores[i], reverse=True)
            hits += idx[:k]
    else:
        hits = list(np.argsort(scores)[::-1][: k * 2])

    return [(CHUNKS[i], float(scores[i])) for i in hits]


def answer(question):
    hits = search(question)
    for chunk, score in hits:
        print(f"  [retrieved] {chunk['source']} (score {score:.2f})")

    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c, _ in hits)
    system = (
        "Answer using only the context below. If the answer is not in the "
        "context, say you don't know. Mention which file the answer came from.\n\n"
        "CONTEXT:\n" + context
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ],
        max_tokens=1000,
    )
    print(response.choices[0].message.content)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python rag.py "your question"')
    else:
        answer(" ".join(sys.argv[1:]))
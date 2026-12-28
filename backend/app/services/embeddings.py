"""Step 3: chunks -> Gemini embeddings -> FAISS index.

Run from backend/:
    python -m app.services.embeddings                      build the index
    python -m app.services.embeddings "your question"      try a search
"""
import json
import sys
import time
from functools import lru_cache

import faiss
import numpy as np
from google import genai
from google.genai import errors, types

from app import config

BATCH = 50


@lru_cache(maxsize=1)
def client():
    """One shared client. A temporary one gets closed before its request is sent."""
    if not config.GEMINI_API_KEY:
        sys.exit("GEMINI_API_KEY is missing. Add it to backend/.env")
    return genai.Client(api_key=config.GEMINI_API_KEY)


def normalise(vectors):
    """Unit length, so that inner product equals cosine similarity."""
    array = np.array(vectors, dtype="float32")
    return array / np.linalg.norm(array, axis=1, keepdims=True)


def embed(texts, task_type):
    """task_type is RETRIEVAL_DOCUMENT for chunks and RETRIEVAL_QUERY for questions."""
    api, vectors = client(), []
    settings = types.EmbedContentConfig(task_type=task_type, output_dimensionality=config.EMBEDDING_DIM)
    for start in range(0, len(texts), BATCH):
        for attempt in range(4):
            try:
                result = api.models.embed_content(model=config.EMBEDDING_MODEL,
                                                  contents=texts[start:start + BATCH], config=settings)
                break
            except errors.APIError as error:
                if error.code != 429 or attempt == 3:
                    raise
                print("Rate limit reached, waiting 60 seconds...")
                time.sleep(60)
        vectors += [e.values for e in result.embeddings]
        print(f"embedded {len(vectors)}/{len(texts)}", file=sys.stderr)
    return normalise(vectors)


def load_chunks():
    return [json.loads(line) for line in (config.DATA / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]


def build_index():
    chunks = load_chunks()
    vectors = embed([c["text"] for c in chunks], "RETRIEVAL_DOCUMENT")
    index = faiss.IndexFlatIP(config.EMBEDDING_DIM)     # exact search; plenty for ~100 chunks
    index.add(vectors)
    config.STORE.mkdir(exist_ok=True)
    faiss.write_index(index, str(config.STORE / "index.faiss"))
    print(f"Saved {index.ntotal} vectors to {config.STORE.name}/index.faiss")


def search(question, k=5):
    """Return [(score, chunk)] ordered by similarity. Row n of the index is chunk n."""
    index = faiss.read_index(str(config.STORE / "index.faiss"))
    chunks = load_chunks()
    scores, rows = index.search(embed([question], "RETRIEVAL_QUERY"), k)
    return [(float(score), chunks[row]) for score, row in zip(scores[0], rows[0])]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for score, chunk in search(" ".join(sys.argv[1:])):
            print(f"{score:.3f}  {chunk['source']}")
    else:
        build_index()
"""Step 4: hybrid retrieval = vector search (meaning) + BM25 (exact words)."""
import collections
import math
import re
from functools import lru_cache

import faiss

from app import config
from app.services.embeddings import embed, load_chunks

STOPWORDS = set("a an the is are do does i my me of to in on for and or if it what how when can".split())


def tokenize(text):
    return [t for t in re.findall(r"[a-z0-9₹]+(?:[.,]\d+)*%?", text.lower()) if t not in STOPWORDS]


class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.docs = [collections.Counter(tokenize(t)) for t in texts]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.average = sum(self.lengths) / len(self.docs)
        self.df = collections.Counter(term for d in self.docs for term in d)
        self.k1, self.b = k1, b

    def rank(self, query):
        """Chunk numbers that share a word with the query, best first."""
        scores = collections.defaultdict(float)
        for term in set(tokenize(query)):
            if term not in self.df:
                continue
            idf = math.log(1 + (len(self.docs) - self.df[term] + 0.5) / (self.df[term] + 0.5))
            for i, doc in enumerate(self.docs):
                if doc[term]:
                    norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
                    scores[i] += idf * doc[term] * (self.k1 + 1) / (doc[term] + norm)
        return sorted(scores, key=scores.get, reverse=True)


def fuse(rankings, k=60):
    """Reciprocal Rank Fusion: combines ranks, so the two score scales never need matching."""
    scores = collections.defaultdict(float)
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] += 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)


@lru_cache(maxsize=1)
def store():
    chunks = load_chunks()
    index = faiss.read_index(str(config.STORE / "index.faiss"))
    return chunks, index, BM25([c["text"] for c in chunks])


def retrieve(query, k=5, mode="hybrid", vector=None):
    """mode is 'vector', 'bm25' or 'hybrid'. Pass vector to reuse an embedding."""
    chunks, index, bm25 = store()
    rankings = []
    if mode != "bm25":
        if vector is None:
            vector = embed([query], "RETRIEVAL_QUERY")
        rankings.append([int(i) for i in index.search(vector, 20)[1][0]])
    if mode != "vector":
        rankings.append(bm25.rank(query)[:20])
    return [chunks[i] for i in fuse(rankings)[:k]]
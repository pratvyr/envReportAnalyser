"""TF-IDF + cosine similarity from scratch (stdlib only), then union-find
clustering so near-duplicate reports of the same incident group together.
"""
from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = set(
    "the a an and or of to in at near on for with was were is are be been "
    "it its this that from by as into over after before during reported report".split()
)
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenise(text: str) -> list:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 2]


def tfidf_vectors(texts: list) -> list:
    """Return list of {term: weight} dicts, L2-normalised."""
    docs = [Counter(tokenise(t)) for t in texts]
    n = len(docs)
    if n == 0:
        return []
    df = Counter()
    for doc in docs:
        df.update(doc.keys())
    vectors = []
    for doc in docs:
        vec = {}
        for term, count in doc.items():
            tf = 1.0 + math.log(count) if count else 0.0
            idf = math.log((1 + n) / (1 + df[term])) + 1.0
            vec[term] = tf * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vectors.append({t: v / norm for t, v in vec.items()})
    return vectors


def cosine(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return sum(w * big.get(t, 0.0) for t, w in small.items())


def cluster_texts(texts: list, threshold: float = 0.45) -> list:
    """Return a cluster id per text (ids assigned in first-seen order)."""
    n = len(texts)
    if n == 0:
        return []
    vectors = tfidf_vectors(texts)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(n):
        for j in range(i + 1, n):
            if cosine(vectors[i], vectors[j]) >= threshold:
                parent[find(j)] = find(i)

    labels, mapping = [], {}
    for i in range(n):
        root = find(i)
        if root not in mapping:
            mapping[root] = len(mapping)
        labels.append(mapping[root])
    return labels

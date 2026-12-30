"""Extractive summarisation fallback: rank sentences by keyword overlap."""
from __future__ import annotations

import re
from collections import Counter

from .clustering import tokenise

_SENT_RE = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list:
    return [s.strip() for s in _SENT_RE.split(text.strip()) if s.strip()]


def extractive_summary(text: str, max_sentences: int = 3) -> str:
    sentences = split_sentences(text)
    if not sentences:
        return ""
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
    freq = Counter(tokenise(text))
    scored = []
    for idx, sent in enumerate(sentences):
        toks = tokenise(sent)
        score = sum(freq[t] for t in toks) / (len(toks) or 1)
        if idx == 0:
            score *= 1.2  # lead sentence usually carries the incident
        scored.append((score, idx, sent))
    top = sorted(scored, reverse=True)[:max_sentences]
    return " ".join(s for _, _, s in sorted(top, key=lambda x: x[1]))

"""Simple extractive summarizer based on sentence scoring."""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import List

SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")
WORD_PATTERN = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str) -> List[str]:
    return [m.group(0).lower() for m in WORD_PATTERN.finditer(text)]


def split_sentences(text: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]


def score_sentences(text: str, max_sentences: int = 3) -> List[str]:
    sentences = split_sentences(text)
    if len(sentences) <= max_sentences:
        return sentences
    tokens = tokenize(text)
    freq = Counter(tokens)
    total = sum(freq.values()) or 1
    scores = []
    for sentence in sentences:
        sentence_tokens = tokenize(sentence)
        if not sentence_tokens:
            continue
        score = sum(freq[t] for t in sentence_tokens) / (len(sentence_tokens) or 1)
        scores.append((score, sentence))
    scores.sort(key=lambda s: s[0], reverse=True)
    top_sentences = [s for _, s in scores[:max_sentences]]
    # preserve original order
    ordered = [s for s in sentences if s in top_sentences]
    return ordered


def summarize(text: str, max_sentences: int = 3) -> str:
    selected = score_sentences(text, max_sentences=max_sentences)
    return " ".join(selected)


__all__ = ["summarize"]

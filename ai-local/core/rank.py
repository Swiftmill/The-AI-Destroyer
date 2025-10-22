"""Lightweight ranking helpers for facts."""
from __future__ import annotations

import math
from collections import Counter
from typing import Dict, Iterable, List, Tuple

from .store import read_json, write_json

INDEX_PATH = "index.json"


def _tokenize(text: str) -> List[str]:
    return [token.lower() for token in text.split() if token]


def load_index() -> Dict[str, any]:
    data = read_json(INDEX_PATH, default={"documents": [], "vocabulary": {}})
    data.setdefault("documents", [])
    data.setdefault("vocabulary", {})
    return data


def rebuild_index(documents: List[Dict[str, str]]) -> None:
    vocab: Dict[str, Dict[str, float]] = {}
    for idx, doc in enumerate(documents):
        tokens = _tokenize(doc.get("text", ""))
        counts = Counter(tokens)
        for token, count in counts.items():
            postings = vocab.setdefault(token, {})
            postings[str(idx)] = count
    write_json(INDEX_PATH, {"documents": documents, "vocabulary": vocab})


def add_document(doc: Dict[str, str]) -> None:
    index = load_index()
    docs = index.get("documents", [])
    docs.append(doc)
    rebuild_index(docs)


def rank(query: str, documents: List[Dict[str, str]], top_k: int = 3) -> List[Tuple[Dict[str, str], float]]:
    query_tokens = _tokenize(query)
    if not query_tokens:
        return []
    scores: List[Tuple[Dict[str, str], float]] = []
    for doc in documents:
        tokens = _tokenize(doc.get("text", ""))
        if not tokens:
            continue
        doc_counts = Counter(tokens)
        score = 0.0
        for token in query_tokens:
            score += doc_counts.get(token, 0)
        if score:
            scores.append((doc, score))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_k]


__all__ = ["load_index", "rebuild_index", "add_document", "rank"]

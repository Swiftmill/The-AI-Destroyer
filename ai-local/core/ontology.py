"""Alias and ontology management."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, Optional

from .store import read_json, write_json

ALIASES_PATH = "ontology/aliases.json"

_ALIAS_PATTERNS = [
    re.compile(r"^(?P<left>.+?)\s*=\s*(?P<right>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<left>.+?)\s+veut\s+dire\s+(?P<right>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<left>.+?)\s+c['e]st\s+(?P<right>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<left>.+?)\s+aka\s+(?P<right>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<left>.+?)\s+abr[eé]g[eé]\s+de\s+(?P<right>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<right>.+?)\s*\((?P<left>.+?)\)$", re.IGNORECASE),
]


@dataclass
class AliasMatch:
    alias: str
    canonical: str
    confidence: float


def load_aliases() -> Dict[str, str]:
    aliases = read_json(ALIASES_PATH, default={})
    return {k.lower(): v.lower() for k, v in aliases.items()}


def save_alias(alias: str, canonical: str) -> None:
    alias = alias.lower().strip()
    canonical = canonical.lower().strip()
    aliases = load_aliases()
    aliases[alias] = canonical
    write_json(ALIASES_PATH, aliases)


def detect_alias(text: str) -> Optional[AliasMatch]:
    text = text.strip()
    for pattern in _ALIAS_PATTERNS:
        m = pattern.match(text)
        if m:
            left = m.group("left").strip().lower()
            right = m.group("right").strip().lower()
            if left and right:
                confidence = 0.95 if pattern.pattern.startswith("^") else 0.8
                return AliasMatch(alias=left, canonical=right, confidence=confidence)
    return None


def normalize_text(text: str) -> str:
    aliases = load_aliases()
    words = re.split(r"(\W+)", text)
    normalized = []
    for token in words:
        key = token.lower()
        normalized.append(aliases.get(key, token))
    return "".join(normalized)


def resolve_alias(term: str) -> str:
    aliases = load_aliases()
    return aliases.get(term.lower(), term)


__all__ = [
    "load_aliases",
    "save_alias",
    "detect_alias",
    "normalize_text",
    "resolve_alias",
    "AliasMatch",
]

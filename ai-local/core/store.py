"""Utility helpers for local file storage with atomic writes and simple caching."""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

BASE_DIR = Path(__file__).resolve().parents[1] / "data"
CACHE_TTL_SECONDS = 60.0

_cache: Dict[str, tuple[float, Any]] = {}


def _full_path(path: str | Path) -> Path:
    path = Path(path)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


def read_json(path: str | Path, default: Any = None) -> Any:
    full = _full_path(path)
    try:
        with full.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json(path: str | Path, data: Any) -> None:
    full = _full_path(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=str(full.parent), encoding="utf-8") as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=2)
        tmp.flush()
        os.fsync(tmp.fileno())
        temp_name = tmp.name
    os.replace(temp_name, full)
    _cache.pop(str(full), None)


def append_jsonl(path: str | Path, records: Iterable[Dict[str, Any]]) -> None:
    full = _full_path(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=str(full.parent), encoding="utf-8") as tmp:
        for record in records:
            tmp.write(json.dumps(record, ensure_ascii=False) + "\n")
        tmp.flush()
        os.fsync(tmp.fileno())
        temp_name = tmp.name
    with full.open("a", encoding="utf-8") as dest:
        with open(temp_name, "r", encoding="utf-8") as src:
            for line in src:
                dest.write(line)
    os.remove(temp_name)
    _cache.pop(str(full), None)


def load_jsonl(path: str | Path) -> List[Dict[str, Any]]:
    full = _full_path(path)
    cache_key = str(full)
    cached = _cache.get(cache_key)
    now = time.time()
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        return cached[1]
    items: List[Dict[str, Any]] = []
    if not full.exists():
        _cache[cache_key] = (now, items)
        return items
    with full.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    _cache[cache_key] = (now, items)
    return items


def overwrite_jsonl(path: str | Path, records: Iterable[Dict[str, Any]]) -> None:
    full = _full_path(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=str(full.parent), encoding="utf-8") as tmp:
        for record in records:
            tmp.write(json.dumps(record, ensure_ascii=False) + "\n")
        tmp.flush()
        os.fsync(tmp.fileno())
        temp_name = tmp.name
    os.replace(temp_name, full)
    _cache.pop(str(full), None)


def touch_file(path: str | Path) -> None:
    full = _full_path(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    full.touch(exist_ok=True)


__all__ = [
    "read_json",
    "write_json",
    "append_jsonl",
    "load_jsonl",
    "overwrite_jsonl",
    "touch_file",
]

"""Web crawling utilities with basic HTML cleaning."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Optional

import httpx
from bs4 import BeautifulSoup

from .store import BASE_DIR

USER_AGENT = "MyLocalAI/0.1 (+https://example.local)"
CACHE_TTL = 60 * 60 * 6  # 6 hours


async def fetch_url(url: str, timeout: float = 10.0) -> Optional[str]:
    if not url.startswith(("http://", "https://")):
        return None
    cache_key = _cache_path(url)
    cached = _read_cache(cache_key)
    if cached:
        return cached
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=timeout) as client:
        try:
            resp = await client.get(url, follow_redirects=True)
            if resp.status_code != 200:
                return None
        except (httpx.RequestError, httpx.HTTPStatusError):
            return None
    text = resp.text
    _write_cache(cache_key, text)
    return text


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.extract()
    text = soup.get_text(" ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return BASE_DIR / "pages" / f"{digest}.txt"


def _read_cache(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    import time

    if path.stat().st_mtime + CACHE_TTL < time.time():
        return None
    return path.read_text(encoding="utf-8", errors="ignore")


def _write_cache(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


__all__ = ["fetch_url", "clean_html"]

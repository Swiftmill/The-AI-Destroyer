"""HTML search providers (DuckDuckGo first, Google fallback)."""
from __future__ import annotations

import asyncio
import re
from typing import Dict, List, Optional

import httpx

from .crawl import clean_html, fetch_url

DUCKDUCKGO_SEARCH = "https://duckduckgo.com/html/"
GOOGLE_SEARCH = "https://www.google.com/search"

_RESULT_RE = re.compile(r"https?://[\w./?=&%-]+", re.IGNORECASE)


async def ddg_search(query: str, limit: int = 5) -> List[Dict[str, str]]:
    params = {"q": query, "kl": "wt-wt", "ia": "web"}
    headers = {"User-Agent": "Mozilla/5.0"}
    async with httpx.AsyncClient(headers=headers, timeout=10.0) as client:
        resp = await client.get(DUCKDUCKGO_SEARCH, params=params)
        resp.raise_for_status()
    html = resp.text
    return _parse_duckduckgo(html, limit=limit)


async def google_search(query: str, limit: int = 5) -> List[Dict[str, str]]:
    headers = {"User-Agent": "Mozilla/5.0"}
    async with httpx.AsyncClient(headers=headers, timeout=10.0) as client:
        resp = await client.get(GOOGLE_SEARCH, params={"q": query, "hl": "fr"})
        resp.raise_for_status()
    return _parse_google(resp.text, limit=limit)


def _parse_duckduckgo(html: str, limit: int = 5) -> List[Dict[str, str]]:
    results: List[Dict[str, str]] = []
    for match in re.finditer(r'<a rel="nofollow" class="result__a" href="(?P<url>[^"]+)">(?P<title>.*?)</a>', html):
        url = httpx.URL(match.group("url"), allow_illegal_hosts=True).raw_path.decode("utf-8")
        title = re.sub(r"<.*?>", "", match.group("title"))
        if url.startswith("//"):
            url = "https:" + url
        results.append({"title": title, "url": url})
        if len(results) >= limit:
            break
    return results


def _parse_google(html: str, limit: int = 5) -> List[Dict[str, str]]:
    pattern = re.compile(r"<a href=\"/url\?q=(?P<url>[^&]+)&amp;.*?<h3.*?>(?P<title>.*?)</h3>", re.DOTALL)
    results: List[Dict[str, str]] = []
    for match in pattern.finditer(html):
        url = httpx.utils.unquote(match.group("url"))
        title = re.sub(r"<.*?>", "", match.group("title")).strip()
        if not url.startswith("http"):
            continue
        results.append({"title": title, "url": url})
        if len(results) >= limit:
            break
    return results


async def gather_pages(urls: List[str]) -> List[Dict[str, str]]:
    tasks = [fetch_url(url) for url in urls]
    pages = await asyncio.gather(*tasks)
    results = []
    for url, html in zip(urls, pages):
        if not html:
            continue
        text = clean_html(html)
        results.append({"url": url, "content": text})
    return results


async def web_search(query: str, limit: int = 5) -> List[Dict[str, str]]:
    try:
        hits = await ddg_search(query, limit=limit)
    except Exception:
        hits = []
    if not hits:
        try:
            hits = await google_search(query, limit=limit)
        except Exception:
            hits = []
    urls = [h["url"] for h in hits if h.get("url")]
    if not urls:
        return []
    return await gather_pages(urls)


__all__ = ["web_search", "ddg_search", "google_search", "gather_pages"]

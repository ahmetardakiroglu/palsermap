"""Yayıncıların kendi RSS akışlarını tarar."""

import asyncio
import calendar
from datetime import datetime, timezone

import feedparser
import requests

from config import USER_AGENT
from pipeline import fetch_pool, store
from sources import RSS_FEEDS

TIMEOUT = 12
ENTRIES_PER_FEED = 60
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml",
}
# Değişmeyen akışı yeniden indirmemek için (ETag / Last-Modified).
_validators: dict[str, dict] = {}


def published_at(entry) -> str | None:
    """Haberin kendi yayın zamanı (UTC). Kaynak bildirmediyse None; tarih uydurulmaz."""
    for field in ("published_parsed", "updated_parsed"):
        if entry.get(field):
            try:
                return datetime.fromtimestamp(calendar.timegm(entry[field]), tz=timezone.utc).isoformat()
            except (TypeError, ValueError, OverflowError):
                continue
    return None


def _fetch(name: str, url: str, lang: str):
    try:
        res = requests.get(url, headers={**HEADERS, **_validators.get(url, {})}, timeout=TIMEOUT)
        if res.status_code == 304:
            return [], None
        if res.status_code != 200:
            return [], f"HTTP {res.status_code}"
        items = [
            {
                "title": e.get("title", ""), "link": e.get("link", ""),
                "summary": e.get("summary", ""), "published_at": published_at(e),
                "source": name.split(" · ")[0], "lang": lang,
            }
            for e in feedparser.parse(res.content).entries[:ENTRIES_PER_FEED]
        ]
        keep = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}
        _validators[url] = {k: v for k, v in keep.items() if v}
        return items, None
    except requests.RequestException as e:
        return [], type(e).__name__


async def fetch_rss() -> dict:
    loop = asyncio.get_running_loop()
    results = await asyncio.gather(*(
        loop.run_in_executor(fetch_pool, _fetch, name, url, lang) for name, (url, lang) in RSS_FEEDS.items()
    ))
    failed = {name: err for name, (_, err) in zip(RSS_FEEDS, results) if err}
    stats = await store([item for items, _ in results for item in items])
    print(f"[rss] {len(RSS_FEEDS) - len(failed)}/{len(RSS_FEEDS)} kaynak, {stats}")
    if failed:
        print(f"[rss] Ulaşılamayan: {failed}")
    return {"sources_ok": len(RSS_FEEDS) - len(failed), "sources_failed": len(failed), **stats}

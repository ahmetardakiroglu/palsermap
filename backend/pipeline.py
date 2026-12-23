"""Bütün kaynakların ortak yolu: temizle, konumla, sınıfla, çevir, kaydet."""

import asyncio
import hashlib
import html
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from categorizer import CATEGORY_COLORS, classify
from config import RETENTION_DAYS, SNIPPET_MAX_CHARS
from database import INSERT_SQL, SAMPLE_LINK_PREFIX, get_connection, is_blocked
from geocoder import get_mentioned_countries, resolve_location, strip_dateline
from translator import build_bilingual

# Ağ taraması ve çeviri ayrı havuzlarda: yavaş çeviri taramayı bekletmez.
fetch_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix="palsermap-fetch")
translate_pool = ThreadPoolExecutor(max_workers=24, thread_name_prefix="palsermap-translate")

BATCH_SIZE = 100
_TAG_RE = re.compile(r"<[^>]+>")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_SPACE_RE = re.compile(r"\s+")
_BAD_TITLES = (
    "error 500", "server error", "404 not found", "access denied", "page not found",
    "bad gateway", "service unavailable", "that's an error", "just a moment",
)
_MOJIBAKE = ("Ã¢â‚¬", "Â\xa0", "ï¿½", "\ufffd", "Ã¼", "Ã§", "Ã–")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_id(link: str) -> str:
    return hashlib.sha256(link.encode("utf-8")).hexdigest()


def clean_text(raw: str) -> str:
    text = _TAG_RE.sub(" ", html.unescape(raw or ""))
    return _SPACE_RE.sub(" ", _CONTROL_RE.sub("", text)).strip()


def normalize_title(title: str) -> str:
    return " ".join(title.lower().split())


def _letters(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def make_snippet(summary: str, title: str) -> str:
    """
    Yayıncı metninden yalnızca kısa bir alıntı bırakır. Özetin tamamı hiçbir
    zaman veritabanına yazılmaz; başlığı tekrar eden özet de atılır.
    """
    if not SNIPPET_MAX_CHARS or not summary:
        return ""
    if len(summary) < len(title) + 40 and _letters(title) in _letters(summary):
        return ""
    if len(summary) <= SNIPPET_MAX_CHARS:
        return summary
    return summary[:SNIPPET_MAX_CHARS].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"


def _valid(title: str, link: str) -> bool:
    low = title.lower()
    return (
        len(title) >= 8
        and link.startswith(("http://", "https://"))
        and not any(b in low for b in _BAD_TITLES)
        and not any(m in title for m in _MOJIBAKE)
    )


async def _translate(item: dict) -> dict:
    original = {
        "title_tr": item["title"], "title_en": item["title"],
        "summary_tr": item["snippet"], "summary_en": item["snippet"],
        "original_lang": item.get("lang") or "unknown",
    }
    if "title_tr" in item:  # yapısal veri: iki dil de hazır, çeviri gerekmez
        return {**original, "title_tr": item["title_tr"], "original_lang": "data"}
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(
            translate_pool, build_bilingual, item["title"], item["snippet"], item.get("lang")
        )
    except Exception:
        return original


async def store(items: list[dict]) -> dict:
    """
    items: {title, link, source, summary?, published_at?, lang?}
    Açık veri kayıtları ayrıca lat, lon, location_name, country, category ve
    title_tr taşır; onlar için konum ve sınıf aranmaz.

    Konumu metinden güvenle bulunamayan haber atlanır. Varsayılan konum verilmez.
    """
    stats = {"received": len(items), "inserted": 0, "no_location": 0, "duplicate": 0, "skipped": 0}
    now = datetime.now(timezone.utc)
    oldest = (now - timedelta(days=RETENTION_DAYS)).isoformat()
    newest = (now + timedelta(minutes=10)).isoformat()

    async with get_connection() as db:
        rows = await (await db.execute("SELECT link, title_tr, title_en FROM news")).fetchall()
    links = {r[0] for r in rows}
    titles = {normalize_title(t) for r in rows for t in r[1:]}

    ready = []
    for raw in items:
        title = clean_text(raw.get("title", ""))
        link = (raw.get("link") or "").strip()
        summary = clean_text(raw.get("summary", ""))
        published = raw.get("published_at") or now.isoformat()
        if not _valid(title, link) or is_blocked(link) or not oldest <= published <= newest:
            stats["skipped"] += 1
            continue
        if link in links or normalize_title(title) in titles:
            stats["duplicate"] += 1
            continue

        item = {**raw, "title": title, "link": link, "published_at": min(published, now.isoformat())}
        if "lat" not in item:
            # Özet yalnızca burada, bellekte, konum ve sınıf bulmak için kullanılır.
            turkish = item.get("lang") == "tr"
            place = resolve_location(f"{strip_dateline(title)} {strip_dateline(summary)}", turkish)
            text = f"{title} {summary}"
            mentioned = get_mentioned_countries(text) if place else set()
            if not place or (mentioned and place["country"] not in mentioned):
                stats["no_location"] += 1
                continue
            item.update(place)
            item["category"] = classify(text)[0]
        item["snippet"] = make_snippet(summary, title)
        item.pop("summary", None)
        links.add(link)
        titles.add(normalize_title(title))
        ready.append(item)

    # Küçük gruplar halinde yazılır: haberler tarama bitmeden haritada belirir.
    for start in range(0, len(ready), BATCH_SIZE):
        batch = ready[start:start + BATCH_SIZE]
        texts = await asyncio.gather(*(_translate(i) for i in batch))
        async with get_connection() as db:
            cursor = await db.executemany(INSERT_SQL, [
                (
                    make_id(i["link"]), t["title_tr"], t["title_en"], t["summary_tr"], t["summary_en"],
                    t["original_lang"], i["source"], i["link"], i["lat"], i["lon"],
                    i.get("country", ""), i.get("location_name", ""), i["category"],
                    CATEGORY_COLORS[i["category"]], now_iso(), i["published_at"],
                )
                for i, t in zip(batch, texts)
            ])
            stats["inserted"] += max(cursor.rowcount, 0)
            # Gerçek haber geldiği anda örnek kayıtlar kaldırılır.
            await db.execute("DELETE FROM news WHERE link LIKE ?", (SAMPLE_LINK_PREFIX + "%",))
            await db.commit()
    return stats

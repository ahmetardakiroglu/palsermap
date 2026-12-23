"""SQLite katmanı. palsermap.db dosyası ilk açılışta kendiliğinden oluşur."""

from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import aiosqlite

from config import BLOCKED_DOMAINS, DB_PATH, MAX_RECORDS, RETENTION_DAYS
from geocoder import fold

SCHEMA = """
CREATE TABLE IF NOT EXISTS news (
    id TEXT PRIMARY KEY,
    title_tr TEXT NOT NULL,
    title_en TEXT NOT NULL,
    summary_tr TEXT,
    summary_en TEXT,
    original_lang TEXT,
    source TEXT,
    link TEXT UNIQUE NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    country TEXT,
    location_name TEXT,
    category TEXT,
    color TEXT,
    created_at TEXT NOT NULL,
    published_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_news_published ON news(published_at DESC, category);
"""

INSERT_SQL = """
INSERT OR IGNORE INTO news (
    id, title_tr, title_en, summary_tr, summary_en, original_lang,
    source, link, lat, lon, country, location_name,
    category, color, created_at, published_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

# ".invalid" alan adı RFC 2606 gereği asla gerçek bir siteye gitmez.
SAMPLE_LINK_PREFIX = "https://ornek.palsermap.invalid/"


def get_connection():
    return aiosqlite.connect(DB_PATH, timeout=30)


async def register_search(db):
    """PM_FOLD(): Türkçe harfleri doğru küçülten arama fonksiyonu."""
    await db.create_function("PM_FOLD", 1, lambda s: fold(s or ""), deterministic=True)


async def init_db():
    async with get_connection() as db:
        # WAL: tarama yazarken harita okumaya devam edebilir.
        await db.execute("PRAGMA journal_mode=WAL")
        await db.executescript(SCHEMA)
        await db.commit()
    await purge()


def is_blocked(link: str) -> bool:
    host = (urlsplit(link).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in BLOCKED_DOMAINS)


async def purge() -> int:
    """Süresi dolan, sınırı aşan ve kaldırılması istenen kayıtları siler."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)).isoformat()
    async with get_connection() as db:
        before = db.total_changes
        await db.execute("DELETE FROM news WHERE published_at < ?", (cutoff,))
        await db.execute(
            "DELETE FROM news WHERE id NOT IN (SELECT id FROM news ORDER BY published_at DESC LIMIT ?)",
            (MAX_RECORDS,),
        )
        if BLOCKED_DOMAINS:
            rows = await (await db.execute("SELECT id, link FROM news")).fetchall()
            await db.executemany(
                "DELETE FROM news WHERE id = ?", [(i,) for i, link in rows if is_blocked(link)]
            )
        await db.commit()
        return db.total_changes - before

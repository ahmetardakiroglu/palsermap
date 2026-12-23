"""
Örnek veri: hiçbir kaynağa ulaşılamadığında harita boş kalmasın diye.

Kayıtlar haber gibi görünmez, hiçbir kuruma atfedilmez ve ilk gerçek haberle
birlikte silinir (bkz. pipeline.store).
"""

from datetime import datetime, timedelta, timezone

from categorizer import CATEGORY_COLORS
from database import INSERT_SQL, SAMPLE_LINK_PREFIX, get_connection
from pipeline import make_id

_PLACES = [
    ("İstanbul", "Istanbul", 41.01, 28.98, "Turkey", "general"),
    ("Ankara", "Ankara", 39.93, 32.86, "Turkey", "politics"),
    ("İzmir", "Izmir", 38.42, 27.14, "Turkey", "economy"),
    ("Trabzon", "Trabzon", 41.00, 39.72, "Turkey", "general"),
    ("Londra", "London", 51.51, -0.13, "United Kingdom", "economy"),
    ("Paris", "Paris", 48.86, 2.35, "France", "politics"),
    ("Berlin", "Berlin", 52.52, 13.40, "Germany", "tech"),
    ("Kahire", "Cairo", 30.04, 31.24, "Egypt", "general"),
    ("Nairobi", "Nairobi", -1.29, 36.82, "Kenya", "tech"),
    ("Mumbai", "Mumbai", 19.08, 72.88, "India", "economy"),
    ("Tokyo", "Tokyo", 35.68, 139.69, "Japan", "tech"),
    ("Sidney", "Sydney", -33.87, 151.21, "Australia", "general"),
    ("New York", "New York", 40.71, -74.01, "USA", "politics"),
    ("Meksiko", "Mexico City", 19.43, -99.13, "Mexico", "general"),
    ("São Paulo", "São Paulo", -23.55, -46.63, "Brazil", "economy"),
]


async def seed_if_empty() -> int:
    async with get_connection() as db:
        if (await (await db.execute("SELECT 1 FROM news LIMIT 1")).fetchone()) is not None:
            return 0
        now = datetime.now(timezone.utc)
        rows = []
        for i, (tr, en, lat, lon, country, category) in enumerate(_PLACES):
            link = f"{SAMPLE_LINK_PREFIX}{i}"
            when = (now - timedelta(hours=i * 2 + 1)).isoformat()
            rows.append((
                make_id(link), f"Örnek kayıt: {tr}", f"Sample entry: {en}",
                "Bu bir haber değildir. Haber kaynaklarına bağlanıldığında kaldırılır.",
                "This is not a news story. It is removed once sources are reachable.",
                "data", "PalserMap", link, lat, lon, country, tr,
                category, CATEGORY_COLORS[category], when, when,
            ))
        await db.executemany(INSERT_SQL, rows)
        await db.commit()
    print(f"[ornek] Kaynaklara ulaşılamadı, {len(rows)} örnek kayıt eklendi.")
    return len(rows)

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from ai_summary import SummaryError, summarize
from config import CORS_ORIGINS, MAX_RECORDS, OPEN_DATA_INTERVAL_MINUTES, RSS_INTERVAL_MINUTES
from database import SAMPLE_LINK_PREFIX, get_connection, init_db, purge, register_search
from geocoder import fold
from open_data import fetch_events, fetch_gdelt
from rss_parser import fetch_rss
from seed_data import seed_if_empty

scheduler = AsyncIOScheduler(timezone="UTC")
scan_lock = asyncio.Lock()
gdelt_lock = asyncio.Lock()
state: dict = {"last_update": None}


async def run_scan() -> dict:
    """RSS + olay verisi. Hata olsa da sunucu çalışmaya devam eder."""
    if scan_lock.locked():
        return {"status": "already_running"}
    async with scan_lock:
        result: dict = {"status": "completed"}
        for name, job in (("events", fetch_events), ("rss", fetch_rss)):
            try:
                result[name] = await job()
            except Exception as e:
                print(f"[main] {name}: {e!r}")
                result[name] = {"error": type(e).__name__}
        await purge()
        await seed_if_empty()
        # Hiçbir kaynağa ulaşılamadıysa "güncellendi" denmez.
        reached = result["rss"].get("sources_ok") or len(result["events"].get("errors", [1, 1])) < 2
        if reached:
            state["last_update"] = datetime.now(timezone.utc).isoformat()
        else:
            result["status"] = "sources_unreachable"
        return {**result, "last_update": state["last_update"]}


async def run_gdelt():
    if gdelt_lock.locked():
        return
    async with gdelt_lock:
        try:
            if (await fetch_gdelt())["inserted"]:
                state["last_update"] = datetime.now(timezone.utc).isoformat()
        except Exception as e:
            print(f"[main] gdelt: {e!r}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # İlk tarama arka planda: sunucu beklemeden açılır.
    first = [asyncio.create_task(run_scan()), asyncio.create_task(run_gdelt())]
    scheduler.add_job(run_scan, "interval", minutes=RSS_INTERVAL_MINUTES)
    scheduler.add_job(run_gdelt, "interval", minutes=OPEN_DATA_INTERVAL_MINUTES)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)
    for task in first:
        task.cancel()


app = FastAPI(title="PalserMap API", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=2000)
app.add_middleware(
    CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["*"]
)

COLUMNS = (
    "id, title_tr, title_en, summary_tr, summary_en, original_lang, source, link, "
    "lat, lon, country, location_name, category, published_at"
)


def serialize(row, lang: str) -> dict:
    (id_, title_tr, title_en, sum_tr, sum_en, original, source, link,
     lat, lon, country, place, category, published) = row
    sample = link.startswith(SAMPLE_LINK_PREFIX)
    return {
        "id": id_,
        "title": title_tr if lang == "tr" else title_en,
        "snippet": (sum_tr if lang == "tr" else sum_en) or "",
        "translated": original not in (lang, "data", "unknown") and title_tr != title_en,
        "source": source,
        "link": None if sample else link,
        "sample": sample,
        "lat": lat,
        "lng": lon,
        "country": country,
        "location_name": place,
        "category": category,
        "published_at": published,
    }


@app.get("/api/news")
async def get_news(
    lang: str = Query("tr", pattern="^(tr|en)$"),
    hours: int = Query(48, ge=1, le=168),
    q: str = Query("", max_length=100, description="Şehir, ülke, kaynak veya kelime"),
):
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    sql, params = f"SELECT {COLUMNS} FROM news WHERE published_at >= ?", [since]
    async with get_connection() as db:
        # Her sözcük ayrı aranır: "izmir yangın" ikisini de içeren haberleri bulur.
        for word in fold(q).split()[:6]:
            sql += (
                " AND instr(PM_FOLD(title_tr || ' ' || title_en || ' ' || location_name"
                " || ' ' || country || ' ' || source), ?) > 0"
            )
            params.append(word)
        if q.strip():
            await register_search(db)
        cursor = await db.execute(f"{sql} ORDER BY published_at DESC LIMIT {MAX_RECORDS}", params)
        items = [serialize(r, lang) for r in await cursor.fetchall()]
    return {"count": len(items), "items": items}


@app.post("/api/news/{news_id}/summary")
async def news_summary(news_id: str, lang: str = Query("tr", pattern="^(tr|en)$")):
    async with get_connection() as db:
        cursor = await db.execute(
            f"SELECT title_{lang}, summary_{lang} FROM news WHERE id = ? AND link NOT LIKE ?",
            (news_id, SAMPLE_LINK_PREFIX + "%"),
        )
        row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "not_found")
    try:
        return {"summary": await asyncio.to_thread(summarize, news_id, row[0], row[1] or "", lang)}
    except SummaryError as e:
        raise HTTPException(e.status, e.code)


@app.get("/api/status")
async def get_status():
    return {"last_update": state["last_update"], "scanning": scan_lock.locked() or gdelt_lock.locked()}


@app.post("/api/fetch-now")
async def fetch_now():
    return await run_scan()


@app.get("/")
async def root():
    return {"name": "PalserMap API", "status": "ok"}

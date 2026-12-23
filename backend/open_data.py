"""
Yeniden kullanıma açık veri kaynakları.

  GDELT Project  Dünya basınının açık dizini (başlık + bağlantı). Ticari kullanım
                 dahil serbest; kaynak gösterimi ve bağlantı ister.
  USGS           Depremler. ABD kamu kurumu verisi, kamu malı.
  NASA EONET     Yangın, fırtına, volkan gibi doğa olayları. Açık veri.

USGS ve EONET kesin koordinat verir; GDELT başlıkları diğer haberler gibi
geocoder.py ile konumlanır. GDELT'in haber görselleri bilerek alınmaz.
"""

import asyncio
from datetime import datetime, timezone

import requests

from config import USER_AGENT
from pipeline import fetch_pool, store

HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}
TIMEOUT = 25

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_DELAY_SECONDS = 6  # GDELT 5 saniyede en çok bir istek ister
USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/{}.geojson"
EONET_URL = "https://eonet.gsfc.nasa.gov/api/v3/events"

# Türkiye: il adlarıyla ayrı sorgular, yerel haber kapsaması için.
_TR_PROVINCES = [
    "adana", "adıyaman", "afyonkarahisar", "aksaray", "amasya", "ankara", "antalya", "ardahan",
    "artvin", "aydın", "balıkesir", "bartın", "batman", "bayburt", "bilecik", "bingöl", "bitlis",
    "burdur", "bursa", "çanakkale", "çankırı", "çorum", "denizli", "diyarbakır", "düzce", "edirne",
    "elazığ", "erzincan", "erzurum", "eskişehir", "gaziantep", "giresun", "gümüşhane", "hakkari",
    "hatay", "ığdır", "isparta", "istanbul", "izmir", "kahramanmaraş", "karabük", "karaman",
    "kastamonu", "kayseri", "kilis", "kırıkkale", "kırklareli", "kırşehir", "kocaeli", "konya",
    "kütahya", "malatya", "manisa", "mardin", "mersin", "muğla", "nevşehir", "niğde", "osmaniye",
    "sakarya", "samsun", "şanlıurfa", "siirt", "sinop", "şırnak", "sivas", "tekirdağ", "trabzon",
    "tunceli", "yalova", "yozgat", "zonguldak",
]
# GDELT, FIPS ülke kodları kullanır (Türkiye = TU, Almanya = GM, Japonya = JA ...).
_COUNTRIES = [
    "US", "UK", "CA", "AS", "NZ", "EI", "GM", "FR", "SP", "IT", "PO", "NL", "SW", "NO", "PL",
    "GR", "RO", "HU", "UP", "RS", "AJ", "GG", "IS", "IR", "IZ", "SY", "LE", "EG", "SA", "AE",
    "IN", "PK", "CH", "JA", "KS", "ID", "RP", "NI", "KE", "SF", "MX", "BR", "AR", "CI", "CO",
]
_LANGS = {"turkish": "tr", "english": "en"}


def _tr_queries():
    for i in range(0, len(_TR_PROVINCES), 8):
        yield f"({' OR '.join(_TR_PROVINCES[i:i + 8])}) sourcecountry:TU"


GDELT_QUERIES = [*_tr_queries(), *(f"sourcecountry:{c}" for c in _COUNTRIES)]
_seeded_queries: set[str] = set()
_cursor = 0


def _iso(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def _get_json(url: str, params: dict | None = None) -> dict:
    res = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    res.raise_for_status()
    return res.json()  # GDELT sınır aşımında düz metin döner; ValueError üst katmanda yakalanır


def parse_usgs(data: dict) -> list[dict]:
    items = []
    for f in data.get("features", []):
        p, (lon, lat, *rest) = f["properties"], f["geometry"]["coordinates"]
        if p.get("type", "earthquake") != "earthquake" or p.get("mag") is None:
            continue
        place = p.get("place") or "Unknown area"
        items.append({
            "title": f"M{p['mag']:.1f} earthquake: {place}",
            "title_tr": f"{p['mag']:.1f} büyüklüğünde deprem: {place}",
            "summary": f"Depth / Derinlik: {rest[0]:.0f} km" if rest and rest[0] is not None else "",
            "link": p["url"], "source": "USGS", "published_at": _iso(p["time"]),
            "lat": lat, "lon": lon, "location_name": place.split(" of ")[-1],
            "category": "disaster",
        })
    return items


_EONET_TR = {
    "wildfires": "Orman yangını", "severeStorms": "Şiddetli fırtına", "volcanoes": "Volkanik hareketlilik",
    "floods": "Sel", "landslides": "Heyelan", "drought": "Kuraklık", "dustHaze": "Toz ve pus",
    "snow": "Yoğun kar", "tempExtremes": "Aşırı sıcaklık",
}


def parse_eonet(data: dict) -> list[dict]:
    items = []
    for e in data.get("events", []):
        kind = next((c["id"] for c in e.get("categories", []) if c["id"] in _EONET_TR), None)
        points = [g for g in e.get("geometry", []) if g.get("type") == "Point"]
        if not kind or not points:
            continue
        last = max(points, key=lambda g: g["date"])
        lon, lat = last["coordinates"][:2]
        sources = e.get("sources") or []
        items.append({
            "title": e["title"], "title_tr": f"{_EONET_TR[kind]}: {e['title']}",
            "link": (sources[0].get("url") if sources else "") or e["link"],
            "source": "NASA EONET",
            "published_at": datetime.fromisoformat(last["date"].replace("Z", "+00:00")).isoformat(),
            "lat": lat, "lon": lon, "location_name": e["title"].split(",")[-1].strip(),
            "category": "disaster",
        })
    return items


def parse_gdelt(data: dict) -> list[dict]:
    items = []
    for a in data.get("articles", []):
        try:
            seen = datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        except (KeyError, ValueError):
            continue
        title = a.get("title", "")
        for mark in ",.;:!?%)":  # GDELT noktalama öncesine boşluk koyar
            title = title.replace(f" {mark}", mark)
        items.append({
            "title": title, "link": a.get("url", ""), "source": a.get("domain", "").removeprefix("www."),
            "published_at": seen.isoformat(), "lang": _LANGS.get(a.get("language", "").lower()),
        })
    return items


async def _load(parser, url: str, params: dict | None = None):
    loop = asyncio.get_running_loop()
    return parser(await loop.run_in_executor(fetch_pool, _get_json, url, params))


async def fetch_events() -> dict:
    """USGS ve NASA: hızlı, tek istekle gelen olay verisi."""
    total, errors = {"inserted": 0}, []
    for name, parser, url, params in (
        ("USGS", parse_usgs, USGS_URL.format("4.5_week"), None),
        ("NASA EONET", parse_eonet, EONET_URL, {"status": "open", "days": 7}),
    ):
        try:
            total["inserted"] += (await store(await _load(parser, url, params)))["inserted"]
        except Exception as e:
            errors.append(f"{name}: {type(e).__name__}")
    print(f"[olaylar] {total} {errors or ''}")
    return {**total, "errors": errors}


async def fetch_gdelt(budget_seconds: int = 600) -> dict:
    """
    Sorguları hız sınırına uyarak sırayla çalıştırır. Kaldığı yerden devam eder,
    böylece süre dolsa da her ülkeye sıra gelir.
    """
    global _cursor
    loop = asyncio.get_running_loop()
    deadline = loop.time() + budget_seconds
    inserted = failures = 0
    for _ in range(len(GDELT_QUERIES)):
        if loop.time() > deadline or failures >= 4:
            break
        query = GDELT_QUERIES[_cursor % len(GDELT_QUERIES)]
        _cursor += 1
        params = {
            "query": query, "mode": "artlist", "format": "json", "maxrecords": 250, "sort": "datedesc",
            "timespan": "1h" if query in _seeded_queries else "24h",
        }
        try:
            inserted += (await store(await _load(parse_gdelt, GDELT_URL, params)))["inserted"]
            _seeded_queries.add(query)
            failures = 0
        except Exception as e:
            failures += 1
            print(f"[gdelt] {query[:50]}: {type(e).__name__}")
            await asyncio.sleep(GDELT_DELAY_SECONDS * failures)
        await asyncio.sleep(GDELT_DELAY_SECONDS)
    print(f"[gdelt] {inserted} yeni haber")
    return {"inserted": inserted}

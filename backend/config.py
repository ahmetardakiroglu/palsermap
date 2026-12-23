"""PalserMap ayarları. Hepsi backend/.env dosyasından ya da ortam değişkeninden okunur."""

import os

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _list(name: str, default: str = "") -> list[str]:
    return [p.strip() for p in os.getenv(name, default).split(",") if p.strip()]


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "") or default)
    except ValueError:
        return default


DB_PATH = os.getenv("PALSERMAP_DB") or os.path.join(BASE_DIR, "palsermap.db")

# Yayına alırken buraya yalnızca kendi alan adınızı yazın.
CORS_ORIGINS = _list("PALSERMAP_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

# Kaynaklara kendimizi açıkça tanıtırız (tarayıcı taklidi yapılmaz).
CONTACT = os.getenv("PALSERMAP_CONTACT", "").strip()
USER_AGENT = "PalserMap/1.0" + (f" (+{CONTACT})" if CONTACT else "")

# Yayıncı metninden saklanan en uzun alıntı (karakter). 0 = yalnızca başlık.
SNIPPET_MAX_CHARS = max(0, _int("PALSERMAP_SNIPPET_MAX", 160))
# Bu süreden eski kayıtlar silinir; kalıcı haber arşivi tutulmaz.
RETENTION_DAYS = max(2, _int("PALSERMAP_RETENTION_DAYS", 7))
MAX_RECORDS = 50000

# Kaldırma talebi gelen yayıncıların alan adları (ör. "ornek.com,site.net").
BLOCKED_DOMAINS = [d.lower().removeprefix("www.") for d in _list("PALSERMAP_BLOCKED_DOMAINS")]

RSS_INTERVAL_MINUTES = max(5, _int("PALSERMAP_RSS_INTERVAL", 10))
OPEN_DATA_INTERVAL_MINUTES = max(15, _int("PALSERMAP_OPEN_DATA_INTERVAL", 15))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.6-flash"

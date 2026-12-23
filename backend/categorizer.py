"""
Anahtar kelime bazli kategori/renk siniflandirmasi.

ONEMLI KURAL: Bir haber hicbir spesifik kategoriye (Catisma, Afet, Siyaset,
Ekonomi, Teknoloji, Spor, Saglik, Kultur) uymuyorsa HABER ASLA ELENMEZ.
Otomatik olarak "general" (Gundem / General) kategorisine atanir ve
haritaya normal sekilde eklenir. classify() bu yuzden HICBIR ZAMAN None
donmez; her zaman gecerli bir (kategori, renk) cifti dondurur.

TEKNIK DUZELTME: Ilk versiyon "anahtar in metin" seklinde basit substring
kontrolu yapiyordu. Bu, kisa kelimelerle yanlis eslesmelere yol aciyordu -
ornegin "dolar yukSELdi" cumlesinde "sel" (Afet anahtar kelimesi) yanlislikla
eslesip haberi "disaster" kategorisine sokuyordu. Artik geocoder.py'deki ile
ayni yontem kullaniliyor: regex kelime siniri (\\b...\\b) + Turkce-guvenli
kucuk harfe cevirme (fold).
"""

import re

from geocoder import fold

# KATEGORI SADELESTIRME: "Sports", "Health", "Culture" ayri kategori olarak
# KALDIRILDI (sol panelden silindi). Bu kategorilere ait haberler
# SILINMIYOR - asagidaki genisletilmis anahtar kelime eslemesiyle kalan ana
# kategorilere (agirlikli olarak "tech") dagitiliyor; hicbir kelimeyle
# eslesmeyen haberler "general" (SON CARE / fallback) kategorisine duser.
CATEGORY_KEYWORDS = {
    "conflict": [
        "war", "attack", "military", "strike", "missile", "troops",
        "invasion", "conflict", "airstrike", "bomb", "clash", "killed",
        "soldiers", "offensive", "ceasefire", "combat",
        # -- yeni eslesme --
        "murder", "shooting", "crime", "court", "police", "abuse", "arrest",
        "victim",
        "savaş", "saldırı", "asker", "füze", "işgal", "çatışma", "bombalı",
        "operasyon",
    ],
    "disaster": [
        "earthquake", "flood", "hurricane", "wildfire", "tsunami",
        "storm", "eruption", "disaster", "volcano", "landslide",
        "drought", "cyclone", "tornado",
        # -- yeni eslesme --
        "fire", "blast", "crash", "rescue",
        "deprem", "sel", "yangın", "fırtına", "volkan",
        "heyelan", "kuraklık", "afet",
    ],
    "politics": [
        "election", "president", "government", "diplomacy", "summit",
        "minister", "parliament", "sanctions", "treaty", "vote",
        "policy", "united nations", "un", "eu", "nato",
        # -- yeni eslesme --
        "white house", "diplomat", "mayor",
        "seçim", "cumhurbaşkanı", "hükümet", "diplomasi", "zirve",
        "bakan", "meclis", "yaptırım", "oy", "parti",
    ],
    "economy": [
        "market", "economy", "inflation", "trade", "gdp", "stocks", "stock",
        "bank", "recession", "tariff", "oil price", "currency",
        "investment", "unemployment", "business", "dollar",
        # -- yeni eslesme --
        "price", "tax", "hike", "profit",
        "piyasa", "ekonomi", "enflasyon", "ticaret", "borsa", "banka",
        "faiz", "döviz", "dolar", "yatırım", "işsizlik", "ihracat",
    ],
    "tech": [
        "technology", "tech", "artificial intelligence", "ai", "software",
        "startup", "chip", "semiconductor", "cyberattack", "cybersecurity",
        "hacking", "robot", "spacex", "nasa", "smartphone", "iphone",
        "android", "app", "internet", "data breach",
        # -- yeni eslesme (eski "Sports"/"Health" kategorilerinin yerini
        # de tutar - kullanicinin istegiyle bu iki alan artik "Tech/General"
        # semsiyesi altinda) --
        "space", "eclipse", "cyber", "moon", "science", "google",
        "health", "medical", "sports", "match",
        "teknoloji", "yapay zeka", "yazılım", "siber", "uzay", "uydu",
        "girişim", "uygulama", "telefon", "çip",
    ],
}

# "general" kategorisi bilerek CATEGORY_KEYWORDS icinde YOK; bu kategori
# hicbir anahtar kelimeyle eslesmeyen haberler icin otomatik varsayilandir
# (SON CARE / fallback).
CATEGORY_COLORS = {
    "conflict": "red",
    "disaster": "orange",
    "politics": "blue",
    "economy": "green",
    "tech": "#8e44ad",     # mor
    "general": "#9ca3af",  # gri
}

# Frontend'de ileride filtre butonu / etiket olarak kullanilmak istenirse
# diye iki dilli isimler (opsiyonel, su an API tarafindan kullanilmiyor).
CATEGORY_LABELS = {
    "conflict": {"tr": "Çatışma", "en": "Conflict"},
    "disaster": {"tr": "Afet", "en": "Disaster"},
    "politics": {"tr": "Siyaset", "en": "Politics"},
    "economy": {"tr": "Ekonomi", "en": "Economy"},
    "tech": {"tr": "Teknoloji", "en": "Tech"},
    "general": {"tr": "Gündem", "en": "General"},
}

# ---------------------------------------------------------------------------
# Her kategori icin ONCEDEN DERLENMIS regex pattern (kelime siniri \b...\b).
# Bu, classify()'in her cagrisinda regex'i yeniden derlemesini onler -
# fetch_and_store_all() yuzlerce haber icin bunu cagirdigindan performans
# acisindan onemlidir.
# ---------------------------------------------------------------------------
# Turkce sozcukler ek alir ("depremde", "bakanligi"). Bu kokler ekleriyle birlikte
# sayilir; "sel", "oy" gibi kisa sozcukler ise yalnizca tam eslesirse sayilir.
TURKISH_STEMS = {
    "conflict": [
        "savaş", "saldırı", "asker", "füze", "işgal", "çatışma", "bomba", "operasyon", "cinayet",
        "polis", "jandarma", "gözaltı", "tutuklan", "yaralan", "yaralı", "hırsız", "uyuşturucu",
        "kaçakçı", "şüpheli", "mahkeme", "bıçakla", "ateşkes",
    ],
    "disaster": [
        "deprem", "yangın", "fırtına", "volkan", "heyelan", "kuraklık", "afet", "su baskını",
        "sağanak", "kasırga", "hortum",
    ],
    "politics": [
        "seçim", "cumhurbaşkan", "başbakan", "hükümet", "diplomasi", "zirve", "bakanlı", "bakanı",
        "meclis", "yaptırım", "partisi", "milletvekili", "büyükelçi",
    ],
    "economy": [
        "piyasa", "ekonomi", "enflasyon", "ticaret", "borsa", "banka", "faiz", "döviz", "dolar",
        "yatırım", "işsizlik", "ihracat", "ithalat", "asgari ücret", "akaryakıt",
    ],
    "tech": [
        "teknoloji", "yapay zeka", "yapay zekâ", "yazılım", "siber", "uydu", "girişimci", "sağlık",
        "futbol", "basketbol", "voleybol", "şampiyon",
    ],
}
# "kaza" ayri yazilir: ekleri serbest birakmak "kazandi" ve "Kazakistan"i da sayardi.
_KAZA = r"kaza(?:da|dan|ya|yi|nin|si|sinda|sindan|lar|lari|larda)?"


def _compile(cat: str, words: list) -> re.Pattern:
    exact = "|".join(re.escape(fold(w)) for w in words)
    stems = "|".join(re.escape(fold(w)) for w in TURKISH_STEMS[cat])
    extra = f"|{_KAZA}" if cat == "conflict" else ""
    return re.compile(rf"\b(?:(?:{exact}{extra})|(?:{stems})\w*)\b")


CATEGORY_PATTERNS = {cat: _compile(cat, words) for cat, words in CATEGORY_KEYWORDS.items()}


def classify(text: str):
    """
    Metni anahtar kelime skoruna gore kategorize eder.
    Sadece TAM KELIME eslesmeleri sayilir (regex \\b...\\b), bu yuzden
    "yukSELdi" icindeki "sel" gibi yanlis alt-dizi eslesmeleri olusmaz.
    Hicbir kategoriyle eslesme olmazsa (skor 0) "general" dondurur.
    ASLA None/hata dondurmez -> haber hicbir zaman bu yuzden elenmez.
    """
    normalized = fold(text or "")

    scores = {cat: len(pattern.findall(normalized)) for cat, pattern in CATEGORY_PATTERNS.items()}

    best_cat = max(scores, key=scores.get)
    if scores[best_cat] == 0:
        best_cat = "general"

    return best_cat, CATEGORY_COLORS[best_cat]

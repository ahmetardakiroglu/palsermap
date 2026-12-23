"""
KRITIK DUZELTME (v1): Eski build_bilingual() mantigi, algilanan dil "tr"
degilse otomatik olarak "bu haber zaten Ingilizce" varsayiyordu. Bu,
Fransizca (Le Figaro), Japonca (NHK), Portekizce (Folha), Rusca (TASS)
gibi ucuncu dillerdeki yerel haberlerin HIC CEVRILMEDEN oldugu gibi
(orijinal dilde) "title_en" alanina yazilmasina neden oluyordu - yani EN
sekmesinde kullanici Fransizca/Japonca metin goruyordu. Artik ucuncu bir
dil algilanirsa hem TR hem EN'e ayri ayri cevriliyor.

KRITIK DUZELTME (v2 - ANLIK CEVIRI KORUMASI): deep_translator/GoogleTranslator
rate limit'e takildiginda veya Google Translate arka ucu hata verdiginde
HER ZAMAN Python Exception FIRLATMIYOR - bazen HTTP 200 ile birlikte
Google'in "Error 500 (Server Error)!!1500. That's an error..." HTML hata
sayfasinin metnini "basarili ceviri" gibi geri donduruyordu. Eskiden bu
deger dogrudan title_tr/title_en olarak veritabanina yaziliyor, sonra
frontend'de haber basligi olarak ekrana basiliyordu. Artik translate_text()
donen metni is_translation_broken() ile dogruluyor; hata deseniyle
eslesirse veya bos/anlamsizsa CEVIRIYI REDDEDIP orijinal metni dondurur.
"""

import re

from deep_translator import GoogleTranslator
from langdetect import detect, DetectorFactory

DetectorFactory.seed = 0  # tutarli langdetect sonuclari

# Google Translate / Google servislerinin rate-limit veya sunucu hatasi
# aninda dondurdugu bilinen hata sayfasi ifadeleri. Bu desenlerden biri
# "cevrilmis" metnin icinde gecerse, bu bir ceviri degil bir HATA
# SAYFASIDIR ve kullaniciya asla gosterilmemelidir.
_TRANSLATION_ERROR_PATTERNS = re.compile(
    r"error\s*500|server error|that'?s an error|"
    r"bad gateway|service unavailable|502 |503 |"
    r"request failed|too many requests|rate limit",
    re.IGNORECASE,
)


def is_translation_broken(original: str, translated: str) -> bool:
    """
    Cevrilmis metnin gecerli bir ceviri mi yoksa Google'in hata sayfasi mi
    oldugunu kontrol eder. True donerse translated metin GUVENSIZDIR.
    """
    if not translated or not translated.strip():
        return True
    if _TRANSLATION_ERROR_PATTERNS.search(translated):
        return True
    # Ceviri servisi bazen HTML etiketleriyle birlikte hata govdesi doner
    # (ör. "<html><head>..."); gercek bir ceviride bu asla olmaz.
    if "<html" in translated.lower() or "<!doctype" in translated.lower():
        return True
    return False


def detect_language(text: str) -> str:
    try:
        return detect(text)
    except Exception:
        return "en"


def translate_text(text: str, target: str) -> str:
    if not text:
        return ""
    try:
        result = GoogleTranslator(source="auto", target=target).translate(text)
        if is_translation_broken(text, result):
            # Google'dan hata sayfasi/bos yanit geldi - kullaniciya hata
            # metni yerine ORIJINAL (ham) metni goster (fallback).
            print(f"[translator] Bozuk ceviri tespit edildi, orijinal metne donuluyor: {text[:60]!r}")
            return text
        return result
    except Exception:
        return text  # ceviri basarisizsa orijinali dondur (asla crash etmez)


def build_bilingual(title: str, summary: str, known_lang: str | None = None):
    """
    Orijinal dili tespit eder, hem TR hem EN versiyonlarini uretir.
    UC DURUM vardir (eskiden sadece iki durum vardi, bu bug'di):
      1) Orijinal dil TR ise      -> TR = orijinal, EN = cevrilmis
      2) Orijinal dil EN ise      -> EN = orijinal, TR = cevrilmis
      3) Orijinal dil BASKA ise   -> hem TR hem EN AYRI AYRI cevrilir
         (ornek: Le Figaro=fr, NHK=ja, Folha=pt, TASS=ru, El Pais=es,
         Corriere=it gibi yerel kaynaklar bu kola duser)
    """
    lang = known_lang or detect_language(f"{title} {summary}")

    if lang == "tr":
        title_tr, summary_tr = title, summary
        title_en = translate_text(title, "en")
        summary_en = translate_text(summary, "en")
    elif lang == "en":
        title_en, summary_en = title, summary
        title_tr = translate_text(title, "tr")
        summary_tr = translate_text(summary, "tr")
    else:
        # UCUNCU DIL: ne TR ne EN - ikisine de ayri ayri cevrilir.
        # Eskiden bu kol yoktu; "lang != tr" ise dogrudan EN sanilirdi.
        title_tr = translate_text(title, "tr")
        summary_tr = translate_text(summary, "tr")
        title_en = translate_text(title, "en")
        summary_en = translate_text(summary, "en")

    return {
        "title_tr": title_tr,
        "title_en": title_en,
        "summary_tr": summary_tr,
        "summary_en": summary_en,
        "original_lang": lang,
    }

"""
Kuresel + Turkiye konum cozumleme (yerel sozluk + regex tabanli geocoding).

Iki onemli teknik duzeltme icerir:

1. TURKCE BUYUK HARF SORUNU:
   Python'un varsayilan str.lower() metodu Turkce 'İ' (noktali buyuk I)
   harfini yanlis cevirir: 'İstanbul'.lower() -> 'i̇stanbul' (araya gizli
   bir "combining dot" karakteri ekler). Bu da "istanbul" anahtar kelimesiyle
   eslesmeyi imkansiz hale getirir. turkish_lower() bu sorunu duzeltir.

2. YANLIS ALT-DIZI (SUBSTRING) ESLESMESI:
   Eski kod "anahtar in metin" seklinde basit substring kontrolu yapiyordu.
   Bu, kisa il isimleriyle ciddi yanlis pozitiflere yol aciyordu:
   ornegin Ingilizce "prize" kelimesinin icinde "rize" (Turkiye ili) gecmesi
   yuzunden alakasiz bir haber Rize'ye pinlenebiliyordu. Artik regex
   kelime siniri (\\b...\\b) kullanilarak sadece TAM kelime eslesmeleri
   kabul ediliyor.
"""

import re

# ---------------------------------------------------------------------------
# TURKCE-GUVENLI KUCUK HARFE CEVIRME
# ---------------------------------------------------------------------------
def turkish_lower(text: str) -> str:
    """
    'İ' -> 'i' (noktali buyuk I -> noktali kucuk i, dogru)
    'I' -> 'ı' (noktasiz buyuk I -> noktasiz kucuk i, dogru)
    Geri kalani standart .lower() ile kucultulur.
    """
    if not text:
        return ""
    text = text.replace("İ", "i").replace("I", "ı")
    return text.lower()


_ENGLISH_I = {
    "india", "indiana", "illinois", "iowa", "idaho", "iceland", "indonesia",
    "ireland", "italy", "iraq", "indianapolis", "islamabad", "ivory", "isle", "island", "islands",
}


def turkish_title(text: str) -> str:
    """Gorsel amacli basit Turkce-uyumlu title-case (location_name icin)."""
    def cap_word(word: str) -> str:
        if not word:
            return word
        # "istanbul" -> "İstanbul", ama Ingilizce yazimlar "India" kalir.
        turkish_i = word[0] == "i" and word not in _ENGLISH_I
        first = "İ" if turkish_i else word[0].upper()
        return first + word[1:]

    return " ".join(cap_word(w) for w in text.split(" "))


# ---------------------------------------------------------------------------
# KONUM SOZLUGU
# ---------------------------------------------------------------------------
# Not: Tum anahtarlar turkish_lower() ciktisiyla birebir eslesecek sekilde
# KUCUK HARFLE yazilmalidir (or. 'ığdır', 'istanbul', 'sao paulo').

LOCATIONS = {
    # =======================================================================
    # TURKIYE - 81 IL (il merkezi koordinatlari, yaklasik)
    # =======================================================================
    "adana": (37.0000, 35.3213, "Turkey"),
    "adıyaman": (37.7648, 38.2786, "Turkey"),
    "afyonkarahisar": (38.7507, 30.5567, "Turkey"),
    "afyon": (38.7507, 30.5567, "Turkey"),
    "ağrı": (39.7191, 43.0503, "Turkey"),
    "amasya": (40.6499, 35.8353, "Turkey"),
    "ankara": (39.9334, 32.8597, "Turkey"),
    "antalya": (36.8969, 30.7133, "Turkey"),
    "artvin": (41.1828, 41.8183, "Turkey"),
    "aydın": (37.8560, 27.8416, "Turkey"),
    "balıkesir": (39.6484, 27.8826, "Turkey"),
    "bilecik": (40.1506, 29.9792, "Turkey"),
    "bingöl": (38.8855, 40.4966, "Turkey"),
    "bitlis": (38.4006, 42.1095, "Turkey"),
    "bolu": (40.5760, 31.5788, "Turkey"),
    "burdur": (37.7203, 30.2908, "Turkey"),
    "bursa": (40.1885, 29.0610, "Turkey"),
    "çanakkale": (40.1553, 26.4142, "Turkey"),
    "çankırı": (40.6013, 33.6134, "Turkey"),
    "çorum": (40.5506, 34.9556, "Turkey"),
    "denizli": (37.7765, 29.0864, "Turkey"),
    "diyarbakır": (37.9144, 40.2306, "Turkey"),
    "edirne": (41.6771, 26.5557, "Turkey"),
    "elazığ": (38.6810, 39.2264, "Turkey"),
    "erzincan": (39.7500, 39.5000, "Turkey"),
    "erzurum": (39.9000, 41.2700, "Turkey"),
    "eskişehir": (39.7767, 30.5206, "Turkey"),
    "gaziantep": (37.0662, 37.3833, "Turkey"),
    "giresun": (40.9128, 38.3895, "Turkey"),
    "gümüşhane": (40.4386, 39.5086, "Turkey"),
    "hakkari": (37.5744, 43.7408, "Turkey"),
    "hatay": (36.2023, 36.1613, "Turkey"),
    "antakya": (36.2023, 36.1613, "Turkey"),
    "isparta": (37.7648, 30.5566, "Turkey"),
    "mersin": (36.8000, 34.6333, "Turkey"),
    "istanbul": (41.0082, 28.9784, "Turkey"),
    "izmir": (38.4237, 27.1428, "Turkey"),
    "kars": (40.6167, 43.1000, "Turkey"),
    "kastamonu": (41.3887, 33.7827, "Turkey"),
    "kayseri": (38.7312, 35.4787, "Turkey"),
    "kırklareli": (41.7333, 27.2167, "Turkey"),
    "kırşehir": (39.1425, 34.1709, "Turkey"),
    "kocaeli": (40.8533, 29.8815, "Turkey"),
    "izmit": (40.7654, 29.9408, "Turkey"),
    "konya": (37.8746, 32.4932, "Turkey"),
    "kütahya": (39.4242, 29.9833, "Turkey"),
    "malatya": (38.3552, 38.3095, "Turkey"),
    "manisa": (38.6191, 27.4289, "Turkey"),
    "kahramanmaraş": (37.5744, 36.9375, "Turkey"),
    "maraş": (37.5744, 36.9375, "Turkey"),
    "mardin": (37.3212, 40.7245, "Turkey"),
    "muğla": (37.2153, 28.3636, "Turkey"),
    "bodrum": (37.0344, 27.4305, "Turkey"),
    "muş": (38.9462, 41.7539, "Turkey"),
    "nevşehir": (38.6244, 34.7239, "Turkey"),
    "niğde": (37.9667, 34.6833, "Turkey"),
    "ordu": (40.9839, 37.8764, "Turkey"),
    "rize": (41.0201, 40.5234, "Turkey"),
    "sakarya": (40.7569, 30.3781, "Turkey"),
    "adapazarı": (40.7569, 30.3781, "Turkey"),
    "samsun": (41.2867, 36.3300, "Turkey"),
    "siirt": (37.9333, 41.9500, "Turkey"),
    "sinop": (42.0231, 35.1531, "Turkey"),
    "sivas": (39.7477, 37.0179, "Turkey"),
    "tekirdağ": (40.9833, 27.5167, "Turkey"),
    "tokat": (40.3167, 36.5500, "Turkey"),
    "trabzon": (41.0027, 39.7168, "Turkey"),
    "tunceli": (39.3074, 39.4388, "Turkey"),
    "şanlıurfa": (37.1591, 38.7969, "Turkey"),
    "urfa": (37.1591, 38.7969, "Turkey"),
    "uşak": (38.6823, 29.4082, "Turkey"),
    "van": (38.4891, 43.4089, "Turkey"),
    "yozgat": (39.8181, 34.8147, "Turkey"),
    "zonguldak": (41.4564, 31.7987, "Turkey"),
    "aksaray": (38.3687, 34.0360, "Turkey"),
    "bayburt": (40.2552, 40.2249, "Turkey"),
    "karaman": (37.1759, 33.2287, "Turkey"),
    "kırıkkale": (39.8468, 33.5153, "Turkey"),
    "batman": (37.8812, 41.1351, "Turkey"),
    "şırnak": (37.4187, 42.4918, "Turkey"),
    "bartın": (41.5811, 32.4610, "Turkey"),
    "ardahan": (41.1105, 42.7022, "Turkey"),
    "ığdır": (39.8880, 44.0048, "Turkey"),
    "yalova": (40.6500, 29.2667, "Turkey"),
    "karabük": (41.2061, 32.6204, "Turkey"),
    "kilis": (36.7184, 37.1212, "Turkey"),
    "osmaniye": (37.0742, 36.2478, "Turkey"),
    "düzce": (40.8438, 31.1565, "Turkey"),
    "turkey": (38.9637, 35.2433, "Turkey"),
    "türkiye": (38.9637, 35.2433, "Turkey"),

    # =======================================================================
    # TURKIYE - ILCE (DISTRICT) DUZEYI - OLAY YERI HASSASIYETI ICIN
    # -----------------------------------------------------------------------
    # Amac: haber, il merkezinden ziyade belirli bir ilceyi/semti aciyorsa
    # (ör. "Sakarya'nin Serdivan ilcesinde...") pin il merkezine degil
    # doğrudan o ilceye dussun. Bu, henuz TUM 973 Turkiye ilcesini kapsayan
    # tam bir veritabani DEGIL - en cok haber uretilen/nufuslu ilceler icin
    # baslangic seti (Sakarya tamami + buyuk metropollerden bir kismi).
    # Gerekirse ayni desenle kolayca genisletilebilir.
    # =======================================================================
    "serdivan": (40.7333, 30.3833, "Turkey"),
    "erenler": (40.7423, 30.3634, "Turkey"),
    "arifiye": (40.6996, 30.3597, "Turkey"),
    "söğütlü": (40.8607, 30.5372, "Turkey"),
    "karasu": (41.1050, 30.6889, "Turkey"),
    "kaynarca": (41.2233, 30.3308, "Turkey"),
    "hendek": (40.7997, 30.7469, "Turkey"),
    "akyazı": (40.6847, 30.6217, "Turkey"),
    "karapürçek": (40.6389, 30.4747, "Turkey"),
    "sapanca": (40.6900, 30.2650, "Turkey"),
    "ferizli": (40.9319, 30.5411, "Turkey"),
    "pamukova": (40.5083, 29.9767, "Turkey"),
    "taraklı": (40.3892, 30.4919, "Turkey"),
    "geyve": (40.5219, 30.2939, "Turkey"),
    "kadıköy": (40.9927, 29.0280, "Turkey"),
    "beşiktaş": (41.0422, 29.0083, "Turkey"),
    "üsküdar": (41.0226, 29.0244, "Turkey"),
    "şişli": (41.0602, 28.9877, "Turkey"),
    "beyoğlu": (41.0370, 28.9772, "Turkey"),
    "bakırköy": (40.9819, 28.8772, "Turkey"),
    "maltepe": (40.9354, 29.1526, "Turkey"),
    "pendik": (40.8776, 29.2338, "Turkey"),
    "kartal": (40.9061, 29.1897, "Turkey"),
    "ümraniye": (41.0165, 29.1247, "Turkey"),
    "sarıyer": (41.1663, 29.0555, "Turkey"),
    "fatih": (41.0186, 28.9490, "Turkey"),
    "bağcılar": (41.0392, 28.8567, "Turkey"),
    "esenyurt": (41.0342, 28.6753, "Turkey"),
    "avcılar": (40.9793, 28.7213, "Turkey"),
    "çankaya": (39.9179, 32.8627, "Turkey"),
    "keçiören": (39.9891, 32.8434, "Turkey"),
    "yenimahalle": (39.9694, 32.7899, "Turkey"),
    "mamak": (39.9294, 32.9089, "Turkey"),
    "sincan": (39.9689, 32.5775, "Turkey"),
    "etimesgut": (39.9563, 32.6742, "Turkey"),
    "polatlı": (39.5806, 32.1467, "Turkey"),
    "konak": (38.4192, 27.1287, "Turkey"),
    "karşıyaka": (38.4610, 27.1103, "Turkey"),
    "bornova": (38.4636, 27.2166, "Turkey"),
    "buca": (38.3789, 27.1783, "Turkey"),
    "çiğli": (38.4953, 27.0619, "Turkey"),
    "urla": (38.3236, 26.7656, "Turkey"),
    "çeşme": (38.3236, 26.3036, "Turkey"),

    # =======================================================================
    # TURKCE ULKE/BOLGE ISIMLERI (EXONYM) - KRITIK EKSIK GIDERILDI
    # -----------------------------------------------------------------------
    # SORUN: LOCATIONS sozlugunde ulke isimleri sadece INGILIZCE yaziliyordu
    # ("france", "germany", "egypt" vb.). Ama Turkce haber kaynaklarinin
    # (AA, TRT, NTV vb.) ezici cogunlugu Turkce
    # ekzonim kullanir ("Fransa", "Almanya", "Mısır"). Sonuc: "Fransa'da
    # spor fotoğrafları festivalinde Gazze'de çekilen fotoğraf kaldırıldı"
    # gibi bir haberde ne "fransa" ne "gazze" hicbir INGILIZCE anahtarla
    # eslesmiyordu, resolve_location() None donuyordu, ve haber source-bazli
    # rastgele bir konuma (ör. o an taranan akisin
    # jitter'li Ankara fallback'ine) dusuyordu - haberle hicbir ilgisi olmayan
    # bir sehre pinlenmis oluyordu.
    # COZUM: Asagidaki Turkce ulke/bolge isimleri, YUKARIDA/ASAGIDA zaten
    # tanimli olan Ingilizce karsiliklariyla AYNI koordinatlara eklendi.
    # Boylece "Fransa" da "France" da "Paris" de ayni Fransa pinine dusuyor.
    # =======================================================================
    "fransa": (46.2276, 2.2137, "France"),
    "almanya": (51.1657, 10.4515, "Germany"),
    "ispanya": (40.4637, -3.7492, "Spain"),
    "italya": (41.8719, 12.5674, "Italy"),
    "yunanistan": (39.0742, 21.8243, "Greece"),
    "polonya": (51.9194, 19.1451, "Poland"),
    "isveç": (60.1282, 18.6435, "Sweden"),
    "hollanda": (52.1326, 5.2913, "Netherlands"),
    "belçika": (50.5039, 4.4699, "Belgium"),
    "isviçre": (46.8182, 8.2275, "Switzerland"),
    "avusturya": (47.5162, 14.5501, "Austria"),
    "portekiz": (39.3999, -8.2245, "Portugal"),
    "sırbistan": (44.0165, 21.0059, "Serbia"),
    "finlandiya": (61.9241, 25.7482, "Finland"),
    "norveç": (60.4720, 8.4689, "Norway"),
    "danimarka": (56.2639, 9.5018, "Denmark"),
    "irlanda": (53.1424, -7.6921, "Ireland"),
    "rusya": (61.5000, 105.0000, "Russia"),
    "ukrayna": (49.0000, 32.0000, "Ukraine"),
    "ingiltere": (55.3781, -3.4360, "United Kingdom"),
    "birleşik krallık": (55.3781, -3.4360, "United Kingdom"),
    "amerika": (37.0902, -95.7129, "USA"),
    "abd": (37.0902, -95.7129, "USA"),
    "kanada": (56.1304, -106.3468, "Canada"),
    "meksika": (23.6345, -102.5528, "Mexico"),
    "küba": (21.5218, -77.7812, "Cuba"),
    "brezilya": (-14.2350, -51.9253, "Brazil"),
    "arjantin": (-38.4161, -63.6167, "Argentina"),
    "şili": (-35.6751, -71.5430, "Chile"),
    "kolombiya": (4.5709, -74.2973, "Colombia"),
    "ekvador": (-1.8312, -78.1834, "Ecuador"),
    "bolivya": (-16.2902, -63.5887, "Bolivia"),
    "mısır": (26.8206, 30.8025, "Egypt"),
    "suudi arabistan": (23.8859, 45.0792, "Saudi Arabia"),
    "birleşik arap emirlikleri": (23.4241, 53.8478, "United Arab Emirates"),
    "bae": (23.4241, 53.8478, "United Arab Emirates"),
    "katar": (25.3548, 51.1839, "Qatar"),
    "israil": (31.0461, 34.8516, "Israel"),
    "irak": (33.2232, 43.6793, "Iraq"),
    "ürdün": (30.5852, 36.2384, "Jordan"),
    "lübnan": (33.8547, 35.8623, "Lebanon"),
    "suriye": (34.8021, 38.9968, "Syria"),
    "umman": (21.4735, 55.9754, "Oman"),
    "kuveyt": (29.3117, 47.4818, "Kuwait"),
    "bahreyn": (26.0667, 50.5577, "Bahrain"),
    "filistin": (31.9038, 35.2034, "Palestine"),
    "gazze": (31.5017, 34.4668, "Palestine"),
    "fas": (31.7917, -7.0926, "Morocco"),
    "cezayir": (28.0339, 1.6596, "Algeria"),
    "tunus": (33.8869, 9.5375, "Tunisia"),
    "nijerya": (9.0820, 8.6753, "Nigeria"),
    "güney afrika": (-30.5595, 22.9375, "South Africa"),
    "etiyopya": (9.1450, 40.4897, "Ethiopia"),
    "gana": (7.9465, -1.0232, "Ghana"),
    "hindistan": (20.5937, 78.9629, "India"),
    "bangladeş": (23.6850, 90.3563, "Bangladesh"),
    "afganistan": (33.9391, 67.7100, "Afghanistan"),
    "çin": (35.8617, 104.1954, "China"),
    "japonya": (36.2048, 138.2529, "Japan"),
    "tayvan": (23.6978, 120.9605, "Taiwan"),
    "güney kore": (35.9078, 127.7669, "South Korea"),
    "kuzey kore": (40.3399, 127.5101, "North Korea"),
    "endonezya": (-0.7893, 113.9213, "Indonesia"),
    "malezya": (4.2105, 101.9758, "Malaysia"),
    "tayland": (15.8700, 100.9925, "Thailand"),
    "filipinler": (12.8797, 121.7740, "Philippines"),
    "singapur": (1.3521, 103.8198, "Singapore"),
    "avustralya": (-25.2744, 133.7751, "Australia"),
    "yeni zelanda": (-40.9006, 174.8860, "New Zealand"),
    "moğolistan": (46.8625, 103.8467, "Mongolia"),
    "kazakistan": (48.0196, 66.9237, "Kazakhstan"),
    "özbekistan": (41.3775, 64.5853, "Uzbekistan"),
    "azerbaycan": (40.1431, 47.5769, "Azerbaijan"),
    "ermenistan": (40.0691, 45.0382, "Armenia"),
    "gürcistan": (42.3154, 43.3569, "Georgia"),

    # =======================================================================
    # AVRUPA
    # =======================================================================
    "london": (51.5074, -0.1278, "United Kingdom"),
    "manchester": (53.4808, -2.2426, "United Kingdom"),
    "paris": (48.8566, 2.3522, "France"),
    "berlin": (52.5200, 13.4050, "Germany"),
    "bonn": (50.7374, 7.0982, "Germany"),
    "frankfurt": (50.1109, 8.6821, "Germany"),
    "munich": (48.1351, 11.5820, "Germany"),
    "madrid": (40.4168, -3.7038, "Spain"),
    "barcelona": (41.3874, 2.1686, "Spain"),
    "rome": (41.9028, 12.4964, "Italy"),
    "milan": (45.4642, 9.1900, "Italy"),
    "brussels": (50.8503, 4.3517, "Belgium"),
    "amsterdam": (52.3676, 4.9041, "Netherlands"),
    "the hague": (52.0705, 4.3007, "Netherlands"),
    "vienna": (48.2082, 16.3738, "Austria"),
    "zurich": (47.3769, 8.5417, "Switzerland"),
    "geneva": (46.2044, 6.1432, "Switzerland"),
    "bern": (46.9480, 7.4474, "Switzerland"),
    "copenhagen": (55.6761, 12.5683, "Denmark"),
    "stockholm": (59.3293, 18.0686, "Sweden"),
    "oslo": (59.9139, 10.7522, "Norway"),
    "helsinki": (60.1699, 24.9384, "Finland"),
    "reykjavik": (64.1466, -21.9426, "Iceland"),
    "dublin": (53.3498, -6.2603, "Ireland"),
    "lisbon": (38.7223, -9.1393, "Portugal"),
    "warsaw": (52.2297, 21.0122, "Poland"),
    "prague": (50.0755, 14.4378, "Czech Republic"),
    "budapest": (47.4979, 19.0402, "Hungary"),
    "bucharest": (44.4268, 26.1025, "Romania"),
    "sofia": (42.6977, 23.3219, "Bulgaria"),
    "belgrade": (44.7866, 20.4489, "Serbia"),
    "zagreb": (45.8150, 15.9819, "Croatia"),
    "sarajevo": (43.8563, 18.4131, "Bosnia and Herzegovina"),
    "ljubljana": (46.0569, 14.5058, "Slovenia"),
    "bratislava": (48.1486, 17.1077, "Slovakia"),
    "vilnius": (54.6872, 25.2797, "Lithuania"),
    "riga": (56.9496, 24.1052, "Latvia"),
    "tallinn": (59.4370, 24.7536, "Estonia"),
    "athens": (37.9838, 23.7275, "Greece"),
    "chisinau": (47.0105, 28.8638, "Moldova"),
    "minsk": (53.9006, 27.5590, "Belarus"),
    "kyiv": (50.4501, 30.5234, "Ukraine"),
    "kiev": (50.4501, 30.5234, "Ukraine"),
    "kharkiv": (49.9935, 36.2304, "Ukraine"),
    "odesa": (46.4825, 30.7233, "Ukraine"),
    "moscow": (55.7558, 37.6173, "Russia"),
    "st petersburg": (59.9311, 30.3609, "Russia"),
    "luxembourg": (49.6116, 6.1319, "Luxembourg"),
    "monaco": (43.7384, 7.4246, "Monaco"),
    "skopje": (41.9981, 21.4254, "North Macedonia"),
    "podgorica": (42.4304, 19.2594, "Montenegro"),
    "pristina": (42.6629, 21.1655, "Kosovo"),
    "tirana": (41.3275, 19.8187, "Albania"),
    "ukraine": (49.0, 32.0, "Ukraine"),
    "russia": (61.5, 105.0, "Russia"),
    "france": (46.2276, 2.2137, "France"),
    "germany": (51.1657, 10.4515, "Germany"),
    "united kingdom": (55.3781, -3.4360, "United Kingdom"),
    "uk": (55.3781, -3.4360, "United Kingdom"),
    "spain": (40.4637, -3.7492, "Spain"),
    "italy": (41.8719, 12.5674, "Italy"),
    "greece": (39.0742, 21.8243, "Greece"),
    "poland": (51.9194, 19.1451, "Poland"),
    "sweden": (60.1282, 18.6435, "Sweden"),
    "netherlands": (52.1326, 5.2913, "Netherlands"),
    "belgium": (50.5039, 4.4699, "Belgium"),
    "switzerland": (46.8182, 8.2275, "Switzerland"),
    "austria": (47.5162, 14.5501, "Austria"),
    "portugal": (39.3999, -8.2245, "Portugal"),
    "serbia": (44.0165, 21.0059, "Serbia"),
    "finland": (61.9241, 25.7482, "Finland"),
    "norway": (60.4720, 8.4689, "Norway"),
    "denmark": (56.2639, 9.5018, "Denmark"),
    "ireland": (53.1424, -7.6921, "Ireland"),

    # =======================================================================
    # KUZEY AMERIKA
    # =======================================================================
    "washington": (38.9072, -77.0369, "USA"),
    "washington dc": (38.9072, -77.0369, "USA"),
    "new york": (40.7128, -74.0060, "USA"),
    "los angeles": (34.0522, -118.2437, "USA"),
    "chicago": (41.8781, -87.6298, "USA"),
    "houston": (29.7604, -95.3698, "USA"),
    "miami": (25.7617, -80.1918, "USA"),
    "san francisco": (37.7749, -122.4194, "USA"),
    "boston": (42.3601, -71.0589, "USA"),
    "atlanta": (33.7490, -84.3880, "USA"),
    "dallas": (32.7767, -96.7970, "USA"),
    "seattle": (47.6062, -122.3321, "USA"),
    "denver": (39.7392, -104.9903, "USA"),
    "detroit": (42.3314, -83.0458, "USA"),
    "philadelphia": (39.9526, -75.1652, "USA"),
    "las vegas": (36.1699, -115.1398, "USA"),
    "united states": (37.0902, -95.7129, "USA"),
    "usa": (37.0902, -95.7129, "USA"),
    "u.s.": (37.0902, -95.7129, "USA"),
    "america": (37.0902, -95.7129, "USA"),
    "toronto": (43.6532, -79.3832, "Canada"),
    "vancouver": (49.2827, -123.1207, "Canada"),
    "montreal": (45.5019, -73.5674, "Canada"),
    "ottawa": (45.4215, -75.6972, "Canada"),
    "canada": (56.1304, -106.3468, "Canada"),
    "mexico city": (19.4326, -99.1332, "Mexico"),
    "mexico": (23.6345, -102.5528, "Mexico"),
    "havana": (23.1136, -82.3666, "Cuba"),
    "cuba": (21.5218, -77.7812, "Cuba"),

    # =======================================================================
    # GUNEY AMERIKA
    # =======================================================================
    "brasilia": (-15.8267, -47.9218, "Brazil"),
    "rio de janeiro": (-22.9068, -43.1729, "Brazil"),
    "sao paulo": (-23.5505, -46.6333, "Brazil"),
    "brazil": (-14.2350, -51.9253, "Brazil"),
    "buenos aires": (-34.6037, -58.3816, "Argentina"),
    "argentina": (-38.4161, -63.6167, "Argentina"),
    "bogota": (4.7110, -74.0721, "Colombia"),
    "colombia": (4.5709, -74.2973, "Colombia"),
    "lima": (-12.0464, -77.0428, "Peru"),
    "peru": (-9.1900, -75.0152, "Peru"),
    "santiago": (-33.4489, -70.6693, "Chile"),
    "chile": (-35.6751, -71.5430, "Chile"),
    "caracas": (10.4806, -66.9036, "Venezuela"),
    "venezuela": (6.4238, -66.5897, "Venezuela"),
    "quito": (-0.1807, -78.4678, "Ecuador"),
    "ecuador": (-1.8312, -78.1834, "Ecuador"),
    "la paz": (-16.5000, -68.1500, "Bolivia"),
    "bolivia": (-16.2902, -63.5887, "Bolivia"),
    "montevideo": (-34.9011, -56.1645, "Uruguay"),
    "asuncion": (-25.2637, -57.5759, "Paraguay"),
    "panama city": (8.9824, -79.5199, "Panama"),
    "guatemala city": (14.6349, -90.5069, "Guatemala"),

    # =======================================================================
    # ORTA DOGU
    # =======================================================================
    "gaza": (31.5017, 34.4668, "Palestine"),
    "gaza strip": (31.5017, 34.4668, "Palestine"),
    "ramallah": (31.9038, 35.2034, "Palestine"),
    "west bank": (31.9466, 35.3027, "Palestine"),
    "jerusalem": (31.7683, 35.2137, "Israel"),
    "tel aviv": (32.0853, 34.7818, "Israel"),
    "israel": (31.0461, 34.8516, "Israel"),
    "beirut": (33.8938, 35.5018, "Lebanon"),
    "lebanon": (33.8547, 35.8623, "Lebanon"),
    "damascus": (33.5138, 36.2765, "Syria"),
    "aleppo": (36.2021, 37.1343, "Syria"),
    "homs": (34.7324, 36.7137, "Syria"),
    "idlib": (35.9306, 36.6339, "Syria"),
    "syria": (34.8021, 38.9968, "Syria"),
    "baghdad": (33.3152, 44.3661, "Iraq"),
    "mosul": (36.3489, 43.1189, "Iraq"),
    "erbil": (36.1911, 44.0093, "Iraq"),
    "fallujah": (33.3489, 43.7867, "Iraq"),
    "basra": (30.5085, 47.7835, "Iraq"),
    "iraq": (33.2232, 43.6793, "Iraq"),
    "tehran": (35.6892, 51.3890, "Iran"),
    "iran": (32.4279, 53.6880, "Iran"),
    "riyadh": (24.7136, 46.6753, "Saudi Arabia"),
    "jeddah": (21.4858, 39.1925, "Saudi Arabia"),
    "mecca": (21.3891, 39.8579, "Saudi Arabia"),
    "saudi arabia": (23.8859, 45.0792, "Saudi Arabia"),
    "doha": (25.2854, 51.5310, "Qatar"),
    "qatar": (25.3548, 51.1839, "Qatar"),
    "abu dhabi": (24.4539, 54.3773, "United Arab Emirates"),
    "dubai": (25.2048, 55.2708, "United Arab Emirates"),
    "uae": (23.4241, 53.8478, "United Arab Emirates"),
    "manama": (26.2285, 50.5860, "Bahrain"),
    "bahrain": (26.0667, 50.5577, "Bahrain"),
    "kuwait city": (29.3759, 47.9774, "Kuwait"),
    "kuwait": (29.3117, 47.4818, "Kuwait"),
    "muscat": (23.5859, 58.4059, "Oman"),
    "oman": (21.4735, 55.9754, "Oman"),
    "amman": (31.9454, 35.9284, "Jordan"),
    "jordan": (30.5852, 36.2384, "Jordan"),
    "sanaa": (15.3694, 44.1910, "Yemen"),
    "aden": (12.7855, 45.0187, "Yemen"),
    "yemen": (15.5527, 48.5164, "Yemen"),

    # =======================================================================
    # ASYA
    # =======================================================================
    "tokyo": (35.6762, 139.6503, "Japan"),
    "osaka": (34.6937, 135.5023, "Japan"),
    "japan": (36.2048, 138.2529, "Japan"),
    "beijing": (39.9042, 116.4074, "China"),
    "shanghai": (31.2304, 121.4737, "China"),
    "hong kong": (22.3193, 114.1694, "China"),
    "china": (35.8617, 104.1954, "China"),
    "taipei": (25.0330, 121.5654, "Taiwan"),
    "taiwan": (23.6978, 120.9605, "Taiwan"),
    "seoul": (37.5665, 126.9780, "South Korea"),
    "south korea": (35.9078, 127.7669, "South Korea"),
    "pyongyang": (39.0392, 125.7625, "North Korea"),
    "north korea": (40.3399, 127.5101, "North Korea"),
    "new delhi": (28.6139, 77.2090, "India"),
    "delhi": (28.6139, 77.2090, "India"),
    "mumbai": (19.0760, 72.8777, "India"),
    "india": (20.5937, 78.9629, "India"),
    "islamabad": (33.6844, 73.0479, "Pakistan"),
    "karachi": (24.8607, 67.0011, "Pakistan"),
    "lahore": (31.5497, 74.3436, "Pakistan"),
    "pakistan": (30.3753, 69.3451, "Pakistan"),
    "kabul": (34.5553, 69.2075, "Afghanistan"),
    "afghanistan": (33.9391, 67.7100, "Afghanistan"),
    "dhaka": (23.8103, 90.4125, "Bangladesh"),
    "bangladesh": (23.6850, 90.3563, "Bangladesh"),
    "colombo": (6.9271, 79.8612, "Sri Lanka"),
    "sri lanka": (7.8731, 80.7718, "Sri Lanka"),
    "kathmandu": (27.7172, 85.3240, "Nepal"),
    "nepal": (28.3949, 84.1240, "Nepal"),
    "bangkok": (13.7563, 100.5018, "Thailand"),
    "thailand": (15.8700, 100.9925, "Thailand"),
    "hanoi": (21.0278, 105.8342, "Vietnam"),
    "ho chi minh city": (10.8231, 106.6297, "Vietnam"),
    "vietnam": (14.0583, 108.2772, "Vietnam"),
    "manila": (14.5995, 120.9842, "Philippines"),
    "philippines": (12.8797, 121.7740, "Philippines"),
    "jakarta": (-6.2088, 106.8456, "Indonesia"),
    "indonesia": (-0.7893, 113.9213, "Indonesia"),
    "kuala lumpur": (3.1390, 101.6869, "Malaysia"),
    "malaysia": (4.2105, 101.9758, "Malaysia"),
    "singapore": (1.3521, 103.8198, "Singapore"),
    "yangon": (16.8409, 96.1735, "Myanmar"),
    "myanmar": (21.9162, 95.9560, "Myanmar"),
    "phnom penh": (11.5564, 104.9282, "Cambodia"),
    "cambodia": (12.5657, 104.9910, "Cambodia"),
    "vientiane": (17.9757, 102.6331, "Laos"),
    "laos": (19.8563, 102.4955, "Laos"),
    "ulaanbaatar": (47.8864, 106.9057, "Mongolia"),
    "mongolia": (46.8625, 103.8467, "Mongolia"),
    "almaty": (43.2220, 76.8512, "Kazakhstan"),
    "astana": (51.1605, 71.4704, "Kazakhstan"),
    "kazakhstan": (48.0196, 66.9237, "Kazakhstan"),
    "tashkent": (41.2995, 69.2401, "Uzbekistan"),
    "uzbekistan": (41.3775, 64.5853, "Uzbekistan"),
    "baku": (40.4093, 49.8671, "Azerbaijan"),
    "azerbaijan": (40.1431, 47.5769, "Azerbaijan"),
    "yerevan": (40.1792, 44.4991, "Armenia"),
    "armenia": (40.0691, 45.0382, "Armenia"),
    "tbilisi": (41.7151, 44.8271, "Georgia"),
    "georgia": (42.3154, 43.3569, "Georgia"),

    # =======================================================================
    # AFRIKA
    # =======================================================================
    "cairo": (30.0444, 31.2357, "Egypt"),
    "egypt": (26.8206, 30.8025, "Egypt"),
    "casablanca": (33.5731, -7.5898, "Morocco"),
    "rabat": (34.0209, -6.8416, "Morocco"),
    "morocco": (31.7917, -7.0926, "Morocco"),
    "algiers": (36.7538, 3.0588, "Algeria"),
    "algeria": (28.0339, 1.6596, "Algeria"),
    "tunis": (36.8065, 10.1815, "Tunisia"),
    "tunisia": (33.8869, 9.5375, "Tunisia"),
    "tripoli": (32.8872, 13.1913, "Libya"),
    "libya": (26.3351, 17.2283, "Libya"),
    "khartoum": (15.5007, 32.5599, "Sudan"),
    "sudan": (12.8628, 30.2176, "Sudan"),
    "addis ababa": (9.0300, 38.7400, "Ethiopia"),
    "ethiopia": (9.1450, 40.4897, "Ethiopia"),
    "mogadishu": (2.0469, 45.3182, "Somalia"),
    "somalia": (5.1521, 46.1996, "Somalia"),
    "nairobi": (-1.2921, 36.8219, "Kenya"),
    "kenya": (-0.0236, 37.9062, "Kenya"),
    "kampala": (0.3476, 32.5825, "Uganda"),
    "uganda": (1.3733, 32.2903, "Uganda"),
    "dar es salaam": (-6.7924, 39.2083, "Tanzania"),
    "tanzania": (-6.3690, 34.8888, "Tanzania"),
    "kigali": (-1.9403, 29.8739, "Rwanda"),
    "kinshasa": (-4.4419, 15.2663, "DR Congo"),
    "lagos": (6.5244, 3.3792, "Nigeria"),
    "abuja": (9.0765, 7.3986, "Nigeria"),
    "nigeria": (9.0820, 8.6753, "Nigeria"),
    "accra": (5.6037, -0.1870, "Ghana"),
    "ghana": (7.9465, -1.0232, "Ghana"),
    "dakar": (14.7167, -17.4677, "Senegal"),
    "senegal": (14.4974, -14.4524, "Senegal"),
    "bamako": (12.6392, -8.0029, "Mali"),
    "mali": (17.5707, -3.9962, "Mali"),
    "niamey": (13.5127, 2.1128, "Niger"),
    "niger": (17.6078, 8.0817, "Niger"),
    "ndjamena": (12.1348, 15.0557, "Chad"),
    "chad": (15.4542, 18.7322, "Chad"),
    "yaounde": (3.8480, 11.5021, "Cameroon"),
    "cameroon": (7.3697, 12.3547, "Cameroon"),
    "abidjan": (5.3600, -4.0083, "Ivory Coast"),
    "harare": (-17.8252, 31.0335, "Zimbabwe"),
    "zimbabwe": (-19.0154, 29.1549, "Zimbabwe"),
    "lusaka": (-15.3875, 28.3228, "Zambia"),
    "zambia": (-13.1339, 27.8493, "Zambia"),
    "maputo": (-25.9692, 32.5732, "Mozambique"),
    "mozambique": (-18.6657, 35.5296, "Mozambique"),
    "luanda": (-8.8390, 13.2894, "Angola"),
    "angola": (-11.2027, 17.8739, "Angola"),
    "pretoria": (-25.7479, 28.2293, "South Africa"),
    "johannesburg": (-26.2041, 28.0473, "South Africa"),
    "cape town": (-33.9249, 18.4241, "South Africa"),
    "south africa": (-30.5595, 22.9375, "South Africa"),
    "djibouti": (11.8251, 42.5903, "Djibouti"),

    # =======================================================================
    # OKYANUSYA
    # =======================================================================
    "canberra": (-35.2809, 149.1300, "Australia"),
    "sydney": (-33.8688, 151.2093, "Australia"),
    "melbourne": (-37.8136, 144.9631, "Australia"),
    "australia": (-25.2744, 133.7751, "Australia"),
    "wellington": (-41.2865, 174.7762, "New Zealand"),
    "auckland": (-36.8485, 174.7633, "New Zealand"),
    "new zealand": (-40.9006, 174.8860, "New Zealand"),
    "suva": (-18.1416, 178.4419, "Fiji"),
    "port moresby": (-9.4438, 147.1803, "Papua New Guinea"),

    # =======================================================================
    # EKSIK ULKE MERKEZLERI (COUNTRY_ALIASES'de tanimli olup LOCATIONS'da
    # HICBIR karsiligi olmayan ulkeler icin ulke-merkezi/centroid koordinati)
    # -----------------------------------------------------------------------
    # SORUN: Asagidaki ulkeler COUNTRY_ALIASES'de (capraz dogrulama icin)
    # taniml olsa da, LOCATIONS'da (fiili pin konumu icin) hicbir anahtari
    # yoktu. Sonuc: bu ulkeler hakkindaki, ICINDE spesifik bir sehir/ilce adi
    # GECMEYEN her haber - dogru ulke acikca metinde yazsa bile -
    # "skipped_no_location" olarak dogrudan cope atiliyordu (ör. sadece
    # "Slovakya'da dron fabrikasina saldiri" gibi bir haber, icinde baska
    # hicbir Turkiye ili/sehri gecmese bile, "spesifik konum yok" sayilip
    # haritadan tamamen dusuyordu). Asagidaki ulke-merkezi koordinatlari
    # bu bosluğu kapatir; boylece bu ulkeler artik en azindan ULKE
    # DUZEYINDE haritada gorunebilir (daha spesifik bir sehir/ilce
    # eslesirse, LOCATIONS'daki diger daha spesifik anahtarlar zaten
    # onceligini korur cunku regex her zaman metindeki EN SOLDAKI/ILK
    # eslesmeyi kullanir - burada sadece hicbir sehir eslesmediginde
    # devreye giren bir "son care" ulke seviyesi ekleniyor).
    # =======================================================================
    "albania": (41.1533, 20.1683, "Albania"), "arnavutluk": (41.1533, 20.1683, "Albania"),
    "belarus": (53.7098, 27.9534, "Belarus"),
    "bosnia and herzegovina": (43.9159, 17.6791, "Bosnia and Herzegovina"),
    "bosna hersek": (43.9159, 17.6791, "Bosnia and Herzegovina"),
    "bulgaria": (42.7339, 25.4858, "Bulgaria"), "bulgaristan": (42.7339, 25.4858, "Bulgaria"),
    "croatia": (45.1000, 15.2000, "Croatia"), "hırvatistan": (45.1000, 15.2000, "Croatia"),
    "czech republic": (49.8175, 15.4730, "Czech Republic"), "çekya": (49.8175, 15.4730, "Czech Republic"),
    "dr congo": (-4.0383, 21.7587, "DR Congo"),
    "kongo demokratik cumhuriyeti": (-4.0383, 21.7587, "DR Congo"),
    "estonia": (58.5953, 25.0136, "Estonia"), "estonya": (58.5953, 25.0136, "Estonia"),
    "fiji": (-17.7134, 178.0650, "Fiji"),
    "guatemala": (15.7835, -90.2308, "Guatemala"),
    "hungary": (47.1625, 19.5033, "Hungary"), "macaristan": (47.1625, 19.5033, "Hungary"),
    "iceland": (64.9631, -19.0208, "Iceland"), "izlanda": (64.9631, -19.0208, "Iceland"),
    "ivory coast": (7.5400, -5.5471, "Ivory Coast"), "fildişi sahili": (7.5400, -5.5471, "Ivory Coast"),
    "kosovo": (42.6026, 20.9030, "Kosovo"), "kosova": (42.6026, 20.9030, "Kosovo"),
    "latvia": (56.8796, 24.6032, "Latvia"), "letonya": (56.8796, 24.6032, "Latvia"),
    "lithuania": (55.1694, 23.8813, "Lithuania"), "litvanya": (55.1694, 23.8813, "Lithuania"),
    "moldova": (47.4116, 28.3699, "Moldova"),
    "montenegro": (42.7087, 19.3744, "Montenegro"), "karadağ": (42.7087, 19.3744, "Montenegro"),
    "north macedonia": (41.6086, 21.7453, "North Macedonia"),
    "kuzey makedonya": (41.6086, 21.7453, "North Macedonia"),
    "panama": (8.5380, -80.7821, "Panama"),
    "papua new guinea": (-6.3150, 143.9555, "Papua New Guinea"),
    "papua yeni gine": (-6.3150, 143.9555, "Papua New Guinea"),
    "paraguay": (-23.4425, -58.4438, "Paraguay"),
    "romania": (45.9432, 24.9668, "Romania"), "romanya": (45.9432, 24.9668, "Romania"),
    "rwanda": (-1.9403, 29.8739, "Rwanda"), "ruanda": (-1.9403, 29.8739, "Rwanda"),
    "slovakia": (48.6690, 19.6990, "Slovakia"), "slovakya": (48.6690, 19.6990, "Slovakia"),
    "slovenia": (46.1512, 14.9955, "Slovenia"), "slovenya": (46.1512, 14.9955, "Slovenia"),
    "uruguay": (-32.5228, -55.7658, "Uruguay"),
    "united arab emirates": (23.4241, 53.8478, "United Arab Emirates"),
    "birleşik arap emirlikleri": (23.4241, 53.8478, "United Arab Emirates"),
}

# ---------------------------------------------------------------------------
# TURKCE DEMONIM / DURUM EKI DESTEGI ("İsrailli", "Fransız", "Ankaralı")
# -----------------------------------------------------------------------
# SORUN: \b...\b TAM KELIME kurali (yanlis alt-dizi eslesmesini onlemek icin
# BILEREK eklendi) yan etki olarak Turkce'nin eklemeli yapisindaki durum/
# aidiyet eklerini KACIRIYORDU: "İsrailli bakan" metninde "israil" span'inin
# hemen ardindan "li" harfleri geldigi icin kelime siniri bulunamiyor, hic
# eslesme olmuyordu (ve artik VARSAYILAN KOORDINAT OLMADIGI icin haber
# tamamen ATILIYORDU - yanlis pinlenmiyor ama gereksiz yere kaybediliyordu).
# Ulke adindan KOK DEGISTIREREK tureyen sifat/demonim formlari ("Fransız",
# "İngiliz" vb.) ise kok kelimeyi hic ICERMEDIGI icin hicbir sekilde
# eslesemiyordu.
#
# COZUM: Asagida (a) LOCATIONS'taki TUM tek-kelimelik anahtarlar icin Turkce
# 4'lu sesli uyumu kuraliyla OTOMATIK turetilen "-lı/-li/-lu/-lü" demonim
# formlari ve (b) en cok haber konusu olan ulkeler icin ELLE dogrulanmis
# DUZENSIZ demonim formlari, LOCATIONS sozlugune orijinal anahtarla BIREBIR
# AYNI koordinat/ulke uclusuyle eklenir. Boylece "İsrailli bakan" dogrudan
# Israil'e, "Fransız hükümeti" dogrudan Fransa'ya, "Ankaralı iş insanı"
# dogrudan Ankara'ya haritalanir - metinde ayrica "İsrail"/"Fransa"/"Ankara"
# kelimesinin GECMESINE gerek KALMAZ. Bu, HICBIR fallback/tahmin ICERMEZ:
# sadece metinde ACIKCA GECEN bir demonim kelimeyi, o kelimenin ait oldugu
# TEK ve ACIK yere baglar (Kural 3'un istedigi "sert metin dogrulamasi").
# ---------------------------------------------------------------------------
_TR_VOWELS = "aeıioöuü"


def _turkish_demonym_suffix(word: str) -> str:
    """Kelimenin SON sesli harfine gore 4'lu Turkce sesli uyumu ekini dondurur."""
    last_vowel = None
    for ch in word:
        if ch in _TR_VOWELS:
            last_vowel = ch
    if last_vowel in ("a", "ı"):
        return "lı"
    if last_vowel in ("e", "i"):
        return "li"
    if last_vowel in ("o", "u"):
        return "lu"
    if last_vowel in ("ö", "ü"):
        return "lü"
    return "lı"  # sesli harf bulunamazsa guvenli varsayim


# Otomatik turetmeden ELENECEK anahtarlar: ya cok kisa/kisaltma oldugu (BAE
# gibi) ya da zaten kendi basina ulke/bolge ismi oldugu (turkey/türkiye)
# icin "-lı" eklenmesi anlamsiz veya yanlis-pozitif riski tasiyan anahtarlar.
_DEMONYM_SKIP_KEYS = {"bae", "turkey", "türkiye"}

_AUTO_DEMONYMS = {}
for _key, _val in list(LOCATIONS.items()):
    if _key in _DEMONYM_SKIP_KEYS or " " in _key or "'" in _key:
        continue  # coklu kelimeli/kisa-kod anahtarlarda otomatik turetme guvenilir degil
    _demonym = _key + _turkish_demonym_suffix(_key)
    if _demonym not in LOCATIONS and _demonym not in _AUTO_DEMONYMS:
        _AUTO_DEMONYMS[_demonym] = _val
LOCATIONS.update(_AUTO_DEMONYMS)

# Duzensiz / kok-degistiren ulke demonimleri (bir ekten degil, tamamen ayri
# bir kelimeden turer - otomatik uretim bunlari YAKALAYAMAZ). Her demonim,
# LOCATIONS'ta ZATEN TANIMLI olan ilgili ulke anahtarinin koordinatlarina
# baglanir; anahtar LOCATIONS'ta yoksa sessizce atlanir (KeyError yok).
IRREGULAR_COUNTRY_DEMONYMS = {
    "fransız": "fransa", "alman": "almanya", "ispanyol": "ispanya",
    "italyan": "italya", "yunan": "yunanistan", "polonyalı": "polonya",
    "isveçli": "isveç", "hollandalı": "hollanda", "belçikalı": "belçika",
    "isviçreli": "isviçre", "avusturyalı": "avusturya", "portekizli": "portekiz",
    "sırp": "sırbistan", "fin": "finlandiya", "norveçli": "norveç",
    "danimarkalı": "danimarka", "irlandalı": "irlanda", "rus": "rusya",
    "ukraynalı": "ukrayna", "ingiliz": "ingiltere", "amerikalı": "amerika",
    "kanadalı": "kanada", "meksikalı": "meksika", "kübalı": "küba",
    "brezilyalı": "brezilya", "arjantinli": "arjantin", "şilili": "şili",
    "kolombiyalı": "kolombiya", "ekvadorlu": "ekvador", "bolivyalı": "bolivya",
    "mısırlı": "mısır", "suudi": "suudi arabistan", "katarlı": "katar",
    "israilli": "israil", "iraklı": "irak", "ürdünlü": "ürdün",
    "lübnanlı": "lübnan", "suriyeli": "suriye", "ummanlı": "oman",
    "kuveytli": "kuveyt", "bahreynli": "bahrain", "filistinli": "filistin",
    "yemenli": "yemen", "iranlı": "iran", "faslı": "fas", "cezayirli": "cezayir",
    "tunuslu": "tunus", "libyalı": "libya", "sudanlı": "sudan",
    "etiyopyalı": "etiyopya", "kenyalı": "kenya", "ugandalı": "uganda",
    "nijeryalı": "nijerya", "ganalı": "gana", "senegalli": "senegal",
    "zimbabveli": "zimbabwe", "zambiyalı": "zambia", "mozambikli": "mozambique",
    "angolalı": "angola", "hintli": "hindistan", "bangladeşli": "bangladeş",
    "afgan": "afganistan", "çinli": "çin", "japon": "japonya",
    "tayvanlı": "tayvan", "endonezyalı": "endonezya", "malezyalı": "malezya",
    "singapurlu": "singapore", "moğol": "moğolistan", "kazak": "kazakistan",
    "özbek": "özbekistan", "azerbaycanlı": "azerbaycan", "azeri": "azerbaycan",
    "ermeni": "ermenistan", "gürcü": "gürcistan", "pakistanlı": "pakistan",
    "nepalli": "nepal", "vietnamlı": "vietnam", "taylandlı": "tayland",
    "filipinli": "filipinler", "avustralyalı": "australia",
    "yenizelandalı": "new zealand",
}
for _demonym, _base_key in IRREGULAR_COUNTRY_DEMONYMS.items():
    if _base_key in LOCATIONS:
        LOCATIONS.setdefault(_demonym, LOCATIONS[_base_key])


# ---------------------------------------------------------------------------
# REGEX PATTERN: sadece TAM KELIME eslesmesi (yanlis alt-dizi eslesmesini
# onlemek icin \b...\b kullanilir). Uzun anahtarlar once denenir ki
# "new york city" gibi coklu kelimeli girdiler "new york"'tan once
# denenmesin diye siralama uzunluga gore azalan sekilde yapilir.
# ---------------------------------------------------------------------------
def fold(text: str) -> str:
    """
    Eslestirme bicimi: turkish_lower + 'ı' -> 'i'.
    turkish_lower tek basina 'Istanbul', 'Iran', 'India', 'Israel' gibi
    Ingilizce yazimlari 'ıstanbul', 'ıran' ... yapar ve sozlukle eslesmezdi.
    Metin de anahtarlar da ayni bicime getirilince iki yazim da bulunur.
    """
    return turkish_lower(text).replace("ı", "i")


_FOLDED_KEYS = {}
for _k in LOCATIONS:
    _FOLDED_KEYS.setdefault(fold(_k), _k)
_SORTED_KEYS = sorted(_FOLDED_KEYS, key=len, reverse=True)
_PATTERN = re.compile(r"\b(" + "|".join(re.escape(k) for k in _SORTED_KEYS) + r")\b")

# Ayni zamanda siradan bir sozcuk olan yer adlari ("ordu", "tokat", "ağrı";
# Felemenkce/Ingilizce "van"; Ispanyolca/Fransizca "fin"). Bunlar yalnizca
# TURKCE bir metinde VE buyuk harfle yazilmissa yer adi sayilir.
_AMBIGUOUS = {fold(k) for k in (
    "van", "ordu", "tokat", "ağrı", "muş", "batman", "bolu", "uşak", "fin",
    "rize", "kars", "sinop", "mersin", "fas", "çin", "rus", "of", "niğde",
)}


# ---------------------------------------------------------------------------
# "YA DOGRU YER YA COP" - METIN/ULKE CAPRAZ DOGRULAMASI (CROSS-VALIDATION)
# -----------------------------------------------------------------------
# SORUN: resolve_location(), metindeki ILK eslesen konumu kullanir. Bir
# haberin govdesi acikca baska bir ULKEDEN bahsediyor olsa bile ("Fransa'da
# yasanan olayda..."), eger metnin baska bir yerinde/ajans imzasinda TR bir
# sehir/il gecerse (ya da haber kaynagin varsayilan konumu uzerinden
# geldiyse), pin YANLIS ULKEYE (or. Turkiye/Istanbul) dusebiliyordu.
#
# COZUM: Asagidaki COUNTRY_ALIASES, sadece ULKE ADI/EKZONIMLERINI
# (sehir/ilce degil) Turkce+Ingilizce olarak kanonik ulke ismine esler.
# get_mentioned_countries(text), bir haber metninde ACIKCA GECEN TUM ulke
# adlarinin kumesini dondurur. Cagiran kod (rss_parser.py), resolve_location
# ile bulunan ulkeyi bu kumeyle KARSILASTIRIR:
#   - Kume BOSSA (metinde acikca ulke adi gecmiyor, sadece bir sehir/ilce
#     adi eslesmis) -> capraz dogrulama YAPILAMAZ, resolve_location'in
#     sonucuna guvenilir (bu, TR yerel haberlerinin BUYUK COGUNLUGUDUR).
#   - Kume DOLUYSA ve resolve_location'in bulundugu ulke bu kumede YOKSA
#     -> CELISKI VAR, haber KESINLIKLE ATILMALIDIR (DROP/DISCARD).
# ---------------------------------------------------------------------------
COUNTRY_ALIASES = {
    # Turkiye
    "turkey": "Turkey", "türkiye": "Turkey",
    # Avrupa
    "france": "France", "fransa": "France",
    "germany": "Germany", "almanya": "Germany",
    "spain": "Spain", "ispanya": "Spain",
    "italy": "Italy", "italya": "Italy",
    "greece": "Greece", "yunanistan": "Greece",
    "poland": "Poland", "polonya": "Poland",
    "sweden": "Sweden", "isveç": "Sweden",
    "netherlands": "Netherlands", "hollanda": "Netherlands",
    "belgium": "Belgium", "belçika": "Belgium",
    "switzerland": "Switzerland", "isviçre": "Switzerland",
    "austria": "Austria", "avusturya": "Austria",
    "portugal": "Portugal", "portekiz": "Portugal",
    "serbia": "Serbia", "sırbistan": "Serbia",
    "finland": "Finland", "finlandiya": "Finland",
    "norway": "Norway", "norveç": "Norway",
    "denmark": "Denmark", "danimarka": "Denmark",
    "ireland": "Ireland", "irlanda": "Ireland",
    "russia": "Russia", "rusya": "Russia",
    "ukraine": "Ukraine", "ukrayna": "Ukraine",
    "united kingdom": "United Kingdom", "uk": "United Kingdom",
    "ingiltere": "United Kingdom", "birleşik krallık": "United Kingdom",
    "iceland": "Iceland", "izlanda": "Iceland",
    "czech republic": "Czech Republic", "çekya": "Czech Republic",
    "hungary": "Hungary", "macaristan": "Hungary",
    "romania": "Romania", "romanya": "Romania",
    "bulgaria": "Bulgaria", "bulgaristan": "Bulgaria",
    "croatia": "Croatia", "hırvatistan": "Croatia",
    "bosnia and herzegovina": "Bosnia and Herzegovina", "bosna hersek": "Bosnia and Herzegovina",
    "slovenia": "Slovenia", "slovenya": "Slovenia",
    "slovakia": "Slovakia", "slovakya": "Slovakia",
    "lithuania": "Lithuania", "litvanya": "Lithuania",
    "latvia": "Latvia", "letonya": "Latvia",
    "estonia": "Estonia", "estonya": "Estonia",
    "moldova": "Moldova",
    "belarus": "Belarus",
    "luxembourg": "Luxembourg", "lüksemburg": "Luxembourg",
    "monaco": "Monaco",
    "north macedonia": "North Macedonia", "kuzey makedonya": "North Macedonia",
    "montenegro": "Montenegro", "karadağ": "Montenegro",
    "kosovo": "Kosovo", "kosova": "Kosovo",
    "albania": "Albania", "arnavutluk": "Albania",
    # Kuzey Amerika
    "usa": "USA", "united states": "USA", "america": "USA",
    "u.s.": "USA", "abd": "USA", "amerika": "USA",
    "canada": "Canada", "kanada": "Canada",
    "mexico": "Mexico", "meksika": "Mexico",
    # Guney Amerika
    "cuba": "Cuba", "küba": "Cuba",
    "brazil": "Brazil", "brezilya": "Brazil",
    "argentina": "Argentina", "arjantin": "Argentina",
    "chile": "Chile", "şili": "Chile",
    "colombia": "Colombia", "kolombiya": "Colombia",
    "ecuador": "Ecuador", "ekvador": "Ecuador",
    "bolivia": "Bolivia", "bolivya": "Bolivia",
    "peru": "Peru",
    "venezuela": "Venezuela",
    "paraguay": "Paraguay",
    "uruguay": "Uruguay",
    "guatemala": "Guatemala",
    "panama": "Panama",
    # Orta Dogu
    "egypt": "Egypt", "mısır": "Egypt",
    "saudi arabia": "Saudi Arabia", "suudi arabistan": "Saudi Arabia",
    "united arab emirates": "United Arab Emirates",
    "birleşik arap emirlikleri": "United Arab Emirates", "bae": "United Arab Emirates",
    "qatar": "Qatar", "katar": "Qatar",
    "israel": "Israel", "israil": "Israel",
    "iraq": "Iraq", "irak": "Iraq",
    "jordan": "Jordan", "ürdün": "Jordan",
    "lebanon": "Lebanon", "lübnan": "Lebanon",
    "syria": "Syria", "suriye": "Syria",
    "oman": "Oman", "umman": "Oman",
    "kuwait": "Kuwait", "kuveyt": "Kuwait",
    "bahrain": "Bahrain", "bahreyn": "Bahrain",
    "palestine": "Palestine", "filistin": "Palestine", "gazze": "Palestine",
    "yemen": "Yemen",
    "iran": "Iran",
    # Afrika
    "morocco": "Morocco", "fas": "Morocco",
    "algeria": "Algeria", "cezayir": "Algeria",
    "tunisia": "Tunisia", "tunus": "Tunisia",
    "libya": "Libya",
    "sudan": "Sudan",
    "ethiopia": "Ethiopia", "etiyopya": "Ethiopia",
    "somalia": "Somalia", "somali": "Somalia",
    "kenya": "Kenya",
    "uganda": "Uganda",
    "tanzania": "Tanzania", "tanzanya": "Tanzania",
    "rwanda": "Rwanda", "ruanda": "Rwanda",
    "dr congo": "DR Congo", "kongo demokratik cumhuriyeti": "DR Congo",
    "nigeria": "Nigeria", "nijerya": "Nigeria",
    "ghana": "Ghana", "gana": "Ghana",
    "senegal": "Senegal",
    "mali": "Mali",
    "niger": "Niger",
    "chad": "Chad", "çad": "Chad",
    "cameroon": "Cameroon", "kamerun": "Cameroon",
    "ivory coast": "Ivory Coast", "fildişi sahili": "Ivory Coast",
    "zimbabwe": "Zimbabwe", "zimbabve": "Zimbabwe",
    "zambia": "Zambia", "zambiya": "Zambia",
    "mozambique": "Mozambique", "mozambik": "Mozambique",
    "angola": "Angola",
    "south africa": "South Africa", "güney afrika": "South Africa",
    "djibouti": "Djibouti", "cibuti": "Djibouti",
    # Asya
    "india": "India", "hindistan": "India",
    "bangladesh": "Bangladesh", "bangladeş": "Bangladesh",
    "afghanistan": "Afghanistan", "afganistan": "Afghanistan",
    "china": "China", "çin": "China",
    "japan": "Japan", "japonya": "Japan",
    "taiwan": "Taiwan", "tayvan": "Taiwan",
    "south korea": "South Korea", "güney kore": "South Korea",
    "north korea": "North Korea", "kuzey kore": "North Korea",
    "indonesia": "Indonesia", "endonezya": "Indonesia",
    "malaysia": "Malaysia", "malezya": "Malaysia",
    "singapore": "Singapore", "singapur": "Singapore",
    "myanmar": "Myanmar",
    "cambodia": "Cambodia", "kamboçya": "Cambodia",
    "laos": "Laos",
    "mongolia": "Mongolia", "moğolistan": "Mongolia",
    "kazakhstan": "Kazakhstan", "kazakistan": "Kazakhstan",
    "uzbekistan": "Uzbekistan", "özbekistan": "Uzbekistan",
    "azerbaijan": "Azerbaijan", "azerbaycan": "Azerbaijan",
    "armenia": "Armenia", "ermenistan": "Armenia",
    "georgia": "Georgia", "gürcistan": "Georgia",
    "pakistan": "Pakistan",
    "nepal": "Nepal",
    "sri lanka": "Sri Lanka",
    "vietnam": "Vietnam",
    "thailand": "Thailand", "tayland": "Thailand",
    "philippines": "Philippines", "filipinler": "Philippines",
    # Okyanusya
    "australia": "Australia", "avustralya": "Australia",
    "new zealand": "New Zealand", "yeni zelanda": "New Zealand",
    "fiji": "Fiji",
    "papua new guinea": "Papua New Guinea", "papua yeni gine": "Papua New Guinea",
}

# Yukarida LOCATIONS'a eklenen duzensiz ulke demonimlerini ("fransız",
# "israilli" vb.) COUNTRY_ALIASES'e de ekle - boylece get_mentioned_countries
# bir demonim GORDUGUNDE de bunu "metinde acikca gecen ulke" olarak sayar ve
# capraz dogrulama (Kural 3) demonim-bazli celiskileri de yakalayabilir
# (ör. "Fransız bakan İstanbul'u ziyaret etti" -> mentioned={France}, pin
# Istanbul/Turkey -> CELISKI -> DROP).
for _demonym, _base_key in IRREGULAR_COUNTRY_DEMONYMS.items():
    if _base_key in LOCATIONS:
        COUNTRY_ALIASES.setdefault(_demonym, LOCATIONS[_base_key][2])

_FOLDED_COUNTRIES = {fold(k): v for k, v in COUNTRY_ALIASES.items()}
_COUNTRY_SORTED_KEYS = sorted(_FOLDED_COUNTRIES, key=len, reverse=True)
_COUNTRY_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in _COUNTRY_SORTED_KEYS) + r")\b"
)


def get_mentioned_countries(text: str) -> set:
    """
    Metinde ACIKCA GECEN ulke adi/ekzonimlerinin KANONIK isimlerinin
    kumesini dondurur (sehir/ilce adlari DEGIL - sadece dogrudan ulke
    adlari). Metinde hicbir ulke adi acikca gecmiyorsa BOS KUME doner.

    Bu, resolve_location() ile bulunan konumun ulkesini dogrulamak
    (cross-validation) icin kullanilir: eger bu fonksiyon bos olmayan
    bir kume donduruyorsa ama resolve_location'in bulundugu ulke bu
    kumede YOKSA, haber metni ile pin'in ulkesi CELISIYOR demektir ve
    haber atilmalidir.
    """
    if not text:
        return set()
    normalized = fold(text)
    found = set()
    for m in _COUNTRY_PATTERN.finditer(normalized):
        found.add(_FOLDED_COUNTRIES[m.group(1)])
    return found


def resolve_location(text: str, turkish: bool = True):
    """
    Metin icinde gecen ilk eslesen konumu (tam kelime, Turkce-guvenli
    kucuk harfe cevrilmis) dondurur. Bulunamazsa None doner.

    ONEMLI: text, resolve_location'a verilmeden ONCE strip_dateline() ile
    temizlenmis olmalidir (bkz. rss_parser.py) - aksi halde haber metninin
    basindaki "ANKARA (AA) -" gibi ajans/muhabir konumu, olayin gectigi
    GERCEK yerden once eslesip pini yanlis sehre dusurebilir.
    """
    if not text:
        return None

    normalized = fold(text)
    for match in _PATTERN.finditer(normalized):
        if match.group(1) in _AMBIGUOUS and not (
            turkish and text[match.start():match.start() + 1].isupper()
        ):
            continue
        break
    else:
        return None

    key = _FOLDED_KEYS[match.group(1)]
    lat, lon, country = LOCATIONS[key]
    return {
        "lat": lat,
        "lon": lon,
        "country": country,
        "location_name": turkish_title(key),
    }


# ---------------------------------------------------------------------------
# "DATELINE" (AJANS/MUHABIR KONUMU) TEMIZLIGI
# -----------------------------------------------------------------------
# Haber ajansi metinleri geleneksel olarak bir "dateline" ile baslar:
# muhabirin/ajansin bulundugu sehir + kaynagin kisaltmasi, sonra bir tire.
# Ornekler: "ANKARA (AA) -", "İSTANBUL (DHA) -", "WASHINGTON -", "NEW YORK (AP) -"
#
# SORUN: resolve_location() metindeki ILK eslesen sehri kullaniyordu. Haber
# "ANKARA (AA) - ... Sakarya'nin Serdivan ilcesinde meydana gelen kazada..."
# seklindeyse, pin OLAYIN gectigi Serdivan/Sakarya'ya degil, sadece haberi
# GECEN ajansin bulundugu Ankara'ya dusuyordu. Bu YANLIS - ajans/muhabir
# konumunun olayla hicbir ilgisi yok.
#
# COZUM: strip_dateline(), metnin EN BASINDA gecen bu kalibi (varsa) siler,
# boylece resolve_location() aramaya dogrudan haberin GOVDESINDEN (olayin
# gectigi yerden) baslar. Yalnizca metnin basindaki kaliba uygulanir (^ ile
# sabitli); metnin ortasinda/sonunda dogal olarak gecen sehir isimlerine
# DOKUNULMAZ - onlar zaten olayin bir parcasi olabilir.
# ---------------------------------------------------------------------------
_TR_UPPER = "A-ZÇĞİÖŞÜ"
_DATELINE_RE = re.compile(
    r'^\s*["“\']?'
    r'(?:[' + _TR_UPPER + r']{2,}[\.\s]+){0,3}[' + _TR_UPPER + r']{2,}'  # 1-4 buyuk harfli kelime (sehir/ulke)
    r'\s*(?:\(\s*[A-Za-zÇĞİÖŞÜçğıöşü\. ]{1,20}\s*\))?'                    # opsiyonel (AJANS KISALTMASI)
    r'\s*[-–—:]\s*'                                                       # ayrac (tire/iki nokta)
)


def strip_dateline(text: str) -> str:
    """
    Metnin BASINDAKI ajans/muhabir "dateline" kalibini ("ANKARA (AA) -",
    "İSTANBUL (DHA) -", "WASHINGTON -" vb.) siler ve geri kalan metni
    dondurur. Kalip bulunamazsa metni degistirmeden dondurur.

    Guvenlik: silme sonrasi metin tamamen bos kalirsa (yani metnin
    tamami yanlislikla "dateline" sanildiysa) orijinal metne geri donulur -
    boylece bir haber bu temizlik yuzunden konum/kategori bilgisinden
    tamamen mahrum kalmaz.
    """
    if not text:
        return text

    cleaned = _DATELINE_RE.sub("", text, count=1)
    return cleaned if cleaned.strip() else text

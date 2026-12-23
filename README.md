# PalserMap

Dünyadan haberleri olayın geçtiği yerde gösteren canlı harita. Python (FastAPI + SQLite) backend, React + Leaflet arayüz.

![PalserMap: Avrupa ve Orta Doğu üzerinde haber kümeleri, solda son haberler, altta saatlik haber yoğunluğu](docs/ekran-goruntusu.png)

## Çalıştırma

Gerekenler: Python 3.10+ ve Node.js 18+.

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --port 8000
```

**Arayüz** (ikinci bir terminalde)

```bash
cd frontend
npm install
npm run dev
```

Tarayıcıda <http://localhost:5173> adresini açın. İlk haberler bir iki dakika içinde gelir. GDELT dizini hız sınırı nedeniyle sırayla tarandığından harita sonraki 10 dakikada dolmaya devam eder.

## Ayarlar

`backend/.env.example` dosyasını `backend/.env` olarak kopyalayın. Bütün ayarlar dosyanın içinde açıklanmıştır. AI özeti için `GEMINI_API_KEY` gerekir. Anahtar yalnızca sunucuda durur, tarayıcıya gitmez.

## Yapı

| Dosya | Görevi |
|---|---|
| `backend/sources.py` | Yayıncıların RSS listesi. Kaynak eklemek ya da çıkarmak için burası |
| `backend/open_data.py` | GDELT, USGS ve NASA EONET |
| `backend/pipeline.py` | Temizleme, konumlama, kısa alıntı, çeviri, kayıt |
| `backend/geocoder.py` | Yer adları sözlüğü |
| `backend/categorizer.py` | Konu sınıflandırması |
| `backend/ai_summary.py` | İsteğe bağlı AI özeti |
| `frontend/src/lib/basemap.js` | PalserMap'in kendi harita çizimi |
| `frontend/public/basemap/` | Harita verisi (`frontend/tools/build_basemap.py` üretir) |

`backend/palsermap.db` ilk açılışta oluşur. Silinirse yeniden kurulur.

## Yayına almadan önce

[YASAL.md](YASAL.md) dosyasındaki listeyi tamamlayın.

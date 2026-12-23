# Telif ve lisans notları

Bu belge projede alınan önlemleri ve yayına çıkmadan önce size kalan işleri anlatır. Hukuki görüş değildir. Ticari yayından önce bir fikri mülkiyet avukatına danışın.

## Projede nasıl çözüldü

| Konu | PalserMap'teki durum |
|---|---|
| Haber metni | Saklanmaz. Yalnızca başlık, en çok 160 karakterlik alıntı ve kaynak bağlantısı tutulur |
| Kaynak gösterimi | Her haberde yayıncı adı ve haberin aslına giden düğme vardır |
| Haber görselleri | Alınmaz ve gösterilmez |
| Arşiv | 7 günden eski kayıtlar silinir |
| Google News | Kullanılmaz. Şartları yalnızca kişisel kullanıma izin verir |
| AI özeti | Yalnızca başlık ve alıntıdan üretilir, cümle kopyalamaması istenir, AI üretimi olduğu yazılır |
| Örnek veri | Hiçbir kuruma atfedilmez, "örnek kayıt" olarak görünür |
| Harita | Natural Earth (kamu malı) verisinden çizilir. Dış harita sunucusu yoktur |
| Logo, arayüz, simgeler | PalserMap için çizildi |
| Yazı tipi ve kütüphaneler | Açık lisanslı. Liste: `THIRD_PARTY_NOTICES.md` |

## Yayına almadan önce size kalanlar

1. **İletişim adresi:** `frontend/.env` içinde `VITE_CONTACT_EMAIL`, `backend/.env` içinde `PALSERMAP_CONTACT` alanlarını doldurun.
2. **RSS şartları:** Her yayıncının RSS koşulu farklıdır ve bazıları ticari kullanımı izne bağlar. Reklam ya da abonelikle gelir elde edecekseniz `backend/sources.py` içindeki yayıncıların şartlarını kontrol edin, uygun olmayanı listeden silin. Abonelikle içerik satan ajanslarda (AA, İHA) yazılı izin isteyin.
3. **Çeviri:** Başlıklar `deep-translator` ile Google Çeviri'nin ücretsiz web arayüzünden çevrilir. Bu resmî bir API değildir. Yayında resmî bir çeviri API'sine geçin.
4. **Ad:** "PalserMap" için TÜRKPATENT ve EUIPO marka sorgusu yapın, alan adını kontrol edin.

## Kaldırma talebi gelirse

`backend/.env` dosyasına sitenin alan adını yazıp sunucuyu yeniden başlatın:

```
PALSERMAP_BLOCKED_DOMAINS=ornek.com
```

Sitenin kayıtları açılışta silinir ve yenileri alınmaz.

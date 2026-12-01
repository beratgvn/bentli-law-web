# Bentli Law — site kaynağı

Siteyi üreten dosyalar. Çıktı `dist/` klasörüne yazılır (`main` dalındaki dosyalar bunun çıktısıdır).

```
pip install pillow cairosvg
python3 src/build.py              # canlı sürüm (bentlilaw.com)
PREVIEW=1 python3 src/build.py    # önizleme sürümü (arama motorlarına kapalı)
```

- `src/content.py` — tüm metinler (müşterinin verdiği içerik, değiştirmeden)
- `src/legal/` — Privacy Policy ve Terms of Use metinleri
- `src/site.css`, `src/site.js` — tasarım ve davranış (tema düğmesi, açılış animasyonu, form)
- `src/send.php` — iletişim formu (PHP mail())
- `src/logo/`, `src/fonts/` — Dayanak logo SVG'leri ve kendi sunucudan yüklenen OFL fontlar
- Portreler gelince `src/img/team-halil.jpg` ve `src/img/team-raisa.jpg` olarak eklenir; telefon `src/content.py` içindeki `PHONE` alanına yazılır.

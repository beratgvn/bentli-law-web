# Bentli Law — web sitesi

Bentli Law (U.S. Immigration Law Firm, Chicago) için tek sayfalık site + Privacy Policy ve Terms of Use sayfaları.

- **Bu dal (`main`)**: yayına hazır site dosyaları. Şu anki kopya **önizleme**: arama motorlarına kapalı (`noindex`, `robots.txt` Disallow).
- **`kaynak` dalı**: siteyi üreten dosyalar (metinler, stil, script, logo ve fontlar). Değişiklik orada yapılır, `python3 src/build.py` ile yeniden üretilir.

## Canlıya alırken (bentlilaw.com)
1. `kaynak` dalında `python3 src/build.py` çalıştır (PREVIEW olmadan) — `noindex` kalkar, `robots.txt` ve `sitemap.xml` gerçek haline döner.
2. `dist/` içeriğini PHP destekli hostinge yükle (iletişim formu `send.php` ile info@bentlilaw.com'a gider; GitHub Pages'te form çalışmaz).

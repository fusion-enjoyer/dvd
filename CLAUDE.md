# CLAUDE.md

Windows masaüstü uygulaması: Blu-ray/WEB kaynaklarını ticari DVD kalitesinde DVD-Video'ya dönüştüren, özelleştirilebilir menülü authoring aracı.
Kullanıcıyla Türkçe konuşulur; belgeler Türkçe.

## Durum

Kod büyük ölçüde yazıldı: ROADMAP Faz 1–8'in çoğu işaretli (`src/dvd`, testler `tests/`). Kod Windows'ta çalışır;
encode/build/arayüz testleri araç zinciri ister (`tools/README.md`, FFmpeg 9.0.2'ye sabit).
Açık kalanlar: gerçek oynatıcıda ilk disk testi (Sony DVP-NS38), test korpusu ve referans DVD'lerle kalite kalibrasyonu,
gerçek yazıcıyla yakma, yayın yolu (GitHub Releases) ve HCEnc dağıtım izni.

## Belgeler

- `ROADMAP.md` — fazlar ve bitti kriterleri (ilerledikçe kutucukları işaretle)
- `docs/ozellikler.md` — öncelik etiketli özellik listesi
- `docs/profiller.md` — katmanlı profil/preset sistemi
- `docs/arayuz.md` — ekran taslakları, kullanım modları, görsel dil özeti
- `docs/tasarim-sistemi.html` — tasarım sistemi (renk, font, bileşen, QSS); arayüz işinden önce buna uy
- `docs/kalite.md` — kalite pipeline'ı ve bitrate bütçesi
- `docs/dvd-spec.md` — DVD-Video teknik notları
- `docs/mimari.md` — teknoloji yığını, modüller, proje dosyası modeli
- `docs/kararlar.md` — açık / verilmiş kararlar (yeni kararları buraya tarihle ekle)

## Kurallar

- Medya dosyaları (MKV, VOB, ISO, test klipleri) repoya girmez; `.gitignore`'a bak.
- Kaliteyle ilgili her seçim ölçülerek (korpus + metrik + A/B görsel) yapılır.
- Commit mesajları İngilizce yazılır (belgeler Türkçe kalır).

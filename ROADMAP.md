# Yol Haritası

Hedef: **Windows masaüstü uygulaması.** Her faz kendi başına kullanılabilir bir çıktı üretir; her özellik önce motora
(CLI ile test edilebilir), sonra arayüze eklenir. Projenin kalbi **Faz 2 (kalite motoru)**.

İlgili belgeler: [özellik listesi](docs/ozellikler.md) · [profiller](docs/profiller.md) · [arayüz](docs/arayuz.md) ·
[kalite](docs/kalite.md) · [DVD teknik notları](docs/dvd-spec.md) · [mimari](docs/mimari.md) · [kararlar](docs/kararlar.md)

---

## Faz 0 — Temel ve keşif

- [x] Arayüz teknolojisi: Python + PySide6
- [x] Kalan açık kararları kapat (lisans, ISO üretimi, yakma yöntemi)
- [x] Windows geliştirme ortamı: Python + `uv`, VapourSynth, FFmpeg, HCEnc, dvdauthor/spumux Windows derlemeleri (VapourSynth eklentileri Faz 2'de)
- [x] `tools/` sürüm listesi: hangi .exe hangi sürüm, nereden indirilir (repoya .exe girmez)
- [x] **HCEnc ↔ VapourSynth köprüsü** prototip denemesi: named pipe + `DvdSource.dll`, 2 geçiş çalışıyor
- [x] Araç zinciri elle denendi: VapourSynth → HCEnc → FFmpeg (AC-3, mux) → dvdauthor → VIDEO_TS (Türkçe yolda)
- [ ] **Test korpusu**: zor kısa klipler (karanlık sahne/banding, film greni, hızlı hareket, ince detay, 2.39:1, 2D animasyon, interlaced yayın), 30–60 sn
- [ ] **Referans DVD seti**: elimizdeki orijinal DVD'lerden farklı türlerde 5–10 tane seç, ripleyip sakla
- [ ] **Referans analizi (elle)**: bitrate eğrisi, GOP, matrisler, pulldown, ses formatları, menü yapısı — bulguları `docs/referans/` altına yaz
- [ ] **Cihaz matrisi**: test edeceğimiz oynatıcılar/TV'ler, her birinin PAL/NTSC/DVD-9 desteği ([docs/cihazlar.md](docs/cihazlar.md); Sony DVP-NS38 eklendi, özellikleri ilk test diskiyle doğrulanacak)

**Bitti kriteri:** Windows'ta araç zinciri elle çalışıyor; referans DVD'lerin teknik profili belgelenmiş.

---

## Faz 1 — Uçtan uca MVP

Amaç: Tek film → oynatılabilir ISO. Kalite ikincil; boru hattı uçtan uca çalışsın.

**Motor + CLI**
- [x] Proje modeli ve proje dosyası (`*.dvd.yaml`, `dvd new`, `dvd check`)
- [x] Kaynak analizi (ffprobe): `dvd probe`; HDR, interlaced, değişken kare hızı ve dikey video tespiti
- [x] Basit video encode (2 geçiş VBR, anamorfik 16:9 / 4:3, PAL / NTSC): BestSource → VapourSynth → HCEnc
- [x] AC-3 ses, 48 kHz; SRT → subpicture (basit render)
  - [x] AC-3 ses (PAL hızlanmasında perde korunur)
  - [x] SRT → subpicture: dosya ya da gömülü metin izi, Türkçe kodlama tespiti, Qt ile 4 renkli render, anamorfik düzeltme, spumux
- [x] Bölümleri içe aktar, I-frame zorla (bölüm, en yakın VOBU başına düşüyor; sapma < 0.4 sn)
- [x] dvdauthor ile menüsüz VIDEO_TS → ISO
  - [x] VIDEO_TS (`dvd build`)
  - [x] ISO (kendi UDF 1.02 + ISO 9660 yazıcımız, K10): `dvd build` ve `dvd iso`
- [x] Bitrate planlayıcı v0
- [ ] Sony DVP-NS38'de ilk gerçek disk testi

**Arayüz**
- [x] Uygulama iskeleti: ana pencere, sol gezinme, alttaki disk bütçe çubuğu (`dvd gui`, Basit/Profesyonel mod)
- [x] Sürükle-bırak kaynak, iz seçimi, profil seçimi, Build, ilerleme
  - [x] Sürükle-bırak / dosya seç, otomatik proje, profil seçimi, disk önizleme karesi
  - [x] Ses ve altyazı izi seçimi (dil, varsayılan iz, SRT ekleme; Pro modda kanal ve bitrate)
  - [x] Build ve ilerleme ekranı (arka planda çalışır, aşama aşama ilerleme, uyarılar Türkçe)

**Paketleme**
- [x] İlk Windows kurulum paketi (araçlar dahil): `scripts/package.py` → `dist/DVDStudyo-Setup-x.y.z.exe` (146 MB, kullanıcı başına kurulum, yönetici izni gerekmez)

**Bitti kriteri:** Uygulamaya MKV sürükleyip ISO alıyoruz, gerçek bir DVD oynatıcıda izliyoruz.

---

## Faz 2 — Kalite motoru ⭐

**Ön işleme (VapourSynth)**
- [x] Siyah bant tespiti + crop, bantları 16 piksel macroblock sınırına hizalı pad (24 kare örneklenir, karanlık kareler atlanır; şekil korunur, gerekirse kaynaktan birkaç piksel fazla kırpılır)
- [ ] Küçültme kernel'ları karşılaştırması (Spline36 / Lanczos / SSIM downsampler / linear-light)
- [x] BT.709 → BT.601 renk dönüşümü + doğru bayraklar: 16-bit matris dönüşümü (aralık dahil); akışta PAL 5/5/5, NTSC 6/6/6 renk açıklaması, denetim uyuşmazlığı uyarır
- [ ] Yüksek bit derinliğinde işlem, deband, kontrollü dithering
  - [x] Altyapı: 16-bit zincir (ölçekleme, matris, deband, bantlar), sonda tek dither adımı; deband vszip ile, kademe profil katmanlarından (`video.overrides` ile elle)
  - [ ] Kademe ve dither türünü test korpusuyla ölç ve ayarla (ripler gelince)
- [ ] Denoise / gren yönetimi, deinterlace (QTGMC), HDR → SDR tonemapping
  - [x] HDR → SDR: HDR10 (PQ) ve HLG, BT.2390 eğrisi en parlak kanala uygulanır (renk tonu kaymaz), tepe MaxCLL / mastering display'den; küçültmeden sonra float'ta, ek eklenti yok. Önizlemede kaynak da aynı şekilde gösterilir
  - [ ] Ton eşleme değerlerini HDR kliplerle kalibre et; Dolby Vision profil 5; denoise/gren; deinterlace
- [x] Kişisel videolar: değişken kare hızı, 50/60 fps → interlaced encode, dikey video yerleşimi, telefon HDR'ı
  - [x] 50p → PAL 25i, 59.94/60p → NTSC 29.97i (iki kaynak karesi bir DVD karesinin iki alanı, üst alan önce; renk alan başına 4:2:0); 30p → NTSC 29.97 (%0.1 yavaşlatma, ses eşlenir); HCEnc ve FFmpeg
  - [x] Değişken kare hızı: ortalama hız en yakın standart hıza oturtulur, kaynak zaman damgalarına göre sabit hıza çevrilir (BestSource), ses senkronu korunur
  - [x] Dikey video: döndürme bilgisi okunur, 4:3 karede yan bantlar; bantlar siyah ya da bulanık görüntü (`side_fill`, telefon profilinde varsayılan bulanık); dikey videoda proje telefon profiliyle açılır
  - [x] Telefon HDR'ı: HLG ve HLG/HDR10 tabanlı Dolby Vision (profil 8) ton eşlemeyle
  - [x] 30/60 fps → PAL kare hızı dönüşümü: saniyede 50 alanın her biri zamanca en yakın kaynak karesini gösterir (30p: her kare 2 ya da 1 alan, hiçbiri atılmaz; 60p: altı karede bir atılır), 29.97/59.94 için %0.1 hızlanma ve ses eşlenir

**Encode**
- [ ] Encoder sürücüleri: HCEnc, FFmpeg (ayarlı parametre seti), x262 (deneysel)
  - [x] HCEnc ve FFmpeg (DVD bayrakları düzeltilmiş, uyumluluk denetiminden geçiyor); `video.overrides: {encoder: ffmpeg}`, HCEnc yoksa otomatik FFmpeg
  - [ ] x262 (deneysel); HCEnc ↔ FFmpeg kalite karşılaştırması korpusla
- [x] NTSC soft pulldown bayrak enjektörü (kendimiz yazacağız): `video/pulldown.py`, FFmpeg encode'una bağlı; denetim GOP'u alan sayısıyla da ölçüyor
- [x] PAL speedup (ses pitch seçenekli): `audio_pitch: keep | raise` (kullanıcı profilinde)
- [x] Encode sonrası uyumluluk denetimi (VBV, tepe bitrate, GOP)
  - [x] Video akışı: MP@ML, boyut, kare hızı, progressive_sequence, GOP uzunluğu, ardışık B, 1 sn tepe, VBV simülasyonu (`dvd verify`, her build'de)
  - [x] VOB düzeyinde mux bitrate'i (10.08 Mbps, ses dahil): 2048 baytlık paketler, bildirilen mux hızı, 1 sn tepe, decode zamanından geç gelen paketler (`dvd verify x.mpg`, her build'de)

**Profiller**
- [x] Katmanlı profil sistemi: standart → medya → içerik tipi → izleme ortamı → ses düzeni → kullanıcı (`src/dvd/profiles.py`, `dvd profile show`; deband/dither/kernel, tepe bitrate, altyazı boyutu ve güvenli alan, ses düzeni)
- [ ] İçerik tipi ve izleme ortamı profillerinin değerlerini korpus + cihaz matrisiyle kalibre et
- [x] Kullanıcı profili kaydet / dışa aktar (`dvd profile save|list|export|import`)

**Ölçüm ve arayüz**
- [x] VMAF / SSIM / PSNR, en kötü sahneler listesi: SSIMULACRA2 + XPSNR (vszip, süreç içinde), en kötü saniyeler; `dvd measure`
- [ ] **Test encode** (seçili aralık) ve **karşılaştırma ekranı** (kaynak / sonuç / referans DVD)
  - [x] Test encode: `dvd trial --at 42:17 --seconds 20 [--kbps N]`, en kötü karenin A/B PNG'leri
  - [x] Arayüzde karşılaştırma: Kaynak / Diskte / Kaydırmalı, filmde gezinme, "Bu aralığı test encode et (20 sn)" ve sonucun puanları
  - [x] Yakınlaştırma (Sığdır / %100 / %200 / %400, sürükleyerek kaydırma), kare kare ilerleme (‹ › ve ← →); disk karesi 720 piksel genişliğinde, kaynak kendi çözünürlüğüne yakın gösterilir
  - [ ] Referans DVD ile üçlü karşılaştırma (ripler gelince)
- [x] Başlık ekranı: crop düzeltme, ön işleme ayarları, önizleme
  - [x] Önizleme (kaynak ve disk görüntüsü aynı geometride), tespit edilen crop ve ön işleme değerleri
  - [x] Crop'u ve ön işleme ayarlarını arayüzden düzenleme: crop Otomatik / Kırpma yok / Elle (4 kenar, 2 piksel adım); küçültme, deband, dither, encoder için "Profilden" ya da elle değer; her değişiklik kaydedilir, önizleme yenilenir

**Bitti kriteri:** Kör karşılaştırmada sonuç, referans ticari DVD'lerle aynı ligde; metrikler raporlanıyor.

---

## Faz 3 — Ses, altyazı, bölümler

- [x] Çoklu ses izi, AC-3 passthrough, HD ses → 5.1 AC-3, stereo downmix, DRC/gece modu, delay: DVD'ye uyan AC-3 bit bit kopyalanır; stereo downmix Dolby Pro Logic II matrisiyle; gece modu sıkıştırıcı; gecikme iz başına (ms) ve dosyanın kendi ses/görüntü kayması otomatik korunur
- [x] Altyazı render motoru: istenen font, anamorfik düzeltme, akıllı kenar yumuşatma (4 renk), Türkçe kodlama tespiti, stil editörü ve stil şablonları: hazır stiller (Varsayılan, Büyük, Sarı, İnce, Kalın), kendi stillerim (`%APPDATA%\DVD Studyo\styles`), iz başına stil seçimi, canlı önizlemeli düzenleyici
- [x] ASS, PGS, VobSub girişi; forced altyazılar; letterbox bandına altyazı
  - [x] ASS/SSA/WebVTT dosyaları (metin olarak, kendi stilimizle çizilir); Blu-ray PGS: kendi .sup okuyucumuz, resim görüntüyle aynı crop/ölçekle DVD karesine taşınır, 4 renge indirilir; PGS'teki tek tek forced işaretleri diske geçer; PGS'te letterbox bandındaki altyazı bantta kalır
  - [x] VobSub (DVD) altyazıları: MKV/VOB içindeki `dvd_subtitle` izleri ve .idx/.sub dosyaları kendi SPU çözücümüzle; .sup dosyası da eklenebilir. Palet yoksa (VOB) dolgu ve kontur şekilden ayrılır
  - [x] Metin altyazıyı letterbox bandına yerleştirme seçeneği: iz başına "Siyah bantta" (Profesyonel), satırlar görüntünün hemen altına; bant inceyse her zamanki yer
  - [x] Renkli resim altyazıda (PGS, VobSub) rengi koruma: iz başına "Rengi koru"; dolgu rengi sarı / camgöbeği / yeşil / turuncu / pembe / kırmızıdan en yakınına yuvarlanır, gri-beyaz stilin rengi kalır
  - [x] DVB resim altyazıları (`subs/dvbsub.py`, ETSI EN 300 743): TS/MKV kayıtlarındaki `dvb_subtitle` izleri kendi çözücümüzle; sayfa/bölge/CLUT/nesne segmentleri, 2-4-8 bit kod dizileri ve eşleme tabloları, iki alan, görüntü tanımı (yoksa 720x576), sayfa zaman aşımı; PGS/VobSub ile aynı yoldan diske
- [x] Bölüm zaman çizelgesi: elle düzenleme, otomatik öneri, thumbnail karesi seçimi
  - [x] Bölümler sayfası: kaynaktan / aralıkla / elle / yok; elle listede zaman düzenleme, silme, önizlemedeki kareye ekleme; her bölümün karesi; sahne geçişlerine göre öneri (her N dakikada bir nokta, ±15 sn içindeki en belirgin kesmeye kaydırılır)
  - [x] Bölüm menüsü için ayrı thumbnail karesi seçimi: Bölümler sayfasında satır başına "Menü karesi: önizlemedeki kare" / "Otomatik"; otomatikte bölüm başı, +1, +2.5, +5 sn içinden ilk canlı (karanlık ya da düz olmayan) kare
- [x] İlgili arayüz ekranları (Ses, Altyazı, Bölümler)

**Bitti kriteri:** Çok dilli, altyazılı, bölümlü film diski; altyazılar ticari DVD'ler kadar temiz.

---

## Faz 4 — Menü motoru ve editör v1

- [x] Menü modeli: sayfalar, öğeler, butonlar, eylemler, navigasyon: proje dosyasında `menus` (sayfa türleri main / chapters / languages / audio / subtitles / custom; eylemler play / page / audio / subtitle); `menu/layout.py` standart sayfaları projeden doldurur (bölümler 6'şar sayfalanır)
- [x] Render: arka plan + 3 durumlu highlight subpicture'ları (4 renk sınırı)
  - [x] `menu/render.py`: etiketler, başlık ve bölüm kareleri arka plan videosunda; vurgu (amber) ve seçim (beyaz) katmanları en çok 3 renk + saydam; kare piksel çizim, 720'ye anamorfik sıkıştırma; buton alanları çift sayılı ve çakışmasız; arka plan film karesi / resim / düz renk
  - [x] Diske yazma: sayfa başına 1 sn MPEG-2 durağan video + sessiz AC-3, spumux ile buton katmanı, dvdauthor titleset menüleri; root / ptt / audio giriş noktaları, film sonunda menüye dönüş, ses/altyazı seçince imleç aynı butonda kalır
  - [x] Menü sayfası (arayüz): menü açık/kapalı, Bölümler / Dil ayarları sayfaları, arka plan (filmden kare: önizlemedeki kare / resim / düz renk), her sayfanın diske gidecek hâliyle önizlemesi (normal ve ilk buton seçili)
- [x] Otomatik navigasyon grafiği + elle düzenleme
  - [x] Otomatik: her yön için o yöndeki en yakın buton (yan sapma iki kat sayılır), kenarda vurgu yerinde kalır; elle verilen yönler korunur (proje dosyasında up/down/left/right)
  - [x] Editörde elle düzenleme: Düzenle görünümünde seçili butonun dört yönü için açılır liste; "Otomatik (hedef)" kuralın seçtiğini gösterir, başka buton seçilince `edits` alanına yazılır
- [x] Standart menü seti: Ana, Bölümler (sayfalı), Ses, Altyazı, Ayarlar (Dil ayarları sayfası ses ve altyazıyı birlikte sunar; ayrı Ses / Altyazı sayfaları da tanımlanabilir)
- [x] Şablon sistemi + ilk hazır şablonlar (Minimal, Sinematik, 2000'ler DVD'si): `menu/templates.py`, şablon hem yerleşimi (ana menü sütun / alt sıra / ortada sütun, başlık yeri) hem çizimi (karartma, renk tonu, büyük harf, gölge, imleç işareti: çubuk / alt çizgi / ok) belirler; Menü sayfasında seçilir
- [x] First Play zinciri (intro → menü), başlık bitince davranışı: `first_play` giriş videoları ikinci titleset'te sırayla oynar, sonra VMG üzerinden menüye (ya da filme) geçer; `at_end`: menüye dön / dur / baştan oynat; Disk sayfası (ad, ortam, standart, giriş videoları, film sonu)
- [x] **TMDB entegrasyonu**: otomatik eşleştirme, Türkçe başlık/özet, arka plan/afiş/saydam logo seçici, menü şablonlarına bağlama: dosya adından ad/yıl tahmini, Türkçe arama (yıl tutmazsa yılsız), yazısız arka planlar ve Türkçe logolar önce; seçilen arka plan menü arka planı, logo ana sayfada başlığın yerine; disk adı Türkçe ad olabilir. Anahtar kullanıcı ayarlarında, görseller yerel önbellekte
- [x] **Menü editörü v1**: tuval, katmanlar, özellikler paneli, güvenli alan kılavuzları, navigasyon okları görünümü
  - [x] Menü sayfasında "Düzenle": butonları sürükle / boyutlandır / yön tuşlarıyla kaydır, buton yazısını değiştir, varsayılana döndür; TV güvenli alan çizgileri (%90 / %80); kumanda yönleri okla gösterilir; çakışan butonlar kırmızı ve build uyarısı. Değişiklikler sayfanın `edits` alanına buton bazında yazılır
  - [x] Yönlerin editörde elle bağlanması
  - [x] Katmanlar: yazı, resim (PNG/JPEG, saydamlık korunur), kutu (renk + saydamlık); Düzenle görünümünde ekle / taşı / boyutlandır / yazısını ve rengini değiştir / sil; sayfanın `layers` listesinde, durağan görüntüye çizilir
- [ ] **Menü editörü v2**
  - [ ] Önizlemenin üzerinde doğrudan düzenleme: ayrı "Düzenle" görünümüne geçmeden görünen her öğe (başlık, logo, alt başlıklar, butonlar, bölüm kareleri, katmanlar) tıklanıp sürüklenebilsin, büyütülüp küçültülebilsin. Bugün yalnız butonlar ve eklenen katmanlar taşınıyor (kullanıcı isteği, 2026-12-20)
  - [ ] Önizleme hızı: bölüm kareleri artık süreç içinde bir kez çözülüyor (Deadpool, 19 bölüm: ilk çizim 40 → 16,5 sn, sonrakiler 0,2 sn), adaylar gerektikçe, aynı anda tek çizim. Kalan: sayfa kareler hazır olmadan gösterilsin, kareler program kapanınca da saklansın
  - [ ] Sinematik şablonda bölüm sayfasının başlığı karelerin altında kalıyor
- [x] **DVD VM simülatörü v1**: menüleri yakmadan klavyeyle gezme: diske giden buton komutlarını (jump title/menu, audio, subtitle, button) yorumlar; Menü sayfasında "Klavyeyle dene" (yön tuşları, Enter, Esc = Menü tuşu), ses/altyazı durumu ve oynatılacak bölüm gösterilir

**Bitti kriteri:** Editörde tasarlanan statik menüler gerçek oynatıcıda doğru çalışıyor.

---

## Faz 5 — Diziler

- [x] Sezon klasörü içe aktarma, S01E01 ayrıştırma, TMDB'den bölüm isimleri ve görselleri
  - [x] Klasör tarama: S01E02, 1x02, "Sezon 3 Bölüm 7", "Bölüm 4"; sample ve numarasız dosyalar atlanır, aynı numara hata; `dvd series plan|new`, disk başına proje (bölüm başına başlık, ses/altyazı izleri dile göre ilk bölümle hizalı)
  - [x] TMDB'den dizi adı, bölüm adları ("5. Kayıp Şehir"), arka plan ve logo: `dvd series new` anahtar ayarlıysa kendiliğinden alır
  - [x] Arayüzde sezon klasörü içe aktarma: boş ekranda "Sezon klasörü" ya da klasörü sürükleme; disk planı (ortam, kalite hedefi), dizi adı, TMDB; projeler yazılınca 1. disk açılır
- [x] **Disk seti planlayıcı** (bölüm sayısı + medya + kalite hedefi → dağılım): hedefe (standart 4 / iyi 5 / yüksek 6 Mbps) ulaşan en az disk, bölümler sırayla ve disk süreleri dengeli (en uzun diski en kısa yapan bölme)
- [x] Hepsini oynat, bölüm seçim menüsü, set boyunca ortak tasarım ("Disk 2 / 4"): ana menüde "Hepsini oynat" (g1 = 1: bölümler arka arkaya; menüden seçilen tek bölüm bitince menüye dönülür), "Bölümler" sayfası (bölüm başına kare ve ad, 6'şar sayfa), dizi adı ve "Disk n / m"; `dvd series new` setin her diskine aynı menü düzenini yazar
- [x] Dizi kutusu menü şablonu: "dizi" (solda koyu panelde ad/logo, "Disk n / m" ve butonlar; diğer sayfalarda eşit karartma); `dvd series new` bunu seçer

**Bitti kriteri:** Bir sezonu tutarlı menülü disk setine çevirebiliyoruz.

---

## Faz 6 — Gelişmiş menüler ve disk mantığı

- [x] Hareketli menüler (video arka plan, giriş + döngü), hareketli thumbnail'lar, geçiş videoları
  - [x] Video arka plan: Menü sayfasında arka plan "Filmden video (hareketli)"; açılış sayfasının arkasında filmin seçilen kareden başlayan 5–60 sn'lik kısmı sesiyle döner (sayfa yazıları her kareye çizilir, butonlar spumux katmanında); diğer sayfalarda aynı kare durağan. Zaman aşımı döngü sayısıyla (g5) çalışır
  - [x] Giriş + döngü: hareketli arka planda isteğe bağlı 1–10 sn giriş; sayfa filmin üstünde yavaşça belirir (bir kez, hücre 1), döngü filmin kaldığı yerden sürer (hücre 2, `jump cell 2`); butonlar döngüyle gelir
  - [x] Hareketli thumbnail'lar: "Bölüm kareleri hareketli" (Menü sayfası); bölüm ve bölüm seçim sayfalarında her kare kendi bölümünden 8 sn döngü (elle seçilen kareden ya da bölüm başı +1 sn), sayfa sessiz döner
  - [x] Geçiş videoları: "Sayfa geçişleri yumuşak"; bir buton başka sayfayı açınca iki sayfa 1 sn'de birbirine karışır (sayfa çifti başına ayrı geçiş menüsü, butonsuz, sonunda hedef sayfaya atlar)
- [x] Kaldığın yerden devam, rastgele bölüm, zaman aşımıyla otomatik oynat: ana menüde isteğe bağlı "Kaldığın yerden" (`resume`) ve çok başlıklı diskte "Rastgele bölüm" (`g3 = random(N)`); açılış sayfası 5–250 sn bekleyip filmi (dizide hepsini) oynatır (`pause` + `post`); Menü sayfasında ayarlanır, simülatörde W ile bekleme biter
- [x] Ses/altyazı menüsünde seçili olanı gösterme: sayfa açılırken imleç o an çalan sesin (ses sütunu yoksa gösterilen altyazının) butonuna gelir (`pre` komutu, `audio`/`subtitle` kayıtlarına göre); sayfadaki seçimden sonra imleç yerinde kalır (g2); simülatör aynı komutları çalıştırır
- [x] Gizli içerik butonları, kumanda kısıtlamaları
  - [x] Kumanda kısıtlamaları: giriş videosu "Atlanamaz" (Disk sayfası); oynarken ileri sarma, bölüm atlama, doğrudan başlık/bölüm seçme ve menü tuşları kapalı. dvdauthor UOP yazamadığı için PGC maskesi authoring'den sonra IFO ve BUP'a yamanır (`author/uops.py`)
  - [x] Gizli içerik butonları: menü editöründe "+ Gizli video bu butonun yanına"; o butonda bir yöne basınca etiketsiz bir nokta seçilir (yanınca küçük işaret), Enter videoyu oynatır, bitince ana menü. Otomatik yönler bu noktaya hiç gitmez. Videolar ikinci titleset'te, VMG menüsü g4'e göre atlar; diskte en çok 8
- [x] **Disk haritası düzenleyicisi** (düğüm grafiği)
  - [x] Disk haritası görünümü (Profesyonel modda "Disk haritası"): disk takılınca → girişler → menü sayfaları → başlıklar ve gizli videolar; butonlar, bitince/beklenince/rastgele geçişler okla ve etiketle, diske giden komutlardan çıkarılır; menü sayfasına tıklayınca menü düzenleyicide açılır
  - [x] Haritada doğrudan düzenleme (`menu/mapedit.py`): menü sayfasına sağ tıklayınca bağlantı ekle (başlığa ya da başka sayfaya buton) / kaldır, yeni sayfa ekle ve bağla, elle eklenen sayfayı sil; ana sayfanın hazır butonları ilk değişiklikte yerleriyle yazılır; bölüm/dil sayfaları projeden geldiği için değişmez
- [x] Menü müziği (`menus.music`, Menüler sayfasında "Menü müziği…"): açılış sayfası beklerken bir ses dosyasının ilk dakikasına kadarı döngüyle çalar (baş ve son yumuşak); "Kimse dokunmazsa oynat" döngü sayısına çevrilir. Hareketli arka planda filmin sesi kalır; arşive girer
- [x] Şablon editörü, şablon dışa/içe aktarma: Menü sayfasında "Şablonu düzenle…" (hazır ya da kendi şablonundan başla, yerleşim/renk/font/imleç, canlı önizleme, kaydet ve kullan, dosyaya aktar, dosyadan al); kullanıcı şablonları `%APPDATA%\DVD Studyo\templates`, temel şablondan farkları yazılır; `dvd template list|export|import`

---

## Faz 7 — Kendi authoring motorumuz (dibine kadar)

- [ ] IFO/BUP okuyucu → referans analizörü uygulamaya entegre (menü ağacı, VM komutları okunur halde)
  - [x] Okuyucu ve komut çözücü: `dvd/ifo` VIDEO_TS.IFO ve VTS IFO'larını okur (başlıklar, bölümler, titleset görüntü/ses/altyazı, menü PGC'leri ve giriş türleri, hücreler ve süreleri, kumanda kısıtlamaları, palet, pre/post/hücre komutları); `ifo/vm.py` 8 baytlık VM komutlarını metne çevirir; `dvd ifo <klasör> [-c]`. İlk bulgusu: dvdauthor'da yalın `call menu` bölüm menüsünü çağırıyormuş, düzeltildi
  - [x] Uygulamada disk inceleme (`gui/disc_inspector.py`, Çıktı sayfasında "Diski incele" ve "Başka bir diski incele…"): disk açılışı, disk menüleri, başlıklar, titleset'ler ve menüleri/PGC'leri ağaç olarak; seçilen parçanın komutları, butonları (NAV paketinden: yer, ok tuşları, komut — `ifo/buttons.py`), hücreleri ve kapalı tuşları; denetim bulguları
  - [ ] Ripler gelince referans DVD'lerle doğrulama
- [x] IFO yazıcı: VMG, VTS, PGC, program/cell tabloları, VM komutları
  - [x] Menüsüz titleset IFO'su (`author/ifo_write.py`): VTSI_MAT ve akış özellikleri, PTT, başlık PGC'leri (komutlar, program haritası, hücre oynatma/konum), zaman haritası, hücre adres tablosu, VOBU adres haritası; NTSC+altyazılı test diskinde dvdauthor'ınkiyle bayt bayt aynı
  - [x] Menüsüz disk baştan sona (`author/own.py`): VMG IFO'su, VOB dosyaları (dolgu paketleri çıkarılır, 524272 sektörde bölünür, NAV paketleri bizden), spumux'un altyazı renklerinin PGC paletine numaralanması (`spu_colors.py`); NTSC+altyazılı test diskinde tüm dosyalar dvdauthor'ınkiyle aynı, FFmpeg'in DVD okuyucusu (libdvdnav) diski açıyor. Build hâlâ dvdauthor kullanıyor
  - [x] Menülü titleset (`menu_write.py`): menü PGC'leri ve giriş türleri, buton bilgisi (spumux'un yerleşimi ve vurgu renkleri, PGC paletine numaralanmış), tek komuta sığmayan butonlar için g15/g14 geçiş tablosu, menü VOB'u ve adres tabloları; son VOBU sesin bittiği yere kadar sürer. Menülü test diski (3 sayfa) tüm dosyalarıyla dvdauthor'ınkiyle aynı
  - [x] VMG menüsü (VIDEO_TS.VOB, VMGM tabloları), ikinci titleset, çok başlıklı titleset, başlık PGC'sinde kumanda kısıtlaması (UOP yama gerekmeden): giriş videolu, gizli videolu ve iki bölümlü dizi test diskleri tüm dosyalarıyla dvdauthor'ınkiyle aynı
  - [x] Build'de kendi authoring'i seçme: `disc.authoring: own` (Disk sayfasında "Diski yazan", `dvd build --authoring own`); build'in dvdauthor'a verdiği XML'den ses biçimi, kanal sayısı ve bölüm hücrelerini dvdauthor gibi bularak yazar (`own.author_xml`), atlanamaz girişin kısıtlaması doğrudan IFO'ya. Varsayılan dvdauthor
- [x] VOB multiplexer: NAV pack (PCI/DSI), VOBU sınırları, zaman damgaları
  - [x] VOBU tarayıcı (`author/vobu.py`): program akışından VOBU başlangıç/bitiş sektörleri, ilk üç referans resmin bittiği sektörler, sunum zamanları; yalnız dolgu paketleri sayılmaz. dvdauthor'ın NAV paketlerine yazdığıyla (PAL, NTSC pulldown, altyazılı) birebir test ediliyor
  - [x] Başlık VOB'larının NAV paketleri (`author/nav.py`): PCI genel bilgisi, DSI (sektörler, referans resimler, hücre, 0,5–120 sn arama tablosu, ses ve altyazı senkron adresleri); alan sayımıyla (pulldown dahil) VOBU bitiş zamanları. PAL ve NTSC+altyazılı test disklerinde dvdauthor'ınkiyle bayt bayt aynı (dvdauthor'ın ilk altyazıdan önceki kararsız değeri hariç)
  - [x] Menü NAV paketleri (buton/vurgu bilgisi), ses bitişinin son VOBU'ya etkisi (`menu_write.py`, menülü disklerde dvdauthor'la aynı)
  - [x] Kendi multiplexer'ımız (`author/psmux.py`): MPEG-2 + AC-3 → 2048 baytlık paketler, her GOP'un önünde NAV paketi (her GOP bir VOBU, bölüm tam kendi karesinde başlar), alan sayımıyla PTS/DTS (pulldown dahil), 230 KB / 4 KB tampon modeline göre DVD hızında zamanlama; ses ilk görüntüyle aynı anda başlar. Kendi authoring seçilince build bunu kullanır. dvdauthor akışımızı uyarısız alıyor ve kendi authoring'imiz aynı diski yazıyor; 2 dk'lık akış 0,9 sn
- [ ] Seamless branching, çoklu açı
- [x] DVD-9 katman geçişi yerleşimi
  - [x] Seçim (`output/layerbreak.py`): başlık hücresi başı, 16 sektörlük ECC bloğu sınırı, katman 0 ≥ katman 1 ve ≤ 2.084.960 sektör (DVD+R DL ve DVD-R DL'ye sığar), ortaya en yakını; DVD-9 build'inde ISO'nun yanına ImgBurn'ün `.dvd` dosyası, uygun yer yoksa uyarı
  - [x] Uygun hücre yoksa hücre bölme: pencerede ortaya en yakın, 16'ya bölünen film VOBU'sunda bölüm olmayan yeni hücre (`layerbreak.split_point`), disk yeniden yazılır (VOB sektörleri değişmez, yalnız IFO; IFO büyürse 3 denemeye kadar). dvdauthor'a `<cell chapter="0">`, kendi authoring'de `TitleSpec.programs`; ikisi aynı diski yazıyor
- [x] VM komut derleyicisi (okunabilir mini dil → DVD VM): `ifo/vmc.py`, menü kodunun yazdığı dil (atama, rastgele, ses/altyazı/buton, jump title/chapter/menu/cell, call menu entry, titleset/VMG atlamaları, resume, exit, if ve if-blokları); dvdauthor'ın ürettiği baytlarla birebir test ediliyor
- [ ] Tam uyumluluk doğrulayıcı
  - [x] İlk sürüm (`qa/validate.py`, `dvd validate`, her build'in sonunda): IFO/BUP varlığı ve eşliği, VOB boyutları, başlık–titleset–bölüm–program–hücre bağlantıları, PGC başına 128 komut sınırı, komutların hedefleri (başlık, bölüm, PGC, satır, menü girişi), hücre sektörleri, VOBU adres haritası ile NAV paketleri (yer, bitiş, süre ≤ 1 sn, hücre, zaman sürekliliği), menüde 36 buton sınırı. Bozuk disklerle test ediliyor
  - [x] Akış düzeyi ilk kurallar: her VOBU'nun görüntüsü sequence header ve I resimle başlar (atlamadan sonra çözmenin başladığı yer), ses/altyazı paketleri IFO'da tanımlı akışlara ait; her VOBU'nun ilk 8 paketinden. Tampon modeli ve hız build'de mux sonrası (`author/pscheck.py`)
  - [x] Tampon modeli: video çözücü tamponu (232 KB) taşması `author/pscheck.py`'de (mux sonrası her build'de); bitmiş diskte `dvd validate --full` her başlık VOB'unu baştan sona okur (hız, geç paket, tampon); saat yeniden başlayınca (art arda mux edilmiş başlıklar) ölçüm de yeniden başlar
  - [ ] Ripler gelince ticari disklerle sınama

**Bitti kriteri:** dvdauthor olmadan üretilen diskler tüm cihaz matrisinde çalışıyor.

---

## Faz 8 — Çıktı ve cila

- [ ] Doğrudan yakma (IMAPI2 / ImgBurn), yakma sonrası doğrulama
  - [x] `output/burn.py`, Çıktı sayfasında "Diske yaz…", `dvd drives|burn|verify-disc`: yazıcılar IMAPI2'den (salt okuma), yazma ImgBurn ile (DVD-9'da `.dvd` katman geçişi, hız, okuyarak doğrulama); ImgBurn yoksa Windows'un disk imajı yakıcısı açılır. Yakılan diskteki VIDEO_TS build edilenle bayt bayt karşılaştırılır
  - [ ] Gerçek yazıcı ve diskle deneme (bu bilgisayarda yazıcı yok)
- [x] Kapak ve disk etiketi tasarımı, yazdırılabilir PDF: `output/cover.py`, Çıktı sayfasında "Kapak ve disk etiketi (PDF)", `dvd cover [--slim]`. Kutu kapağı 273 x 183 mm (ince kutu 267, 7 mm sırt), arka | sırt | ön, 3 mm taşma ve kesim işaretleri; disk etiketi 118 mm / 41 mm göbek, kesim çizgileri; A4. Resim menünün resmi ya da film karesi, başlık disk adı ya da menü logosu, arkada süre/görüntü/ses/altyazı/ortam
- [x] Build öncesi disk alanı denetimi (`budget/space.py`): iş klasörü 3 x disk boyutu (encode + mux zinciri), çıktı klasörü VIDEO_TS + ISO, %10 pay; build'in değiştireceği eski dosyalar boş sayılır. Yetmezse build encode başlamadan durur; Çıktı sayfası sürücü başına gereken ve boş alanı gösterir. Altyazı eklenirken ara akışlar hemen silinir
- [x] Ayarlar: iş klasörü (build'in ara dosyaları başka sürücüde), işlemci iş parçacığı sayısı (VapourSynth ve FFmpeg encoder'ı; 0 = hepsi), araç klasörü (FFmpeg, HCEnc, dvdauthor, spumux başka yerden); Ayarlar penceresinde. Testler her seferinde kendi ayar ve kuyruk dosyasını kullanır (`tests/conftest.py`)
- [x] Build önbelleği: encode edilen görüntü ve ses, girdilerinin özetiyle (kaynak dosyanın yolu/boyutu/tarihi, görüntü ve profil ayarları, hedef, bitrate, bölümler, encoder, uygulama sürümü) saklanır; aynıysa yeniden kullanılır (menü değişikliği filmi yeniden encode ettirmez), sonuçta kaç parça alındığı yazar; `dvd build --fresh` hepsini yeniden yapar
- [x] İş kuyruğu, bitince bildirim/kapatma, duraklat-devam
  - [x] Motor ve komut satırı (`jobs.py`, `pause.py`): kuyruk dosyası (`%APPDATA%\DVD Studyo\queue.yaml`), projeler sırayla, hata kuyruğu durdurmaz, yarıda kalan iş sonra yeniden; bitince uyku ya da 2 dk sonra kapatma (`shutdown /a` iptal); duraklatma build'in başlattığı süreçleri askıya alır; `dvd queue add|list|remove|clear|run --then`
  - [x] Arayüz (`gui/queue_panel.py`): Çıktı sayfasında kuyruk listesi (bekliyor / build ediliyor / bitti / hata), bu projeyi kuyruğa ekle, başlat, duraklat/devam (tek disk build'inde de), bitenleri temizle, kuyruk bitince hiçbir şey / uyut / kapat (her seferinde seçilir, hatırlanmaz); bitince görev çubuğu düğmesi yanıp söner
- [ ] Proje arşivi, Türkçe/İngilizce arayüz, tema, otomatik güncelleme
  - [x] Türkçe/İngilizce arayüz: tüm metinlerin İngilizcesi (`gui/texts_en.py`, anahtar ve yer tutucuları Türkçeyle aynı, testle denetleniyor); üst çubukta Ayarlar → arayüz dili (`settings.yaml` / DVD_LANG), program yeniden açılınca geçerli. Disk haritasındaki düğüm adları ve diske yazılan menü yazıları şimdilik Türkçe
  - [x] Proje arşivi (`project/archive.py`, `dvd archive` / `dvd restore`): tek .zip içinde proje (yollar arşivin içini gösterir), kullandığı küçük dosyalar (altyazı, giriş/gizli videolar, menü resimleri, logo), kullanıcının şablonu/stilleri/profili, kaynakların boyut ve parmak izi; kaynaklar istenirse (`--with-sources`). Açarken eksik kaynak verilen klasörlerde parmak iziyle bulunur, kullanıcı dosyaları yalnız yoksa kurulur. Pencerede: Çıktı sayfasında "Projeyi arşivle…" (kaynak videolar isteğe bağlı); .zip "Proje aç" ya da sürükle-bırak ile açılır, arşivin yanına açılır ve kaynaklar arşivin klasöründe aranır
  - [x] Açık tema: aynı token adlarıyla açık palet (`gui/theme.py`, tasarım sisteminde "Açık tema" bölümü; kontrast oranları ölçülerek seçildi), Ayarlar'dan seçilir ve hemen uygulanır (`settings.yaml` / DVD_THEME)
  - [ ] Otomatik güncelleme

---

## Fikir havuzu

- Referans DVD'den otomatik profil çıkarma ("bu diskin ayarlarını kopyala")
- Otomatik sorunlu sahne tespiti → segment yeniden encode
- Çevrimiçi meta veri (dizi bölüm isimleri, afişler)
- Harici dublaj sesini otomatik senkronlama

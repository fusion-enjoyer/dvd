"""Interface text (K11): Turkish first; every visible string goes through `t()`.

English lives in `texts_en.py`; a key missing there falls back to Turkish. The language is
chosen in the settings (`language`, or DVD_LANG) and applies when the program starts.
"""

from __future__ import annotations

import os

from dvd.gui.texts_en import EN

LANGUAGES = ("tr", "en")

TEXTS: dict[str, dict[str, str]] = {
    "tr": {
        "app.title": "DVD Stüdyo",
        "mode.simple": "Basit",
        "mode.pro": "Profesyonel",
        "build.simple": "Diski oluştur",
        "build.pro": "Build",
        "nav.video": "Video",
        "nav.picture.simple": "Görüntü ve kalite",
        "nav.audio_subs": "Ses ve altyazı",
        "nav.menu": "Menü",
        "nav.build": "Diski oluştur",
        "nav.sources": "Kaynaklar",
        "nav.titles": "Başlıklar",
        "nav.audio": "Ses",
        "nav.subs": "Altyazı",
        "nav.chapters": "Bölümler",
        "nav.menus": "Menüler",
        "nav.disc": "Disk",
        "nav.output": "Çıktı",
        "nav.map": "Disk haritası",
        "map.title": "Disk haritası",
        "map.hint": (
            "Disk takılınca neyin oynadığı, menü sayfalarının nereye götürdüğü ve her başlıktan "
            "sonra ne olduğu. Düz çizgi: buton ya da sıradaki adım; kesikli: kendiliğinden "
            "(bitince, beklenince); noktalı: rastgele. Menü sayfasına tıklayınca menü "
            "düzenleyicide açılır; sağ tıklayınca bağlantı ve sayfa eklenir, kaldırılır."
        ),
        "map.open": "Menü düzenleyicide aç",
        "map.fixed": "Bu sayfanın butonları projeden gelir",
        "map.add_link": "Bağlantı ekle",
        "map.remove_link": "Bağlantıyı kaldır",
        "map.add_page": "Yeni sayfa ekle ve bağla",
        "map.remove_page": "Sayfayı sil",
        "empty.title": "Videoyu buraya sürükleyin",
        "empty.body": (
            "MKV, M2TS, MP4, TS veya MOV. Blu-ray kopyası da olur, telefonla çekilmiş video da. "
            "Dizi için sezon klasörünü sürükleyin."
        ),
        "empty.open": "Dosya seç",
        "empty.open_project": "Proje aç",
        "empty.reading": "Video okunuyor…",
        "empty.open_season": "Sezon klasörü",
        "empty.reading_season": "Bölümler okunuyor… ({n} / {count})",
        "series.title": "Sezon klasöründen disk seti",
        "series.found": "{count} bölüm: {first} – {last}",
        "series.name": "Dizi adı",
        "series.quality": "Kalite hedefi",
        "series.quality.standart": "Standart (görüntü 4 Mbps)",
        "series.quality.iyi": "İyi (görüntü 5 Mbps)",
        "series.quality.yuksek": "Yüksek (görüntü 6 Mbps)",
        "series.tmdb": "Dizi adını, bölüm adlarını ve görselleri TMDB'den al",
        "series.disc": "Disk {n} / {count}: {codes} · {episodes} bölüm · {minutes} dk · "
        "görüntü {mbps} Mbps",
        "series.below": "hedefin altında",
        "series.exists": "{count} proje dosyası zaten var; üzerine yazılır.",
        "series.create": "Projeleri oluştur",
        "series.creating": "Projeler yazılıyor…",
        "series.close": "Kapat",
        "series.tmdb_failed": "TMDB'ye ulaşılamadı ({error}); bölüm numaraları kullanıldı.",
        "series.tmdb_unknown": "TMDB bu diziyi bulamadı; bölüm numaraları kullanıldı.",
        "page.later": "Bu bölüm henüz hazır değil.",
        "video.title": "Kaynak video",
        "video.duration": "Süre",
        "video.file": "Dosya",
        "video.picture": "Görüntü",
        "video.audio": "Ses izleri",
        "video.subs": "Altyazılar",
        "video.chapters": "Bölümler",
        "video.none": "yok",
        "picture.title.simple": "Bu film için seçtiklerimiz",
        "picture.preview_loading": "Önizleme hazırlanıyor…",
        "compare.source": "Kaynak",
        "compare.disc": "Diskte",
        "compare.split": "Kaydırmalı",
        "compare.before": "Encode öncesi",
        "compare.after": "Encode sonrası",
        "trial.button": "Bu aralığı test encode et (20 sn)",
        "trial.running": "Test encode: {stage} %{pct}",
        "trial.encode": "kodlanıyor",
        "trial.measure": "ölçülüyor",
        "trial.result": (
            "{kbps:.1f} Mbps · SSIMULACRA2 {ss:.1f} · XPSNR {xp:.1f} dB · en kötü kare {tc}"
        ),
        "trial.failed": "Test encode yapılamadı.",
        "picture.content": "Film türü",
        "picture.viewing": "İzleneceği yer",
        "picture.audio": "Ses",
        "picture.all_settings": "Tüm ayarlar için Profesyonel mod",
        "pro.video": "VİDEO",
        "pro.source": "Kaynak",
        "pro.target": "Hedef",
        "pro.active": "Aktif",
        "pro.crop": "Crop",
        "pro.crop_auto": "otomatik",
        "pro.crop_none": "otomatik: bant yok",
        "pro.crop_found": "otomatik: üst {top}, alt {bottom}, sol {left}, sağ {right}",
        "pro.preprocess_section": "ÖN İŞLEME",
        "pro.preprocess": "Ön işleme",
        "pro.kernel": "Küçültme",
        "pro.deband": "Deband",
        "pro.dither": "Dither",
        "pro.dither.error_diffusion": "error diffusion",
        "pro.dither.ordered": "ordered",
        "pro.dither.none": "yok",
        "pro.from_override": "elle ayarlandı",
        "picture.prev_frame": "Önceki kare (←)",
        "picture.next_frame": "Sonraki kare (→)",
        "picture.frame": "{tc} · kare {n}",
        "zoom.fit": "Sığdır",
        "pro.from_profile_value": "Profilden ({value})",
        "pro.crop_mode.auto": "Otomatik",
        "pro.crop_mode.none": "Kırpma yok",
        "pro.crop_mode.manual": "Elle",
        "pro.side.top": "Üst",
        "pro.side.bottom": "Alt",
        "pro.side.left": "Sol",
        "pro.side.right": "Sağ",
        "pro.encoder_used": "Kodlama",
        "pro.side_fill": "Yan bantlar",
        "style.open": "Altyazı stilleri…",
        "style.title": "Altyazı stili",
        "style.base": "Başlangıç",
        "style.font": "Yazı tipi",
        "style.weight": "Kalınlık",
        "style.size": "Yükseklik (kare)",
        "style.outline_width": "Kenar kalınlığı",
        "style.bottom": "Alttan uzaklık",
        "style.colours": "Renkler",
        "style.fill": "Yazı",
        "style.outline": "Kenar",
        "style.name_hint": "Stil adı (ör. Salon)",
        "style.save": "Kaydet",
        "style.builtin_name": "Bu ad hazır bir stile ait; başka bir ad seçin.",
        "style.bad_name": "Ad 1-40 karakter olmalı: harf, rakam, boşluk, - ve _.",
        "style.name.varsayilan": "Varsayılan",
        "style.name.buyuk": "Büyük",
        "style.name.sari": "Sarı",
        "style.name.ince": "İnce",
        "style.name.kalin": "Kalın",
        "disc.title": "Disk",
        "disc.name": "Disk adı",
        "disc.media": "Ortam",
        "disc.media.dvd5": "DVD-5 (4.7 GB, tek katman)",
        "disc.media.dvd9": "DVD-9 (8.5 GB, çift katman)",
        "disc.standard": "TV standardı",
        "disc.at_end": "Film bitince",
        "disc.at_end.menu": "Menüye dön",
        "disc.at_end.stop": "Dur",
        "disc.at_end.repeat": "Baştan oynat",
        "inspect.window": "Disk inceleme: {folder}",
        "inspect.open": "Diski incele",
        "inspect.open_other": "Başka bir diski incele…",
        "inspect.choose": "VIDEO_TS klasörünü seç",
        "inspect.unreadable": "Disk okunamadı: {error}",
        "inspect.clean": "Disk kurallarına uyuyor; bulgu yok.",
        "inspect.findings": "Denetim {n} bulgu verdi (listenin sonunda).",
        "inspect.check": "Denetim ({n} bulgu)",
        "inspect.disc": "Disk",
        "inspect.summary": "{titles} başlık, {titlesets} titleset",
        "inspect.provider": "Yazan program: {name}",
        "inspect.first_play": "Disk açılışı",
        "inspect.disc_menus": "Disk menüleri ({n})",
        "inspect.menus": "Menüler ({n})",
        "inspect.menu": "Menü {n}",
        "inspect.entry.root": "ana menü",
        "inspect.entry.ptt": "bölüm menüsü",
        "inspect.entry.audio": "ses menüsü",
        "inspect.entry.subtitle": "altyazı menüsü",
        "inspect.entry.title": "başlık menüsü",
        "inspect.entry.angle": "açı menüsü",
        "inspect.titles": "Başlıklar ({n})",
        "inspect.title": "Başlık {n}",
        "inspect.title_line": "Titleset {titleset}, içindeki {n}. başlık; {chapters} bölüm, "
        "{angles} açı",
        "inspect.titleset": "Titleset {n} ({standard} {aspect})",
        "inspect.titleset_detail": "Görüntü: {standard} {aspect}, {width} piksel genişlik\n"
        "Ses: {audio}\nAltyazı: {subs}",
        "inspect.title_pgcs": "Başlık PGC'leri ({n})",
        "inspect.title_pgc": "PGC {n}",
        "inspect.pgc": "{programs} program, {cells} hücre, {time}",
        "inspect.still": "Son karede {seconds} sn bekler",
        "inspect.still_forever": "Son karede tuşa basılana kadar bekler",
        "inspect.blocked": "Kapalı tuşlar:",
        "inspect.pre": "Önce çalışan komutlar (pre):",
        "inspect.post": "Sonra çalışan komutlar (post):",
        "inspect.cell": "Hücre komutları:",
        "inspect.buttons": "Butonlar ({n}): yer, ok tuşlarıyla gidilen buton, komut",
        "inspect.cells": "Hücreler:",
        "inspect.sectors": "sektör {first}–{last}",
        "inspect.cell_command": "hücre komutu {n}",
        "build.layer_break": "Katman geçişi: sektör {sector} (başlık {title}, hücre {cell}); "
        "yakma programı için .dvd dosyasına yazıldı",
        "warning.layer_break": "Katman geçişi için uygun yer bulunamadı ({value}); yakma "
        "programında elle seçin.",
        "queue.title": "KUYRUK",
        "queue.add": "Bu projeyi kuyruğa ekle",
        "queue.start": "Kuyruğu başlat",
        "queue.pause": "Duraklat",
        "queue.resume": "Devam et",
        "queue.paused": "Duraklatıldı",
        "queue.clear": "Bitenleri temizle",
        "queue.empty": "Kuyruk boş. Projeler kuyruğa eklenince sırayla build edilir.",
        "queue.after": "Kuyruk bitince",
        "queue.after.nothing": "Hiçbir şey yapma",
        "queue.after.sleep": "Bilgisayarı uyut",
        "queue.after.shutdown": "Bilgisayarı kapat (2 dk sonra, iptal edilebilir)",
        "queue.state.waiting": "Bekliyor",
        "queue.state.running": "Build ediliyor",
        "queue.state.done": "Bitti",
        "queue.state.failed": "Hata",
        "queue.summary": "Kuyruk bitti: {done} disk hazır, {failed} hata",
        "burn.open": "Diske yaz…",
        "burn.title": "Diske yaz",
        "burn.image": "Disk imajı",
        "burn.drive": "Yazıcı",
        "burn.no_drive": "Bu bilgisayarda DVD yazıcı bulunamadı",
        "burn.no_dl": " (çift katman yazamaz)",
        "burn.speed": "Hız",
        "burn.speed_auto": "En yüksek",
        "burn.verify": "Yazdıktan sonra diski okuyup imajla karşılaştır",
        "burn.with_imgburn": (
            "ImgBurn ile yazılır; DVD-9'da katman geçişi build'in seçtiği yerde olur."
        ),
        "burn.with_windows": (
            "ImgBurn kurulu değil: Windows'un disk imajı yakıcısı açılır (katman geçişi ve "
            'okuma denetimi onda yok). Yazınca "Diski doğrula" ile denetleyin.'
        ),
        "burn.write": "Yaz",
        "burn.check": "Diski doğrula",
        "burn.writing": "Yazılıyor… ImgBurn kendi penceresinde ilerlemeyi gösterir.",
        "burn.checking": "Disk okunuyor ve karşılaştırılıyor…",
        "burn.done_imgburn": "Disk yazıldı ve doğrulandı.",
        "burn.done_windows": "Windows'un yakıcısı açıldı; orada bitirin, sonra diski doğrulayın.",
        "burn.failed": "Olmadı: {error}",
        "burn.matches": "Disk, build edilen dosyalarla bayt bayt aynı.",
        "burn.differs": "{n} sorun bulundu; ilki: {first}",
        "cover.open": "Kapak ve disk etiketi (PDF)",
        "cover.hint": (
            "DVD kutusu kapağı (273 x 183 mm, kesim işaretli) ve disk etiketi, "
            "A4'e yazdırmak için; menünün resmi ve diskteki ses/altyazı bilgisiyle"
        ),
        "cover.making": "Kapak ve etiket hazırlanıyor…",
        "cover.done": "Kapak ve etiket yazıldı: {folder}",
        "archive.open": "Projeyi arşivle…",
        "archive.hint": (
            "Proje ve kullandığı dosyalar (altyazılar, giriş videoları, menü resimleri, "
            "kendi şablon ve stilleriniz) tek bir .zip'e; başka bilgisayarda Proje aç ile "
            "açılır"
        ),
        "archive.with_sources": "Kaynak videoları da koy (büyük olur)",
        "archive.making": "Arşiv yazılıyor…",
        "archive.done": "Arşiv yazıldı: {path} ({mb} MB)",
        "archive.filter": "Proje arşivi (*.zip)",
        "archive.project": "Proje",
        "archive.missing": (
            "Arşiv {folder} klasörüne açıldı ama kaynak video bulunamadı: {names}. Videoyu "
            "arşivin yanına koyup arşivi yeniden açın."
        ),
        "build.reused": "Değişmeyen {n} parça (görüntü, ses) önceki build'den alındı.",
        "build.space": "{drive} sürücüsünde gereken boş alan yaklaşık {need} (boş: {free}).",
        "build.space_short": (
            "{drive} sürücüsünde yer yetmiyor: yaklaşık {need} gerekiyor, {free} boş."
        ),
        "menu.music": "Menü müziği…",
        "menu.music_file": "Müzik: {name}",
        "menu.music_hint": (
            "Açılış sayfası beklerken arkada döner (dosyanın ilk dakikasına kadar, başı ve "
            "sonu yumuşak). Hareketli arka planda filmin sesi kalır."
        ),
        "menu.music_filter": "Ses (*.mp3 *.flac *.wav *.m4a *.aac *.ogg *.opus *.ac3 *.mka)",
        "settings.work": "İş klasörü",
        "settings.work_hint": (
            "Build'in ara dosyaları (encode, mux) burada tutulur; boş bırakılırsa projenin "
            "yanında. Bir film için diskin üç katı kadar yer gerekir."
        ),
        "settings.threads": "İşlemci iş parçacığı",
        "settings.threads_all": "Hepsi",
        "settings.threads_hint": (
            "Build'in kullanacağı iş parçacığı sayısı; az seçilirse bilgisayar build "
            "sırasında daha rahat kullanılır, build uzar."
        ),
        "settings.tools": "Araç klasörü",
        "settings.tools_hint": (
            "FFmpeg, HCEnc, dvdauthor ve spumux'u uygulamayla gelenler yerine bu klasörden "
            "kullan; boş bırakılırsa uygulamanınkiler."
        ),
        "settings.default": "Varsayılan",
        "settings.choose": "Seç…",
        "settings.open": "Ayarlar",
        "settings.title": "Ayarlar",
        "settings.language": "Arayüz dili",
        "settings.language.tr": "Türkçe",
        "settings.language.en": "English",
        "settings.restart": "Dil değişikliği program yeniden açılınca geçerli olur.",
        "settings.theme": "Tema",
        "settings.theme.dark": "Koyu",
        "settings.theme.light": "Açık",
        "disc.authoring": "Diski yazan",
        "disc.authoring.dvdauthor": "dvdauthor",
        "disc.authoring.own": "Kendi motorumuz (deneme)",
        "disc.authoring_hint": (
            "Kendi motorumuz testlerde dvdauthor'la aynı diski yazıyor; gerçek oynatıcılarda "
            "denenene kadar varsayılan dvdauthor."
        ),
        "disc.intros": "GİRİŞ VİDEOLARI",
        "disc.intro_locked": "Atlanamaz",
        "disc.intro_locked_hint": (
            "Oynarken ileri sarma, bölüm atlama ve menü tuşları çalışmaz (uyarı ekranları "
            "gibi). Duraklatma ve durdurma çalışır."
        ),
        "disc.intros_hint": "Disk takılınca menüden önce sırayla oynar (logo, uyarı ekranı). "
        "Kumandanın Title (Top Menu) tuşu atlatır.",
        "disc.no_intros": "Giriş videosu yok; disk doğrudan menüyle açılır.",
        "disc.add_intro": "Giriş videosu ekle",
        "tmdb.open": "TMDB'den görsel bul",
        "tmdb.open_hint": "Filmin Türkçe adını, arka plan ve logo görsellerini "
        "themoviedb.org'dan alır",
        "tmdb.title": "TMDB'de film bul",
        "tmdb.key": "TMDB API anahtarı",
        "tmdb.key_hint": "themoviedb.org hesabınızın ayarlarından (ücretsiz)",
        "tmdb.year": "Yıl",
        "tmdb.search": "Ara",
        "tmdb.searching": "Aranıyor…",
        "tmdb.found": "{n} sonuç",
        "tmdb.none": "Sonuç yok; adı ya da yılı değiştirip tekrar deneyin.",
        "tmdb.loading": "Görseller yükleniyor…",
        "tmdb.backdrops": "Arka plan",
        "tmdb.logos": "Logo (ana menüde başlığın yerine)",
        "tmdb.rename": "Disk adını filmin Türkçe adı yap",
        "tmdb.apply": "Menüye uygula",
        "tmdb.downloading": "Seçilen görseller indiriliyor…",
        "tmdb.credit": "Bu uygulama TMDB API'sini kullanır; TMDB tarafından onaylanmış ya da "
        "desteklenmiş değildir.",
        "menu.title": "Menü",
        "menu.enabled": "Diskte menü olsun",
        "menu.off": "Menü kapalı: disk takılınca film doğrudan başlar.",
        "menu.page.chapters": "Bölümler sayfası",
        "menu.page.languages": "Dil ayarları sayfası",
        "menu.background": "Arka plan",
        "menu.template": "Şablon",
        "menu.template.minimal": "Minimal",
        "menu.template.sinematik": "Sinematik",
        "menu.template.2000ler": "2000'ler DVD'si",
        "menu.template.dizi": "Dizi kutusu",
        "menu.template.edit": "Şablonu düzenle…",
        "tpl.window": "Menü şablonu",
        "tpl.start_from": "Başlangıç",
        "tpl.name": "Adı",
        "tpl.save": "Kaydet ve kullan",
        "tpl.export": "Dosyaya aktar…",
        "tpl.import": "Dosyadan al…",
        "tpl.need_name": "Kaydetmek için bir ad yazın (hazır şablonların üzerine yazılmaz).",
        "tpl.saved": '"{name}" kaydedildi.',
        "tpl.exported": "{path} yazıldı.",
        "tpl.imported": '"{name}" olarak eklendi.',
        "tpl.none": "yok",
        "tpl.tint_on": "Açık",
        "tpl.main": "Ana menü yerleşimi",
        "tpl.main.column-left": "Solda sütun",
        "tpl.main.row-bottom": "Altta sıra",
        "tpl.main.column-center": "Ortada sütun",
        "tpl.main.panel-left": "Solda panel",
        "tpl.title_align": "Başlık hizası",
        "tpl.title_align.left": "Sola",
        "tpl.title_align.center": "Ortaya",
        "tpl.title_y": "Başlık yüksekliği (üstten)",
        "tpl.title_x": "Başlık sol kenarı",
        "tpl.title_width": "Başlık genişliği",
        "tpl.shade": "Karartma",
        "tpl.shade.left": "Solda",
        "tpl.shade.bottom": "Altta",
        "tpl.shade.vignette": "Kenarlarda",
        "tpl.shade.panel": "Panel",
        "tpl.shade_strength": "Karartma gücü",
        "tpl.tint": "Renk tonu",
        "tpl.title_font": "Başlık fontu",
        "tpl.label_font": "Buton fontu",
        "tpl.uppercase": "Butonlar büyük harf",
        "tpl.text": "Buton yazısı",
        "tpl.title": "Başlık yazısı",
        "tpl.muted": "İkincil yazı",
        "tpl.highlight": "Seçili buton",
        "tpl.select": "Basılan buton",
        "tpl.marker": "İmleç işareti",
        "tpl.marker.bar": "Çubuk",
        "tpl.marker.underline": "Alt çizgi",
        "tpl.marker.arrow": "Ok",
        "tpl.shadow": "Gölge",
        "tpl.label_size": "Buton yazı boyu",
        "tpl.title_size": "Başlık yazı boyu",
        "menu.bg.frame": "Filmden kare",
        "menu.bg.motion": "Filmden video (hareketli)",
        "menu.bg.motion_unit": " sn döngü",
        "menu.bg.intro_off": "girişsiz",
        "menu.bg.intro_prefix": "giriş ",
        "menu.bg.intro_unit": " sn",
        "menu.bg.intro_hint": (
            "Döngüden önce bir kez: sayfa bu sürede filmin üstünde yavaşça belirir, butonlar "
            "döngüyle gelir. Döngü filmin kaldığı yerden sürer."
        ),
        "menu.bg.motion_hint": (
            "Açılış sayfasının arkasında filmin bu kareden başlayan kısmı sesiyle döner. "
            "Diğer sayfalarda aynı kare durağan kalır. Önizleme ilk kareyi gösterir."
        ),
        "menu.bg.image": "Resim dosyası",
        "menu.bg.color": "Düz renk",
        "menu.bg.use_frame": "Önizlemedeki kareyi kullan ({tc})",
        "menu.bg.pick_image": "Resim seç",
        "menu.view.plain": "Normal",
        "menu.view.lit": "Seçili buton",
        "menu.rendering": "Menü sayfaları çiziliyor…",
        "menu.rendering_thumbs": "Bölüm kareleri filmden alınıyor…",
        "menu.view.try": "Klavyeyle dene",
        "menu.view.edit": "Düzenle",
        "menu.edit.label": "Buton yazısı",
        "menu.edit.reset": "Bu butonu varsayılana döndür",
        "menu.edit.arrows": "Kumanda yönlerini göster",
        "menu.edit.nav": "Kumandada bu butondan",
        "menu.resume": '"Kaldığın yerden" butonu',
        "menu.resume_hint": (
            "Ana menüye, filmi Menü tuşuyla bırakılan yerden sürdüren bir buton ekler. "
            "Oynatıcı yarıda kalan bir film yoksa basışı yok sayar."
        ),
        "menu.shuffle": '"Rastgele bölüm" butonu',
        "menu.moving_thumbs": "Bölüm kareleri hareketli",
        "menu.moving_thumbs_hint": (
            "Bölüm (ve dizide bölüm seçim) sayfalarında her kare kendi bölümünden 8 saniyelik "
            "bir döngü oynatır. Disk biraz büyür, diski oluşturmak uzar."
        ),
        "menu.transition": "Sayfa geçişleri yumuşak",
        "menu.transition_hint": (
            "Bir butonla başka menü sayfasına geçerken iki sayfa 1 saniyede birbirine karışır."
        ),
        "menu.timeout": "Kimse dokunmazsa oynat",
        "menu.timeout_off": "kapalı",
        "menu.timeout_unit": " sn sonra",
        "menu.timeout_hint": (
            "Disk açılış sayfasında bu kadar bekledikten sonra filmi (dizide bütün bölümleri) "
            "kendiliğinden oynatır. 5–250 saniye."
        ),
        "menu.hidden.add": "+ Gizli video bu butonun yanına",
        "menu.hidden.hint": (
            "Seçili butondayken bir yöne (önce sağ) basınca görünmeyen bir nokta seçilir; "
            "Enter gizli videoyu oynatır, video bitince ana menüye dönülür. Nokta seçilince "
            "küçük bir işaret yanar."
        ),
        "menu.hidden.remove": "Gizli videoyu kaldır",
        "menu.hidden.full": "Bir diskte en çok {n} gizli video olabilir.",
        "menu.layer.add_text": "+ Yazı",
        "menu.layer.add_image": "+ Resim",
        "menu.layer.add_shape": "+ Kutu",
        "menu.layer.text": "Yazı",
        "menu.layer.label": "Katman yazısı",
        "menu.layer.colour": "Katman rengi",
        "menu.layer.remove": "Katmanı sil",
        "menu.edit.up": "Yukarı",
        "menu.edit.down": "Aşağı",
        "menu.edit.left": "Sol",
        "menu.edit.right": "Sağ",
        "menu.edit.nav_auto": "Otomatik ({target})",
        "menu.edit.stay": "yerinde kalır",
        "menu.edit.hint": "Butonu sürükleyerek taşıyın, sağ alt köşesinden boyutlandırın; "
        "yön tuşları seçili butonu biraz kaydırır (Shift ile daha çok). Kesikli çizgiler "
        "TV'nin güvenli alanları: yazılar içteki çizginin içinde kalsın. Mavi kesikli "
        "kutular katmanlar (yazı, resim, kutu): butonların altında, görüntünün parçası.",
        "menu.edit.overlap": "Kırmızı butonlar üst üste biniyor; oynatıcı yanlış butonu "
        "vurgulayabilir.",
        "menu.sim.audio": "Ses: {lang}",
        "menu.sim.subs": "Altyazı: {lang}",
        "menu.sim.off": "kapalı",
        "menu.sim.playing": "Film {chapter}. bölümden başlardı",
        "menu.sim.keys": "(yön tuşları, Enter: seç, Esc: Menü tuşu, W: beklemeyi bitir)",
        "chapters.title": "Bölümler",
        "chapters.hint": "Bölüm başları oynatıcıda ileri/geri atlama noktalarıdır; "
        "bölüm menüsünde bu kareler gösterilir.",
        "chapters.mode.from-source": "Kaynaktaki bölümler ({n})",
        "chapters.mode.every": "Belirli aralıklarla",
        "chapters.mode.manual": "Elle",
        "chapters.mode.none": "Bölüm yok",
        "chapters.minutes": " dakikada bir",
        "chapters.suggest": "Sahne geçişlerine göre öner",
        "chapters.suggest_hint": "Seçili aralıkla, her noktayı en yakın sahne geçişine "
        "kaydırarak bölüm listesi oluşturur",
        "chapters.suggesting": "Sahne geçişleri aranıyor… %{pct}",
        "chapters.suggested": "{n} bölüm önerildi; listeyi düzenleyebilirsiniz.",
        "chapters.add": "Önizlemedeki kareye bölüm ekle",
        "chapters.full": "Bir başlıkta en fazla {n} bölüm olabilir.",
        "tracks.delay_hint": "Ses gecikmesi: artı değer sesi geciktirir, eksi değer öne alır",
        "pro.side_fill.black": "siyah",
        "pro.side_fill.blur": "bulanık görüntü",
        "pro.encoder": "Encoder",
        "pro.bitrate": "Ortalama",
        "pro.peak": "Tepe",
        "pro.from_profile": "{profile} profilinden",
        "budget.disc": "Disk",
        "budget.fits": "Film diske rahat sığıyor",
        "budget.tight": "Sığıyor ama kalite düşük",
        "budget.too_big": "Diske sığmıyor",
        "budget.empty": "Video eklenmedi",
        "budget.video": "Video",
        "budget.audio": "Ses",
        "budget.subs": "Altyazı",
        "budget.free": "Boş",
        "quality.commercial": "Ticari DVD seviyesi",
        "quality.good": "İyi kalite",
        "quality.low": "Düşük kalite: DVD-9 önerilir",
        "error.read": "Video okunamadı",
        "tracks.audio": "Ses izleri",
        "tracks.audio_hint": (
            "İşaretli izler diske AC-3 olarak yazılır. Varsayılan iz, oynatıcıda film "
            "başladığında duyulan izdir."
        ),
        "tracks.subs": "Altyazılar",
        "tracks.subs_hint": "Varsayılan seçilen altyazı film başlarken açık gelir.",
        "tracks.subs_off": "Altyazı kapalı başlasın",
        "tracks.default": "Varsayılan",
        "tracks.remove": "Kaldır",
        "chapters.thumb_here": "Menü karesi: önizlemedeki kare",
        "chapters.thumb_hint": (
            "Bölüm menüsünde bu bölümün butonunda önizlemede açık olan kare görünür. "
            "Seçilmezse bölüm başından sonraki ilk canlı kare (karanlık ya da düz olmayan) alınır."
        ),
        "chapters.thumb_auto": "Otomatik",
        "tracks.band": "Siyah bantta",
        "tracks.keep_colour": "Rengi koru",
        "tracks.keep_colour_hint": (
            "Renkli altyazılar (ör. sarı şarkı sözleri) rengini korur; renk sarı, camgöbeği, "
            "yeşil, turuncu, pembe ya da kırmızıdan en yakınına yuvarlanır. Kapalıyken hepsi "
            "stilin dolgu rengiyle çizilir."
        ),
        "tracks.band_hint": (
            "Altyazı görüntünün altındaki siyah banda, görüntünün hemen altına yerleşir. "
            "Bant ince ise satırlar her zamanki yerinde kalır. TV'de yakınlaştırma (zoom) "
            "açıksa bant kesilebilir."
        ),
        "tracks.add_srt": "Altyazı dosyası ekle",
        "tracks.unsupported": "Bu altyazı türü ({codec}) diske konamıyor",
        "build.title": "Diski oluştur",
        "build.start": "Oluşturmaya başla",
        "build.summary": "Çıktı: {folder}",
        "build.open_folder": "Klasörü aç",
        "build.failed": "Disk oluşturulamadı.",
        "build.wrote": "Yazıldı: {path}",
        "build.stage.index": "Kaynak video taranıyor (büyük dosyada birkaç dakika sürer)",
        "build.stage.audio": "Ses izleri hazırlanıyor",
        "build.stage.video": "Görüntü hazırlanıyor",
        "build.stage.check": "DVD uyumluluğu denetleniyor",
        "build.stage.mux": "Ses ve görüntü birleştiriliyor",
        "build.stage.subs": "Altyazılar ekleniyor",
        "build.stage.menus": "Menüler çiziliyor",
        "build.stage.author": "DVD yapısı oluşturuluyor",
        "build.stage.iso": "Disk imajı yazılıyor",
        "build.stage.done": "Disk hazır",
        "warning.no_hcenc": "HCEnc kurulu değil; görüntü FFmpeg ile kodlandı.",
        "warning.menu_overlap": "Menü sayfası {value}: iki buton üst üste biniyor.",
        "warning.crop": "Siyah bantlar bulunamadı; görüntünün tamamı kodlandı.",
        "warning.low_dvd5": "Ortalama görüntü bitrate'i {value} Mbps, düşük. DVD-9 önerilir.",
        "warning.low_dvd9": (
            "Ortalama görüntü bitrate'i {value} Mbps, düşük. "
            "Daha az ya da daha küçük ses izi seçin."
        ),
        "lang.tr": "Türkçe",
        "lang.en": "İngilizce",
        "lang.de": "Almanca",
        "lang.fr": "Fransızca",
        "lang.es": "İspanyolca",
        "lang.it": "İtalyanca",
        "lang.ru": "Rusça",
        "lang.ja": "Japonca",
        "lang.ko": "Korece",
        "lang.zh": "Çince",
        "lang.ar": "Arapça",
        "lang.nl": "Felemenkçe",
        "lang.sv": "İsveççe",
        "lang.pl": "Lehçe",
        "content.modern-film": "Modern film",
        "content.grenli-film": "Grenli film",
        "content.eski-film": "Eski film",
        "content.animasyon-2d": "2D animasyon",
        "content.animasyon-3d": "3D animasyon",
        "content.dizi": "Dizi",
        "content.yayin": "TV yayını",
        "content.icerik-4-3": "4:3 içerik",
        "content.telefon": "Telefon videosu",
        "content.kamera": "Kamera videosu",
        "content.eski-kamera": "Eski kamera kaydı",
        "content.ekran-kaydi": "Ekran kaydı",
        "viewing.modern-tv": "Salon TV'si",
        "viewing.projeksiyon": "Projeksiyon",
        "viewing.crt": "Tüplü TV",
        "viewing.bilgisayar": "Bilgisayar",
        "viewing.konsol": "Oyun konsolu",
        "viewing.tasinabilir": "Taşınabilir oynatıcı",
        "viewing.evrensel": "Belli değil",
        "audio.tv": "TV hoparlörü",
        "audio.5.1": "5.1 ev sineması",
        "audio.gece": "Gece modu",
        "audio.hepsi": "5.1 ve stereo",
    },
    "en": EN,
}

_language = "tr"


def set_language(code: str) -> None:
    global _language
    _language = code if code in TEXTS else "tr"


def t(key: str, **values: object) -> str:
    text = TEXTS[_language].get(key) or TEXTS["tr"].get(key) or key
    return text.format(**values) if values else text


def current_language() -> str:
    return _language


def startup_language() -> str:
    """DVD_LANG, else the saved setting, else Turkish."""
    from dvd import settings

    code = os.environ.get("DVD_LANG") or str(settings.load().get("language") or "tr")
    return code if code in LANGUAGES else "tr"

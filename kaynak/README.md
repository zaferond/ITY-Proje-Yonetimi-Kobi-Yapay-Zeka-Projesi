# Esnaf Asistanı — kaynak kod

Küçük işletmeye mesajla gelen talepleri (sipariş, soru, şikâyet, iade, diğer + işletmeye özgü türler) yapay zekâ ile
sınıflandıran, bilgileri çıkaran, eksik bilgiyi bulan ve cevap öneren tek dosyalık web uygulaması. Cevabı her zaman
esnaf onaylar. Yanıtlanan talebin işi (ör. sipariş hazırlığı) ilgili birime aktarılır ve **Görevler** panosunda
izlenir. Varsayılan birimi olan yanıtlanmış taleplerde bekleyen aktarımlar işaretlenir. Sunucu yoktur: uygulama tek bir HTML dosyasıdır, veriler kullanıcının seçtiği klasördeki JSON
dosyasında durur, yapay zekâ isteği tarayıcıdan doğrudan sağlayıcıya gider.

Yapay zekâ sağlayıcısı seçilebilir:

- **Google Gemini** (varsayılan, ücretsiz katman): doğrudan REST, SDK yok.
- **Anthropic Claude** (ücretli): resmi `@anthropic-ai/sdk` tarayıcı paketi.

İstem ve JSON şeması iki sağlayıcıda ortaktır.

## Kurulum: Mac

1. Masaüstünde `KobiYapayZekaProjesi` klasörü olsun ve içinde `esnafasistani.html` bulunsun
   (paketleme bu klasöre otomatik kopyalar).
2. `kurulum/Esnaf Asistani.command` dosyasına çift tıklayın. Chrome (yoksa Edge) uygulama penceresi olarak açılır.
   İlk seferde macOS uyarı verirse: sağ tık > Aç. Dosyayı doğrudan Chrome'a veya Edge'e sürükleyip de açabilirsiniz.

## Kurulum: Windows

Teslim paketi `kurulum/Windows/` klasörüdür; ekip bu klasörü zip'leyip gönderir. İçinde şunlar var:

- `esnafasistani.html` (paketleme her derlemede günceller)
- `Esnaf Asistani Kurulum.bat`
- `Esnaf Asistani.bat`
- `OKUBENI-Windows.txt`

1. Zip'e sağ tık > **Tümünü ayıkla**.
2. Çıkan klasörde `Esnaf Asistani Kurulum.bat` dosyasına çift tıklayın. SmartScreen uyarısı çıkarsa:
   **Ek bilgi** > **Yine de çalıştır**. Yönetici izni gerekmez.
3. Kurulum şunları yapar:
   - Masaüstü yolunu Windows'a sorar (`[Environment]::GetFolderPath('Desktop')`); masaüstü OneDrive'a yönlendirilmişse de doğru yolu bulur.
   - Masaüstünde `KobiYapayZekaProjesi` klasörünü oluşturur ve `esnafasistani.html` dosyasını kopyalar.
   - Dosya zaten varsa ve farklıysa güncellemeyi sorar. `veritabani.json`, `yedek\` ve `anahtar.json` dosyalarına asla dokunmaz.
   - Masaüstüne **Esnaf Asistanı** kısayolunu koyar ve uygulamayı açar. Kısayol Chrome'u `--app=file:///…` ile açar; Chrome yoksa Edge kullanılır.
   - Chrome ve Edge'i şu yerlerde arar: kayıt defterindeki App Paths, Program Files, Program Files (x86) ve `%LOCALAPPDATA%`.
4. Sonraki açılışlarda masaüstündeki kısayol kullanılır. Paketteki `Esnaf Asistani.bat` kurulum yapmadan yalnız uygulamayı açar.

`.bat` dosyası UTF-8 (BOM'suz) ve CRLF satır sonludur. Toplu iş bölümü yalnız ASCII komutlardan oluşur ve
`chcp 65001`'e geçer. Asıl iş aynı dosyadaki PowerShell bölümündedir; PowerShell bu bölümü kendisi UTF-8 olarak okur,
bu yüzden Türkçe karakterli yollar ve iletiler konsolun kod sayfasından etkilenmez.

## Her iki sistemde ilk açılış

1. **Klasörü Seç** ile masaüstündeki `KobiYapayZekaProjesi` klasörünü seçin ve tarayıcının dosya izni sorusuna izin verin.
2. Klasörde veritabanı yoksa iki seçenekten biriyle `veritabani.json` oluşturulur:
   - **Örnek verilerle**: pastane ve butik profilleri ile örnek konuşmalar.
   - **Boş**: yalnız hazır profiller, konuşma yok.
3. Sonraki açılışlarda klasör hatırlanır. Tarayıcı izni yeniden isterse **İzin Ver ve Aç** düğmesine basılır.

Yalnız Google Chrome ve Microsoft Edge desteklenir (File System Access API); Mac ve Windows'ta aynı çalışır.
Safari ve Firefox'ta uygulama, desteklenmediğini söyleyen bir ekran gösterir.

## API anahtarı

**Gemini (varsayılan, ücretsiz)**

1. [aistudio.google.com](https://aistudio.google.com)'da Google hesabıyla oturum açın: **Get API key** >
   **Create API key**. Anahtar `AIza` ile başlar.
2. Uygulamada **Admin** > **Yapay zekâ sağlayıcısı** > **Gemini (ücretsiz)** seçiliyken anahtarı Gemini alanına
   yapıştırıp **Kaydet**'e basın.
3. **Bağlantıyı Test Et** `GET /v1beta/models` çağırır ve metin üretimini (`generateContent`) destekleyen modelleri
   listeler. Ardından seçili modele (seçili değilse önerilene) tek kelimelik küçük bir `generateContent` gönderir:
   "model yanıt veriyor" ile "Bağlantı tamam, model şu an yoğun (503)" ayrı gösterilir. **Yapay zekâ ayarları**'ndan
   model seçilir; seçilmezse listedeki en yeni flash-lite model (yoksa en yeni flash) önerilir ve ilk çağrıda
   kullanılıp kaydedilir. Model adı kodda sabit değildir.

**Otomatik model yedeği (Gemini).** Ücretsiz katmandaki modeller zaman zaman uzun süre 503 "high demand" döndürür
(03.12.2026'da birkaç saat süren durum gözlendi). Seçili model 503/5xx (bir kısa yeniden denemeden sonra), zaman
aşımı (model başına 45 sn) ya da 404 verirse aynı istek listedeki sıradaki modelle tekrarlanır:

- Sıra: seçili model, sonra listedeki metin modelleri; önce flash-lite, sonra flash, her grupta en yeni sürüm önce.
  pro, preview, tts, image, embedding, live, robotics ve computer-use modelleri denenmez. En çok 4 model denenir.
- Model listesi oturum boyunca anahtar başına önbellekte durur; her denemede yeniden çekilmez.
- Yanıtı veren model talebin `ai.model` alanına yazılır (`ai.yedekModel`, `ai.istenenModel`, `ai.yedekNedeni` ile).
  Talep Detayı'nda "Yedek model kullanıldı: X (Y yoğundu)" notu çıkar. Seçili model ayarı değişmez.
- Hepsi yoğunsa: "Gemini modelleri şu an yoğun (denenen: …). Birkaç dakika sonra Yeniden Dene'ye basın ya da
  Admin'den Claude'a geçin." Test Ölçümü bu durumda 30 sn bekleyip aynı örneği yeniden dener; olmazsa kısmi kayıtla durur.
- 429 (kota) ve 400/403 (anahtar) hatalarında yedeğe geçilmez.
- Test Ölçümü her örnekte yanıtlayan modeli `sonuclar[].model`'e yazar.

Ücretsiz katmanın sınırları:

- **İstek sınırı:** dakikalık ve günlük istek sınırları vardır; günlük sınır Pasifik saatiyle gece yarısı sıfırlanır. Değerler modele ve projeye göre değişir: [aistudio.google.com/rate-limit](https://aistudio.google.com/rate-limit).
- **Sınır aşılırsa:** HTTP 429 döner ve uygulama "Ücretsiz kullanım sınırına ulaşıldı, X sn sonra tekrar deneyin" der. X, yanıttaki `retryDelay` değeridir.
- **Test Ölçümü:** istekleri hız sınırıyla gönderir (varsayılan dakikada 5; Admin'den ayarlanır). 429'da bekleyip yeniden dener.
- **Veri kullanımı:** ücretsiz katmanda gönderilen mesajlar Google tarafından ürün geliştirmede kullanılabilir. Yalnız uydurma/anonim veri kullanın; Admin ekranı bunu Gemini seçiliyken hatırlatır.

**Claude (ücretli, isteğe bağlı)**

console.anthropic.com > API Keys'ten alınan `sk-ant-...` anahtarı, **Admin** > **Claude** seçiliyken Claude alanına
girilir.

Anahtarlar HTML dosyasına gömülmez, veritabanına ve yedeklere yazılmaz. Seçilen klasördeki `anahtar.json`
dosyasında durur (`{"gemini": "AIza...", "anthropic": "sk-ant-..."}`) ve ekranda maskeli gösterilir. Klasörü
paylaşırken bu dosyayı silin. Anahtarsız da uygulama açılır: mesajlar talebe dönüşür ama "İşlenemedi" olarak kalır;
anahtar girildikten sonra talep detayında **Yeniden Dene** ile analiz edilir.

## Kullanım

| Ekran | Ne yapılır |
|---|---|
| Müşteri Ekranı | Telefon görünümlü kurgusal mesajlaşma ("Çarşı Mesaj"). Müşteri seçilir/eklenir, mesaj yazılır. Mesajlar WhatsApp'taki gibi eskiden yeniye sıralanır, en yenisi altta. Gönderilen mesaj otomatik talebe dönüşür ve analiz edilir. Sağdaki panelde müşterinin talepleri, durumları ve görev durumu görünür. |
| Gelen Talepler | Üstte **aksiyon özeti**: yanıt bekleyen, aktarım bekleyen, birimlerde açık iş, geciken (her biri tıklanabilir filtre ya da Görevler'e geçiş). Talepler türe göre gruplanır; durum filtresi (Açık, Yeni, Yanıtlandı, İşlemde, Tamamlandı, Tümü) ve arama vardır. Satırda eksik bilgi, "Aktarım bekliyor" ve görev durumu ("Üretim Mutfağı · Yapılıyor") görünür. Henüz işlenmemiş gelen mesajlar için **Şimdi İşle** uyarısı çıkar. |
| Talep Detayı | Tür, aciliyet, çıkarılan bilgiler (düzenlenebilir), eksik bilgiler ve cevap önerisi gösterilir. **Onayla ve Gönder** cevabı müşteriye iletir; türün varsayılan birimi varsa ardından **Birime aktar** diyaloğu açılır (birim, başlık, açıklama, son tarih, saat, öncelik önceden dolu; "Şimdi değil" denirse talep "Aktarım bekliyor" kalır). **İş takibi** bölümünde talebin görevleri ve **Birime Aktar** düğmesi vardır. Tamamlanan talepte **Müşteriye Haber Ver** bildirim taslağı hazırlar; o da yalnız onayla gider. Yapay zekâ hata verirse "İşlenemedi" rozeti ve **Yeniden Dene** düğmesi çıkar. |
| Görevler | Kanban panosu. Üstte tek satır **birim çipleri** ("Tümü" + her birim, açık iş sayısıyla; geciken varsa sayı kırmızı), yanında Bekliyor / Yapılıyor / Bugün / Gecikti sayaçları ve arama. Altında ekranı dolduran üç sütun: Bekliyor, Yapılıyor, Tamamlandı (son 7 gün, en çok 20). Her sütun kendi içinde kayar, sayfa kaymaz. Kart sadedir: öncelik, birim, iş, müşteri, talep bağlantısı, son tarih ("Gecikti" kırmızı, "Bugün" turuncu), aktarıldıysa önceki birim, not sayısı. Kart **sürüklenerek** taşınır (aşağıya bakın); tüm eylemler kartın **⋯** menüsünde de vardır (klavyeyle de): Başla, Tamamla, Beklemeye al, Birime aktar…, Not ekle, İptal, Geri al. Son görev bitince talep tamamlanır ve "Müşteriye haber ver" önerilir. Menüdeki rozet açık görev sayısıdır; geciken varsa kırmızıdır. |
| İşletme Profili | Temel bilgiler, **birimler** (ad, kod, açıklama; açık görevi olan birim silinmez), katalog, talep türleri (beş çekirdek tür + işletmeye özgü; her türün **varsayılan birimi**, boşsa aktarım gerekmez), toplanacak bilgiler, SSS ve kurallar. Yeni profil hazır birimlerle (Hazırlık, Teslimat / Kasa, Yönetim) gelir. Değişiklikler otomatik kaydedilir. **Dışa Aktar / İçe Aktar** ile profil (birimler dahil) JSON dosyası olarak taşınır. |
| Demo Görünümü | Solda müşteri telefonu, sağda aynı anda oluşan talep ve analiz (sunum için); aktarım diyaloğu burada da çalışır. |
| Admin | Sağlayıcı seçimi (Gemini / Claude) ve anahtarlar; model (Claude'da efor da); yedek alma, yedekten geri yükleme ve veritabanını indirme; örnek verileri yükleme ve sıfırlama; **Test Ölçümü**; işlem günlüğü. |

**Test Ölçümü** profilin test setini çalıştırır; doğruluk, süre, token ve tahmini maliyeti `olcumler[]`'e yazar
(Gemini'de maliyet "0 $ (ücretsiz katman)"). Sonuçlar her örnekten sonra kaydedilir, bu yüzden yarıda kalan ölçüm
kaybolmaz. Ölçüm **Durdur**'la, günlük sınırla, ağ hatasıyla ya da pencere kapanarak yarıda kalırsa kayıt "Kısmi"
olarak görünür. **Devam Et** aynı sürümde kalan örnekleri gönderir. Ara verirken profili değiştirdiyseniz yeni ölçüm başlatın.

**0.4.5** sürümünde sınırlı ölçüm denemedir. Rapor için tam setin tüm kimliklerini birer kez başarıyla içeren iki kayıt gerekir. [Doğrulama eki](../teslim/Esnaf_Asistani_Dogrulama.html) içindeki test etiketleri bu sürüme aittir. Test seti veya puanlama kuralı değişirse eki de güncelleyin.

Örnek yükleme ve sıfırlama için önce başarılı kayıt ve yedek gerekir. Kimlik çakışırsa yükleme iptal edilir. Cevabı profile kaydetmek için gönderimden önce kutuyu işaretleyin. Birden çok tutar geçen metinde katalog aynı kalır. Gösterilen tek tutarın ilgili ürün fiyatı olduğunu onaydan önce kontrol edin.

Üst çubuktaki seçiciden aktif işletme profili değiştirilir. Yanındaki çip etkin modeli gösterir; açık/koyu tema
düğmesi sağ üsttedir.

Veriler üç yerde durur:

- `veritabani.json`: her değişiklikten yaklaşık 0,7 sn sonra kaydedilir.
- `yedek/`: otomatik yedek en sık 30 dakikada bir alınır ve en fazla 40 tane tutulur. Elle alınan ve riskli işlemden önce alınan yedekler silinmez. Dosya adlarında Windows'ta geçersiz karakter yoktur (`veritabani-20261203-151843-elle.json`).
- `anahtar.json`.

Şema: `veri/VERI_SOZLESMESI.md` (sema 2: `gorevler[]`, talepte `gorevIdleri`, `islemde` durumu, profilde `birimler`).

**Talep durumu:** Yeni (esnafın yanıtı gerekiyor) → Yanıtlandı → İşlemde (açık görevi var) → Tamamlandı. Görev
açılınca talep İşlemde olur; son açık görev kapanınca en az biri tamamlandıysa Tamamlandı, hepsi iptalse cevap
gittiyse Yanıtlandı (ve yeniden "Aktarım bekliyor"), gitmediyse Yeni. Müşteri yeniden yazarsa talep Yeni'ye döner,
açık görevleri sürer. Tamamlanan talebe giden mesaj `tur: "bildirim"` taşır ve durumu değiştirmez.

**Görevler panosunda sürükle-bırak** (masaüstü Chrome/Edge):

| Bırakılan yer | Sonuç |
|---|---|
| Bekliyor → Yapılıyor | Başla |
| Bekliyor / Yapılıyor → Tamamlandı | Tamamla (talebin son görevi ise talep tamamlanır, "Müşteriye haber ver" önerilir) |
| Yapılıyor → Bekliyor | Beklemeye al (geçmişte `geri_alindi`) |
| Tamamlandı → Bekliyor | Geri al |
| Tamamlandı → Yapılıyor | Geri al + Başla |
| Başka birimin çipi | Onay penceresi ("Üretim Mutfağı → Paketleme ve Teslimat"): **Bu birimdeki iş bitti, aktar** (varsayılan; görev tamamlanır) ya da **Yanlış birim, taşı** (görev iptal edilir); isteğe bağlı not. Enter onaylar, Esc vazgeçer. Hedef birimde yeni görev Bekliyor'da açılır. |

Sürüklerken hedef sütun ya da çip vurgulanır, sütunda kartın düşeceği yer gösterilir, kartın kendi birimi soluk
görünür. Tamamlanmış ya da iptal edilmiş kart başka birime bırakılamaz (uyarı verilir; önce Bekliyor'a geri alınır).
Her bırakmadan sonra 6 saniye **Geri al** düğmeli bildirim çıkar: önceki durum geri yüklenir; aktarımda açılan yeni
görev silinir, eski görev eski hâline döner. "Talep tamamlandı" uyarısı ve "`yeni` önceliklidir" kuralı sürükle-bırakta
da geçerlidir.

**Sistem güncellemesi bildirimi** (Rapor Sistemi'ndeki gibi): uygulama açılışta, sonra dakikada bir ve pencereye her
dönüşte veritabanı klasöründeki `esnafasistani.html`'in başındaki sürümü (`<meta name="generator">`) okur; dosyada
sürüm yoksa veritabanındaki `sistemSurumu` esas alınır (her yeni sürüm açıldığında yazılır). Açık sürümden yeniyse
**Sistem Güncellemesi** penceresi çıkar: "Sistem güncellemesi yapılmıştır, lütfen Yenile butonuna basınız." Pencere
kapatılırsa üstte **Yenile** düğmeli bant kalır. **Yenile** bekleyen kaydı yazar, sayfayı yeniler ve aynı ekrana
(sekme, talep detayı, Görevler süzgeci) döner; uygulamayı kapatıp açmak gerekmez. Yapay zekâ analizi sürüyorsa önce
onay sorulur; yarıda kalan talep "İşlenemedi" olarak kalır ve **Yeniden Dene** ile tamamlanır. Uyarının işe yaraması
için uygulama klasördeki dosyadan açılmalıdır (Mac `.command` ve Windows kısayolu öyle açar). Başka bir kopyadan
(ör. `kurulum/Windows/` ya da proje kökü) açılmış pencerede, güncel sürümün yerini ve kısayoldan açılması gerektiğini
söyleyen bir satır eklenir.

**Eski veritabanı açılınca (sema 1 → 2):** `gorevler: []` ve her talebe `gorevIdleri` eklenir; birimi olmayan profile
aynı kimlikli gömülü profilin birimleri ve tür → birim eşlemesi eklenir (yalnız eksikse; gömülü karşılığı yoksa
"Genel" birimi kabul edilir). Göçten önceki dosya ilk kayıtta `yedek/`'e kopyalanır.

**Örnek veri tarihleri:** örnek veri yüklenirken tüm tarihler tam gün kaydırılır; en son örnek mesaj yükleme
gününden bir önceki güne düşer. Daha önce (kaydırmasız) kurulmuş veritabanında kimliği, metni ve zamanı gömülü
örnekle aynı olan ileri tarihli mesajlar ve bunlara bağlı talepler açılışta bir kez kaydırılır; kullanıcının yazdığı
mesajlara dokunulmaz.

## Geliştirme

Gerekenler: Python 3.8+ (macOS, Windows ya da Linux), Node.js 18+ ve testler için Google Chrome (`CHROME_YOLU` ile
değiştirilebilir).

```bash
# 1) Anthropic SDK'yı tarayıcı paketine çevir (yalnız SDK sürümü değişince; çıktı kaynak/lib/anthropic-sdk.js)
(cd kaynak/paketle && npm ci && npm run paketle)

# 2) Tek HTML'i üret: proje kökünde esnafasistani.html; kopyaları masaüstündeki KobiYapayZekaProjesi klasörüne
#    (Windows'ta OneDrive'a yönlendirilmiş masaüstü dahil) ve kurulum/Windows/ paketine
python3 kaynak/build.py --yerel  # masaüstüne de kopyalamak için --yerel seçeneğini kaldırın

# 3) Testler (önce paketleme yapar; --agsiz internet gerektiren gerçek ağ testini atlar)
(cd kaynak/test && npm ci && node hepsini-calistir.mjs --agsiz)
```

Yapı:

- **Şablon ve betikler:** `index.html` şablondur, stiller `styles.css`'tedir. `js/*.js` dosyaları ad sırasıyla tek betikte birleşir:
  - `01-util`
  - `02-store`: dosya, kayıt ve yedek
  - `03-asistan`: DOM'suz yapay zekâ çekirdeği. İstem, JSON şeması, sağlayıcı katmanı (Gemini REST / Claude SDK), doğrulama ve ölçüm burada.
  - `04-talep`: talep akışı
  - `045-gorev`: birimler, görevler, durum kuralları, aksiyon özeti, gecikme, görev önerisi (yapay zekâsız)
  - `05-app`: kabuk
  - `06`–`10`: ekranlar (`075-gorevler`: Görevler panosu)
- **build.py:** CSS'i, IBM Plex yazı tiplerini (`assets/`, OFL), SDK paketini ve gömülü verileri tek dosyaya koyar. İki satır içi betiğin SHA-256 özetiyle CSP yazar.
  - Gömülen veriler: `veri/profiller`, `veri/test-seti`, `veri/ornek-konusmalar.json`. Adı `-taslak` ile bitenler gömülmez; `veri/` yoksa `yer-tutucu/` kullanılır.
- **CSP:** `default-src 'none'; script-src 'sha256-…' 'sha256-…'; style-src 'unsafe-inline'; img-src data: blob:;
  font-src data:; connect-src https://api.anthropic.com https://generativelanguage.googleapis.com; form-action 'none';
  base-uri 'none'`. Uygulama yalnız bu iki API adresine bağlanabilir.

**Sağlayıcı katmanı** (`js/03-asistan.js`): her istemci `uret(profil, girdi, ayarlar) → { metin, meta }` ve
`baglantiTest()` sunar. `analizEt` ortak istemi ve şemayı kullanır; yanıtı ortak doğrulayıcıdan (`sonucDogrula`)
geçirir ve `{ sonuc, meta: { saglayici, model, sureMs, girdiToken, ciktiToken, … } }` döndürür.

- **Gemini:** `POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`.
  - Anahtar `x-goog-api-key` başlığında gider, URL'de değil.
  - Gövde: `systemInstruction`, `contents` ve `generationConfig: { responseMimeType: "application/json", responseJsonSchema }`.
  - Şema Gemini'nin desteklediği anahtarlara süzülür (`geminiSemasi`).
  - Token sayısı `usageMetadata.promptTokenCount` / `candidatesTokenCount` alanlarından alınır.
  - `finishReason` SAFETY, RECITATION ya da PROHIBITED_CONTENT ise, `promptFeedback.blockReason` varsa veya yanıt boşsa anlaşılır bir hata verilir.
  - 500/503'te kısa bekleyişle iki kez yeniden denenir.
- **Claude:** model `claude-opus-5-5`; `output_config: { effort: "low", format: { type: "json_schema", schema } }`.
  - `thinking`, `temperature` ve `top_p` gönderilmez; ön doldurma (prefill) yok.
  - Sistem istemi önbelleğe işaretlidir.
  - Ret durumunda sunucu tarafı yedek model kullanılır: `betas: ["server-side-fallback-2026-07-01"], fallbacks: "default"`.

Testler (`test/`, yerel Chrome + playwright-core; klasör seçici OPFS ile taklit edilir):

| Betik | Ne doğrular |
|---|---|
| `kritik-akislar.mjs` | Dağıtım dosyasında kimlik çakışması, ardışık mesajlar, tarih, fiyat, adet, görev ve ölçüm kontrolleri |
| `ogrenme-akisi.mjs` | Profil onayı, çoklu tutar ve öğrenilen kayıtları geri alma |
| `windows-denetim.py` | Windows paketi (statik): CRLF, kodlama, tırnak/parantez/% dengesi, PowerShell 5.1 uyumu, yalnız html kopyalanması; build.py'nin OneDrive masaüstü bulması (taklit) |
| `birim.mjs` | Node'da istem, şema, yanıt doğrulama, ölçüm karşılaştırması; Gemini istemcisi sahte fetch ile: gövde, başlık, hata kodları, 429/retryDelay, günlük kota, hız sınırı, Devam Et |
| `uctan-uca.mjs gemini` / `uctan-uca.mjs anthropic` | Sahte API ile tam akış (her sağlayıcı için): anahtar, bağlantı testi ve model listesi, mesaj → talep → onay → cevap telefonda, istek gövdesi, İşlenemedi + Yeniden Dene, 429, ret/SAFETY, Test Ölçümü (Gemini'de hız sınırı, 429 sonrası yeniden deneme, durdurma + Devam Et), dosya ve yedek |
| `gorev-akisi.mjs` | Sema 1 → 2 göçü ve ileri tarihli örnek kayıtların bir kez onarımı (kullanıcı mesajına dokunulmaz, ikinci açılışta kaymaz); mesaj sırası (telefon, talep detayı, demo; en yeni altta, görünüm altta); örnek verilerin tarih kaydırması, Bugün/Gecikti; aksiyon özeti sayıları (bağımsız hesapla); aktarım akışı uçtan uca sürükle-bırakla (onay → diyalog → görev → Yapılıyor'a sürükle → klavyeyle ⋯ menüsünden not → birim çipine bırak + Enter → Tamamlandı'ya sürükle → talep tamamlandı → haber ver → bildirim); kanban: sürüklerken vurgu, yer tutucu ve soluk kendi birimi, tüm sütun geçişleri (başla, tamamla, geri al + başla, beklet), Geri al bildirimi (durum geçişi ve aktarım), "Yanlış birim, taşı" + not, Esc ile vazgeçme, tamamlanmış kartın çipe bırakılmasının reddi, ⋯ menüsünden klavyeyle eylem, çok kartta sütunun kendi içinde kayması ve sayfanın kaymaması; "yeni önceliklidir" kuralı; profil birimleri; gecikme hesabı |
| `surum-guncelleme.mjs` | Sistem güncellemesi bildirimi: açılışta `sistemSurumu` yazılması; klasördeki HTML sürümü eşit/eski iken uyarı olmaması; yeni sürümde pencere (başlık, metin, tek "Yenile"); analiz sürerken onay ve Vazgeç; kapatınca bant ve pencerenin yeniden açılmaması; bant üzerinden Yenile → bekleyen kaydın yazılması, aynı ekrana (Görevler + birim süzgeci) dönüş, yarıda kalan analizin "İşlenemedi" olması; veritabanındaki `sistemSurumu` yolu; başka kopyadan açılınca güncel sürümün yeri |
| `giris-ekrani.mjs` | Giriş ekranı butonları: tıklayınca butonların kilitlenmesi ve durum satırı ("Klasör seçme penceresi açılıyor…", "Tarayıcının izin penceresi bekleniyor…", 3 sn sonra iCloud notu); çift tıklamada seçicinin ve veritabanının bir kez açılması; "seçici zaten açık" ve iptal (AbortError) sonrası ekranın bozulmaması; `requestPermission`ın tıklamayla aynı anda (taze kullanıcı etkileşimiyle) çağrılması; izin reddi ve SecurityError uyarıları; 7 pencere boyutunda butonların üstünün kapalı olmaması |
| `profil-akisi.mjs` | Şimdi İşle; arayüzden sıfırdan kuaför profili; yeni tür ve alanın şemaya girmesi; dışa/içe aktarma; sayfa yenilenince verinin kalması |
| `ekranlar.mjs` | 10 ekran (Görevler panosu çok kartla, iş takibi dolu talep detayı ve aksiyon özetli Gelen Talepler dahil) + aktarım diyaloğu + Görevler'de sürüklerken vurgulu çipler (`09b`) ve aktarım onayı (`09c`) + sistem güncellemesi penceresi (`11`) ve bandı (`11b`) × açık/koyu × 1366×768 ve 1920×1080 ekran görüntüsü (`test/cikti-ekranlar/`; Admin hem Gemini hem Claude seçiliyken), yatay taşma. Ek görevler yalnız bu testin veritabanında açılır |
| `gercek-api.mjs` | Gerçek ağ, geçersiz anahtarla: Gemini 400 API_KEY_INVALID (model listesi ve generateContent), Claude 401; CSP başka adresi engeller; `file://` ile açılış |

## Bilinen sınırlar

- **Gerçek başarılı API çağrısı doğrulanmadı.** Geliştirme makinesinde geçerli Gemini ya da Claude anahtarı yoktu.
  - Uçtan uca akış sahte API yanıtlarıyla denendi; gerçek ağda yalnız geçersiz anahtarla deneme yapıldı.
  - Gemini gövde alanlarının adları (`systemInstruction`, `contents`, `generationConfig.responseMimeType/responseJsonSchema`) gerçek API'ce tanındı: Gemini alan adlarını anahtardan önce denetler ve yanıt "API_KEY_INVALID" oldu, "Unknown name" değil.
  - Şemanın içeriğinin ve gerçek model listesinin doğrulanması ise geçerli anahtar ister.
  - Claude'un `fallbacks`/beta parametrelerinin sunucuda kabulü de doğrulanmadı.
  - İlk gerçek anahtarla Admin > Bağlantıyı Test Et yapılmalı, bir demo mesajı ve 3–5 örneklik bir Test Ölçümü denenmeli.
- Ücretsiz katmanın gerçek dakikalık ve günlük sınırları belgede modele göre verilmiyor (AI Studio'da görünür). Test
  Ölçümü'nün varsayılanı olan dakikada 5 istek temkinli bir varsayımdır. Günlük sınır tüm test setine (34 + 35 örnek)
  yetmeyebilir; o durumda ölçüm kısmi kalır ve ertesi gün **Devam Et** ile tamamlanır.
- Anahtar tarayıcıda kullanılır. Dosyalara erişen herkes anahtarı görebilir. Uygulama tek kişilik yerel kullanım içindir.
- Yalnız Chrome ve Edge desteklenir. Aynı klasörü aynı anda iki pencerede açmak kayıtların birbirini ezmesine yol açabilir.
- Aynı müşterinin 24 saat içindeki yeni mesajı açık talebine eklenir (varsayım); daha sonraki mesaj için ayrı talep açılır.
- Claude için Test Ölçümü'ndeki maliyet, Kasım 2026 liste fiyatları varsayımıyla hesaplanan **tahmindir**
  (`js/03-asistan.js` `FIYAT_USD_MTOK`). Gemini ücretsiz katmanda 0 $ gösterilir; faturalı Gemini projesinde gerçek
  maliyet farklıdır.
- **Windows paketi bir Windows makinesinde çalıştırılmadı.** Yalnız statik olarak denetlendi (`windows-denetim.py`); ilk Windows kurulumunda denenmeli:
  - kısayolun açılması,
  - OneDrive masaüstü,
  - Türkçe karakterli kullanıcı klasörü,
  - SmartScreen uyarısı.
- Gerçek mesajlaşma uygulamasıyla bağlantı yoktur; Müşteri Ekranı bir benzetimdir.
- Örnek veride tarih kaydırması yalnız tarih alanlarına uygulanır; mesaj metinleri ve özetlerdeki tarih ve gün adları ("20 Aralık pazar") kaymaz (sözleşme §6, kabul edildi).
- Sürükle-bırak HTML5 sürükleme olaylarıyla çalışır: masaüstü Chrome/Edge'de fareyle; dokunmatik ekranda sürükleme yoktur (⋯ menüsü kullanılır). Kart sütun içinde yeniden sıralanmaz (sıra öncelik ve son tarihe göredir). Geri al yalnız sürükle-bırak için ve 6 saniye sunulur; bu arada görevler başka yoldan değiştiyse geri alma reddedilir. ⋯ menüsündeki eylemlerde Geri al bildirimi yoktur (menüde "Geri al" eylemi vardır).
- Sistem güncellemesi bildirimi aynı klasörü açan başka pencerenin veritabanına yazdığı `sistemSurumu`'nu ancak yeniden açılışta görür (veritabanı açıkken diskten yeniden okunmaz); klasördeki HTML ise dakikada bir okunur.
- Görevler tek kullanıcılıdır: birim bir ekip değil etikettir; kim üstlendi, bildirim (SMS/e-posta) yoktur. "Bugün/Gecikti" bilgisayarın saatine göre hesaplanır.

# Esnaf Asistanı

**KOBİ'ler için işletmeye göre uyarlanabilir, yapay zeka destekli müşteri talep yönetimi asistanı (prototip)**

İTÜ İşletme ve Teknoloji Yönetimi Tezsiz Yüksek Lisans Programı · ITY530 Proje Yönetimi dönem projesi · Grup 9
Danışman: Doç. Dr. Ayberk Soyer

| Proje ekibi | Öğrenci no |
|---|---|
| Mehmet Zafer Önder | 417261144 |
| Mehmet Sait Erikel | 417261149 |
| Esra Dağ | 417261141 |

## Teslimler

| Belge | Dosya |
|---|---|
| Dönem raporu | [teslim/rapor/Esnaf_Asistani_Donem_Raporu.pdf](teslim/rapor/Esnaf_Asistani_Donem_Raporu.pdf) ([.docx](teslim/rapor/Esnaf_Asistani_Donem_Raporu.docx)) |
| Final sunumu | [teslim/sunum/Esnaf_Asistani_Sunum.pdf](teslim/sunum/Esnaf_Asistani_Sunum.pdf) ([.pptx](teslim/sunum/Esnaf_Asistani_Sunum.pptx)) |
| Uygulama (tek dosya) | [esnafasistani.html](esnafasistani.html) |
| Proje özeti, kapsam ve karar kaydı | [PROJE_OZETI.md](PROJE_OZETI.md) |

## 12 Aralık 2026 güncellemesi

[Doğrulama eki](teslim/Esnaf_Asistani_Dogrulama.html) ve [üç sayfalık PDF](teslim/Esnaf_Asistani_Dogrulama.pdf) mevcut raporu ve sunumu tamamlar. [İnceleme](TESLIM_INCELEMESI.md) ilk teslimdeki bulguları ve 0.4.5 kontrollerini ayırır. Müşteri ekranı bir simülasyondur.

1. [Demo senaryosu](veri/demo-senaryosu.md) için ayrı bir klasör kullanın. Prova hedefi 170 saniye anlatım ve 10 saniye geçiştir.
2. Gerçek ölçümde başlangıç profillerini kullanın. Öğrenmeyi kapatın. Aynı sağlayıcı, model, sürüm ve ayarlarla Admin → Test Ölçümü bölümünde pastane ve butiği sınırlama olmadan ayrı çalıştırın. Her sonuçtan **JSON İndir** ile ölçüm kaydını alın.
3. Doğrulama ekinde **İki ölçüm dosyası seç** ile aynı turdaki iki kaydı açın. Denemeler ve eksik setler kabul edilmez. Dosya içeriği yerel olarak kontrol edilir. Kaynağı, ölçüm turunu ve yedek model kullanımını ayrıca doğrulayın.
4. [Süre deneyinin](veri/elle-isleme-deneyi.md) 20 çift süresini saniye cinsinden girin. Sayfayı yenilemeden PDF olarak yazdırın. G1 ve G2 için ayrı çıktı alın, ham kayıtları koruyun.

## Uygulama ne yapar?

Küçük bir işletmeye (pastane, butik, kuaför...) mesajla gelen talepleri yapay zeka türüne göre ayırır: sipariş, soru, şikayet, iade ve işletmeye özgü türler. Asistan sipariş bilgilerini (ürün, adet, tarih, saat...) çıkarır, eksik bilgiyi bulur ve işletmenin üslubunda bir cevap önerir. İşin sonrası da izlenir:

1. **Gelen Talepler:** talepler türe göre gruplanır. Yanıt bekleyen, aktarım bekleyen, bilgi bekleyen ve geciken işler üstteki özet kartlarında görünür.
2. **Onay:** müşteriye hiçbir mesaj esnaf onaylamadan gitmez.
3. **Birime aktarım:** cevap gönderildikten ve işletme profilinde zorunlu işaretlenen bilgiler (ör. siparişte tarih ve saat) alındıktan sonra iş ilgili birime aktarılır (ör. sipariş → üretim mutfağı).
4. **Görevler panosu (kanban):** kartlar Bekliyor / Yapılıyor / Tamamlandı sütunları arasında ve birimler arasında sürüklenerek taşınır. Gecikenler işaretlenir.
5. **Müşteri durum bildirimleri:** iş başlayınca ("siparişiniz hazırlanmaya başladı") ve bitince ("siparişiniz hazır") müşteriye mesaj önerilir. Metinler işletmeye ve talep türüne göre profilden ayarlanır, esnaf onayıyla gider.

Yeni bir işletme, kod değiştirmeden yalnız **İşletme Profili** doldurularak eklenir. Profilde katalog, talep türleri, birimler, toplanacak bilgiler, sık sorulan sorular, kurallar ve bildirim metinleri tanımlanır.

**Teknik özet:**
- Sunucusuz tek HTML dosyası; yalnız Chrome ve Edge'de çalışır (File System Access API).
- Veriler kullanıcının seçtiği klasördeki JSON dosyasında durur.
- Yapay zeka sağlayıcısı Admin ekranından seçilir: Google Gemini (varsayılan) ya da Anthropic Claude. Çıktı yapılandırılmış JSON'dur.
- API anahtarı HTML'e gömülmez; veritabanı klasöründeki ayrı bir dosyada durur.
- Örnek verilerdeki bütün müşteri bilgileri uydurmadır (KVKK).

## Klasörler

```
kaynak/     uygulama kaynağı (HTML/CSS/JS), build.py, tarayıcı testleri (kaynak/test)
veri/       işletme profilleri, örnek konuşmalar, etiketli test seti, gereksinimler, demo senaryosu, veri sözleşmesi
yonetim/    WBS, CPM ve Gantt, bütçe, RACI, risk kaydı, zaman kaydı, durum raporları
teslim/     dönem raporu ve final sunumu (üretici betikleriyle)
kurulum/    Mac başlatıcısı ve Windows paketi
```

## Çalıştırma

- **Mac:** masaüstünde `KobiYapayZekaProjesi` klasörü oluşturun ve `esnafasistani.html` dosyasını içine koyun. Sonra `kurulum/Esnaf Asistani.command` dosyasını açın.
- **Windows:** `kurulum/Windows/` klasöründeki `Esnaf Asistani Kurulum.bat` dosyasını çalıştırın. Ayrıntılar `OKUBENI-Windows.txt` dosyasında.
- **İlk açılışta:**
  1. Veritabanı klasörünü seçin.
  2. Admin ekranında Gemini ya da Claude API anahtarını girin.
  3. İsterseniz örnek verileri yükleyin.

Uygulama ve test ayrıntıları için: [kaynak/README.md](kaynak/README.md).

## Geliştirme

```
python3 kaynak/build.py --yerel           # kök HTML ve Windows paketi
(cd kaynak/test && npm install && npm test -- --agsiz)  # tarayıcı testleri
.venv/bin/python yonetim/cpm.py          # zaman planı tabloları ve Gantt
.venv/bin/python teslim/rapor/uret.py    # rapor .docx + .pdf
.venv/bin/python teslim/sunum/uret.py    # sunum .pptx + .pdf
```

Python belgeleri için sanal ortamda `python-docx`, `python-pptx`, `matplotlib`, `openpyxl` ve `pymupdf` gerekir.

## Notlar

- Raporun gerçekleşen bölümleri (zaman kaydı, ölçüm sonuçları) projenin gerçek kayıtlarına dayanır. Henüz oluşmamış veriler belgelerde "doldurulacak" olarak işaretlidir.
- Prototip yapay zeka destekli geliştirme araçlarıyla geliştirilmiştir.

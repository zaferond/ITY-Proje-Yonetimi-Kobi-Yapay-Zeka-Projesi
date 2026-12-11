# Esnaf Asistanı: Gereksinimler

Sürüm 2 · 03.12.2026 (birimler ve görev takibi eklendi: İG-19–İG-26) · Sürüm 1 · 02.12.2026 · Hazırlayan: analist (WBS 2) · Kaynak: `PROJE_OZETI.md` §2–5, §10, `veri/VERI_SOZLESMESI.md`

> Bu belge planlama aşamasında yazılmıştır. Esnaf görüşmeleri (faaliyet B) henüz yapılmadı; görüşme bulguları geldiğinde "Görüşme kaynaklı değişiklikler" bölümüne işlenecek. Hedef sayılar (süre, maliyet) aksi yazılmadıkça **varsayımdır**.

## 1. Paydaşlar

| Paydaş | Beklenti |
|---|---|
| Esnaf (işletme sahibi/çalışanı) | Mesajları tek yerde görmek, hızlı ve doğru cevap vermek, sipariş kaçırmamak, son sözün kendisinde olması |
| İşletme birimleri (mutfak, paketleme/teslimat, depo, kargo, kasa) | Kendilerine devredilen işi, son tarihiyle birlikte tek listede görmek; işi bitirince sonraki birime aktarmak |
| Müşteri | Hızlı, doğru, işletmenin kurallarına uygun cevap |
| Proje ekibi ve ders danışmanı | Uyarlanabilirliğin ölçülebilir kanıtı (KPI), çalışan demo |

## 2. İşlevsel gereksinimler (İG)

| No | Gereksinim | Kabul ölçütü | Öncelik |
|---|---|---|---|
| İG-01 | Müşteri ekranında (WhatsApp benzeri) müşteri seçilip onun adına mesaj gönderilebilir. | Gönderilen mesaj `mesajlar[]`'a `yon: "gelen"`, doğru `profilId`/`musteriId` ve ISO zamanla kaydedilir; ekranda balon olarak görünür. | Zorunlu |
| İG-02 | Her gelen mesaj, aktif profilin talep türlerinden birine sınıflandırılır. | Etiketli test setinde sınıflandırma doğruluğu ≥ %85 (her profil ayrı ve toplam raporlanır). | Zorunlu |
| İG-03 | Mesajdan standart alanlar (`urun`, `adet`, `tarih`, `saat`) ve profile özel alanlar çıkarılır; bilinmeyen değer `null`. | Test setinde bilgi çıkarma doğruluğu ≥ %80 (sözleşme §5 kuralı). | Zorunlu |
| İG-04 | Göreli tarihler ("yarın", "cumartesi", "haftaya salı") mesaj zamanına göre `YYYY-MM-DD` olarak çözülür. | Test setindeki tarih etiketli 21 örnekte tarih alanı ayrıca raporlanır; hedef ≥ %90 (varsayım). | Zorunlu |
| İG-05 | Talep türü için zorunlu olup mesajda bulunmayan alanlar "eksik bilgi" olarak gösterilir. | Demo mesajında "Teslim saati" eksik uyarısı çıkar; test setinde `eksik_bilgiler` ile uyum bilgi amaçlı raporlanır. | Zorunlu |
| İG-06 | Profilin tonunda ve yalnız profildeki bilgiye dayanan bir cevap önerisi üretilir; profilde olmayan bilgi için "kontrol edip dönüyoruz" denir. | 20 önerinin elle incelemesinde uydurma fiyat/ürün/söz sayısı 0; ton uyumu 20/20 (inceleme formu: elle işleme deneyi §6). | Zorunlu |
| İG-07 | Her talebe aciliyet (`dusuk`/`orta`/`yuksek`) atanır ve listede renkle gösterilir. | Şikayet ve 48 saatten yakın tarihli siparişler en az `orta` görünür (gözlem). | Önemli |
| İG-08 | Gelen talepler ekranı türe göre gruplu liste ve sayıları; her satırda müşteri, özet, eksik bilgi uyarısı, aciliyet, durum gösterir. Üstte aksiyon özeti: yanıt bekleyen, aktarım bekleyen, birimlerde açık iş, geciken. | Örnek verilerle açıldığında iki profilde de 6'şar talep, doğru gruplarda ve sayılarla görünür; aksiyon özeti sayıları `veri/denetle.py` görev tablosuyla aynıdır. | Zorunlu |
| İG-09 | Talep detayında sohbet geçmişi, düzenlenebilir çıkarılan bilgiler ve düzenlenebilir cevap önerisi bulunur. | Esnaf alan ve cevap metnini değiştirip kaydedebilir; değişiklik veritabanına yazılır. | Zorunlu |
| İG-10 | Müşteriye giden mesaj yalnız esnafın "Onayla ve gönder" eylemiyle oluşur. | Onay olmadan `yon: "giden"` mesaj oluşmaz (kod incelemesi + tarayıcı testi); onaylanan cevap müşteri ekranında görünür. | Zorunlu |
| İG-11 | Talep durumu Yeni → Yanıtlandı → İşlemde → Tamamlandı akışını izler (sözleşme §3 durum kuralları). | Onayla gönderilen talep açık görevi yoksa "Yanıtlandı", varsa "İşlemde" olur; birime aktarılan talep "İşlemde"; son açık görevi kapanan talep "Tamamlandı"; müşteri yeni mesaj yazınca talep "Yeni"ye döner, görevleri sürer; her geçişte `guncelleme` yenilenir. | Zorunlu |
| İG-12 | İşletme profili ekranında katalog, SSS, kurallar, talep türleri (varsayılan birimleriyle), birimler, ton, imza, çalışma saatleri ve toplanacak bilgiler eklenir/düzenlenir/silinir. | 5 çekirdek tür silinemez; kod alanları ASCII doğrulanır; kayıt sonrası asistan yeni profili kullanır. | Zorunlu |
| İG-13 | Birden çok profil arasında profil seçiciyle geçiş yapılır; her profil kendi müşteri ve talepleriyle çalışır. | Pastane ↔ butik geçişinde liste ve müşteri ekranı ilgili profile göre değişir. | Zorunlu |
| İG-14 | Yeni işletme profili kod değişikliği olmadan oluşturulup hemen kullanılır. | Kuaför profili kronometreyle < 15 dk'da girilir, ilk mesaj doğru türe (randevu) ayrılır; kod değişikliği 0. | Zorunlu |
| İG-15 | Yeni veritabanı "örnek verilerle" kurulabilir (`veri/profiller/*.json`, `veri/ornek-konusmalar.json`); örnek tarihler yükleme gününe tam gün kaydırılır (sözleşme §6). | API anahtarı girilmeden panel ve Görevler dolu açılır; `ai.model = "ornek-veri"` talepler işaretli görünür; en son örnek mesaj dünün tarihini taşır; Görevler'de en az 1 "Gecikti" ve 1 "Bugün" kartı, listede en az 1 "Aktarım bekliyor" talep görünür. | Önemli |
| İG-16 | Admin > Test Ölçümü, gömülü test setini çalıştırıp sözleşme §5 kurallarıyla doğrulukları hesaplar ve `olcumler[]`'e kaydeder. | Sonuç ekranı ve kayıt; örnek bazında beklenen/bulunan tür, doğru/beklenen alan, süre. | Zorunlu |
| İG-17 | Admin ekranında API anahtarı girilir; yedek alınır ve geri yüklenir. | Anahtar `anahtar.json`'a yazılır, yedeğe girmez; geri yükleme sonrası veriler aynı. | Zorunlu |
| İG-18 | Yapay zeka çağrısı başarısız olursa mesaj kaybolmaz; talep "işlenemedi" olarak işaretlenir ve yeniden denenebilir. | İnternet kapalıyken gönderilen mesaj kayıtlıdır; bağlantı gelince "Yeniden dene" ile işlenir. | Önemli |
| İG-19 | **Birim tanımlama:** Profilde işletmenin işi devrettiği birimler (kod, ad, açıklama) tanımlanır; her talep türüne varsayılan birim atanır ya da "aktarım gerekmez" (boş) bırakılır. | Profil ekranında birim eklenir/düzenlenir/silinir; kod ASCII ve profil içinde benzersiz; en az 2 birim; görevi olan birim silinmek istenirse uyarı verilir. Kuaför profilinde 2 birim ve `randevu → resepsiyon` eşlemesi kurulum süresine dahil girilir. Birimsiz eski profil "Genel" birimiyle açılır. | Zorunlu |
| İG-20 | **Talebi birime aktarma:** Talep detayında "Birime aktar" ile talepten görev açılır; birim türün varsayılanıyla önerilir, esnaf değiştirebilir; başlık, son tarih/saat ve öncelik talep bilgilerinden önerilir ve düzenlenebilir. | Pastane siparişinde öneri "Üretim Mutfağı" gelir; görev `gorevler[]`'e yazılır, talebin `gorevIdleri`'ne eklenir, talep "İşlemde" olur, `gunluk`'e `gorev-olusturuldu` düşer. Yapay zeka birim seçmez (eşleme profilden). | Zorunlu |
| İG-21 | **Görev panosu:** Görevler ekranında birim bazlı pano (Bekliyor / Yapılıyor / Tamamlandı); her kartta iş, müşteri, son tarih, öncelik ve talebe bağlantı; "Başla", "Tamamla", "İptal", not ekleme. | Birim filtresi ile yalnız o birimin kartları görünür; "Başla" kartı Yapılıyor'a, "Tamamla" Tamamlandı'ya taşır; her işlem `gecmis`'e ve `gunluk`'e yazılır; karttan talep detayına geçilir. | Zorunlu |
| İG-22 | **Birimden birime aktarma:** Görev "Tamamla ve aktar" ile başka birime devredilir (ör. mutfak → paketleme/teslimat). | Eski görev "Tamamlandı" (yanlış birimse "İptal") olur, hedef birimde `oncekiGorevId` dolu yeni görev açılır; ikisi de talebin `gorevIdleri`'nde; kartta önceki birim görünür; talep "İşlemde" kalır. | Zorunlu |
| İG-23 | **Gecikme uyarısı:** Son tarihi (ve varsa saati) geçmiş, kapanmamış görev "Gecikti", son tarihi bugün olan "Bugün" diye işaretlenir; geciken iş sayısı talepler ekranındaki aksiyon özetinde görünür. | Örnek veride `g-000007` (Paketleme ve Teslimat, yapılıyor) "Gecikti", `g-000006` (Kargo, bekliyor) "Bugün" görünür; tamamlanan görevde uyarı yoktur. | Zorunlu |
| İG-24 | **"Aktarım bekliyor" uyarısı:** Durumu "Yanıtlandı" olan, türünün varsayılan birimi tanımlı ve hiç görevi olmayan talep listede ve aksiyon özetinde "Aktarım bekliyor" diye işaretlenir. | Örnek veride `t-000005` (pastane sipariş) ve `t-000006` (butik iade) işaretli; `t-000002` (soru, birimsiz tür) işaretsiz; aktarım yapılınca işaret kalkar. | Zorunlu |
| İG-25 | **Tamamlanma ve müşteriye haber:** Talebin son açık görevi kapanınca (en az biri tamamlandıysa) talep "Tamamlandı" olur ve esnafa "Müşteriye haber ver" önerilir; bildirim de yalnız esnaf onayıyla gönderilir. | Demo Adım 2'de paketleme görevi tamamlanınca talep "Tamamlandı" olur; onaylanan "siparişiniz hazır" mesajı müşteri telefonunda görünür; onaysız giden mesaj oluşmaz (İG-10). | Zorunlu |
| İG-26 | **Mesaj sırası:** Sohbet görünümlerinde (müşteri telefonu, talep detayı) mesajlar eskiden yeniye sıralanır, en yeni mesaj altta (WhatsApp gibi); sıralama `zaman` artan, eşitlikte dizideki sıra. | Örnek verilerle kurulan veritabanına yeni mesaj yazıldığında mesaj sohbetin en altında görünür; örnek mesajların hiçbiri yeni mesajın altına düşmez (tarih kaydırma, İG-15). | Zorunlu |

## 3. İşlevsel olmayan gereksinimler (İOG)

| No | Gereksinim | Kabul ölçütü |
|---|---|---|
| İOG-01 | Yerel çalışma: tek HTML dosyası, sunucu yok, Chrome/Edge. | `esnafasistani.html` çift tıklamayla açılır, masaüstü klasörüyle çalışır. |
| İOG-02 | Güvenlik: ağ izni yalnız iki yapay zeka sağlayıcısına (`https://generativelanguage.googleapis.com`, `https://api.anthropic.com`; karar 03.12.2026); API anahtarı HTML'e gömülmez. | CSP `connect-src` yalnız bu iki adres; derlenen HTML'de `sk-ant` ve `AIza` geçmez; `anahtar.json` yedek klasörüne kopyalanmaz. |
| İOG-03 | KVKK: yalnız uydurma/anonim müşteri verisi. | `veri/` altındaki tüm mesajlar uydurma; telefon, açık adres, IBAN yok (denetim: `veri/denetle.py` + elle okuma). |
| İOG-04 | Yanıt süresi: mesaj başına yapay zeka işleme süresi kabul edilebilir olmalı. | Test ölçümünde medyan ≤ 10 sn (varsayım; ilk ölçümden sonra gözden geçirilir). |
| İOG-05 | Maliyet: API harcaması düşük tutarda kalmalı. | Test ölçümü başına toplam token kaydedilir; birim fiyat varsayımıyla tutar bütçe tablosunda raporlanır. |
| İOG-06 | Kullanılabilirlik: esnaf bir talebi listeden açıp onaylamayı ≤ 3 tıklamada yapar; arayüz Türkçe. | Demo akışında sayım. |
| İOG-07 | Güvenilirlik: değişiklikler otomatik kaydedilir, düzenli yedek alınır. | Tarayıcı kapatılıp açıldığında son onaylanan cevap yerinde. |
| İOG-08 | Uyarlanabilirlik: profil yapısı veri sözleşmesine uyar; sektöre özel türler ve alanlar eklenebilir. | Pastane, butik ve kuaför profilleri aynı kodla çalışır. |
| İOG-09 | Görünüm: Kaynak Yönetimi V2.0.0 teması (açık/koyu), demo için iki bölmeli düzen. | Görsel karşılaştırma ekran görüntüsü. |
| İOG-10 | Dil kalitesi: Türkçe karakterler ve imla doğru; cevaplar profil tonunda. | Elle inceleme (İG-06 formu). |

## 4. Kullanıcı hikayeleri

### Esnaf

| No | Hikaye | Kabul | İlgili İG |
|---|---|---|---|
| E-1 | Bir esnaf olarak gelen tüm talepleri türe göre gruplu görmek istiyorum, böylece önce siparişlere ve şikayetlere bakabilirim. | Gruplar ve sayılar görünür. | İG-08 |
| E-2 | Bir esnaf olarak mesajdaki ürün, tarih ve adetin otomatik çıkarılmasını istiyorum, böylece yeniden okumak zorunda kalmam. | Detayda alanlar dolu gelir. | İG-03, İG-04 |
| E-3 | Bir esnaf olarak eksik bilgiyi (ör. teslim saati) hemen görmek istiyorum, böylece eksik bilgiyle sipariş almam. | Eksik bilgi uyarısı. | İG-05 |
| E-4 | Bir esnaf olarak kurallarıma ve üslubuma uygun hazır bir cevap istiyorum, ama göndermeden önce düzeltebilmeliyim. | Düzenlenebilir öneri, onaysız gönderim yok. | İG-06, İG-09, İG-10 |
| E-5 | Bir esnaf olarak hangi talebin hangi durumda olduğunu görmek istiyorum, böylece hiçbir siparişi unutmam. | Yeni/Yanıtlandı/İşlemde/Tamamlandı. | İG-11 |
| E-8 | Bir esnaf olarak yanıtladığım siparişi tek tıkla mutfağa (ilgili birime) aktarmak istiyorum, böylece iş sözlü talimatta kaybolmaz. | "Birime aktar", varsayılan birim önerisi. | İG-19, İG-20 |
| E-9 | Bir birim çalışanı (ör. mutfak) olarak bana devredilen işleri son tarihleriyle tek panoda görmek ve bitince sonraki birime (paketleme/teslimat) aktarmak istiyorum. | Birim bazlı pano, "Tamamla ve aktar". | İG-21, İG-22 |
| E-10 | Bir esnaf olarak geciken ve yanıtlanıp hiçbir birime iletilmemiş işleri kendiliğinden görmek istiyorum, böylece yanıt sonrası hiçbir iş unutulmaz. | "Gecikti", "Bugün", "Aktarım bekliyor" işaretleri. | İG-23, İG-24 |
| E-6 | Bir esnaf olarak katalog, SSS ve kurallarımı kod bilmeden kendim girmek istiyorum. | Profil ekranı, 15 dk altında kurulum. | İG-12, İG-14 |
| E-7 | Bir esnaf olarak müşteri mesajlarımın gereksiz yere dışarı gitmediğinden emin olmak istiyorum. | Tek ağ adresi, anahtar ayrı dosyada. | İOG-02, İOG-03 |

### Müşteri

| No | Hikaye | Kabul | İlgili İG |
|---|---|---|---|
| M-1 | Bir müşteri olarak alıştığım gibi mesajla sipariş vermek istiyorum. | Müşteri ekranından serbest metin. | İG-01 |
| M-2 | Bir müşteri olarak eksik bıraktığım bilgi bana sorulsun istiyorum, böylece siparişim yanlış hazırlanmaz. | Cevap önerisi eksik alanı sorar. | İG-05, İG-06 |
| M-3 | Bir müşteri olarak işletmenin gerçek kurallarına (iade süresi, sipariş süresi) uygun cevap almak istiyorum. | Cevapta profil kuralı geçer, uydurma bilgi yok. | İG-06 |
| M-4 | Bir müşteri olarak siparişim hazır olduğunda haber almak istiyorum, böylece boşuna sormam. | Son görev bitince esnafın onayladığı "siparişiniz hazır" mesajı. | İG-25 |
| M-5 | Bir müşteri olarak sohbeti alıştığım düzende (en yeni mesaj altta) görmek istiyorum. | Mesaj sırası. | İG-26 |

## 5. KPI izlenebilirlik tablosu

| KPI (PROJE_OZETI §10) | Hedef | Gereksinimler | Veri / araç | Ölçüm yöntemi | Sorumlu |
|---|---|---|---|---|---|
| Talep sınıflandırma doğruluğu | ≥ %85 | İG-02, İG-16 | `veri/test-seti/pastane.json` (34), `butik.json` (35) | Admin > Test Ölçümü; `tur` eşleşen / tüm örnek | Geliştirici + Analist |
| Bilgi çıkarma doğruluğu | ≥ %80 | İG-03, İG-04, İG-16 | Aynı test seti; 80 etiketli alan (pastane 48, butik 32) | Doğru alan / beklenen alan (sözleşme §5) | Geliştirici + Analist |
| Yeni işletme kurulum süresi | < 15 dk | İG-12, İG-14, İG-19 | `veri/profiller/kuafor-taslak.json` | Kronometre: profil ekranı açılışından ilk mesajın doğru sınıflanmasına kadar (`veri/demo-senaryosu.md` §6) | Analist |
| Yeni işletme için kod değişikliği | 0 | İG-14, İOG-08 | Kaynak kod | Kuaför kurulumu öncesi/sonrası `kaynak/` farkı (dosya karşılaştırma) | Geliştirici |
| İşleme süresi: elle ve asistanla | Asistanla ≥ %50 daha hızlı | İG-03, İG-06, İG-09, İG-10 | Test setinden 20 mesaj | `veri/elle-isleme-deneyi.md` protokolü | Analist (uygulayan: proje yöneticisi önerilir) |
| Süre kullanım | ≤ 1 | – | `yonetim/zaman-kaydi.xlsx` | Gerçekleşen / planlanan süre | Proje yöneticisi |
| Bütçe kullanım | ≤ 1 | İOG-05 | Zaman kaydı + ölçüm token kayıtları | Gerçekleşen / planlanan maliyet | Proje yöneticisi |
| (KPI değil) Yanıt sonrası unutulan iş | Örnek veride ve demoda her açık iş görünür | İG-19–İG-25 | `veri/ornek-konusmalar.json` görevleri, `veri/denetle.py` görev tablosu | Tarayıcı testi: örnek veride "Gecikti", "Bugün", "Aktarım bekliyor" sayıları denetim tablosuyla aynı; demo Adım 2 akışı uçtan uca çalışır | Geliştirici + Analist |

## 6. Görüşme kaynaklı değişiklikler

[doldurulacak: esnaf görüşmeleri yapıldıktan sonra, `veri/esnaf-gorusme-kilavuzu.md` sonuç tablosundaki her bulgu için hangi gereksinimin eklendiği/değiştiği yazılır.]

---

## Ek A. Test seti etiketleme kuralları

Test setleri (`veri/test-seti/*.json`) aşağıdaki kurallarla etiketlenmiştir; yapay zeka istemi (prompt) ve elle işleme deneyi aynı kuralları kullanmalıdır.

1. **Tür önceliği:** Mesajda ürün/hizmet sorunu bildirimi (kusur, eksik, gecikme, cevapsız kalma) varsa tür `sikayet`'tir; para iadesi veya değişim istense bile. Sorun bildirmeden iptal veya iade isteniyorsa `iade`.
2. **Satın alma niyeti:** Belirli bir ürün için tarih veya stok soran mesajlar ("yarına yetişir mi", "M bedeni var mı, almak istiyorum") `siparis`'tir. Ürün belirsizse ("bu elbise hala var mı") `soru`.
3. **Butik:** Aynı modelin başka beden **veya rengiyle** değiştirme isteği `beden_degisimi`'dir.
4. **Pastane:** Tadım randevusu alma, değiştirme ve iptal `tadim_randevusu`'dur.
5. **İki istek:** Sipariş + soru içeren mesaj `siparis`; aynı türden iki soru `soru`.
6. **`beklenen.bilgiler`** yalnız ölçülen standart alanları içerir: `urun`, `adet`, `tarih`. Mesajda olmayan alan yazılmaz.
7. **`urun`:** Katalogdaki tam ad. Ürün genel bir sözcükle anılıyorsa ("pasta", "pantolon") ve katalogda tek karşılığı yoksa yazılmaz. Katalog dışı ürün müşterinin yazdığı adla yazılır (bilinçli tek örnek: `pastane-34` "Makaron").
8. **Birden çok ürün:** `urun` ve `adet` ilk anılan ürüne göre yazılır.
9. **`adet`:** Sayı açıkça yazılmışsa o sayı. Siparişte sayı yoksa ve tekil ürün isteniyorsa 1 ("15 kişilik pasta" → `adet: 1`). Şikayet, iade ve sorularda sayı yazılmamışsa alan yazılmaz.
10. **`tarih`:** Yalnız talebin konusu olan, mesaj tarihinden sonraki teslim/randevu günü (iptal edilen siparişin teslim günü dahil). Geçmiş tarihler ("dün aldığım", "pazartesi aldığım") ve varsayımsal tarihler ("cumadan alsam") yazılmaz.
11. **Göreli tarih çözümü:** "yarın" = +1 gün; "cumartesi" = mesaj gününden sonraki ilk cumartesi; "haftaya salı" = bir sonraki takvim haftasının (pazartesi başlangıçlı) salısı; "12 Aralık cumartesi" gibi açık tarih gün adından önce gelir. Denetim `veri/denetle.py` ile yapılır.
12. **`eksik_bilgiler`:** Profilde bu tür için `zorunlu: true` olup mesajda bulunmayan alanlar, profildeki sırayla. Belirsiz saat ifadeleri ("öğleden sonra") eksik sayılır; "5 gibi", "akşam 7 gibi" verilmiş sayılır.
13. **Zorluk:** `kolay` = tek, açık istek; `orta` = göreli tarih, dolaylı ürün adı veya kural çatışması; `zor` = kısaltma/yazım hatası/emoji ağırlıklı, belirsiz, birden çok istek veya tür sınırında.

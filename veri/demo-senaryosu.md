# Demo Senaryosu (yaklaşık 3 dk)

Sürüm 4 · 12.12.2026 · Uygulama 0.4.5 · İlk adımda müşteri ekranının bir simülasyon olduğunu söyleyin. Ana akışta 1, 2, 4 ve 5. adımları izleyin. Butik örneğini soru-cevaba ayırın. Bu süreler prova hedefidir.

Sürüm 3 · 10.12.2026 (aktarım koşulu: saat alınmadan sipariş birime aktarılamaz; Adım 2'ye müşterinin saati yazdığı ara adım eklendi) · Sürüm 2 · 03.12.2026 (birime aktarım ve görev takibi adımı eklendi; adımlar 3 dakikaya sığacak biçimde kısaltıldı) · Sürüm 1 · 02.12.2026 · Kaynak: `PROJE_OZETI.md` §3 ve §12, `veri/VERI_SOZLESMESI.md` §3, §6, §7
Sunum tarihi: [doldurulacak] · Sunucu (ekran başındaki kişi): [doldurulacak] · Anlatan: [doldurulacak]

| Adım | İçerik | Süre |
|---|---|---|
| 1 | Pastane: sipariş mesajı → talep → cevap onayı | ≈ 45 sn |
| 2 | Pastane: "Bilgi bekleniyor: Saat" → müşteri saati yazar → teyit cevabı → birime aktar → Görevler panosu → mutfak → paketleme/teslimat → talep tamamlandı → müşteriye "hazır" bildirimi | ≈ 60 sn |
| 3 | Butik iadesi (soru-cevap için yedek) | ana akış dışında |
| 4 | Kuaför taslağında birim eşlemesi ve ilk mesaj | ≈ 55 sn |
| 5 | Kapanış | ≈ 10 sn |
| | **Toplam** | **170 sn anlatım + 10 sn geçiş payı** |

## 0. Demo öncesi hazırlık (sunumdan 30 dk önce)

| # | Kontrol | Tamam |
|---|---|---|
| 1 | Yalnızca demoya ayrılmış boş klasörde **sunum günü** örnek verilerle kurulmuş `veritabani.json` var (örnek tarihler yükleme gününe kaydırılır, sözleşme §6); aynı dosyanın yedeği `yedek/` altında ve USB bellekte. Prova sonrası veritabanı bu temiz kopyadan geri yüklenir (provada açılan görev kartları demoda görünmesin). | ☐ |
| 2 | Öğrenme kapalı. Admin ekranında API anahtarı girili, bir deneme mesajı işlendi (internet ve anahtar çalışıyor). | ☐ |
| 3 | **Tarih kontrolü:** Adım 1'deki "Cumartesi" sunum gününe göre çözülür. Sunum günü Perşembe veya daha erkense mesaj olduğu gibi kullanılır; **Cuma veya Cumartesi ise** kural gereği (en az 2 gün önceden) asistan "yetişmez" der. Bu durumda Adım 1 metninde "Cumartesi" yerine **"Pazar"** (Cuma sunumu) ya da açık tarih (ör. "27 Aralık Pazar") kullanılır. | ☐ |
| 4 | Sunum günü Pazartesi ise Adım 4 kuaför mesajındaki "yarın" Salı'ya düşer (sorun yok); sunum günü Pazar ise "yarın" Pazartesi (kuaför kapalı) olur, metindeki "yarın" yerine "salı" yazılır. | ☐ |
| 5 | **Görevler ekranı kontrolü:** Pastane profilinde Üretim Mutfağı'nda 1 bekleyen kart (Karamelli Fındıklı Pasta), Paketleme ve Teslimat'ta **"Gecikti"** rozetli 1 kart (Ataşehir ofis teslimatı); talepler listesinde Deniz K. siparişi **"Aktarım bekliyor"**. Butikte Kargo biriminde **"Bugün"** rozetli 1 kart. Görünmüyorsa veritabanı sunum günü yeniden kurulmamıştır (#1). | ☐ |
| 6 | Ekran ikiye bölünmüş: solda müşteri telefonu, sağda esnaf paneli; tarayıcı yakınlaştırma %110–125, koyu/açık tema salonun ışığına göre seçili. | ☐ |
| 7 | Aşağıdaki üç mesaj ve kuaför alanları bir metin dosyasında açık (kopyala-yapıştır için). | ☐ |
| 8 | Yedek demo videosu sunum dosyasında gömülü ve oynatılıyor (internetsiz denenmiş). | ☐ |
| 9 | Bildirimler kapalı (Rahatsız Etme), şarj takılı, gereksiz sekmeler kapalı. | ☐ |

## 1. Adım 1: Pastane profili, sipariş (≈ 45 sn)

**Profil:** Tarçın Sokak Pastanesi (`pastane`) · **Müşteri:** demo için müşteri ekranında eklenen yeni müşteri, ör. **Duygu A.** (uydurma). Örnek verideki müşteriler kullanılmaz: Zeynep A.'nın açık bir siparişi (işlemde) olduğu için yeni mesajı o talebe bağlanabilir ve akış karışır.

**Mesaj (müşteri ekranına yapıştır):**

```
Cumartesi 15 kişilik çikolatalı pasta istiyorum, üstüne 'İyi ki doğdun Ece' yazılsın.
```

**Beklenen sonuç:**

| Yer | Görünmesi gereken |
|---|---|
| Gelen talepler | Yeni satır, grup **Sipariş**, durum **Yeni**, eksik bilgi uyarısı (sarı) |
| Çıkarılan bilgiler | Ürün: Çikolatalı Yaş Pasta · Adet: 1 · Tarih: sunum gününden sonraki ilk cumartesi · Kişi sayısı: 15 · Pasta yazısı: İyi ki doğdun Ece |
| Eksik bilgi | **Teslim / randevu saati** |
| Cevap önerisi | Samimi ton; 12–15 kişilik boy (2.050 TL) bilgisi; teslim saatini ve gel-al/adrese teslim tercihini sorar; %30 kapora ile kesinleştiğini söyler; "Tarçın Sokak Pastanesi" imzası |

**Anlatım cümlesi:** "Asistan mesajı siparişe ayırdı, bilgileri çıkardı, teslim saatinin eksik olduğunu yakaladı. Ben onaylamadan müşteriye hiçbir şey gitmiyor." → **Onayla ve gönder** → cevap soldaki telefonda, sohbetin **en altında** belirir.

**Olası sorunlar ve yedek plan:**

| Sorun | Belirti | Yapılacak |
|---|---|---|
| Tarih kuralı tetiklenir | Cevap "2 gün önceden sipariş" uyarısı veriyor | Hazırlık #3 atlanmış demektir; avantaja çevir: "Asistan pastanenin kuralını uyguladı" de, devam et. |
| Saat eksik görünmüyor | Eksik bilgi boş | Detayda saat alanının boş olduğunu göster, cevabın saati sorduğunu vurgula. |
| Yanıt 15 sn'den uzun sürer | Yükleniyor göstergesi | Beklerken Görevler ekranındaki "Gecikti" kartını göster (Adım 2'nin anlatımını öne al); 30 sn'yi geçerse yedek videoya geç. |
| API/internet hatası | Hata mesajı | Yedek videonun 1. bölümüne geç; mesajın kaybolmadığını (işlenemedi durumu) göster. |

## 2. Adım 2: Birime aktarım ve görev takibi (≈ 60 sn)

Aynı talep üzerinde devam edilir. Not: gerçek hayatta bu adımlar günlere yayılır; demoda zaman sıkıştırılır ve bu bir cümleyle söylenir.

| # | Eylem (esnaf panelinde) | Beklenen görünüm | Süre |
|---|---|---|---|
| 2.0 | Adım 1'deki onaydan sonra talep detayına bak | Aktarım penceresi **açılmaz**; İş takibinde **"Bilgi bekleniyor: Saat"** uyarısı: saat alınmadan iş mutfağa aktarılamaz (profilde siparişte tarih ve saat zorunlu). | ≈ 4 sn |
| 2.1 | Müşteri ekranına ikinci mesajı yapıştır: `Saat 14:00'te gelip alırım.` → talep yeniden **Yeni**, saat dolar → kısa teyit cevabını **Onayla ve gönder** | Onaydan sonra **Birime aktar** penceresi kendiliğinden açılır: birim **Üretim Mutfağı** (profilde `siparis → mutfak` eşlemesi; yapay zeka seçmez), görev başlığı ("Çikolatalı Yaş Pasta, 15 kişilik…"), son tarih (cumartesi) ve saat 14:00 talepten dolu. **Aktar** → talep **İşlemde**. | ≈ 20 sn |
| 2.2 | **Görevler** ekranı → Üretim Mutfağı kartını **Yapılıyor** sütununa sürükle → açılan bildirimde **Gönder** | Kart Bekliyor'dan **Yapılıyor**'a geçer (kısa "Geri al" bildirimi). "Müşteriye haber ver: iş başladı" penceresi: "Merhaba Duygu, Çikolatalı Yaş Pasta siparişiniz hazırlanmaya başladı. Teslim zamanı: … saat 14:00…". Gönder → mesaj soldaki telefonda en altta. Panoda örnek verideki "Gecikti" rozetli teslimat kartı da görünür (anlatımda gösterilir). | ≈ 8 sn |
| 2.3 | Kartı üstteki **Paketleme ve Teslimat** birim çipine sürükle → onayda **"Bu birimdeki iş bitti, aktar"** (Enter) | Mutfak kartı **Tamamlandı**; Paketleme ve Teslimat'ta yeni kart **Bekliyor**, üzerinde önceki birim (Üretim Mutfağı) bilgisi. Talep hala **İşlemde**. | ≈ 10 sn |
| 2.4 | Yeni kartı **Tamamlandı** sütununa sürükle | Talebin son açık görevi kapandı → talep **Tamamlandı**; aynı ekranda **"Talep tamamlandı: müşteriye haber ver"** penceresi "siparişiniz hazır" metniyle açılır. (Paketleme kartı Yapılıyor'a alınsa da "iş başladı" ikinci kez sorulmaz.) | ≈ 7 sn |
| 2.5 | Pencerede **Gönder** | Soldaki telefonda, sohbetin en altında "siparişiniz hazır" mesajı belirir. Bildirimler de esnaf onayıyla gider; metinleri İşletme Profili › Müşteri bildirimleri'nden işletmeye göre değişir. | ≈ 5 sn |

**Beklenen bildirimler (pastane profilinin varsayılan sipariş şablonundan; esnaf pencerede düzenleyebilir; imza profildeki imzadır):**

```
Merhaba Duygu, Çikolatalı Yaş Pasta siparişiniz hazırlanmaya başladı. Teslim zamanı: <cumartesi tarihi> saat 14:00. Hazır olunca size haber vereceğiz.
```

```
Merhaba Duygu, Çikolatalı Yaş Pasta siparişiniz hazır. Teslim zamanı: <cumartesi tarihi> saat 14:00. Teşekkür ederiz.
```

**Anlatım cümlesi:** "Saat gelmeden sipariş mutfağa düşmüyor; eksik bilgiyle hazırlığa başlanmıyor. Cevap vermekle de iş bitmiyor. Sipariş mutfağa, oradan paketlemeye geçti; her birim kendi panosunu görüyor. Yanıtlanıp hiçbir birime iletilmeyen işi 'Aktarım bekliyor', süresi geçeni 'Gecikti' diye kendisi gösteriyor. Bu uyarı, varsayılan birimi tanımlı talepleri kapsıyor."

**Olası sorunlar ve yedek plan:**

| Sorun | Belirti | Yapılacak |
|---|---|---|
| "Birime aktar" görünmüyor | Düğme yok veya pasif | Talep onaylanmamış olabilir; önce Adım 1'deki onayı yap. Hala yoksa yedek videonun 2. bölümü. |
| Önerilen birim yanlış | Mutfak yerine başka birim | Listeden Üretim Mutfağı'nı elle seç: "Öneri profilden gelir, son söz esnafta." |
| Son tarih boş | Tarih alanı boş | Cumartesi tarihini elle gir (5 sn); talep bilgisindeki tarihin düzenlenebildiğini söyle. |
| "Müşteriye haber ver" önerisi çıkmaz | Talep tamamlandı ama öneri yok | Talep detayında cevap kutusuna bildirim metnini yapıştır, **Onayla ve gönder**. |
| Süre aşılıyor | Adım 2 > 60 sn | 2.3'ten sonra dur: "Paketleme kartı da aynı şekilde kapanınca talep tamamlanır ve müşteriye haber verilir" de, Adım 4'e geç. |

## 3. Yalnız soru-cevap için butik iadesi (≈ 25 sn)

**Profil seçiciden** Kumru Butik'e (`butik`) geç. **Müşteri:** demo için eklenen yeni müşteri (ör. "Merve T."; örnek verideki müşterilerin açık talepleri var).

**Mesaj:**

```
Merhaba, geçen hafta aldığım keten gömlek elbiseyi iade etmek istiyorum, üzerimde beklediğim gibi durmadı. Sipariş numaram KB-10415.
```

**Beklenen sonuç:**

| Yer | Görünmesi gereken |
|---|---|
| Gelen talepler | Grup **İade / iptal**, durum Yeni |
| Çıkarılan bilgiler | Ürün: Keten Gömlek Elbise · Sipariş no: KB-10415 · İade nedeni: beklendiği gibi durmadı |
| Eksik bilgi | Yok |
| Cevap önerisi | Kurumsal ton ("Sayın …", emoji yok); **14 gün** iade süresi; ürünün kullanılmamış, etiketli ve faturalı olması; anlaşmalı kargo iade kodu; para iadesinin ürün depoya ulaştıktan sonra **3 iş günü** içinde yapılacağı; "Kumru Butik Müşteri Hizmetleri" imzası |

**Anlatım cümlesi:** "Aynı çekirdek asistan, bu kez butiğin iade kuralını ve kurumsal üslubunu kullandı. Kodda hiçbir şey değişmedi, yalnız profil değişti." (Onay ve aktarım bu adımda gösterilmez; gerekirse "iade, Satış ve Kasa birimine gider" denir.)

**Olası sorunlar ve yedek plan:**

| Sorun | Belirti | Yapılacak |
|---|---|---|
| Tür "Beden / renk değişimi" çıkar | Yanlış grup | Detayda türü elle "İade" yap: "Son söz esnafta." |
| Cevap 14 gün kuralını anmaz | Kural yok | Profildeki kural satırını göster, cevabı elle tamamla. |
| Yedek mesaj (eksik bilgi göstermek istenirse) | – | `Merhaba, aldığım saten eteği iade etmek istiyorum, hiç giymedim.` → eksik: **Sipariş numarası**. |

## 4. Adım 4: Canlı uyarlama, kuaför profili (≈ 55 sn)

Kaynak: `veri/profiller/kuafor-taslak.json` (derlemeye girmez; değerler buradan elle girilir).

**Prova için kısaltılmış profil.** Sunumdan önce aşağıdaki alanları hazırlayın. Randevu türünde birimi boş bırakın. Canlı gösterimde bu hazırlığı açıklayıp Resepsiyon eşlemesini yapın ve ilk mesajı gönderin. Eşleme ve profil anlatımı için 25 saniye, mesaj ve sonucu için 30 saniye ayırın. Tam profil kurulumunu §6 uyarınca ayrı ölçün.

| Alan | Değer |
|---|---|
| Ad | Ayna Saç Tasarım |
| Sektör | Kuaför |
| Ton | samimi |
| İmza | Ayna Saç Tasarım |
| Çalışma saatleri | Salı–Pazar 10:00–20:00 (Pazartesi kapalı) |
| Katalog (2 satır) | Fön – 450 TL · Kadın Saç Kesimi – 900 TL |
| Birimler (2 satır) | `resepsiyon` – Resepsiyon · `salon` – Salon Ekibi |
| Talep türü (ekle) | kod `randevu`, ad "Randevu", açıklama "Yeni randevu alma veya değiştirme", varsayılan birim **Resepsiyon** |
| Kural (1 satır) | Pazartesi kapalıyız. |
| Toplanacak bilgiler | `hizmet` (Hizmet, tür: randevu, zorunlu) · `tarih` (Randevu tarihi, randevu, zorunlu) · `saat` (Randevu saati, randevu, zorunlu) |

**Mesaj:**

```
Merhaba yarın akşamüstü fön için yeriniz var mı? 6 gibi gelebilirim
```

**Beklenen sonuç:** Tür **Randevu** · Hizmet: Fön · Tarih: sunum gününün ertesi günü · Saat: 18:00 · Eksik bilgi yok · Cevap samimi tonda, fiyatı (450 TL) verir, müsaitliği "kontrol edip dönüyoruz" diye söz vermeden yanıtlar. Talep detayında "Birime aktar" önerisi **Resepsiyon** (gösterilmesi isteğe bağlı, zaman kalırsa).

**Anlatım cümlesi:** "Kuaförün hizmetlerini önceden girdik. Az önce randevuları Resepsiyon birimine bağladık. Bunu profil ekranından, kod değiştirmeden yaptık."

**Olası sorunlar ve yedek plan:**

| Sorun | Belirti | Yapılacak |
|---|---|---|
| Yanıt gecikir | 30 saniye içinde sonuç yok | Randevu türündeki birim eşlemesini göster ve video kaydına geç. |
| Profil kaydı hatası | Hata mesajı | Profil içe aktarma özelliği varsa `kuafor-taslak.json`'u içe aktar; yoksa yedek videonun 4. bölümü. |
| Tür "Soru" çıkar | Yanlış grup | Türü elle "Randevu" yap; talep türü açıklamasının önemini anlat. |

## 5. Kapanış (≈ 10 sn)

“Teslim saati gelince siparişi mutfağa aktardık. Aynı uygulamada kuaför randevusu resepsiyona yönlendi.”

Ölçümler hazırsa sonuç ekranında doğru tür ve alan sayılarını sırasıyla 69 ve 80 üzerinden gösterin. Kısmi sonuç veya deneme kullanmayın.

## 6. Kurulum süresi KPI ölçümü (demodan ayrı, hedef < 15 dk)

Demo 3 dakikaya sığmak zorunda olduğu için **"Yeni işletme kurulum süresi < 15 dk" KPI'ı demodan önce ayrı bir oturumda** ölçülür; demoda yalnız kısaltılmış sürüm gösterilir.

- Girilecek veri: `kuafor-taslak.json`'un tamamı (6 hizmet, 6 talep türü içinden 1 yeni tür, **2 birim ve 6 türün varsayılan birimi**, 3 SSS, 4 kural, 4 toplanacak bilgi, ton, imza, çalışma saatleri, tanıtım). Birim girişi için tahmini ek süre ≈ 1 dk (varsayım); 15 dk hedefi değişmez.
- Uygulayan: geliştirici olmayan bir ekip üyesi; taslak değerleri kağıt/ekran çıktısından okur (kopyala-yapıştır serbest, JSON içe aktarma **yasak**).
- Kronometre başlangıcı: "Yeni profil" düğmesine basış. Bitiş: profil kaydedilip ilk kuaför mesajı (§4'teki) **Randevu** olarak sınıflandığında ve talep detayının İş takibi bölümünde varsayılan birim **Resepsiyon** göründüğünde ("Önce müşteriye cevap verin… Resepsiyon birimine aktarılır").
- Kod değişikliği KPI'ı: ölçüm öncesi ve sonrası `kaynak/` klasörünün dosya özeti (ör. `shasum`) karşılaştırılır; fark 0 olmalı.

| Ölçüm | Tarih | Uygulayan | Süre (dk:sn) | İlk mesaj türü | Önerilen birim | Kod farkı | Not |
|---|---|---|---|---|---|---|---|
| 1 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| 2 (gerekirse) | | | | | | | |

## 7. Yedek video planı

| Bölüm | İçerik | Süre |
|---|---|---|
| 1 | Adım 1 akışı (mesaj → panel → detay → onay → telefon) | ~45 sn |
| 2 | Adım 2 bilgi bekleniyor → müşteri saati yazar → aktarım (mutfak → paketleme/teslimat → tamamlandı → "hazır" bildirimi) | ~60 sn |
| 4 | Adım 4 kuaför taslağında birim eşlemesi ve ilk mesaj | ~55 sn |
| 5 | Kapanış | ~10 sn |

Video, sunum gününden en az 1 gün önce, bu senaryonun birebir aynısıyla kaydedilir; kayıt tarihi ve sürümü sunum notuna yazılır.

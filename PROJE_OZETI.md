# Esnaf Asistanı

**KOBİ'ler İçin İşletmeye Göre Uyarlanabilir, Yapay Zeka Destekli Müşteri Talep Yönetimi Asistanı: Prototip Geliştirme Projesi**

İTÜ MBA · Proje Yönetimi dersi · Grup 9
Ekip: Mehmet Zafer Önder, Mehmet Sait Erikel, Esra Dağ

> *"Mesajlar dağınık, siparişler kayıpsız."*

---

## 1. Sorun

Küçük işletmelere (pastane, butik, kuaför vb.) müşteri talepleri WhatsApp, Instagram DM, telefon ve e-posta gibi dağınık kanallardan gelir. Bu yüzden:

- Siparişler gözden kaçar ya da unutulur,
- Müşteriye geç yanıt verilir,
- Eksik bilgiyle (tarih, adet, adres) sipariş alınır,
- Kim ne istedi, hangi talep ne durumda, takip edilemez.

## 2. Çözüm fikri

Tek bir çekirdek yapay zeka asistanı geliştirilir. Her işletme bu asistanı **kod değiştirmeden, yalnızca kendi bilgilerini girerek** şekillendirir.

Asistan gelen her müşteri mesajı için:

1. Talebi **sınıflandırır**: sipariş, soru, şikayet, iade, diğer
2. Bilgileri **çıkarır**: ürün, adet, tarih, müşteri, özel istek
3. **Eksik bilgiyi** belirtir: "teslim saati yok" gibi
4. İşletmenin kurallarına ve tonuna uygun bir **cevap önerir**

Cevabı **esnaf onaylar**. Asistan müşteriye kendi başına cevap göndermez. Böylece yanlış bilgi riski azalır ve son söz esnafta kalır.

### İşletmenin tanımladığı ayarlar (işletme profili)

| Ayar | Pastane örneği | Butik örneği |
|---|---|---|
| Ürün ve hizmet kataloğu | Pasta çeşitleri, fiyatlar | Ürünler, beden ve renk seçenekleri |
| Talep türleri | Özel sipariş, tadım randevusu | Sipariş, iade, beden değişimi |
| Sık sorulan sorular | "Glutensiz var mı?" | "Kargo kaç günde gelir?" |
| Kurallar | En az 2 gün önceden sipariş | 14 gün içinde iade |
| Konuşma tonu | Samimi | Kurumsal |
| Toplanacak bilgiler | Tarih, kişi sayısı, pasta yazısı | Beden, adres |

## 3. Sistem akışı ve ekranlar

```
[1] Müşteri ekranı   ─►  [2] Gelen talepler  ─►  [3] Talep detayı    ─►  [1] Müşteri ekranı
(WhatsApp benzeri)       (türe göre             (çıkarılan bilgi +       (onaylanan cevap
müşteri mesaj atar)      gruplanmış liste)      cevap önerisi,           müşteriye düşer)
                                                esnaf onaylar)
                                                        │ birime aktar
                                                        ▼
                                              [5] Görevler (iş takibi)
                                              birim bazlı pano: Bekliyor →
                                              Yapılıyor → Tamamlandı; birimden
                                              birime aktarma, gecikme uyarısı
              [4] İşletme profili: asistanın davranışını belirleyen ayarlar (birimler dahil)
```

| # | Ekran | İçerik |
|---|---|---|
| 1 | **Müşteri ekranı** | Telefon görünümünde WhatsApp benzeri sohbet; en yeni mesaj altta. Müşteri seçilip onun adına mesaj atılır. Onaylanan cevap burada görünür. |
| 2 | **Gelen talepler** | Talep bazlı liste. Solda türe göre gruplar ve sayılar. Üstte aksiyon özeti (yanıt bekleyen, aktarım bekleyen, birimlerde açık iş, geciken). Her satırda müşteri, kısa özet, eksik bilgi uyarısı, aciliyet rengi, durum (Yeni → Yanıtlandı → İşlemde → Tamamlandı). |
| 3 | **Talep detayı** | Solda müşterinin sohbet geçmişi. Sağda çıkarılan bilgiler, eksik bilgi uyarısı, düzenlenebilir cevap önerisi, "Onayla ve gönder"; cevaptan sonra birime aktarım önerisi (ör. sipariş → mutfak), zorunlu bilgi eksikse "Bilgi bekleniyor"; talebin görevleri ve durumları. |
| 4 | **İşletme profili** | Katalog, SSS, kurallar, talep türleri ve varsayılan birimleri, birimler, ton. Profil seçiciyle işletmeler arasında geçiş yapılır. |
| 5 | **Görevler** | Birim bazlı iş panosu (Bekliyor / Yapılıyor / Tamamlandı). Her kartta iş, müşteri, son tarih (Bugün/Gecikti), talep bağlantısı. Kanban mantığı: kart sürükle-bırak ile sütunlar arasında taşınır (durum değişir) ya da üstteki birim satırında başka bir birimin üzerine bırakılarak o birime aktarılır (ör. mutfak → teslimat); klavye için kart menüsü kalır. Son görev bitince talep tamamlanır ve müşteriye haber verme önerilir. Amaç: yanıtlanan hiçbir işin unutulmaması. |

**Demo düzeni:** Ekran ikiye bölünür. Solda müşteri telefonu, sağda esnaf paneli. Seyirci tüm döngüyü tek bakışta görür.

### Gerçek hayatta kanallar

Gerçekte talepler ağırlıklı olarak WhatsApp'tan, ardından Instagram DM'den gelir. Sistem **kanaldan bağımsız** tasarlanır: her kanal için ayrı bir bağlayıcı yazılır, çekirdek asistan değişmez.

WhatsApp entegrasyonu Meta'nın WhatsApp Business Platform onayını, işletme doğrulamasını ve mesaj başı ücretlendirmeyi gerektirir. Bu dış bağımlılık kritik yolu belirsizleştirdiği için **2. faza** bırakılmıştır. Prototipte WhatsApp, benzer görünümlü bir ekranla simüle edilir.

## 4. Kısıtlar

| Kısıt | Açıklama |
|---|---|
| **Süre** | 3 hafta (15 iş günü), sona 2 günlük proje tamponu dahil |
| **Ekip** | 3 kişi, rol ayrımı yok; yazılım işini bir kişi yapar. Geliştirme yapay zeka destekli yapılır. |
| **Ortam** | Sistem **yerelde** çalışır: tek HTML dosyası + masaüstündeki klasörde `veritabani.json`. Sunucu yok. Yalnızca Chrome veya Edge. |
| **Kanallar** | Gerçek WhatsApp, Instagram ya da e-posta entegrasyonu yok. Müşteri ekranı simülasyondur. |
| **Pilot** | Gerçek işletmede pilot yok. Kanıt, 2 örnek işletme profili ve ölçüm deneyleriyle sağlanır. |
| **Veri / KVKK** | Yalnızca anonimleştirilmiş ya da uydurma müşteri mesajları kullanılır. Gerçek kişisel veri yok. |
| **Bütçe** | Para harcaması yalnızca yapay zeka API kullanımı (düşük tutar). Adam-saat maliyeti varsayımsal ücretle hesaplanır. |
| **Otomasyon sınırı** | Asistan cevap gönderemez, yalnızca önerir. Her cevabı esnaf onaylar. |
| **Bağımlılık** | Yapay zeka API'si internet bağlantısı gerektirir. Bu, Rapor Sistemi'nin "hiçbir dış bağlantı yok" ilkesinden tek bilinçli sapmadır. Demo için yedek video hazırlanır. |

## 5. Kapsam

**Kapsam içi (MVP):**
- 5 ekran: müşteri ekranı, gelen talepler, talep detayı, işletme profili, görevler (iş takibi)
- Yanıtlanan talebin ilgili birime aktarılması ve birim bazlı görev takibi (03.12.2026 kapsam eklemesi)
- Talep sınıflandırma, bilgi çıkarma, eksik bilgi tespiti, cevap önerisi
- 2 hazır işletme profili: **pastane** ve **butik**
- Demoda canlı olarak 3. bir işletme profili oluşturma (örneğin kuaför)

**Kapsam dışı (2. faz):**
- WhatsApp, Instagram ve e-posta entegrasyonu
- Sunucuya yayın, kullanıcı girişi, çoklu kullanıcı
- Ödeme, muhasebe, stok entegrasyonu
- Raporlama ve istatistik ekranları
- Gerçek işletmede pilot uygulama

**Vakit kalırsa (tampon günlerinde):** Telegram botu bağlayıcısı. Ücretsizdir, onay gerektirmez, yerelde çalışır. Demoda gerçek bir telefondan atılan mesajın panele düşmesi gösterilebilir.

## 6. Teknik çerçeve

Sistem iki mevcut çalışmamız üzerine kurulacak. İkisinin de yerel kopyası `Desktop/Yapay Zeka Projeleri/Zafer` altında:

| Repo | Yerel klasör | Bu projedeki rolü |
|---|---|---|
| [zaferond/AA-Proje_Yonetim_Rapor_Sistemi_Rev0](https://github.com/zaferond/AA-Proje_Yonetim_Rapor_Sistemi_Rev0) | `Proje Takvimi Değerlendirme Raporu` | **Çalışma mantığı:** mimari, veri saklama, kurulum ve çalıştırma şekli birebir bu sistemle aynı olacak |
| [zaferond/AA-Kaynak-Yonetimi-Sistemi_V2.0.0](https://github.com/zaferond/AA-Kaynak-Yonetimi-Sistemi_V2.0.0) | `AA-Kaynak-Yonetimi-Sistemi_V2.0.0-main` | **Arayüz:** görsel dil, tema, ekran düzeni ve bileşen görünümleri buradan alınacak |

### Çalışma mantığı (Rapor Sistemi ile aynı)

- **Tek HTML dosyası:** Uygulama saf HTML, CSS ve JavaScript ile yazılır. `kaynak/` klasöründeki dosyalar `python3 kaynak/build.py` ile tek bir HTML dosyasında birleştirilir. Kütüphaneler ve yazı tipleri dosyanın içine gömülür.
- **Sunucu yok:** Kurulum gerektiren bir sunucu ya da veritabanı sunucusu yoktur. Dosya Chrome veya Edge ile açılır.
- **Yerel veritabanı:** Veriler masaüstündeki proje klasöründe tek bir `veritabani.json` dosyasında tutulur. İşletme profilleri, müşteri mesajları, talepler ve cevaplar buradadır.
- **Klasör seçimi:** İlk açılışta **Klasörü Seç** ile masaüstündeki proje klasörü seçilir (File System Access API, yalnızca Chrome/Edge). Klasörde veritabanı yoksa onayla yeni bir `veritabani.json` oluşturulur. Seçim tarayıcıda hatırlanır.
- **Otomatik kayıt ve yedek:** Değişiklikler otomatik kaydedilir, `yedek/` klasörüne düzenli yedek alınır. Admin ekranından yedek alınıp geri yüklenebilir.
- **Masaüstü kısayolu:** Kurulum betiği ile sistem adres çubuğu olmadan, uygulama penceresi gibi açılır. Rapor Sistemi'ndeki `.bat` Windows içindir; demo Mac'te yapılacaksa Mac için eşdeğer bir başlatma dosyası hazırlanır.
- **Sistem kimliği:** Rapor Sistemi'nin kodu kopyalanarak başlanacağı için `kaynak/js/01-util.js` içindeki `APP.kimlik` ve `kaynak/js/02-store.js` içindeki `CONFIG.varsayilanKlasor` / `CONFIG.beklenenKlasorAdi` değerleri Esnaf Asistanı'na göre değiştirilmelidir. Aksi halde iki sistem tarayıcıda klasör ve tercihleri paylaşır.

**Basitleştirmeler (tek kullanıcılı demo olduğu için):** Rapor Sistemi'ndeki tek yazar kilidi, erişim takibi, çoklu kullanıcı ve paylaşımlı ağ klasörü özellikleri bu projede gerekmez. Kapsam dışıdır.

### Rapor Sistemi'nden tek bilinçli fark: yapay zeka bağlantısı

Rapor Sistemi tasarım gereği **hiçbir dış hizmete bağlanmaz** (içerik güvenlik ilkesinde `connect-src 'none'`). Esnaf Asistanı'nın ise mesajları yapay zeka API'sine göndermesi gerekir. Bu yüzden:

- İçerik güvenlik ilkesinde **yalnızca yapay zeka API adresine** izin verilir. Başka hiçbir adrese istek gidemez.
- **API anahtarı HTML dosyasına gömülmez.** Admin ekranından bir kez girilir ve yerel klasörde saklanır. Klasör paylaşılırsa anahtar da paylaşılmış olur; bu nedenle demo klasörü kimseyle paylaşılmaz.
- API çağrısı doğrudan tarayıcıdan yapılır. Seçilecek sağlayıcının tarayıcıdan doğrudan çağrıya izin verdiği geliştirmenin ilk gününde doğrulanır.
- Bu, rapordaki risk ve KVKK bölümlerinde açıkça belirtilir: müşteri mesajları yapay zeka hizmetine gönderilir, bu yüzden yalnızca anonim veya uydurma mesajlar kullanılır.

### Arayüz (Kaynak Yönetimi Sistemi V2.0.0'dan)

Kaynak Yönetimi Sistemi, Node.js/Express sunucusu ve React arayüzüyle farklı bir mimaride çalışıyor. Bu yüzden kodu doğrudan taşınmaz. Alınacak olanlar:

- Tema ve renkler, açık/koyu mod (`frontend/src/styles/`, bileşen CSS dosyaları)
- Sol menü, üst çubuk, tablo, panel ve diyalog düzenleri
- Rozet, durum etiketi ve kart görünümleri

Bunlar saf HTML/CSS/JS ile yeniden yazılır. Böylece Esnaf Asistanı, mevcut sistemlerimizle aynı görünümde olur.

### Masaüstü klasörü

```
Masaüstü/KobiYapayZekaProjesi/
 ├─ esnafasistani.html      ← uygulama (tek dosya)
 ├─ veritabani.json         ← tüm veriler (ilk açılışta oluşturulur)
 ├─ anahtar.json            ← API anahtarı (yedeğe girmez, paylaşılmaz)
 └─ yedek/                  ← otomatik yedekler
```

Demo öncesinde pastane ve butik profilleri ile örnek mesajlar yüklenmiş bir `veritabani.json` hazırlanır ve yedeklenir.

### Katmanlar

| Katman | Seçim |
|---|---|
| Uygulama | Saf HTML + CSS + JavaScript, `build.py` ile tek dosyaya derlenir (Rapor Sistemi yapısı) |
| Görünüm | Kaynak Yönetimi Sistemi V2.0.0'ın tema ve ekran düzeni |
| Veri | Masaüstündeki klasörde `veritabani.json` (File System Access API) |
| Yapay zeka | İki sağlayıcı, Admin'den seçilir: Google Gemini (ücretsiz katman, varsayılan) ve Claude (`claude-opus-5-5`, ücretli); yapılandırılmış JSON çıktı, yalnızca bu iki API adresine ağ izni |
| Tarayıcı | Google Chrome veya Microsoft Edge |
| Gelecek seçenek | Ollama ile tamamen yerel model: veri bilgisayardan çıkmaz ve Rapor Sistemi'ndeki gibi hiçbir dış bağlantı kalmaz (KVKK avantajı), Türkçe kalitesi daha düşük |

## 7. İş kırılım yapısı (WBS)

```
1. Proje Yönetimi   – başlatma belgesi, WBS, Gantt, risk kaydı, RACI, durum takibi
2. Analiz           – esnaf görüşmeleri, örnek mesaj toplama, gereksinimler
3. Geliştirme
   3.1 Çekirdek asistan (sınıflandırma, bilgi çıkarma, cevap önerisi)
   3.2 İşletme profili (yapılandırma) modülü
   3.3 Müşteri ekranı, talep paneli, talep detayı, görevler (birime aktarım)
4. Test             – etiketli test seti, doğruluk ölçümü, iyileştirme
5. Kapanış
   5.1 Demo senaryosu ve yedek demo videosu
   5.2 Proje raporu (bkz. Bölüm 13)
   5.3 Final sunumu (bkz. Bölüm 13)
```

## 8. Zaman planı ve kritik yol (15 iş günü)

| Kod | Faaliyet | Süre (gün) | Öncül | Başl.–Bitiş | Bolluk | Sorumlu |
|---|---|---|---|---|---|---|
| A | Başlatma belgesi, kapsam, sektör seçimi | 2 | – | 0–2 | 0 | Ekip (üç kişi) |
| B | Esnaf görüşmeleri, örnek mesaj toplama | 2 | A | 2–4 | 2 | Esra Dağ, Mehmet Sait Erikel |
| C | Kurulum ve çekirdek asistan | 3 | A | 2–5 | 0 | Mehmet Zafer Önder |
| D | İşletme profili modülü | 2 | C | 5–7 | 0 | Mehmet Zafer Önder |
| E | Ekranlar: müşteri, panel, detay, görevler | 2 | D | 7–9 | 0 | Mehmet Zafer Önder |
| F | Test seti (işletme başına ~30 etiketli mesaj) | 3 | B | 4–7 | 2 | Esra Dağ, Mehmet Sait Erikel |
| I | Proje yönetimi dokümanları (WBS, Gantt, risk, RACI) | 4 | A | 2–6 | 5 | Mehmet Sait Erikel, Esra Dağ |
| G | Test, doğruluk ölçümü, iyileştirme | 2 | E, F | 9–11 | 0 | Mehmet Zafer Önder (yazılım), Esra Dağ ve Mehmet Sait Erikel (test) |
| H | Final sunumu ve demo senaryosu | 2 | G | 11–13 | 0 | Ekip (üç kişi) |
| R | Proje raporunun tamamlanması (izleme ve sonuç bölümleri) | 2 | G, I | 11–13 | 0 | Esra Dağ, Mehmet Sait Erikel |
| – | **Proje tamponu** | 2 | H, R | 13–15 | – | – |

Raporun planlama bölümleri (1–12) **I** faaliyetinde, proje sürerken yazılır. **R** yalnızca gerçekleşen verilere dayanan izleme ve sonuç bölümlerini (13–17) kapsar.

**Kritik yollar:** A → C → D → E → G → H ve A → C → D → E → G → R = **13 gün** + 2 gün tampon. Kritik iş gücü kaynağı, yazılım geliştirme işlerini yürüten Mehmet Zafer Önder'dir. Ayrıntılı hesap, Gantt, bütçe ve dengeleme: `yonetim/` (`yonetim/OKUBENI.md`).

Tampon, **kritik zincir (critical chain)** yaklaşımıyla faaliyetlere dağıtılmaz, proje sonunda tek bir tampon olarak tutulur.

| Hafta | Odak |
|---|---|
| 1 | Kapsam, esnaf görüşmeleri, çekirdek asistan |
| 2 | Profil modülü, ekranlar, test seti, proje yönetimi dokümanları |
| 3 | Test ve iyileştirme, sunum, tampon |

**Metodoloji:** Hibrit. Dış çerçeve şelale (analiz → geliştirme → test → kapanış), geliştirme kısa iterasyonlarla çevik.

## 9. Ekip

Ekipte rol ayrımı yoktur: üç kişi de eşit proje ekibi üyesidir. İşler faaliyet bazında paylaşılır; yazılım geliştirme işleri (C, D, E) Mehmet Zafer Önder'dedir, diğer faaliyetler ekipçe dağıtılır. Ayrıntılı faaliyet–kişi eşleştirmesi ve RACI: `yonetim/tablolar/tablo05-is-gucu.md`, `tablo05b-raci.md`.

| Kişi | Öğrenci no |
|---|---|
| Mehmet Zafer Önder | 417261144 |
| Mehmet Sait Erikel | 417261149 |
| Esra Dağ | 417261141 |

## 10. Başarı ölçütleri (KPI)

| KPI | Nasıl ölçülür | Hedef |
|---|---|---|
| Talep sınıflandırma doğruluğu | Etiketli test seti | ≥ %85 |
| Bilgi çıkarma doğruluğu | Test seti (ürün, adet, tarih) | ≥ %80 |
| Yeni işletme kurulum süresi | Tam kuaför profili girişinden ilk doğru randevu ve Resepsiyon eşleşmesine kadar | < 15 dk |
| Yeni işletme için gereken kod değişikliği | Sayım | 0 |
| İşleme süresi: elle ve asistanla | Bir ekip üyesi 20 mesajı önce elle, sonra asistanla işler | Toplam sürede en az %50 azalma |
| Gözden kaçan iş sayısı | Yanıtlanmış, türünün birimi tanımlı olup ne görevi ne "Aktarım bekliyor" uyarısı olan talep sayısı (demo ve test verisinde) | 0 |

**12 Aralık ölçüm notu.** 0.4.5 sürümünde tam set için pastanede 34, butikte 35 benzersiz mesaj gerekir. 69 mesajda en az 59 tür ve 80 etiketli alanda en az 64 alan doğru olmalı. Saat ayrı bir aktarım kontrolüdür. Deneme çalıştırmaları ile kesintili kayıtlar sonuç hesabına girmez. G1 ve G2 turlarını ayrı raporlayın.

**Ek analiz:** Geliştirme işi önce klasik yöntemle (yapay zekasız) tahmin edilir, sonra yapay zeka ile gerçekleşen süre kaydedilir. Karşılaştırma sunumun özgün katkısıdır: *"Yapay zeka, yazılım projelerinde süre ve maliyet tahminini nasıl değiştiriyor?"*

## 11. Başlıca riskler

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| Süre yetmez | Orta | Yüksek | Kapsam dondurulur, yeni fikirler 2. faz listesine yazılır |
| Yazılım işinin tek kişiye bağımlılığı | Orta | Yüksek | Yapay zeka destekli hızlı geliştirme; test ve dokümantasyon diğer üyelerde |
| Yapay zeka yanlış bilgi verir | Orta | Yüksek | Yalnızca profildeki bilgiye dayanır, cevabı esnaf onaylar |
| Demoda internet / API sorunu | Düşük | Yüksek | Önceden kaydedilmiş demo videosu |
| KVKK | Düşük | Yüksek | Yalnızca anonim / uydurma mesajlar |
| Kapsam kayması (03.12'de gerçekleşti: iki plan değişikliği) | Yüksek | Orta | Değişiklik kontrolü: karar kaydı → plan.json → cpm.py → bütçe/risk; tamponu tüketen ekleme ekip onayı olmadan alınmaz; 2. faz listesi |
| Demo süresinin aşılması (demo 4 adıma çıktı) | Orta | Orta | Kronometreli prova, hazır demo veritabanı, yedek video |
| Gemini ücretsiz katman kotası (ölçüm/demoda 429) | Orta | Yüksek | Hız sınırlı ölçüm, ölçümü günlere yayma, demo öncesi kota kontrolü, Claude'a geçiş, yedek video |
| Ücretsiz katman koşullarının değişmesi / modelin kaldırılması | Düşük | Orta | Model listeden seçilir, Claude yedeği kodda |

Tam risk kaydı (20 risk, puanlı): `yonetim/risk-kaydi.xlsx`. Bütçe (03.12.2026, plan değişikliği 2 sonrası): toplam 161.960 TL (değişiklik 1 sonrası 160.560 TL; görev ekranı için +2 adam-saat; kodlama asistanı aboneliği aylık 20 USD = 960 TL), API 0 TL (Gemini ücretsiz katman); Claude'a geçiş için 780 TL yedek bütçe, toplama dahil değil.

## 12. Demo senaryosu (yaklaşık 3 dk, 4 adım; ayrıntı `veri/demo-senaryosu.md`)

1. **Pastane profili:** Müşteri ekranından mesaj atılır: *"Cumartesi 15 kişilik çikolatalı pasta istiyorum, üstüne 'İyi ki doğdun Ece' yazılsın."* Talep panelde "Sipariş" olarak belirir. Detayda bilgiler çıkarılmış, "teslim saati eksik" uyarısı ve cevap önerisi görünür. Onaylanır, cevap müşteri ekranına düşer.
2. **Birime aktarım ve iş takibi:** Saat eksik olduğu için talep "Bilgi bekleniyor" görünür; müşteri saati yazınca esnaf kısa bir teyit cevabı onaylar ve sipariş Üretim Mutfağı'na aktarılır. Görevler panosunda kart sürüklenerek Yapılıyor'a alınır, ardından üstteki Paketleme ve Teslimat birim çipine bırakılarak aktarılır; o da Tamamlandı sütununa sürüklenince talep kapanır ve "siparişiniz hazır" bildirimi esnaf onayıyla telefona düşer.
3. **Butik profili:** İade talebi gönderilir. Asistan bu kez butiğin iade kuralına göre cevap önerir.
4. **Canlı uyarlama:** Sıfırdan bir kuaför profili (birimleriyle) oluşturulur ve hemen çalıştırılır. Bu, "uyarlanabilir" iddiasının kanıtıdır.

## 13. Final teslimleri: proje raporu ve sunum

Dönem sonunda iki çıktı teslim edilecek: **proje raporu (PDF)** ve **final sunumu**. `referans/` klasöründeki örnek çalışma (*Proje Yönetimi-Dönem Projesi.pdf* ve *Proje Yönetimi-Dönem Projesi Sunumu.pdf*, "Üretim Hattı Kurulumu ve Devreye Alınması") dersin beklediği yapıyı gösteriyor. Raporumuz ve sunumumuz aynı başlık sırasını izleyecek.

### 13.1 Proje raporu

**Kapak:** İTÜ İşletme Enstitüsü · Program: İşletme ve Teknoloji Yönetimi · Proje Danışmanı: Ayberk Soyer · Proje adı · Ekip üyeleri
**Ön sayfalar:** İçindekiler, Tablo Listesi, Şekil Listesi

| # | Rapor bölümü | Bizim projede içeriği | Kaynak (bu dosyada) |
|---|---|---|---|
| – | Giriş | KOBİ'lerde dağınık müşteri talepleri sorunu, yapay zekanın fırsatı, raporun amacı | Bölüm 1–2 |
| 1 | Proje Yapılabilirliği | 1.1 Neden yapıyoruz? · 1.2 Gerekçeler · 1.3 Katma değer · 1.4 Yapmalı mıyız? · 1.5 Yapmazsak ne eksik kalır? | Bölüm 1–2 |
| 2 | Proje Amacı | 2.1 Hangi ihtiyacı karşılayacak? · 2.2 Beklentiler (SMART hedefler) | Bölüm 2, 10 |
| 3 | Proje Kapsamı | 3.1 Kapsam içi · 3.2 Kapsama giren alanlar (ve kapsam dışı) · 3.3 Başlangıç ve bitiş noktaları | Bölüm 4–5 |
| 4 | Proje Faaliyetleri | WBS ve faaliyet listesi (Tablo 1) | Bölüm 7 |
| 5 | Faaliyetler Arası İlişkiler | Öncül tablosu (Tablo 2) | Bölüm 8 |
| 6 | Faaliyet Süreleri | Süre tablosu (Tablo 3). İsteğe bağlı: yapay zekasız klasik tahmin ile karşılaştırma | Bölüm 8 |
| 7 | Proje Zamanının Hesaplanması | Erken/geç başlama-bitiş, bolluk, takvim tarihleri, kritik yol (Tablo 4) | Bölüm 8 |
| 8 | Proje Görsel Tasarımı | Gantt şeması (Şekil 1) | Bölüm 8 |
| 9 | Proje İş Gücü Planlaması | Faaliyet–kişi eşleştirmesi, RACI, kritik kaynak: yazılım işlerini yürüten Mehmet Zafer Önder (Tablo 5) | Bölüm 9 |
| 10 | Proje Kaynak Planlaması | Makine yerine yazılım kaynakları: bilgisayarlar, yapay zeka API'si, yeniden kullanılan iki mevcut sistem (Rapor Sistemi ve Kaynak Yönetimi arayüzü), test verisi (Tablo 6) | Bölüm 6 |
| 11 | Proje Bütçe Planlaması | Adam-saat × varsayımsal ücret + API maliyeti; haftalık nakit akışı ve grafik (Tablo 7, Şekil 2) | Bölüm 4 |
| 12 | Proje Dengeleme ve Düzgünleştirme | Yazılım işlerini yürüten kişiye yığılan işin dağıtılması: bolluğu olan işlerin (I, B, F) diğer üyelere verilmesi, kritik zincir tamponu | Bölüm 8–9 |
| 13 | Proje Performansının Tanımlanması | Başarı kriterleri ve KPI'lar. Ders örneğindeki göstergeler de eklenir: **Süre kullanım = gerçekleşen / planlanan süre ≤ 1**, **Bütçe kullanım = gerçekleşen / planlanan maliyet ≤ 1** | Bölüm 10 |
| 14 | Projenin İzlenmesi | Günlük/haftalık takip, planlanan ve gerçekleşen ilerleme S-eğrisi, tespit edilen sapmalar (Şekil 3) | Proje sürerken tutulan kayıtlar |
| 15 | Proje İlerlemesinin Raporlanması | Haftalık durum raporları, aşama sonu raporları | Proje sürerken tutulan kayıtlar |
| 16 | Proje Güncelleştirilmesi | Sapmalara karşı alınan düzeltici önlemler, değişiklik talepleri, tamponun kullanımı | Karar kaydı, risk kaydı |
| 17 | Projenin Tamamlanması | KPI sonuçları (hedef ve gerçekleşen), demo çıktıları, öğrenilen dersler, 2. faz önerileri (Şekil 4) | Ölçüm sonuçları |

**Önemli fark:** Örnek çalışma geçmişte yapılmış bir projeyi anlatıyor. Bizim projemiz ise ders süresince **gerçekten yürütülüyor**. Bu yüzden bölüm 14–17 için gereken veriler (gerçekleşen süreler, harcanan saatler, sapmalar, alınan önlemler) **ilk günden itibaren kayıt altına alınmalı**:

- **Zaman kaydı:** Her ekip üyesi her gün hangi faaliyete kaç saat harcadığını yazar (basit bir tablo yeterli).
- **Haftalık durum notu:** Plan ve gerçekleşen, sorunlar, alınan kararlar.
- **Karar kaydı ve risk kaydı:** Bu dosyanın sonundaki tablolar güncel tutulur.

### 13.2 Final sunumu

Örnek sunum, rapor bölümlerinin her biri için **bir infografik slayt** kullanıyor (yaklaşık 20 slayt). Biz aynı yapıyı izleyip **canlı demoyu** ekliyoruz:

| # | Slayt |
|---|---|
| 1 | Kapak (konu, anabilim dalı, program, danışman, ekip) |
| 2 | Proje yapılabilirliği: sorun, katma değer, yapmazsak ne olur |
| 3 | Proje amacı: ihtiyaç ve beklentiler |
| 4 | Proje kapsamı: kapsam içi/dışı, başlangıç ve bitiş |
| 5 | Çözüm ve sistem akışı (4 ekran, kanal bağımsız mimari) |
| 6 | Proje faaliyetleri (WBS) |
| 7 | Faaliyetler arası ilişkiler |
| 8 | Faaliyet süreleri |
| 9 | Zaman planı ve kritik yol |
| 10 | Gantt şeması |
| 11 | İş gücü planlaması ve roller |
| 12 | Kaynak planlaması |
| 13 | Bütçe planlaması |
| 14 | Dengeleme ve düzgünleştirme |
| 15 | Başarı kriterleri ve KPI'lar |
| 16 | **Canlı demo** (bkz. Bölüm 12) |
| 17 | Projenin izlenmesi: planlanan ve gerçekleşen S-eğrisi |
| 18 | Raporlama ve güncelleştirme: sapmalar ve önlemler |
| 19 | Proje sonuçları: hedef ve gerçekleşen KPI'lar, yapay zeka ile tahmin karşılaştırması |
| 20 | Öğrenilen dersler ve 2. faz yol haritası |
| 21 | Teşekkürler |

**Yedek:** Demo için önceden kaydedilmiş bir video sunum dosyasına eklenir.

---

## Karar kaydı

| Tarih | Karar | Gerekçe |
|---|---|---|
| 01.12.2026 | Proje konusu: Esnaf Asistanı | Diğer gruplardan ayrışıyor, çalışan bir ürünle sunulabilir |
| 01.12.2026 | Süre 3 hafta, sistem yerelde çalışacak | Ders takvimi |
| 01.12.2026 | Gerçek kanal entegrasyonu ve pilot kapsam dışı | Dış onay bağımlılığı ve süre kısıtı |
| 01.12.2026 | Asistan cevap göndermez, yalnızca önerir | Yanlış bilgi ve itibar riskini azaltmak |
| 01.12.2026 | Rapor ve sunum, dersteki örnek çalışmanın 17 bölümlük yapısını izleyecek | Dersin beklediği formata uyum |
| 01.12.2026 | Zaman ve ilerleme kayıtları ilk günden tutulacak | Rapordaki izleme ve sonuç bölümleri gerçek veriye dayanacak |
| 01.12.2026 | Arayüz için AA-Kaynak-Yonetimi-Sistemi_V2.0.0 reposu kullanılacak | Mevcut arayüz altyapısını yeniden kullanarak geliştirme süresini kısaltmak |
| 01.12.2026 | Çalışma mantığı AA-Proje_Yonetim_Rapor_Sistemi_Rev0 reposundaki sistemle aynı olacak | Denenmiş bir yapıyı yeniden kullanmak |
| 01.12.2026 | Sistem masaüstünde belirlenecek bir klasörde, yerel veritabanıyla çalışacak | Sunucu gerektirmeden kurulum ve demo |
| 01.12.2026 | Mimari: tek HTML + `veritabani.json` (Rapor Sistemi). Arayüz görünümü Kaynak Yönetimi V2.0.0'dan, saf HTML/CSS'e uyarlanarak | Kaynak Yönetimi'nin sunuculu React yapısı "sunucusuz yerel" hedefine uymuyor |
| 01.12.2026 | Yalnızca yapay zeka API adresine ağ izni verilecek, API anahtarı HTML'e gömülmeyecek | Rapor Sistemi'nin güvenlik ilkesini mümkün olduğunca korumak |
| 01.12.2026 | Tek yazar kilidi, erişim takibi ve çoklu kullanıcı kapsam dışı | Tek kullanıcılı demo, 3 haftalık süre |
| 02.12.2026 | Veritabanı klasörü: `~/Desktop/KobiYapayZekaProjesi` | Kullanıcı kararı |
| 02.12.2026 | Yapay zeka: resmi `@anthropic-ai/sdk` tarayıcı paketi HTML'e gömülür, model `claude-opus-5-5`, yapılandırılmış JSON çıktı, varsayılan efor `low` | Resmi SDK, tek dosya ilkesiyle uyumlu; sınıflandırma için düşük efor yeterli ve hızlı |
| 02.12.2026 | API anahtarı veritabanı klasöründe ayrı `anahtar.json` dosyasında, yedeklere girmez | Yedek ve veritabanı paylaşılsa bile anahtar sızmasın |
| 02.12.2026 | Ekipte rol ayrımı yok: üç kişi eşit proje ekibi üyesi; unvan kullanılmaz, saatlik ücret varsayımı herkes için aynı | Kullanıcı kararı |
| 02.12.2026 | Rapor kapağında Anabilim Dalı: İşletme Enstitüsü | Kullanıcı kararı (örnek raporla aynı) |
| 02.12.2026 | Rapor, örnek ödevin biçimini, mantığını, üslubunu ve uzunluğunu (~20 sayfa) izler | Kullanıcı kararı |
| 02.12.2026 | Claude tarafındaki iş beş ajana bölündü (`.claude/agents/`: gelistirici, analist, proje-yoneticisi, rapor-yazari, sunum-hazirlayici; kişi rolü değildir) | Paralel çalışma, dosya sahipliğiyle çakışmasız |
| 02.12.2026 | R faaliyetinin öncülü "G, I"; R de kritik yolda (ikinci kritik yol) | Raporun planlama bölümleri (I) bitmeden izleme bölümleri yazılmaz; I'nın 5 günlük bolluğu ancak bu bağla tutar |
| 03.12.2026 | Sunumun görsel tasarımı referans sunumdan farklı, kendine özgü (teal/kiremit "Esnaf Asistanı" kimliği); referanstan yalnız slayt akışı ve kapak bilgi alanları alınır | Kullanıcı kararı: arkadaşın sunumuyla aynı görünmemeli |
| 03.12.2026 | Yapay zeka sağlayıcısı seçilebilir: Google Gemini (ücretsiz katman, varsayılan) + Claude (mevcut, ücretli). CSP'ye `generativelanguage.googleapis.com` eklenir; Gemini için doğrudan REST (`generateContent`, `responseJsonSchema`), SDK gömülmez; ücretsiz katman sınırı için Test Ölçümü istekleri hız sınırıyla gönderilir. Bütçede API maliyeti Gemini ile 0 TL; Claude yedek seçenek | Kullanıcı kararı: ücretsiz API anahtarıyla çalışabilmek. Ücretsiz katmanda istemler Google ürün geliştirmesinde kullanılabilir; verimiz uydurma olduğu için kabul edilebilir (raporun KVKK kısmında belirtilir) |
| 03.12.2026 | Gemini otomatik model yedeği: seçili model 503/5xx, zaman aşımı veya 404 verirse sıradaki modele geçilir (en çok 4 model, önce flash-lite); varsayılan öneri en yeni flash-lite; bağlantı testi modele gerçek deneme isteği gönderir | 03.12.2026 akşamı ücretsiz katmanda flash modelleri saatlerce 503 ("high demand") verdi; gemini-3.5-flash-lite yanıt veriyordu (gerçek API denemesi) |
| 03.12.2026 | Kapsam eklemesi: birimler ve görev takibi. Profile `birimler` ve tür başına varsayılan birim; yanıtlanan talep birime aktarılır (sipariş → hazırlayan birim), "Görevler" ekranında birim bazlı pano, birimden birime aktarma, gecikme uyarısı; talep durumuna "İşlemde" eklendi. Yapay zeka çıktı şeması değişmez (birim eşlemesi profilden). Sohbet görünümlerinde en yeni mesaj altta; örnek veri tarihleri yükleme gününe kaydırılır | Kullanıcı kararı: KOBİ çalışanı mesajları grup bazlı yanıtlayıp ilgili birime aktarabilmeli, yanıt sonrası işler (ör. sipariş hazırlığı) unutulmamalı. Sıralama hatası: ileri tarihli örnek mesajlar yeni mesajları üste itiyordu |
| 03.12.2026 | Görevler panosu kanban: kartlar butonla değil sürükle-bırakla taşınır; birimler üstte tek satır (süzgeç + bırakma hedefi = aktarım), altında durum sütunları ekranı tam kaplar, kart çoğalınca sütun içinde dikey kaydırma. Butonlar yalnız kart menüsünde (klavye/erişilebilirlik) | Kullanıcı kararı: çevik (agile) pano mantığı |
| 03.12.2026 | Sistem güncellemesi bildirimi Rapor Sistemi'ndeki gibi: klasördeki `esnafasistani.html` sürümü (generator etiketi) ve veritabanındaki `sistemSurumu` dakikada bir ve pencereye dönüşte denetlenir; yeni sürüm varsa "Sistem güncellemesi yapılmıştır, lütfen Yenile butonuna basınız" penceresi, kapatılırsa üstte Yenile bandı; Yenile bekleyen kaydı yazıp sayfayı yeniler ve açık ekrana geri döner | Kullanıcı kararı: güncelleme sonrası uygulamayı kapatıp açmadan yeni sürüme geçilebilsin |
| 10.12.2026 | Birime aktarım koşulları: talep yalnız müşteriye cevap gönderildikten sonra ve profilde bu tür için "zorunlu" işaretli bilgiler (ör. siparişte tarih ve saat) alındıktan sonra birime aktarılır; eksikse talep "Bilgi bekleniyor" diye izlenir. Talep detayındaki ayrı "Birime Aktar" butonu kaldırıldı; aktarım cevaptan sonra önerilir, ertelenirse "Aktarım bekliyor" uyarısından yapılır | Kullanıcı kararı: hazırlığa eksik bilgiyle başlanmasın, cevapsız talep birime gitmesin |
| 10.12.2026 | Standart bilgi alanları (ürün, adet, tarih, saat) profil ekranında her zaman görünür ve silinemez; aynı bilgi için açılan alan (ör. "Miktar") standart alana birleşir, eski veritabanında açılışta bir kez birleştirilir | Hata: yapay zeka "1 adet"i standart `adet`e yazdı, zorunlu "miktar" boş kaldı ve sipariş birime aktarılamadı |
| 10.12.2026 | Müşteri durum bildirimleri: iş Yapılıyor'a geçince ("hazırlanmaya başladı") ve talebin son işi bitince ("hazır") müşteriye mesaj önerilir. Metinler İşletme Profili › Müşteri bildirimleri'nde tür başına (boş: önerilmez), yapay zekasız şablonla doldurulur; her bildirim esnaf onayıyla gider | Kullanıcı isteği; "asistan müşteriye kendi başına mesaj göndermez" ilkesi korundu (tek tıkla onay) |
| 11.12.2026 | Kodlama asistanı aboneliği ekibin kullandığı aylık 20 USD'lik paketle güncellendi (önceki varsayım 100 USD): abonelik 4.800 TL → 960 TL, toplam planlanan bütçe 165.800 TL → 161.960 TL. Süre, kritik yol ve işçilik değişmedi (kullanıcı kararı). |

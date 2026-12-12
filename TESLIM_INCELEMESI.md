# Esnaf Asistanı | Teslim öncesi inceleme

12 Aralık 2026 · İTÜ ITY530 Proje Yönetimi · Grup 9

## 12 Aralık güncellemesi • 0.4.5

İlk inceleme aşağıda 0.4.4 sürümü ve 11 Aralık teslimi için korunmuştur. Aşağıdaki altı uygulama bulgusu 0.4.5 sürümünde ele alındı. Sunum ve raporun ilk dosyaları korundu. [Doğrulama eki](teslim/Esnaf_Asistani_Dogrulama.html) ve [PDF çıktısı](teslim/Esnaf_Asistani_Dogrulama.pdf) yeni kayıtları içerir.

| Doğrulama | Sonuç |
|---|---|
| Birim ve kritik akışlar | 107 + 21 kontrol geçti. Sekiz zorunlu yanıt alanı, kimlik koruması, tarih kaydırma, son mesaj, adet ve fiyat kontrolleri dahil. |
| Chrome ve taklit sağlayıcı yanıtları | Gemini 70, Anthropic 47, öğrenme 38, görev 86, profil 17, sürüm 20, giriş 11, ekranlar 31. Toplam 320 kontrol geçti. İki sağlayıcıda da yedek hatası yükleme ve sıfırlamayı durdurdu. |
| Windows paketi | 43 statik kontrol geçti. Windows üzerinde gerçek kurulum denenmedi. Kök HTML, Windows dağıtımı ve Chrome test kopyası aynı içerikte. |
| Veri | 0 hata, 12 uyarı. İki kuaför alanı, dokuz tarih ifadesi ve bir katalog dışı ürün. |
| Doğrulama eki | Taklit ölçüm dosyalarıyla iki tam set birleşti. Yinelenen kimlik reddedildi. 20 çift sürede %50 eşiği denendi. Örnek sonuçlar teslim PDF’sine yazılmadı. |

Test edilen HTML dosyasının SHA-256 özeti `c6e9918156541c675cb1f0885cfa12accace2d51390844e04a3916ac71ed8dc0`. Yeni paketleme derleme zamanını da değiştirir.

**Açık konular.** Aynı müşterinin ayrı konularını ayırma ve gerekçeli kapanış önerileri sürüyor. Gerçek sağlayıcı ölçümü, süre deneyi, tam profil kurulumu, saha görüşmesi ve gerçekleşen maliyet için doğrulanabilir kayıt gerekiyor. [Güncel demo planında](veri/demo-senaryosu.md) kuaför taslağı önceden hazırlanır, birim eşlemesi canlı yapılır. 170 saniye anlatım ve 10 saniye geçiş payı bir prova hedefidir.

## İlk teslim değerlendirmesi

**Kararım** — Planlama bölümü sunulabilecek düzeyde. Sonuç ve izleme bölümleri 11 Aralık itibarıyla bir ara değerlendirme niteliğinde. En önemli teslim riski, planlanan faydaların ölçülmüş sonuç gibi anlaşılması. En önemli uygulama riski, örnek veri yüklenirken mevcut kayıtların üzerine yazılabilmesi.

Karşılaştırma için yalnızca geçen yılın [üretim hattı sunumunu](referans/Proje%20Yönetimi-Dönem%20Projesi%20Sunumu.pdf) kullandım. Bu çalışma bir öğrenci örneği. Resmî değerlendirme ölçütü olduğu varsayılmadı. İncelenen teslimler [sunum](teslim/sunum/Esnaf_Asistani_Sunum.pdf), [konuşmacı notları](teslim/sunum/Esnaf_Asistani_Sunum.pptx), [rapor](teslim/rapor/Esnaf_Asistani_Donem_Raporu.pdf), [Word belgesi](teslim/rapor/Esnaf_Asistani_Donem_Raporu.docx) ve [tek dosyalık uygulama](esnafasistani.html). Sayfa ve slayt numaraları kapaktan başlıyor.

## 1. Geçen yılki sunumdan ne alınmalı?

İki sunum da 20 slayt. Bölüm sırası, 2. slayttaki terazi, 4. slayttaki kapsam çemberi, 8–10 arasındaki üç takvim anlatımı ve 19. slayttaki dört sonuç kutusu çok benzer. Renk ve tipografi size ait bir görsel kimlik oluşturuyor. Projenin özgün tarafını öne çıkarmak için başlıkları ve örnekleri de kendi kararlarınız etrafında kurun.

| Slayt | Geçen yılın örneği | Esnaf Asistanı için önerim |
|---|---|---|
| 1–4 | Üretim hattının kapasite sorunu ve yatırım kararı açıklanıyor. | “Stratejik bir zorunluluk” iddiası yerine “Bir sipariş yanıtlandıktan sonra nasıl kayboluyor?” sorusuyla açın. Müşteri ekranının bir simülasyon olduğunu 4. slaytta görünür yazın. Bu bilgi şu an konuşmacı notunda kalıyor. |
| 5–7 | Faaliyetler, bağımlılıklar ve süreler veriliyor. | Sizin 6. slayttaki ağ daha kolay izleniyor. Koruyun. 5. slaytta alt görevleri azaltıp her aşamanın teslimini gösterin. Sayımı “5 aşama, 10 ana faaliyet, 33 alt görev ve ayrıca 2 günlük tampon” şeklinde sabitleyin. Rapordaki 11 ve 34 sayıları tamponu içeriyor. |
| 8–10 | Özet takvim, kritik yol ve Gantt peş peşe geliyor. | 8. slaytı ürünün tek bir siparişi nasıl izlediğine ayırın. 9'da iki kritik kolu, 10'da kaynak dengelemesinden sonraki Gantt'ı gösterin. Aynı kritik yol tanımını üç kez anlatmaya gerek kalmaz. |
| 11–14 | İş gücü, ekipman, harcama ve dengeleme anlatılıyor. | Sizin 14. slaytınız örneğin genel çiziminden daha ikna edici. Beş kapasite aşımının sıfıra indiğini günlük saatlerle gösteriyor. Başlığı “İş paylaşımını değiştirerek beş günlük kapasite aşımını giderdik” yapın ve bunun plan üzerindeki sonuç olduğunu belirtin. |
| 15–18 | Hava koşullarından doğan gecikme, eğrideki fark ve alınan önlem birbirine bağlanıyor. | İkinci haftadaki gerçek bir kararı gösterin. Örneğin “Miktar” ve “Adet” ayrımı aktarımı durdurdu. Alanlar birleştirildi, eski kayıt sınandı. Düzeltmeye harcanan süreyi kayıttan ekleyin. 18'de bütçeyi değiştiren kararları tarih sırasıyla gösterin. |
| 19–20 | Hedef tutmadığında da gerçekleşen değer yazılmış. Süre 247 yerine 285 gün. | Sonuçları saklamadan her gösterge için hedef, gerçekleşen, sapma ve kısa neden verin. Özellikle zaman, maliyet, doğruluk ve işlem süresini öne çıkarın. Tam profil kurulum ölçümünü ve diğer göstergeleri raporda tutun. |

**Okunabilirlik.** 2, 5 ve 12. slaytlarda metnin önemli bölümü 12 punto. 10'da bazı etiketler 11 punto. Sunum sırasında arkadan okumak zorlaşır. 2'de tek müşteri örneği, 5'te beş teslim, 12'de ücretli hizmet, ücretsiz kullanım varsayımı ve yedek maliyeti yeterli. Ayrıntılar notlara taşınabilir. 17. slaytta rapor ikonlarının yanına “hazırlandı / bekliyor / planlandı” bilgisi eklemek, boş alanı değerlendirmeyi ve mevcut durumu göstermeyi sağlar.

## 2. Proje yönetimi açısından savunulması gereken kararlar

### Takvim ve kaynaklar

[Plan verisinden](yonetim/plan.json) öncülleri, erken ve geç tarihleri, kişi yüklerini yeniden hesapladım. Ana faaliyet düzeyinde **A–C–D–E–G–H** ve **A–C–D–E–G–R** 13'er iş günü. İşler 17 Aralık'ta bitiyor. 18 ve 21 Aralık tampon. Planlanan son tarih 21 Aralık. Dengeleme sonrasında kişi toplamları 88, 72 ve 70 saat, haftalık yükler 60, 96, 74 ve 0 saat. Toplam 230 saat doğru.

- **Rapor s. 13–15 ve 18–19, slayt 8–10 ve 14.** İlk Gantt erken başlangıçları, bütçe ve iş gücü dengelenmiş dağılımı gösteriyor. Planlama belgeleri 3–8 Aralık'tan 7–10 Aralık'a, E4 görevi 11'inden 14'üne kaydırılmış. Kalan bolluk sırasıyla 3 ve 1 gün. 14. slayttaki “ekranların geliştirilmesi” ifadesini “yalnız E4 görevi” olarak daraltın. Gantt'a plan sürümünü yazın. Erken planı saklayıp yanına [dengelenmiş takvimi](yonetim/sekiller/gantt-dengelenmis.png) koyabilirsiniz.
- **Rapor s. 11, slayt 6.** G1'in öncülleri E2, E3 ve F4. E4, H1'e bağlı iş akışında gerekli. Bu nedenle 14 Aralık'ta E4 ile G1 paralel yürüyebiliyor. “Tüm ekranlar bitmeden test başlayamaz” anlatımı bu ayrıntıyı gizliyor. G1'in sınıflandırma ve bilgi çıkarma testi olduğunu açıklayın. Görev akışının kabulünü H4'te ayrıca gösterin.
- **Rapor s. 20–22.** Erken başlangıç tek başına toplam süre kazancını kanıtlamaz. E4'ün 3 Aralık'ta geliştirilmesi, öncülü E1'in plan tarihinden de önce. O gün yapılan prototip çalışmasıyla sonradan yapılan bütünleştirme ve kabulü ayırın. İlk planı koruyup gerçekleşen tarihleri ayrı sütunda gösterin.

### Bütçe ve izleme

**Güncel toplam doğru.** 230 kişi-saat × 700 TL = 161.000 TL emek. Buna 960 TL abonelik eklendiğinde 161.960 TL oluyor. 780 TL, yedek sağlayıcıya geçiş senaryosu için toplam dışında tutulmuş. Tam kullanılırsa toplam 162.740 TL olur. Bunun hangi kararla kullanılacağını belirtin.

**Değişiklik geçmişinde bir adım kaybolmuş.** Rapor s. 17 ve 22–23 ile slayt 18, 3 Aralık değişikliklerini daha sonra düzeltilen abonelik bedeliyle yeniden hesaplıyor. [Karar kaydı](PROJE_OZETI.md) ve 0ca4646 değişikliği öncesindeki bütçe tablosu şu kronolojiyi destekliyor.

| Karar | Etki | Karar sonrasındaki plan |
|---|---:|---:|
| İlk varsayımlar | — | 165.180 TL |
| 3 Aralık, varsayılan sağlayıcının değişmesi | −780 TL | 164.400 TL |
| 3 Aralık, görev panosu için 2 saat ek iş | +1.400 TL | 165.800 TL |
| 11 Aralık, abonelik varsayımının 100 USD'den 20 USD'ye düzeltilmesi | −3.840 TL | **161.960 TL** |

Bu tabloyu kullanın veya mevcut seriyi “20 USD abonelik varsayımıyla yeniden hesaplanan senaryolar” olarak adlandırın. 3.840 TL, ilk tahmindeki düzeltmedir. Fiilen sağlanmış bir tasarruf olarak sunulmamalı. Plan dosyasında son güncelleme tarihi 3 Aralık görünüyor. Değişiklik kaydı, rapor Tablo 14 ve sunumun kapsadığı kararları aynı tarihe kadar güncelleyin.

**Slayt 13.** “Haftalık Nakit Akışı Planı” başlığını “Haftalık planlanan proje maliyeti” olarak değiştirin. 67.200 TL, ikinci haftanın 96 saatlik emek karşılığı. Ödeme kaydı olmadan “960 TL harcandı” yerine “960 TL doğrudan gider planlandı” deyin. Rapor s. 24 Tablo 16'da YZ destekli işçilik sütununun proje toplamı aboneliği de içeriyor. İşçiliği 161.000 TL, toplamı ayrı satırda 161.960 TL verin.

**Rapor s. 20–24, slayt 16–19.** 11 Aralık kesitinde planlanan değer 110.160 TL, bütçenin %68,0'ı. [Zaman kaydında](yonetim/zaman-kaydi.xlsx) sekiz satırda kişi ve saat boş. İlerleme ve Giderler sayfalarına veri girilmemiş. İlerleme yüzdeleri kazanılmış değeri (EV), çalışma saatleri ve giderler gerçekleşen maliyeti (AC) belirliyor. Yalnız saatleri girmek yeterli olmaz. SPI = EV/PV ve CPI = EV/AC için ilgili veriler tamamlanmalı. Veri olmayan tarihlere sıfır yazmayın.

> **16. slayt için ara sunum metni**
> 11 Aralık itibarıyla planlanan işin bütçe karşılığı 110.160 TL'dir. Çekirdek geliştirme ve planlama belgelerine erken başladık. Tamamlanma ve maliyet kayıtları eksik olduğu için sapmayı henüz sayısal olarak doğrulayamıyoruz.

Raporun metin katmanında 39, sunumda 9 adet “[doldurulacak]” geçiyor. Raporun görsel olarak eklenmiş Şekil 7'sinde ayrıca sekiz boş sonuç var. Ara sunumda her birinin yerine ölçüm tarihi veya veri durumu yazılabilir. Finalde sonuçları kayıtlardan alın. Rapor klasörü dışında yalnız [birinci hafta taslağını](yonetim/durum-raporlari/hafta-1.md) buldum. 17. slayt notlarındaki haftalık risk güncellemesi iddiasını 3 Aralık tarihli son risk kaydıyla uzlaştırın.

## 3. Ölçümün güvenilirliği

| Konu | Bulgum ve uygulanabilir düzeltme |
|---|---|
| Saha dayanağı | B2 planda 4 Aralık'ta. [Görüşme kılavuzundaki](veri/esnaf-gorusme-kilavuzu.md) özet boş, [gereksinimler](veri/gereksinimler.md) görüşmelerin beklediğini söylüyor. Yapıldıysa kaç işletme, hangi bulgu, hangi karar bilgisini ekleyin. Aksi halde problemi saha doğrulaması bekleyen varsayım olarak sunun. |
| Sınıflandırma ve alanlar | Pastane 34 mesaj ve 48 etiketli alan, butik 35 mesaj ve 32 alan. Birleşik eşikler en az **59/69 doğru tür** ve **64/80 doğru alan**. Profil bazında da pay ve paydayı verin. Tek tek yüzdelerin basit ortalamasını almayın. Saat, aktarım için kritik olmasına rağmen alan puanına girmiyor. Eksik saat ve yanlış saat vakalarını ayrıca sayın. |
| Tekrarlanabilirlik | G1 sonuçlarına göre istem değiştirilip aynı set G2'de tekrar çalıştırılıyor. İki turu ayrı gösterin. Mümkünse iyileştirme sırasında görülmemiş bir doğrulama grubu ayırın. Profilin ve test setinin sürümünü, gerçekten cevap veren modelleri, hataları ve tekrarları saklayın. |
| Kurulum | Slayt 15 ve rapor s. 20 ölçümü demoya bağlıyor. [Demo senaryosu §6](veri/demo-senaryosu.md) tam kurulumu ayrı oturumda ölçüyor. “Tam profil, ilk doğru randevu ve Resepsiyon eşleşmesine kadar, 15 dakikanın altında” deyin. Canlı gösterimdeki 55 saniyelik kısa formu bu ölçüme katmayın. |
| İşlem süresi | [Deney protokolü](veri/elle-isleme-deneyi.md) süre azalmasını ölçüyor. Hedefi “20 mesajın toplam işlem süresinde en az %50 azalma” yazın. Örneğin elle 40 dakika ise asistanla en çok 20 dakika. Her mesaj için ayrı müşteri veya temiz oturum kullanın. Aksi halde uygulama bağımsız mesajları birleştirebilir. Öğrenmeyi kapatın, aynı sürüm ve aynı başlangıç profilini kullanın. |
| Deneyin uygulanabilirliği | Raporda s. 15'te F2 ve F3'te test setlerini hazırlayan iki kişi G3'e de atanmış. Protokol etiketleri hazırlamamış bir uygulayan istiyor. Üçüncü kişi aynı gün G2'ye 8 saat atanmış. Ayrıca iki tur arasında önerilen bir günlük ara tek günlük G3'e sığmıyor. İlk turu 14'üne, ikinciyi 15'ine ayırıp kişi yükünü yeniden dengeleyin. İki saatlik yedek aralık kullanılırsa sıra etkisini açıklayın. |
| Gözden kaçan işler | KPI-8 yalnız eşlenmiş ve yanıtlanmış kayıtları kapsıyor. Örnek veride koşula uyan iki talebin ikisinde de uyarı var. Bu kontrol bütün müşteri siparişlerini kapsamaz. “Kaçan Sipariş Yok” yerine “Yanıtlanan ve aktarılmayan işlere uyarı” deyin. H4'te ayrıca iptal, eksik bilgi, elle kapatma ve yeniden açma vakalarını kaydedin. |
| YZ ile geliştirme | Rapor s. 24'teki 27,5 gün klasik PERT tahmini, 9 gün YZ destekli plan. Yaklaşık %67 fark iki senaryo arasında. 33,5 ve 15 gün tüm projeye ait. Gerçekleşen süreyi ayrıca gösterin. [Üç nokta tahminlerini](yonetim/tablolar/tablo09-klasik-karsilastirma.md) ekleyin. Önceki kodun yeniden kullanımı da süreyi etkileyebilir. |

## 4. Uygulama incelemesi

Satırlar kökteki HTML'in 0.4.4 sürümüne ait. Denemeler geçici kopyada, yapay veriler ve taklit edilmiş API yanıtlarıyla yapıldı. Aşağıdaki ilk altı davranışı doğrudan gömülü JavaScript üzerinde yeniden ürettim.

| Öncelik ve yer | Gözlenen davranış | Düzeltme ve kabul kontrolü |
|---|---|---|
| **Kritik** · 1236–1245, 1353–1359, 2601–2604, 5578–5582 | Boş veritabanında “Deneme” müşterisi c-001 oldu. Örnek veri yüklenince aynı kimlikle “Zeynep A.” geldi ve ilk müşteri kayboldu. Ekran diğer verilerin korunacağını söylüyor. Yedekleme hatası da sessizce geçiliyor. | Demoyu ayrı klasörde çalıştırın. Örnek kayıtlara ayrı kimlikler verin, kullanıcı verisiyle çakışınca işlemi durdurun veya tüm ilişkileri birlikte yeniden eşleyin. Yedek alınamazsa devam etmeyin. İki yükleme sonunda kullanıcı kayıtları ve bağlantıları aynı kalmalı. |
| **Yüksek** · 2650–2729 | İlk analiz sürerken ikinci mesaj olarak “Saat 14:00 olsun” gönderdim. İki mesaj da kaydedildi ama yalnız bir analiz çağrısı yapıldı. Saat boş ve eksik kaldı. | Her talepte son analiz edilen mesajı izleyin. Eski yanıtı uygulamadan son mesajı kuyruktan tekrar işleyin. Sonuç güncellenene kadar eski taslağın onayını engelleyin. İki hızlı mesajdan sonra saat 14.00 görünmeli. |
| **Yüksek** · 3152–3163, 3259–3294, 4955–4958 | “Teslimat 80 TL, pasta 950 TL” yanıtından katalog dışındaki Fıstıklı Pasta için 80 TL öğrenildi. İlk fiyat alınıyor. Öğrenme varsayılan olarak açık. | Mesajı gönderme ve kalıcı fiyat kaydetme onaylarını ayırın. Birden fazla tutar varsa esnaf ürünü ve fiyatı seçmeden kataloğu değiştirmeyin. Demo öncesinde öğrenmeyi kapatın. |
| **Yüksek** · 2369–2389, 2400–2428, 5678 | 34 örneğin yalnız biri seçilince 1/1 kayıt “kısmi değil” sayıldı. Ayrıca yalnız “pasta” cevabı “Çikolatalı Yaş Pasta” için tam puan aldı. | Deneme ve tam set sonuçlarını ayırın. Tamamlanmayı tüm beklenen örnek kimliklerine göre doğrulayın. Tekil ürün veya onaylı eş ad eşleşmesi kullanın. Kural değişirse veri sözleşmesini güncelleyip iki profili aynı kuralla yeniden ölçün. |
| **Orta** · 2783–2798, 2850–2864, 4164 | Diğer bilgiler doluyken 0 adet kabul edildi. “Çikolatalı Yaş Pasta ×0 hazırla” görevi önerildi. | Girilmiş adet pozitif tam sayı olmalı. Boş ve isteğe bağlı alanı sıfırdan ayırın. Elle girişte, model yanıtında ve görev oluştururken aynı denetimi uygulayın. |
| **Orta** · 1203–1232 | Örnek veriyi 12 Aralık'ta yükleyince t-000001 özeti “20 Aralık”, teslim alanı ve görev 15 Aralık oldu. 21 Aralık yüklemesinde teslim 24 Aralık'a kaydı, metin yine aynı kaldı. | Tarih, gün adı, özet ve mesaj metnini aynı şablondan üretin. Rapor s. 8'deki örnekte de yeni aktarılan görev gecikmiş görünüyor. Normal akış ve gecikme örneğini farklı kartlarda gösterin. |

**Ayrıca gözden geçirilecek iki iş kuralı**

- 2613–2643. Aynı müşterinin 24 saat içindeki açık talebine her yeni konu eklenebiliyor. Teslim saatini tamamlamak için faydalı. İkinci bir sipariş veya bağımsız bir iade için “Yeni talep aç” ve “Bu mesajı ayır” seçenekleri ekleyin.
- 4211–4251. Açık görev yoksa “Tamamlandı” işlemi cevapsız veya aktarım bekleyen bir işi gerekçesiz kapatabiliyor. “İş gerektirmiyor”, “Vazgeçildi” gibi kapanış gerekçeleri ve geçmiş kaydı ekleyin. Böylece KPI-8'in dışında kalan işleri de açıklayabilirsiniz.

### Sürüm, test ve teslim disiplini

- HTML satır 9'da derleme 10 Aralık 20.11. Rapor s. 8 ve 20'de 11 Aralık yazıyor. 11'i doğrulama tarihi olarak kullanıyorsanız bunu açıkça adlandırın. Windows paketindeki HTML kök dosyayla aynı.
- HTML satır 1821'de yedi alan var. [Kaynak şeması](kaynak/js/03-asistan.js#L169) sekizinci alan olarak `hitap` istiyor. [Birim testi](kaynak/test/birim.mjs#L50) yedi bekliyor. 107 kontrolden 104'ü geçti. Geçici kopyada beklentiyi sekiz ve `hitap` denetimiyle güncellediğimde 107'si de geçti. Sürümü seçin, şemayı ve testleri eşitleyin, ardından yeniden paketleyip **aynı HTML'de** test, ölçüm ve demo yapın.
- Teslim HTML'inde Chrome ile görev, öğrenme, Gemini uçtan uca ve profil akışlarında sırasıyla 86, 34, 67 ve 17 kontrol geçti. Bunlar kontrollü uygulama testleridir. Gerçek sağlayıcı doğruluğunu veya gecikmesini ölçmedim. [Toplu test betiği](kaynak/test/hepsini-calistir.mjs) öğrenme akışını içermiyor. Bu testi ve yukarıdaki altı senaryoyu ekleyin.
- Veri denetimi sıfır hata ve 12 uyarı verdi. Kuaför taslağındaki standart alanlar ile örnek metinlerdeki tarih uyarılarını prova öncesinde gözden geçirin. Ölçüm dışa aktarımında alan ayrıntıları atılıyor. Hangi alanın neden hatalı sayıldığını göstermek için beklenen ve bulunan değerleri de saklayın.

## 5. Önerilen üç dakikalık gösterim

| Süre | Gösterilecek karar |
|---|---|
| 0–40 sn | Eksik saatli pastane siparişini açın. Esnafın cevap önerisini onayladığını ve mutfağa aktarımın hâlâ kapalı olduğunu gösterin. |
| 40–100 sn | Saat gelince teyit edin, mutfağa aktarın ve pano üzerinden işi bitirin. Hazır bildirimini esnafın onayladığını gösterin. |
| 100–155 sn | Kuaför için kısaltılmış profil girişini ve randevunun Resepsiyon'a eşlenmesini gösterin. Tam kurulum ölçümünü ayrı açıklayın. |
| 155–165 sn | Sonuç slaytına dönün. Ölçüm tamamlandıysa pay ve paydayı söyleyin. |
| 165–180 sn | Bağlantı ve ekran geçişleri için pay bırakın. |

Butik iadesini soru-cevap için saklayın. Mevcut 195 saniyelik senaryoda yalnız bu adımı çıkarmak bile süreyi 170 saniyeye indiriyor. Yerel ve temiz bir demo klasörü kullanın. Yedek video ile canlı gösterimin aynı sürüme ait olduğunu kontrol edin.

**Son okuma.** Raporda içindekiler ve s. 6'daki “Projeyi Yapmalım mı?” başlığını “Projeyi yapmalı mıyız?” olarak düzeltin. Kapakta ders kodu, grup numarası ve durum tarihini sunumla eşitleyin. Slayt 15'in konuşmacı notlarında “birin altında” yerine “en fazla 1” deyin. Slayt 9'da tamponun iki günü aşan gecikmeleri karşılayamayacağını belirtin. Otomatik üretilen belgelerde kalıcı düzeltmeleri [rapor üreticisine](teslim/rapor/uret.py), [sunum üreticisine](teslim/sunum/uret.py) ve ilgili veri kaynaklarına da yansıtın.

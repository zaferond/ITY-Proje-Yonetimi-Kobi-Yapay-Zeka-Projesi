# Haftalık Durum Raporu — 1. hafta (01.12.2026–04.12.2026)

**Proje:** Esnaf Asistanı · **Hazırlayan:** proje ekibi (Mehmet Zafer Önder, Mehmet Sait Erikel, Esra Dağ) · **Rapor tarihi:** [doldurulacak, hafta sonu] · **Ara güncelleme:** 03.12.2026

> Bu şablon `yonetim/durum_raporu.py` ile plan.json'dan üretildi. Planlanan değerler betikten gelir; gerçekleşen bilgiler yalnız zaman kaydı ve ekip bilgisine dayanarak elle yazılır, tahmin edilmez.

## 1. Bu haftanın planı

| Kod | Alt faaliyet | Plan başlangıç | Plan bitiş | İş gücü | Plan adam-saat |
|---|---|---|---|---|---|
| A1 | Proje fikrinin netleştirilmesi ve sektör seçimi (pastane, butik) | 01.12.2026 | 01.12.2026 | Mehmet Zafer Önder %50, Mehmet Sait Erikel %50, Esra Dağ %50 | 12 |
| A2 | Proje başlatma belgesi, kapsam ve kısıtların yazılması | 02.12.2026 | 02.12.2026 | Mehmet Sait Erikel %50, Esra Dağ %50, Mehmet Zafer Önder %25 | 10 |
| A3 | Görev dağılımı, iletişim düzeni ve zaman kaydı tablosunun kurulması | 02.12.2026 | 02.12.2026 | Mehmet Sait Erikel %25, Esra Dağ %25 | 4 |
| B1 | Görüşme formu ve soru listesinin hazırlanması | 03.12.2026 | 03.12.2026 | Esra Dağ %50, Mehmet Sait Erikel %50 | 8 |
| B2 | Esnaf görüşmeleri ve gereksinimlerin çıkarılması | 04.12.2026 | 04.12.2026 | Esra Dağ %50, Mehmet Sait Erikel %25 | 6 |
| B3 | Örnek müşteri mesajlarının toplanması ve anonimleştirilmesi | 04.12.2026 | 04.12.2026 | Mehmet Sait Erikel %50 | 4 |
| C1 | Rapor Sistemi altyapısının uyarlanması (kimlik, klasör, build.py) | 03.12.2026 | 03.12.2026 | Mehmet Zafer Önder %100 | 8 |
| C2 | Yapay zeka API bağlantısı, sağlayıcı seçimi, tarayıcıdan çağrı ve CSP doğrulaması | 04.12.2026 | 04.12.2026 | Mehmet Zafer Önder %100 | 8 |

Bu hafta planlanan maliyet: **42.960 TL** · Hafta sonu kümülatif planlanan (PV): **42.960 TL** (toplam bütçenin %26,5'i; toplam bütçe 03.12.2026 kapsam eklemesinden sonra 161.960 TL; kodlama asistanı aboneliği aylık 20 USD = 960 TL).

Not: 03.12.2026 sağlayıcı kararıyla API maliyeti 0 TL'ye indi; bu haftanın planlanan maliyeti 42.997 TL'den 42.960 TL'ye, toplam bütçe 161.340 TL'den 160.560 TL'ye düştü (plan.json → `cpm.py`, tablo14).

Not: 03.12.2026 akşamı kapsam eklemesi (Plan değişikliği 2) yeni alt faaliyet E4'ü getirdi; E4 dengelenmiş planda 14.12.2026'da (3. hafta) olduğundan bu haftanın planlanan maliyeti değişmedi; toplam bütçe 160.560 TL'den 161.960 TL'ye çıktı.

## 2. Gerçekleşen

| Kod | Gerçekleşen başlangıç | Gerçekleşen bitiş | Tamamlanma (%) | Gerçekleşen adam-saat | Not |
|---|---|---|---|---|---|
| A1 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| A2 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| A3 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| B1 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| B2 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| B3 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| C1 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| C2 | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |
| E4 (plan 14.12.2026) | 03.12.2026 | 03.12.2026 (geliştirme ve otomatik test; ekip incelemesi bekleniyor) | [ekip dolduracak] | [ekip dolduracak] | Plan dışı erken yapıldı: yapay zeka destekli geliştirme yaklaşık 24 dk (20:19–20:43) ve bir düzeltme turu; 336 otomatik kontrol geçti |

Kaynak: `yonetim/zaman-kaydi.xlsx` (Kayıt ve İlerleme sayfaları).

**Bugüne kadar kayıtlı gerçekler (03.12.2026 itibarıyla):**

- 01.12.2026: Proje başladı. A faaliyeti kapsamında proje konusu (Esnaf Asistanı), 3 haftalık süre, yerel çalışma, kapsam dışı kalemler (gerçek kanal entegrasyonu, pilot), "asistan yalnız önerir" ilkesi ve mimari kararları alındı (PROJE_OZETI.md karar kaydı). Harcanan saatler: [ekip dolduracak].
- 02.12.2026: Veritabanı klasörü, yapay zeka SDK'sı ve modeli (`claude-opus-5-5`), API anahtarının saklanma biçimi ve ekip düzeni (rol ayrımı yok) kararları alındı; iş beş yapay zeka ajanına bölündü (PROJE_OZETI.md karar kaydı). Harcanan saatler: [ekip dolduracak].
- 02.12.2026: Yapay zeka ile geliştirme başlatıldı. C faaliyeti planda 03.12.2026'da başlıyordu, yani plana göre 1 gün erken başlandı. Yazılım, veri ve proje yönetimi işleri için yapay zeka ajanları aynı gün `kaynak/`, `veri/` ve `yonetim/` altında paralel çalışmaya başladı.
- 02.12.2026: I faaliyetinin (proje yönetimi dokümanları) ilk çıktıları yapay zeka ajanıyla üretildi: plan.json, CPM tabloları, Gantt, iş gücü/RACI, kaynak ve bütçe planı, risk kaydı, zaman kaydı şablonu. Aynı gün ekip kararıyla (rol ayrımı yok, tek saatlik ücret) güncellendi. Dengelenmiş planda I1–I4 07–10.12.2026'ya konmuştu; yani bu çıktılar plandan önce geldi. Ekip incelemesi ve onayı bekleniyor.
- 03.12.2026: Yapay zeka sağlayıcısı seçilebilir yapıldı: varsayılan Google Gemini (ücretsiz katman), yedek Claude (`claude-opus-5-5`, ücretli). Kod değişikliğini Mehmet Zafer Önder aynı gün yapıyor (C2 kapsamına giren iş, C2 planda 04.12.2026'da). Plan, bütçe, kaynak ve risk kaydı aynı gün güncellendi (değişiklik kaydı: `tablolar/tablo14-degisiklik-kaydi.md`). Harcanan saatler: [ekip dolduracak].
- 03.12.2026 akşamı: Kullanıcı (ekip) kararıyla kapsam eklemesi yapıldı: işletme profiline birimler, yanıtlanan talebin ilgili birime aktarılması, birim bazlı görev panosu (5. ekran "Görevler"), birimden birime aktarma, gecikme uyarısı ve "Aktarım bekliyor" uyarısı; talep durumuna "İşlemde" eklendi. Ayrıca sohbetlerde en yeni mesajın altta görünmesi için sıralama hatası düzeltildi. Geliştirme yapay zeka destekli yaklaşık 24 dk sürdü (20:19–20:43), ardından bir düzeltme turu yapıldı; 336 otomatik kontrol geçti. Aynı gün veri işleri yapıldı: profillere birimler ve örnek görevler, demo senaryosu v2 (4 adım), gereksinimler v2 (26 işlevsel + 10 işlevsel olmayan gereksinim). Yapay zeka çıktı şeması ve ölçüm yöntemi değişmedi. Harcanan saatler: [ekip dolduracak].
- Gerçekleşen saat ve tamamlanma yüzdeleri henüz zaman kaydına girilmedi.

## 3. Göstergeler (hafta sonu)

| Gösterge | Değer |
|---|---|
| PV (planlanan değer) | 42.960 TL |
| EV (kazanılmış değer) | [doldurulacak: s_egrisi.py] |
| AC (gerçekleşen maliyet) | [doldurulacak: s_egrisi.py] |
| SPI = EV / PV | [doldurulacak] |
| CPI = EV / AC | [doldurulacak] |
| Kullanılan tampon (gün) | [doldurulacak] / 2 |

## 4. Sorunlar ve sapmalar

- C ve I faaliyetleri plandan önce başladı (olumlu yönde sapma). Planın gerçekleşen başlangıçlarla yeniden temellendirilip temellendirilmeyeceğine ekip karar verecek: [doldurulacak].
- Plan değişikliği (03.12.2026): yapay zeka sağlayıcısı değişti. Bütçe etkisi: planlanan API maliyeti 780 TL → 0 TL, toplam bütçe 161.340 TL → 160.560 TL; Claude'a geçiş gerekirse 780 TL yedek bütçe (toplama dahil değil). Süre etkisi: C2 ve G1–G3'te küçük ek iş (ikinci sağlayıcı bağlantısı, hız sınırlı ölçüm), mevcut süreler içinde; kritik yol (A → C → D → E → G → H ve … → G → R, 13 gün + 2 gün tampon) ve bitiş tarihi (21.12.2026) değişmedi (`cpm.py` ile doğrulandı).
- Plan değişikliği 2 (03.12.2026 akşamı, kapsam eklemesi: birimler ve görev takibi). Değişiklik kontrolüyle şöyle ele alındı:
  1. Karar, gerekçesiyle PROJE_OZETI.md karar kaydına yazıldı (ana oturum).
  2. Etki analizi plan.json → `degisiklik_kaydi`na 2. kayıt olarak işlendi. Yeni alt faaliyet E4 (Görevler ekranı ve birime aktarım; 1 gün, Mehmet Zafer Önder %25 = 2 adam-saat) eklendi. Veri, demo, sunum ve rapor güncellemeleri (B2, D1–D3, E3, H1, H3, H4, I4) mevcut süre ve atamalar içinde kalıyor (varsayım).
  3. `cpm.py` yeniden çalıştırıldı. E'nin süresi 2 gün kaldı. Kritik yol (A → C → D → E → G → H ve … → G → R, 13 gün + 2 gün tampon) ve bitiş tarihi (21.12.2026) değişmedi; PROJE_OZETI §8 ile tutarlılık kontrolünde fark yok. E4 erken başlamada Mehmet Zafer Önder'i 11.12'de %125 yüklüyordu; bolluğu içinde 1 gün kaydırılarak 14.12'ye alındı, kalan bolluğu 1 gün. Tampon tüketilmedi.
  4. Bütçe 160.560 TL'den 161.960 TL'ye çıktı (+1.400 TL, %0,87). API maliyeti değişmedi (0 TL, yapay zeka şeması aynı). Klasik (PERT) karşılaştırmada E aynı kapsam için güncellendi.
  5. Risk kaydında R06 (kapsam kayması) "Gerçekleşti" olarak işaretlendi; olasılık 4 ve etki 3 korundu, önlem değişiklik kontrolüyle güncellendi. R20 (demo süresinin aşılması) eklendi. KPI-8 (gözden kaçan iş sayısı, hedef 0) eklendi.
  6. Zaman kaydına 03.12.2026 satırları eklendi; kişi ve saat [ekip dolduracak].
- Diğer sorunlar: [doldurulacak]

## 5. Alınan kararlar

PROJE_OZETI.md karar kaydındaki 01.12, 02.12 ve 03.12.2026 satırlarının özeti:

- **01.12.2026:**
  - Proje konusu Esnaf Asistanı, süre 3 hafta.
  - Sistem yerelde çalışır (tek HTML + `veritabani.json`).
  - Gerçek kanal entegrasyonu ve pilot kapsam dışı.
  - Asistan yalnız önerir, esnaf onaylar.
  - Rapor ve sunum, örnek çalışmanın 17 bölümlük yapısını izler.
  - Zaman ve ilerleme kayıtları ilk günden tutulur.
- **02.12.2026:**
  - Veritabanı klasörü `~/Desktop/KobiYapayZekaProjesi`.
  - Resmi `@anthropic-ai/sdk` tarayıcı paketi, model `claude-opus-5-5`, varsayılan efor `low` (03.12.2026'dan itibaren yedek sağlayıcı).
  - API anahtarı ayrı `anahtar.json` dosyasında.
  - Ekipte rol ayrımı yok: üç kişi eşit proje ekibi üyesi, unvan kullanılmaz, saatlik ücret varsayımı herkes için aynı. Rapor kapağında Anabilim Dalı: İşletme Enstitüsü.
  - İş beş yapay zeka ajanına bölündü.
- **03.12.2026:**
  - Sunumun görsel tasarımı referans sunumdan farklı, kendine özgü olacak.
  - Yapay zeka sağlayıcısı seçilebilir: varsayılan Google Gemini (ücretsiz katman; dakikalık ve günlük istek sınırı var, istemler Google ürün geliştirmesinde kullanılabilir), yedek Claude (`claude-opus-5-5`, ücretli, kodda duruyor). Neden: ücretsiz API anahtarıyla çalışabilmek. Verimiz uydurma olduğu için veri kullanım koşulu kabul edildi.
  - Kapsam eklemesi (akşam): birimler ve görev takibi. Profile birimler ve tür başına varsayılan birim; yanıtlanan talep birime aktarılır; "Görevler" ekranında birim bazlı pano, birimden birime aktarma, gecikme uyarısı; talep durumuna "İşlemde". Yapay zeka çıktı şeması değişmez. Neden: KOBİ çalışanı mesajları grup bazlı yanıtlayıp ilgili birime aktarabilmeli, yanıt sonrası işler unutulmamalı. Aynı kararla sohbetlerde en yeni mesaj altta gösterilir.
- Karar bekleyen (öneri): kapsam dondurma. Yapay zeka şemasını veya ölçümü değiştiren ekleme 14.12.2026'dan, yeni ekran veya özellik 16.12.2026'dan sonra alınmasın (R06 önlemi): [ekip karar verecek]
- Bu hafta alınacak diğer kararlar: [doldurulacak]

## 6. Riskler

En yüksek puanlı açık riskler (plan tarihindeki puanlar; güncel durum `risk-kaydi.xlsx`):

- R01 Süre yetmez (puan 12) — durum: [doldurulacak]
- R02 Yazılım geliştirmenin tek kişiye (Mehmet Zafer Önder) bağımlılığı (puan 12) — durum: [doldurulacak]
- R03 Yapay zeka yanlış bilgi verir (puan 12) — durum: [doldurulacak]
- R06 Kapsam kayması (scope creep) (puan 12) — durum: Gerçekleşti (03.12.2026, Plan değişikliği 2; değişiklik kontrolüyle ele alındı, yeni eklemeler için izleniyor)
- R08 Tarayıcı izin sorunu (File System Access API izni, tarayıcıdan doğrudan API çağrısı, CSP engeli) (puan 12) — durum: [doldurulacak]
- R17 Gemini ücretsiz katman kotası aşılır: doğruluk ölçümü ya da demo sırasında 429 hatası (puan 12, 03.12.2026'da eklendi) — durum: [doldurulacak]
- 03.12.2026 sağlayıcı kararıyla ayrıca R18 (ücretsiz katman koşullarının değişmesi / modelin kaldırılması, puan 6) ve R19 (veri kullanım koşulu, KVKK, puan 8) eklendi; R07 ve R11 güncellendi.
- 03.12.2026 kapsam eklemesiyle R20 (demo süresinin aşılması, demo 4 adıma çıktı; puan 9) eklendi; R02'ye E4 notu düşüldü.

## 7. Gelecek hafta planı

07.12.2026–11.12.2026:

- I1 WBS ve faaliyet listesinin hazırlanması (07.12.2026)
- I2 Öncül ve süre tabloları, CPM zaman hesabı ve Gantt şeması (08.12.2026)
- I3 İş gücü, RACI, kaynak ve bütçe planı (09.12.2026)
- I4 Risk kaydı, KPI'lar ve raporun 1–13. bölüm taslağı (10.12.2026)
- C3 Sınıflandırma, bilgi çıkarma ve cevap önerisi (yapılandırılmış JSON) (07.12.2026)
- D1 Profil veri modeli ve veritabanı şeması (08.12.2026)
- D2 Profil düzenleme ekranı ve profil seçici (09.12.2026)
- D3 Pastane ve butik profillerinin yüklenmesi ve denenmesi (09.12.2026)
- E1 Arayüz teması ve sayfa düzeninin uyarlanması (Kaynak Yönetimi V2.0.0) (10.12.2026)
- E2 Müşteri ekranı (WhatsApp benzeri sohbet) (11.12.2026)
- E3 Gelen talepler paneli ve talep detayı (onayla ve gönder) (11.12.2026)
- F1 Etiketleme kılavuzu ve test seti biçimi (07.12.2026)
- F2 Pastane test seti (~30 etiketli mesaj) (08.12.2026)
- F3 Butik test seti (~30 etiketli mesaj) (08.12.2026)
- F4 Test setinin çapraz kontrolü ve KVKK denetimi (09.12.2026)

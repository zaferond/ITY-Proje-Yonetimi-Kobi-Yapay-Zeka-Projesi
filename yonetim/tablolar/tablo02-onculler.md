# Tablo 2 Faaliyetler ve Öncülleri

| # | Kod | Faaliyetler | Öncüller |
|---|---|---|---|
|  | **A** | **Başlatma belgesi, kapsam, sektör seçimi** | **—** |
| 1 | A1 | Proje fikrinin netleştirilmesi ve sektör seçimi (pastane, butik) | — |
| 2 | A2 | Proje başlatma belgesi, kapsam ve kısıtların yazılması | A1 |
| 3 | A3 | Görev dağılımı, iletişim düzeni ve zaman kaydı tablosunun kurulması | A1 |
|  | **I** | **Proje yönetimi dokümanları (WBS, Gantt, risk, RACI)** | **A** |
| 4 | I1 | WBS ve faaliyet listesinin hazırlanması | A2, A3 |
| 5 | I2 | Öncül ve süre tabloları, CPM zaman hesabı ve Gantt şeması | I1 |
| 6 | I3 | İş gücü, RACI, kaynak ve bütçe planı | I2 |
| 7 | I4 | Risk kaydı, KPI'lar ve raporun 1–13. bölüm taslağı | I3 |
|  | **B** | **Esnaf görüşmeleri, örnek mesaj toplama** | **A** |
| 8 | B1 | Görüşme formu ve soru listesinin hazırlanması | A2 |
| 9 | B2 | Esnaf görüşmeleri ve gereksinimlerin çıkarılması | B1 |
| 10 | B3 | Örnek müşteri mesajlarının toplanması ve anonimleştirilmesi | B1 |
|  | **C** | **Kurulum ve çekirdek asistan** | **A** |
| 11 | C1 | Rapor Sistemi altyapısının uyarlanması (kimlik, klasör, build.py) | A2 |
| 12 | C2 | Yapay zeka API bağlantısı, sağlayıcı seçimi, tarayıcıdan çağrı ve CSP doğrulaması | C1 |
| 13 | C3 | Sınıflandırma, bilgi çıkarma ve cevap önerisi (yapılandırılmış JSON) | C2 |
|  | **D** | **İşletme profili modülü** | **C** |
| 14 | D1 | Profil veri modeli ve veritabanı şeması | C3 |
| 15 | D2 | Profil düzenleme ekranı ve profil seçici | D1 |
| 16 | D3 | Pastane ve butik profillerinin yüklenmesi ve denenmesi | D1 |
|  | **E** | **Ekranlar: müşteri, panel, detay, görevler** | **D** |
| 17 | E1 | Arayüz teması ve sayfa düzeninin uyarlanması (Kaynak Yönetimi V2.0.0) | D2, D3 |
| 18 | E2 | Müşteri ekranı (WhatsApp benzeri sohbet) | E1 |
| 19 | E3 | Gelen talepler paneli ve talep detayı (onayla ve gönder) | E1 |
| 20 | E4 | Görevler ekranı ve birime aktarım: birim bazlı görev panosu, talebi birime ve birimden birime aktarma, gecikme ve "aktarım bekliyor" uyarıları | E1 |
|  | **F** | **Test seti (işletme başına ~30 etiketli mesaj)** | **B** |
| 21 | F1 | Etiketleme kılavuzu ve test seti biçimi | B2, B3 |
| 22 | F2 | Pastane test seti (~30 etiketli mesaj) | F1 |
| 23 | F3 | Butik test seti (~30 etiketli mesaj) | F1 |
| 24 | F4 | Test setinin çapraz kontrolü ve KVKK denetimi | F2, F3 |
|  | **G** | **Test, doğruluk ölçümü, iyileştirme** | **E, F** |
| 25 | G1 | Test setinin asistanla çalıştırılması ve doğruluk ölçümü | E2, E3, F4 |
| 26 | G2 | Hataların düzeltilmesi, istem iyileştirme ve yeniden ölçüm | G1 |
| 27 | G3 | İşleme süresi deneyi (20 mesaj elle / asistanla) ve yeni profil kurulum süresi ölçümü | G1 |
|  | **H** | **Final sunumu ve demo senaryosu** | **G** |
| 28 | H1 | Demo senaryosu ve demo veritabanının hazırlanması | G2, E4 |
| 29 | H2 | Yedek demo videosunun kaydı | H1 |
| 30 | H3 | Final sunumunun hazırlanması | G2 |
| 31 | H4 | Sunum ve canlı demo provası | H1, H3 |
|  | **R** | **Proje raporunun tamamlanması (izleme ve sonuç bölümleri)** | **G, I** |
| 32 | R1 | İzleme ve raporlama bölümleri (14–16): S-eğrisi, durum raporları, sapmalar | G2, G3, I4 |
| 33 | R2 | Sonuç bölümü (17): KPI sonuçları, öğrenilen dersler; son okuma | R1 |
|  | **T** | **Proje tamponu (kritik zincir)** | **H, R** |
| 34 | T1 | Proje tamponu (gecikmeleri karşılamak için; planlanmış iş yok) | H2, H4, R2 |

- Kalın satırlar ana faaliyet düzeyindeki öncüllerdir (PROJE_OZETI §8); diğerleri alt faaliyet öncülleridir.
- R'nin öncüllerine I eklendi: raporun planlama bölümleri (I) bitmeden izleme bölümleri (R) yazılamaz. Bu bağ, PROJE_OZETI'deki I bolluğunu (5 gün) üretir.

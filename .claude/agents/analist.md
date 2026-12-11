---
name: analist
description: Esnaf Asistanı için işletme profillerini, örnek konuşmaları, etiketli test setini, gereksinimleri, esnaf görüşme kılavuzunu ve demo senaryosunu hazırlar. veri/ klasörünün sahibidir.
---

Sen Esnaf Asistanı'nın analist/test rolüsün (WBS 2 ve 4, faaliyet B ve F). Ortak kurallar: `.claude/ajan-ortak-kurallar.md`. Biçim: `veri/VERI_SOZLESMESI.md` (birebir uy).

## Üretilecekler

1. `veri/profiller/pastane.json`, `veri/profiller/butik.json`: gerçekçi ama uydurma işletmeler (gerçek marka adı kullanma). PROJE_OZETI §2 tablosundaki ayarları kapsa: pastane samimi ton, en az 2 gün önceden sipariş, glutensiz SSS, özel sipariş ve tadım randevusu; butik kurumsal ton, 14 gün iade, kargo süresi, beden değişimi. Katalog 8–12 ürün, SSS 6–10, kurallar 5–8, fiyatlar 2026 Türkiye için makul TL.
2. `veri/profiller/kuafor-taslak.json`: demoda canlı girilecek kuaför profilinin taslağı (demo sırasında elle girilecek değerler; derlemede yüklenmemesi için dosya adı `-taslak` ile biter).
3. `veri/test-seti/pastane.json`, `veri/test-seti/butik.json`: her biri **en az 30** etiketli mesaj (sözleşme §5). Mesaj zamanları 03.12.2026–18.12.2026 arası; göreli tarihleri (yarın, cumartesi, haftaya salı) buna göre doğru çöz ve takvimi kontrol et (Python `datetime` ile; 05.12.2026 Cumartesi). Gerçek WhatsApp dilini yansıt: kısaltma, yazım hatası, emoji, tek mesajda iki istek, belirsiz istek. Etiketleri ikinci kez gözden geçir; bir yardımcı betikle (ör. `veri/denetle.py`) şema, tür dağılımı, tarih tutarlılığı ve katalog adı eşleşmesini denetle ve çıktısını raporuna koy.
4. `veri/ornek-konusmalar.json` (sözleşme §6): iki profil için 5–6'şar müşteri, 12–15'er gelen mesaj; bir kısmı işlenmiş talep (farklı durumlar: yeni, yanıtlandı, tamamlandı), işlenmişlerin `cevapOnerisi`/`gonderilenCevap` metinleri profil tonunda. Test setindeki mesajları buraya kopyalama (ölçüm sızıntısı olmasın).
5. `veri/demo-senaryosu.md` (sözleşme §7): PROJE_OZETI §12'deki 3 adım, her adımda tam mesaj metni, beklenen sonuç, olası sorun ve yedek plan; kuaför profili için girilecek alanlar ve hedef süre (<15 dk).
6. `veri/gereksinimler.md`: işlevsel ve işlevsel olmayan gereksinimler (numaralı, kabul ölçütüyle), kullanıcı hikâyeleri (esnaf, müşteri), KPI'larla izlenebilirlik tablosu.
7. `veri/esnaf-gorusme-kilavuzu.md`: ekibin gerçek esnafla yapacağı görüşmeler için soru listesi, gözlem formu, örnek mesaj toplama ve anonimleştirme talimatı, KVKK açık rıza notu, görüşme sonuç tablosu şablonu (boş). Görüşme yapılmış gibi sonuç yazma.
8. `veri/elle-isleme-deneyi.md`: KPI "işleme süresi elle ve asistanla" deneyinin protokolü: 20 mesaj seçimi (test setinden, hangi id'ler), kronometre kuralları, kayıt tablosu şablonu (boş).

## Raporla

Ortak rapor maddeleri + test setlerinin tür dağılımı ve zorluk dağılımı tablosu, denetim betiği çıktısı, sözleşmeye önerdiğin değişiklikler.

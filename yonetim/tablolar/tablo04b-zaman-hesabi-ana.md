# Tablo 4b Ana Faaliyet Düzeyinde Zaman Hesabı

| Kod | Faaliyet | Süre | Öncüller | Erken Başlama | Erken Bitiş | Geç Başlama | Geç Bitiş | Toplam Bolluk | Başlangıç Tarihi | Bitiş Tarihi | Kritik | Sorumlu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | Başlatma belgesi, kapsam, sektör seçimi | 2 | — | 0 | 2 | 0 | 2 | 0 | 01.12.2026 | 02.12.2026 | Evet | Mehmet Sait Erikel, Esra Dağ, Mehmet Zafer Önder |
| I | Proje yönetimi dokümanları (WBS, Gantt, risk, RACI) | 4 | A | 2 | 6 | 7 | 11 | 5 | 03.12.2026 | 08.12.2026 | — | Mehmet Sait Erikel, Esra Dağ |
| B | Esnaf görüşmeleri, örnek mesaj toplama | 2 | A | 2 | 4 | 4 | 6 | 2 | 03.12.2026 | 04.12.2026 | — | Esra Dağ, Mehmet Sait Erikel |
| C | Kurulum ve çekirdek asistan | 3 | A | 2 | 5 | 2 | 5 | 0 | 03.12.2026 | 07.12.2026 | Evet | Mehmet Zafer Önder |
| D | İşletme profili modülü | 2 | C | 5 | 7 | 5 | 7 | 0 | 08.12.2026 | 09.12.2026 | Evet | Mehmet Zafer Önder |
| E | Ekranlar: müşteri, panel, detay, görevler | 2 | D | 7 | 9 | 7 | 9 | 0 | 10.12.2026 | 11.12.2026 | Evet | Mehmet Zafer Önder |
| F | Test seti (işletme başına ~30 etiketli mesaj) | 3 | B | 4 | 7 | 6 | 9 | 2 | 07.12.2026 | 09.12.2026 | — | Esra Dağ, Mehmet Sait Erikel |
| G | Test, doğruluk ölçümü, iyileştirme | 2 | E, F | 9 | 11 | 9 | 11 | 0 | 14.12.2026 | 15.12.2026 | Evet | Mehmet Zafer Önder (yazılım), Esra Dağ ve Mehmet Sait Erikel (test) |
| H | Final sunumu ve demo senaryosu | 2 | G | 11 | 13 | 11 | 13 | 0 | 16.12.2026 | 17.12.2026 | Evet | Mehmet Sait Erikel, Mehmet Zafer Önder, Esra Dağ |
| R | Proje raporunun tamamlanması (izleme ve sonuç bölümleri) | 2 | G, I | 11 | 13 | 11 | 13 | 0 | 16.12.2026 | 17.12.2026 | Evet | Esra Dağ, Mehmet Sait Erikel |
| T | Proje tamponu (kritik zincir) | 2 | H, R | 13 | 15 | 13 | 15 | 0 | 18.12.2026 | 21.12.2026 | Evet | Ekip ortak kararı (hesap veren: Mehmet Sait Erikel) |

- Kritik yollar: A → C → D → E → G → H → T ; A → C → D → E → G → R → T (tampon hariç 13 iş günü + 2 gün tampon).
- T: proje tamponu (kritik zincir yaklaşımı; faaliyetlere dağıtılmaz).

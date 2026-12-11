# PROJE_OZETI §8 ile Tutarlılık Kontrolü

| Kod | Süre | Öncül (plan) | Öncül (PROJE_OZETI) | Başl.–Bitiş (hesap) | Başl.–Bitiş (PROJE_OZETI) | Bolluk (hesap) | Bolluk (PROJE_OZETI) | Sonuç |
|---|---|---|---|---|---|---|---|---|
| A | 2 | — | — | 0–2 | 0–2 | 0 | 0 | Tutarlı |
| I | 4 | A | A | 2–6 | 2–6 | 5 | 5 | Tutarlı |
| B | 2 | A | A | 2–4 | 2–4 | 2 | 2 | Tutarlı |
| C | 3 | A | A | 2–5 | 2–5 | 0 | 0 | Tutarlı |
| D | 2 | C | C | 5–7 | 5–7 | 0 | 0 | Tutarlı |
| E | 2 | D | D | 7–9 | 7–9 | 0 | 0 | Tutarlı |
| F | 3 | B | B | 4–7 | 4–7 | 2 | 2 | Tutarlı |
| G | 2 | E, F | E, F | 9–11 | 9–11 | 0 | 0 | Tutarlı |
| H | 2 | G | G | 11–13 | 11–13 | 0 | 0 | Tutarlı |
| R | 2 | G, I | G, I | 11–13 | 11–13 | 0 | 0 | Tutarlı |
| T | 2 | H, R | H, R | 13–15 | 13–15 | 0 |  | Tutarlı |

- Hesaplanan proje süresi 15 iş günü (PROJE_OZETI: 15); tamponsuz kritik yol 13 gün (PROJE_OZETI: 13).
- Hesaplanan bitiş 21.12.2026 (PROJE_OZETI: 21.12.2026).
- Hesaplanan kritik yollar: A → C → D → E → G → H → T ; A → C → D → E → G → R → T. PROJE_OZETI de iki kritik yolu (… → G → H ve … → G → R) gösterir.
- R ← G, I bağı (raporun 1–12. bölümleri bitmeden izleme bölümleri yazılmaz) PROJE_OZETI §8'e 02.12.2026'da işlendi; I'nın 5 günlük bolluğu bu bağla tutar.
- Alt faaliyet düzeyindeki CPM, ana faaliyetlerin başlangıç–bitişlerini aynen üretir: evet.
- Dengelenmiş programın öncül/geç bitiş ihlali: yok.

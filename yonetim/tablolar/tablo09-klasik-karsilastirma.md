# Tablo 9 Klasik Tahmin (Yapay Zekasız, PERT) ile Yapay Zeka Destekli Planın Karşılaştırılması

| Kod | Faaliyet | a (iyimser) | m (en olası) | b (kötümser) | Klasik te (PERT), gün | σ, gün | Klasik işçilik, TL | YZ destekli plan, gün | YZ destekli işçilik, TL | Planlanan süre kazancı | Gerçekleşen süre, gün | Gerçekleşen maliyet, TL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C | Kurulum ve çekirdek asistan | 5 | 8 | 14 | 8,50 | 1,50 | 47.600 | 3 | 16.800 | %65 | [doldurulacak] | [doldurulacak] |
| D | İşletme profili modülü | 3 | 5 | 8 | 5,17 | 0,83 | 36.167 | 2 | 14.000 | %61 | [doldurulacak] | [doldurulacak] |
| E | Ekranlar: müşteri, panel, detay, görevler | 6 | 9 | 15 | 9,50 | 1,50 | 59.850 | 2 | 12.600 | %79 | [doldurulacak] | [doldurulacak] |
| G | Test, doğruluk ölçümü, iyileştirme | 3 | 4 | 7 | 4,33 | 0,67 | 42.467 | 2 | 19.600 | %54 | [doldurulacak] | [doldurulacak] |
|  | **Geliştirme toplamı (C+D+E+G)** | **17** | **26** | **44** | **27,50** | **2,37** | **186.083** | **9** | **63.000** | **%67** | **[doldurulacak]** | **[doldurulacak]** |
|  | **Proje toplamı (tampon dahil)** |  |  |  | **33,50** |  | **284.083** | **15** | **161.960** | **%55** | **[doldurulacak]** | **[doldurulacak]** |

- te = (a + 4m + b) / 6, σ = (b − a) / 6. Klasik tahminler varsayım (ekip tahmini, onay bekliyor).
- Klasik işçilik = YZ destekli plandaki iş gücü karışımı × (te / plan süresi). Toplam satırında σ = √(Σσ²).
- Proje satırı: klasik sürelerle yeniden hesaplanan kritik yol A → C → D → E → G → H → T; toplam bütçe API dahil. Klasik senaryoda kodlama asistanı aboneliği (O1) yoktur; uygulamanın kendi API çağrıları aynı kabul edilir.
- API maliyeti iki senaryoda da varsayılan sağlayıcıyla (Google Gemini, ücretsiz katman) 0,00 TL'dir; yedek sağlayıcı tutarı (780,00 TL) iki senaryoda da bütçe dışıdır, bu yüzden karşılaştırma etkilenmez.
- Gerçekleşen sütunları proje sonunda zaman-kaydi.xlsx'ten doldurulacaktır.

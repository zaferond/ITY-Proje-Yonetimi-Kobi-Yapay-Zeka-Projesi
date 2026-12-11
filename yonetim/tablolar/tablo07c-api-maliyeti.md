# Tablo 7c Yapay Zeka API Maliyeti Hesabı (varsayılan ve yedek sağlayıcı)

| Kalem | Varsayılan sağlayıcı (bütçede) | Yedek sağlayıcı (bütçe dışı) | Kaynak |
|---|---|---|---|
| Sağlayıcı | Google Gemini (K2) | Anthropic Claude (K11) | Proje kararı 03.12.2026 |
| Katman | Ücretsiz katman | Ücretli (kullandıkça öde) | Proje kararı |
| Model | Admin ekranında listeden seçilen Gemini modeli | claude-opus-5-5 | Proje kararı |
| Girdi birim fiyatı | 0 USD / 1M token | 4 USD / 1M token | Ücretsiz katman (kota sınırlı) / ekibin verdiği birim fiyat |
| Çıktı birim fiyatı | 0 USD / 1M token | 20 USD / 1M token | Ücretsiz katman (kota sınırlı) / ekibin verdiği birim fiyat |
| Çağrı başına girdi | 3.000 token | 3.000 token | Varsayım (profil + sohbet geçmişi) |
| Çağrı başına çıktı | 700 token | 700 token | Varsayım (JSON + cevap önerisi) |
| Çağrı başına maliyet | 0,0000 USD = 0,000 TL | 0,0260 USD = 1,248 TL | Hesap |
| Planlanan çağrı sayısı | 625 | 625 | Varsayım (tablo07b) |
| Toplam API maliyeti | 0,00 USD = 0,00 TL | 16,25 USD = 780,00 TL | Hesap |
| Toplam bütçeye dahil mi? | Evet (planlanan) | Hayır: yedek bütçe / risk karşılığı | Karar 03.12.2026; risk R11, R17, R18 |
| Dolar kuru | 1 USD = 48,00 TL | 1 USD = 48,00 TL | Varsayım |

- Çağrı başına maliyet = (girdi token × girdi fiyatı + çıktı token × çıktı fiyatı) / 1.000.000.
- Ücretsiz katmanda dakikalık ve günlük istek sınırı vardır; ölçüm istekleri hız sınırıyla gönderilir (risk R17).
- Yedek tutar, 03.12.2026 öncesi planın (yalnız Claude) API tutarıyla aynı varsayımlardan hesaplanır.
- Claude'a geçilirse sağlayıcı hesabında aylık harcama limiti tanımlanması önerilir (risk R11).

# Tablo 11 Planlama Varsayımları

| Konu | Değer | Kaynak |
|---|---|---|
| Saatlik ücret | Her ekip üyesi için 700 TL/saat (tek ücret) | Varsayım. Aralık 2026 için kaba serbest çalışan piyasa tahmini; ödeme yapılmaz, adam-saat maliyetini göstermek için kullanılır. Ekipte rol ayrımı olmadığından herkes için aynıdır. |
| Günlük çalışma | Tam yüklemede kişi başı 8 saat/gün; yüzdeler bu süreye göre | Varsayım |
| Dolar kuru | 1 USD = 48,00 TL | Varsayım (Aralık 2026 için tahmini kur); gerçek kur proje sonunda güncellenir. |
| Yapay zeka sağlayıcısı | Varsayılan: Google Gemini, ücretsiz katman (0 TL; dakikalık ve günlük istek sınırı var). Yedek: Claude (claude-opus-5-5, ücretli), yalnız Gemini kullanılamazsa | Kullanıcı kararı 03.12.2026 (PROJE_OZETI karar kaydı) |
| API birim fiyatı | Gemini ücretsiz katman: 0 USD. Yedek claude-opus-5-5: girdi 4 USD / 1M token, çıktı 20 USD / 1M token | Claude fiyatı proje ekibinin verdiği birim fiyattır; Gemini ücretsiz katmanında ücret alınmaz |
| Ücretsiz katman koşulları | İstek sayısı dakikalık ve günlük sınırlıdır; ölçüm istekleri hız sınırıyla gönderilir. Ücretsiz katmanda gönderilen istemler Google'ın ürün geliştirmesinde kullanılabilir; projede yalnız uydurma/anonim veri kullanılır | Sağlayıcı koşulları; sınırlar sağlayıcı tarafından değiştirilebilir (risk R17, R18) |
| Yedek API bütçesi | Gemini kullanılamazsa planlanan tüm çağrıların Claude ile yapılması durumundaki tahmini tutar; toplam bütçeye eklenmez, risk karşılığıdır (tutar: tablo07c) | Hesap (aynı çağrı sayısı ve token varsayımlarıyla) |
| API çağrı sayısı ve token | Toplam çağrı alt faaliyetlere göre planlandı (geliştirme denemeleri, ölçüm, demo); çağrı başına ortalama 3.000 girdi + 700 çıktı token | Varsayım (işletme profili + sohbet geçmişi ≈ 3.000 token, JSON çıktı + cevap önerisi ≈ 700 token) |
| Kodlama asistanı aboneliği | 1 ay × 100 USD | Varsayım; yazılım geliştirmede kullanılan yapay zeka kodlama aracının gerçek ücret modeli ekipçe teyit edilecek |
| Donanım ve yazılım lisansları | Bilgisayarlar, Word/PowerPoint, Chrome mevcut; projeye ek maliyet 0 TL | Varsayım (amortisman hesaplanmadı) |
| Tampon | 2 iş günlük proje tamponunda planlanmış iş ve maliyet yok; kullanılırsa sapma olarak izlenir | Kritik zincir yaklaşımı (PROJE_OZETI §8) |
| İzleme eforu | Günlük zaman kaydı ve haftalık durum raporu için ayrı faaliyet açılmadı (kişi başı günde ~15 dk); I ve R faaliyetlerinin içinde kabul edildi | Varsayım |

- Bu varsayımlar değişirse plan.json güncellenir ve betikler yeniden çalıştırılır.

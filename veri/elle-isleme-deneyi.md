# Elle ve Asistanla İşleme Süresi Deneyi (protokol)

Sürüm 2 · 12.12.2026 · KPI: "İşleme süresi: elle ve asistanla" (PROJE_OZETI §10), hedef **20 mesajın toplam işlem süresinde en az %50 azalma**
Planlanan uygulama: faaliyet G (test ve ölçüm), [tarih doldurulacak] · Durum: **henüz uygulanmadı**, tablolar boştur.

## 1. Tanımlar

- **İşleme:** Bir müşteri mesajını okuyup (1) türünü belirlemek, (2) ürün, adet, tarih, saat ve eksik bilgiyi yazmak, (3) gönderilmeye hazır bir cevap metni oluşturmak.
- **Elle süre (T_elle):** Mesaj kartı açıldığı an → işleme formu ve cevap metni tamamlanıp "bitti" denildiği an.
- **Asistanla süre (T_asistan):** Mesaj müşteri ekranından gönderildiği an (yapay zeka bekleme süresi **dahil**) → esnaf panelinde "Onayla ve gönder"e basıldığı an.
- **Süre azalması** = 1 − (ΣT_asistan / ΣT_elle). Hedef ≥ 0,50. Ek olarak mesaj başına medyan süreler raporlanır.

## 2. Mesaj seçimi (20 mesaj, test setinden)

Tür ve zorluk dağılımı test setine yakın tutuldu: 10 pastane + 10 butik, her türden en az 1, 4 zor (%20).

| Sıra | Id | Tür | Zorluk |
|---|---|---|---|
| 1 | pastane-01 | siparis | kolay |
| 2 | butik-02 | soru | kolay |
| 3 | pastane-05 | sikayet | orta |
| 4 | butik-06 | beden_degisimi | kolay |
| 5 | pastane-07 | tadim_randevusu | orta |
| 6 | butik-09 | siparis | orta |
| 7 | pastane-09 | siparis | zor |
| 8 | butik-14 | iade | orta |
| 9 | pastane-03 | soru | kolay |
| 10 | butik-18 | sikayet | zor |
| 11 | pastane-26 | iade | kolay |
| 12 | butik-01 | siparis | kolay |
| 13 | pastane-13 | siparis | zor |
| 14 | butik-23 | sikayet | orta |
| 15 | pastane-20 | diger | kolay |
| 16 | butik-19 | soru | orta |
| 17 | pastane-22 | soru | orta |
| 18 | butik-31 | siparis | zor |
| 19 | pastane-04 | siparis | orta |
| 20 | butik-24 | diger | kolay |

Mesajlar her iki koşulda **aynı sırayla** işlenir. Mesaj zamanı olarak test setindeki `zaman` değeri esas alınır (göreli tarihler buna göre çözülür); asistanla koşulda uygulama gerçek saati kullanıyorsa bu fark tarih doğruluğu için not edilir, süre ölçümünü etkilemez.

## 3. Katılımcı ve malzeme

- **Uygulayan:** Test setini etiketlemeyen bir ekip üyesi (öneri: proje yöneticisi). Analist etiketleri bildiği için elle koşulda avantajlıdır; uygulayamaz, yalnız kronometre ve kayıt tutar.
- **Elle koşul malzemesi:** İlgili profilin çıktısı (katalog, SSS, kurallar; `veri/profiller/*.json`'dan okunur hale getirilmiş tek sayfa), mesaj kartları (her kartta yalnız `zaman` ve `metin`), boş işleme formu (§6), düz metin düzenleyici (cevap metni için).
- **Asistanla koşul malzemesi:** Esnaf Asistanı, aynı profiller, API anahtarı girili, görüşme geçmişi boş, öğrenme kapalı; mesajlar ayrı bir ekip üyesi tarafından müşteri ekranından yapıştırılır.
- **Kronometre:** Telefon kronometresi (tur özelliği) veya ekran kaydı zaman damgası; saniye çözünürlüğü.

Her mesaj için ayrı bir deneme müşterisi açın. İki profili başlangıç hallerinde kullanın. Deney boyunca sürümü, modeli ve profilleri değiştirmeyin. Her turda tarih, uygulayan, başlangıç saati, sürüm ve varsa yedek model kullanımını kaydedin. Göreli tarihleri her koşulun gerçek mesaj gününe göre kontrol edin.

**Takvim kontrolü.** G3 tek güne planlandı. Testi uygulayacak kişinin etiketleme görevinden bağımsız olduğunu ve çalışma kapasitesini önceden kontrol edin. Bir günlük ara için ilk oturumu önceki iş gününe taşıyıp planı yeniden dengeleyin. Aynı gün yapılırsa iki oturum arasındaki süreyi ve olası öğrenme etkisini rapora yazın.

## 4. Uygulama adımları

1. Uygulayan profili 5 dk inceler (her iki koşuldan önce aynı süre).
2. **Elle koşul (önce):** Kayıt tutan kartı açar ve kronometreyi başlatır → uygulayan formu doldurur ve cevabı yazar → "bitti" der, tur alınır. 20 mesaj tamamlanır.
3. **Ara:** En az 1 gün (öğrenme etkisini azaltmak için). Mümkün değilse en az 2 saat ve bu durum not edilir.
4. **Asistanla koşul (sonra):** Yardımcı mesajı müşteri ekranından gönderir ve kronometre başlar → uygulayan talep detayını açar, gerekirse alanları ve cevabı düzeltir → "Onayla ve gönder" → tur alınır.
5. Her iki koşulda da çıktılar saklanır (elle: form + metin; asistan: veritabanındaki `talepler[]`, `gonderilenCevap`).

**Kronometre kuralları**

- Kesinti (telefon, soru, teknik sorun) olursa kronometre durdurulur, kesinti süresi düşülür ve "Not" sütununa yazılır.
- Yapay zeka hata verirse: süre durdurulmaz, yeniden deneme dahil ölçülür; 2 dk'yı aşarsa mesaj "başarısız" işaretlenir ve ΣT hesabına 2 dk ile girer (iyimser sonucu önlemek için).
- Uygulayan profil çıktısına her iki koşulda da bakabilir; internetten bilgi aramaz.
- Bir mesajda elle 5 dk'yı aşan süre olduğu gibi kaydedilir (kesilmez).

## 5. Kalite denetimi

Hız, kaliteden ödün verilerek kazanılmamalıdır. Her iki koşulun çıktısı test setindeki `beklenen` değerlerle karşılaştırılır:

| Ölçüt | Nasıl |
|---|---|
| Tür doğru mu | `beklenen.tur` ile eşleşme |
| Alan doğruluğu | Sözleşme §5 kuralı (ürün adında normalleştirilmiş tam eşleşme, adette sayısal eşitlik, tarihte aynı gün. Saat ayrıca incelenir) |
| Cevapta yanlış/uydurma bilgi | Profilde olmayan fiyat, ürün, söz: var/yok (iki ekip üyesi bağımsız değerlendirir, ayrışmada tartışarak karar) |
| Ton uyumu | Profil tonuna uygun: evet/hayır |

Asistanla koşulda doğruluk elle koşuldan 10 puandan fazla düşükse, süre azalması raporda bu uyarıyla birlikte verilir.

## 6. Kayıt tablosu (boş şablon)

Uygulayan: [doldurulacak] · Kayıt tutan: [doldurulacak] · Elle koşul tarihi: [doldurulacak] · Asistanla koşul tarihi: [doldurulacak] · Model/efor: [doldurulacak]

| Sıra | Id | T_elle (sn) | Elle tür doğru | Elle alan doğru/beklenen | Elle uydurma bilgi | T_asistan (sn) | Asistan tür doğru | Asistan alan doğru/beklenen | Esnaf düzeltti mi | Asistan uydurma bilgi | Not |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | pastane-01 | | | | | | | | | | |
| 2 | butik-02 | | | | | | | | | | |
| 3 | pastane-05 | | | | | | | | | | |
| 4 | butik-06 | | | | | | | | | | |
| 5 | pastane-07 | | | | | | | | | | |
| 6 | butik-09 | | | | | | | | | | |
| 7 | pastane-09 | | | | | | | | | | |
| 8 | butik-14 | | | | | | | | | | |
| 9 | pastane-03 | | | | | | | | | | |
| 10 | butik-18 | | | | | | | | | | |
| 11 | pastane-26 | | | | | | | | | | |
| 12 | butik-01 | | | | | | | | | | |
| 13 | pastane-13 | | | | | | | | | | |
| 14 | butik-23 | | | | | | | | | | |
| 15 | pastane-20 | | | | | | | | | | |
| 16 | butik-19 | | | | | | | | | | |
| 17 | pastane-22 | | | | | | | | | | |
| 18 | butik-31 | | | | | | | | | | |
| 19 | pastane-04 | | | | | | | | | | |
| 20 | butik-24 | | | | | | | | | | |

### Özet (deney sonrası)

| Gösterge | Elle | Asistanla |
|---|---|---|
| Toplam süre ΣT (sn) | [doldurulacak] | [doldurulacak] |
| Mesaj başına medyan (sn) | [doldurulacak] | [doldurulacak] |
| Tür doğruluğu | [doldurulacak] | [doldurulacak] |
| Alan doğruluğu | [doldurulacak] | [doldurulacak] |
| Uydurma bilgi içeren cevap sayısı | [doldurulacak] | [doldurulacak] |
| Esnafın düzelttiği öneri sayısı | – | [doldurulacak] |
| **Süre azalması** 1 − ΣT_asistan/ΣT_elle | [doldurulacak] (hedef ≥ %50) | |

## 7. Geçerlilik notları (raporda belirtilecek)

- **Sıra etkisi:** KPI tanımı gereği önce elle, sonra asistanla işlenir; ikinci turda mesajlar tanıdık olduğu için sonuç asistan lehine yanlı olabilir. Ara süre (§4.3) bunu azaltır, tamamen gidermez. Zaman kalırsa ikinci bir uygulayanla ters sıra (önce asistan, sonra elle) tekrarlanır ve iki sonuç birlikte raporlanır.
- **Tek uygulayan:** Bireysel hız farkları sonucu etkiler; sonuç genellenmez, prototip ölçümü olarak sunulur.
- **Uydurma mesajlar:** Gerçek esnaf mesajları değildir; görüşme kalıpları (bkz. `esnaf-gorusme-kilavuzu.md`) bu sınırlılığı kısmen azaltır.
- **Ağ gecikmesi:** Asistan süresi internet hızına bağlıdır; ölçüm sırasındaki bağlantı (Wi-Fi/kablolu) not edilir.

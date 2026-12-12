# Veri Sözleşmesi

Geliştirici (`kaynak/`) ve analist (`veri/`) ajanlarının ortak dili. Bir alan eklenecek/değişecekse önce bu dosya güncellenir. Tüm dosyalar UTF-8 JSON, girintili (2 boşluk), Türkçe metin.

## 1. Kimlikler ve tarih biçimi

- Kimlikler kısa, ASCII, küçük harf: `pastane`, `butik`, `m-pastane-001`, `t-000123`.
- Zaman damgası ISO 8601 yerel saat: `2026-12-05T14:32:00+03:00`. Tarih alanları `YYYY-MM-DD`, saat `HH:MM`.

## 2. İşletme profili (`veri/profiller/<id>.json`)

```json
{
  "id": "pastane",
  "ad": "Tatlı Köşe Pastanesi",
  "sektor": "Pastane",
  "tanitim": "Kadıköy'de butik pasta ve tatlı atölyesi. ...",
  "ton": "samimi",                       // "samimi" | "kurumsal" | "resmi" | serbest metin
  "imza": "Tatlı Köşe",                  // cevabın sonuna eklenen ad
  "calismaSaatleri": "Salı–Pazar 09:00–20:00",
  "katalog": [
    { "ad": "Çikolatalı Yaş Pasta", "fiyat": "1.250 TL (8–10 kişilik)", "aciklama": "...", "secenekler": "8, 12, 16, 20 kişilik" }
  ],
  "talepTurleri": [
    { "kod": "siparis", "ad": "Sipariş", "aciklama": "Ürün satın alma veya özel sipariş isteği", "birim": "mutfak" }
  ],
  "birimler": [
    { "kod": "mutfak", "ad": "Üretim Mutfağı", "aciklama": "Pasta ve tatlıların hazırlanması" }
  ],
  "sss": [ { "soru": "Glutensiz pastanız var mı?", "cevap": "..." } ],
  "kurallar": [ "Özel pasta siparişleri en az 2 gün önceden verilir." ],
  "toplanacakBilgiler": [
    { "alan": "tarih", "etiket": "Teslim tarihi", "turler": ["siparis"], "zorunlu": true }
  ]
}
```

Kurallar:
- `talepTurleri` her profilde **en az** şu 5 çekirdek kodu içerir: `siparis`, `soru`, `sikayet`, `iade`, `diger`. Profil bunlara kendi türlerini ekleyebilir (pastane: `tadim_randevusu`; butik: `beden_degisimi`; kuaför: `randevu`). `kod` ASCII küçük harf ve alt çizgi.
- `toplanacakBilgiler[].alan` ASCII küçük harf/alt çizgi. Şu **standart alanlar** her profilde aynı adla kullanılır ve doğruluk ölçümü bunlarla yapılır:
  - `urun`: katalogdaki ürün adı (katalogda yoksa müşterinin yazdığı ürün)
  - `adet`: sipariş edilen ürün sayısı (tam sayı). "15 kişilik pasta" → `adet: 1`, `kisi_sayisi: 15`.
  - `tarih`: teslim/randevu tarihi `YYYY-MM-DD` (göreli ifadeler mesaj zamanına göre çözülür: "cumartesi" = mesaj tarihinden sonraki ilk cumartesi)
  - `saat`: `HH:MM`
- Profile özel alan örnekleri: pastane `kisi_sayisi`, `pasta_yazisi`, `teslimat_sekli`; butik `beden`, `renk`, `siparis_no`, `adres`; kuaför `hizmet`, `personel`.
- `turler` boş dizi ise alan tüm talep türleri için geçerlidir.
- **Standart alanlar listede her zaman bulunur, eş anlamlı alan açılmaz (10.12.2026):** `urun`, `adet`, `tarih`, `saat` profil ekranında silinemeyen satırlar olarak görünür (etiketi, türleri ve zorunluluğu değiştirilebilir). Aynı bilgi için açılan özel alan (ör. `miktar`, `sayi`, `teslim_tarihi`, `teslim_saati`, `urun_adi`) standart alana birleştirilir: türler birleşir, zorunluluk "veya" ile alınır. Gerekçe: yapay zeka "1 adet" bilgisini standart `adet`e yazar; ayrı bir zorunlu `miktar` alanı boş kalır ve talep "Bilgi bekleniyor"da takılır. Uygulama eski veritabanlarında bu birleştirmeyi açılışta bir kez yapar, talepteki değerleri standart alana taşır ve eksik bilgileri yeniden hesaplar (günlük: `profil-alan-birlestirildi`).
- `talepTurleri[].bildirim` (isteğe bağlı, 10.12.2026): müşteri durum bildirimi şablonları `{ "basladi": "...", "tamamlandi": "..." }`. `basladi`: talebin işi bir birimde ilk kez **Yapılıyor**'a geçince; `tamamlandi`: talebin son görevi bitince önerilen mesaj. Boş metin: o aşamada bildirim önerilmez. Alan yoksa tür koduna göre varsayılan metin kullanılır (sipariş: "hazırlanmaya başladı" / "hazır"; iade, şikayet, değişim için uygun metinler; adında `randevu` geçen türlerde yalnız "randevunuz oluşturuldu"; soru ve diğer: bildirim yok). Yer tutucular `{ad}` `{urun}` `{zaman}` `{isletme}`; `[ ]` içindeki bölüm, içindeki bilgi boşsa çıkarılır; imza otomatik eklenir. Metin yapay zeka çağrısı olmadan doldurulur; bildirim yalnız esnaf onayıyla gider.
- `birimler` (03.12.2026 eklendi): işletmenin işi devrettiği birimler (mutfak, paketleme/teslimat, kasa, yönetim…). `kod` ASCII küçük harf/alt çizgi, profil içinde benzersiz. Her profilde en az 2 birim; küçük işletmede "Ben (sahip)" gibi tek kişilik birim de olabilir. Eski profilde alan yoksa uygulama `[{ "kod": "genel", "ad": "Genel", "aciklama": "Tüm işler" }]` kabul eder.
- `talepTurleri[].birim` (isteğe bağlı): bu türdeki talep yanıtlandıktan sonra işin aktarılacağı **varsayılan birim** kodu; `null`/yoksa tür aktarım gerektirmez (ör. `soru`). Esnaf aktarırken başka birim seçebilir. Yapay zeka birim seçmez; eşleme bu alandan gelir (§4 çıktı şeması değişmez).
- Hizmet işletmeleri (kuaför) ürün yerine kendi `hizmet` alanını kullanabilir; standart alanlar o profilde zorunlu değildir, ölçüm yalnız pastane ve butik test setleriyle yapılır.

## 3. Veritabanı (`~/Desktop/KobiYapayZekaProjesi/veritabani.json`)

```json
{
  "uygulama": "esnaf-asistani",
  "sema": 2,
  "olusturma": "2026-12-02T19:40:00+03:00",
  "ayarlar": { "aktifProfil": "pastane", "saglayici": "gemini", "model": "<gemini flash modeli>", "efor": "low" },
  "profiller": [ /* §2 */ ],
  "musteriler": [ { "id": "c-001", "profilId": "pastane", "ad": "Ayşe K.", "renk": "#6b8afd" } ],
  "mesajlar": [
    { "id": "m-000001", "profilId": "pastane", "musteriId": "c-001", "yon": "gelen", "metin": "...", "zaman": "...", "talepId": "t-000001" }
  ],
  "talepler": [
    {
      "id": "t-000001", "profilId": "pastane", "musteriId": "c-001", "mesajIdleri": ["m-000001"],
      "tur": "siparis", "ozet": "Cumartesi 15 kişilik çikolatalı pasta",
      "bilgiler": { "urun": "Çikolatalı Yaş Pasta", "adet": 1, "tarih": "2026-12-05", "saat": null, "kisi_sayisi": 15, "pasta_yazisi": "İyi ki doğdun Ece" },
      "eksikBilgiler": ["saat"], "aciliyet": "orta",
      "durum": "yeni",                    // "yeni" | "yanitlandi" | "islemde" | "tamamlandi"
      "gorevIdleri": [],                  // bu talepten açılan görevler (birime aktarımlar)
      "cevapOnerisi": "...", "gonderilenCevap": null,
      "olusturma": "...", "guncelleme": "...",
      "ai": { "saglayici": "anthropic", "model": "claude-opus-5-5", "sureMs": 2140, "girdiToken": 1830, "ciktiToken": 410, "hata": null }
    }
  ],
  "gorevler": [
    {
      "id": "g-000001", "profilId": "pastane", "talepId": "t-000001", "musteriId": "c-001",
      "birim": "mutfak",                  // profil.birimler[].kod
      "baslik": "Çikolatalı Yaş Pasta, 15 kişilik hazırla",
      "aciklama": "Pasta yazısı: İyi ki doğdun Ece. Teslim: gel-al.",
      "sonTarih": "2026-12-05", "sonSaat": "14:00",   // talep bilgilerinden önerilir, düzenlenebilir; yoksa null
      "oncelik": "orta",                  // "dusuk" | "orta" | "yuksek" (talep aciliyetinden)
      "durum": "bekliyor",                // "bekliyor" | "yapiliyor" | "tamamlandi" | "iptal"
      "oncekiGorevId": null,              // başka birimden aktarıldıysa önceki görev (ör. mutfak → teslimat)
      "olusturma": "...", "guncelleme": "...", "tamamlanma": null,
      "gecmis": [ { "zaman": "...", "islem": "olusturuldu", "detay": "Mutfak'a aktarıldı" } ]   // olusturuldu | basladi | tamamlandi | aktarildi | not | iptal | geri_alindi
    }
  ],
  "olcumler": [ /* Admin > Test Ölçümü sonuçları, §5 */ ],
  "gunluk": [ { "zaman": "...", "islem": "talep-onaylandi", "detay": "t-000001" } ]
}
```

- `mesajlar[].yon`: `gelen` (müşteri → işletme) veya `giden` (onaylanmış cevap). Giden mesaj yalnız esnaf onayıyla oluşur. Henüz işlenmemiş gelen mesajda `talepId: null`.
- `talepler[].gonderilenCevap`: esnafın onaylayıp gönderdiği son cevap. Yapay zeka çağrısı başarısızsa talep `durum: "yeni"` kalır, `ai.hata` doludur ve arayüz "İşlenemedi" rozeti ile "Yeniden Dene" gösterir.
- **Talep durumu ve görevler (03.12.2026):** `yeni` (esnafın yanıtlaması gerekiyor) → `yanitlandi` (cevap gitti) → `islemde` (en az bir açık görevi var: `bekliyor`/`yapiliyor`) → `tamamlandi`.
  - Görev açılınca (birime aktarım) talep `islemde` olur. Cevap gönderildiğinde talebin açık görevi varsa durum `islemde`, yoksa `yanitlandi` olur; `tamamlandi` talebe gönderilen bildirim (ör. "siparişiniz hazır") durumu değiştirmez.
  - Talebin son açık görevi `tamamlandi`/`iptal` olunca: en az bir görevi `tamamlandi` ise talep `tamamlandi` olur ve esnafa "Müşteriye haber ver" önerilir; görevlerin hepsi `iptal` ise talep cevap gönderilmişse `yanitlandi`, gönderilmemişse `yeni` olur. Müşteri yeni mesaj yazarsa talep yine `yeni`ye döner (açık görevleri sürer).
  - **`yeni` önceliklidir:** talep `yeni` iken (cevaplanmamış ya da müşteri yeniden yazmış) görev açma, tamamlama, iptal ve aktarma talep durumunu değiştirmez; talep "Yanıt bekleyen"de kalır. Durum, cevap gönderilince yukarıdaki kurala göre (açık görev → `islemde`, görevler bitmiş → `tamamlandi`, yoksa `yanitlandi`) yeniden belirlenir.
  - Yeni mesajın bağlanacağı talep: müşterinin `tamamlandi` olmayan (`yeni`/`yanitlandi`/`islemde`) ve son 24 saatte güncellenmiş talebi varsa mesaj ona eklenir; yoksa yeni talep açılır.
  - **Aksiyon bekliyor:** durumu `yanitlandi` olan, türünün varsayılan birimi tanımlı ve iptal edilmemiş hiç görevi olmayan talep "Aktarım bekliyor" diye işaretlenir; böylece yanıtlanıp birime iletilmeyen iş unutulmaz.
  - **Aktarım koşulları (10.12.2026):** talepten birime ilk aktarım (görev açma) yalnız (1) müşteriye cevap gönderilmişse (`gonderilenCevap` dolu ve durum `yeni` değil) ve (2) profilde bu tür için `zorunlu: true` olan tüm `toplanacakBilgiler` alanları talepte doluysa yapılır (ör. pastanede siparişte `tarih` ve `saat`). Ayrı bir "Birime Aktar" butonu yoktur: aktarım Onayla ve Gönder'den sonra önerilir; "Şimdi değil" denirse "Aktarım bekliyor" uyarısından yapılır. Birimden birime devir (görevler panosu) bu koşullara bağlı değildir.
  - **Durum bildirimleri (10.12.2026):** bildirim giden mesajdır: `tur: "bildirim"`, `asama: "basladi" | "tamamlandi"` (eski kayıtlarda `asama` yoksa `tamamlandi` sayılır). Bildirim talep durumunu ve `gonderilenCevap`'ı değiştirmez. "İş başladı" bir talep için bir kez önerilir; esnaf "Gönderme" derse `talepler[].basladiSoruldu: true` yazılır ve yeniden sorulmaz.
  - **Bilgi bekleniyor:** "Aktarım bekliyor" olup zorunlu bilgisi eksik talep "Bilgi bekleniyor: <alanlar>" diye işaretlenir; eksik bilgi müşteriden gelince (ya da esnaf Bilgiler bölümüne girince) aktarılabilir. `toplanacakBilgiler[].zorunlu` hem asistanın müşteriden istemesini hem bu aktarım koşulunu belirler.
  - Görev aktarımı: görev başka birime aktarılınca eski görev `tamamlandi` (veya esnaf "yanlış birim" derse `iptal`) olur, hedef birimde `oncekiGorevId` dolu yeni görev açılır; ikisi de talebin `gorevIdleri`'ne girer. Eski görevin `gecmis`'ine aynı zamanla `tamamlandi` (ya da `iptal`) ve `aktarildi` (detay: hedef birim, yeni görev id) yazılır; yeni görevin `gecmis`'i `olusturuldu` (detay: kaynak görev id, birim) ile başlar.
  - **Müşteriye bildirim:** tamamlanan talep için esnafın onayladığı "siparişiniz hazır" gibi mesaj normal giden mesajdır, ek olarak `mesajlar[].tur: "bildirim"` taşır (alan yoksa olağan cevap). `gonderilenCevap` son giden mesaj olur; talep durumu değişmez.
  - Gecikme: `sonTarih` (ve varsa `sonSaat`) geçmiş, kapanmamış görev "Gecikti"; bugün olan "Bugün" diye gösterilir.
  - Günlük (`gunluk[].islem`): `gorev-olusturuldu`, `gorev-basladi`, `gorev-tamamlandi`, `gorev-aktarildi`, `gorev-iptal`, `gorev-not`, `gorev-geri-alindi`, `gorev-guncellendi`, `talep-bildirim-gonderildi`.
- **Adet ve analiz (12.12.2026)** Girilmiş adet pozitif tam sayı olmalıdır. Yeni mesaj gelirse önceki analiz atılır ve son mesaj konuşma geçmişiyle yeniden işlenir.
- **Hitap ve nezaket (10.12.2026):** asistanın her cevap önerisi müşteriye `hitap` ile seslenir ("Merhaba Ayşe Hanım,"), her zaman "siz" diliyle ve nazik yazar; profilin tonu (samimi/kurumsal/resmi) sıcaklık düzeyini belirler, nezaketi değil. `hitap` talebe (`ai.hitap`) ve müşteriye (`musteriler[].hitap`, son bilinen) yazılır. Durum bildirimi şablonlarındaki `{ad}` yer tutucusu `hitap` ile doldurulur; hitap yoksa "Değerli müşterimiz" kullanılır. Esnaf hitabı talep detayında düzeltebilir; düzeltme müşteriye kaydedilir ve sonraki cevaplarda kullanılır.
- **Cevaplardan öğrenme (12.12.2026)** asistan çıktısındaki `bilinmeyen_konu` (aşağıda) doluysa, esnaf o talebe cevabı gönderdiğinde (Onayla ve Gönder) uygulama yalnızca ayrı profil onayı verilirse cevabı öğrenir; ek yapay zeka çağrısı yapılmaz:
  - `sss`'e `{ "soru": <bilinmeyen_konu ya da müşteri mesajı>, "cevap": <gönderilen cevap; selamlama satırı, müşteri adı ve imza çıkarılmış>, "kaynak": "T-000123", "ogrenildi": "2026-12-10T..." }` eklenir. Aynı `kaynak` ile kayıt varsa güncellenir.
  - Talepte `bilgiler.urun` dolu, katalogda karşılığı yok ve gönderilen cevapta tek ve onaylanmış bir ürün fiyatı geçiyorsa (`950 TL`, `950₺`, `1.250 TL`) `katalog`'a `{ "ad": <urun>, "fiyat": "<fiyat> TL", "aciklama": "", "secenekler": "", "kaynak": "T-000123", "ogrenildi": "..." }` eklenir. Katalogda aynı adlı ürün varsa dokunulmaz.
  - `kaynak`/`ogrenildi` taşıyan kayıtlar profil ekranında "Öğrenildi · T-…" etiketiyle görünür, esnaf düzenler veya siler; düzenlenince etiket kalır. Öğrenmeden hemen sonra 8 sn "Geri al" sunulur.
  - Profilde `ogrenme: false` ise hiçbir şey eklenmez (varsayılan açık; alan yoksa açık sayılır).
  - Günlük: `profil-ogrendi` (ayrinti: talepId, eklenen sss/katalog).
  - Test Ölçümü cevap göndermez, bu yüzden profili değiştirmez. Ölçümün hangi profil durumuyla yapıldığı `profilOzeti` (katalog/sss sayısı) olarak ölçüm kaydına yazılır.
- **Mesaj sırası:** sohbet görünümleri (müşteri telefonu, talep detayı) mesajları eskiden yeniye, en yenisi altta gösterir (WhatsApp gibi); sıralama `zaman` artan, eşitlikte dizideki sıra.
- `sistemSurumu` (isteğe bağlı, 03.12.2026): bu veritabanını açmış en yeni uygulama sürümü (ör. "0.4.0"). Daha yeni sürüm açılınca yazılır; eski sürümü açık kalan pencere bunu ve klasördeki `esnafasistani.html`'in `<meta name="generator">` sürümünü dakikada bir denetleyip "Sistem güncellemesi yapılmıştır" uyarısı verir.
- `sema`: 2 (görevler eklendi). Sema 1 veritabanı açılınca `gorevler: []`, her talebe `gorevIdleri: []` eklenir.
- `ayarlar.saglayici`: `"gemini"` (varsayılan, ücretsiz katman) veya `"anthropic"`. `ayarlar.model` seçili sağlayıcının model kimliği; Gemini için Admin'deki model listesinden seçilir. `efor` yalnız Claude'da kullanılır. Eski veritabanında `saglayici` yoksa `"anthropic"` kabul edilir (geriye uyum).
- `talepler[].ai.saglayici` ve `olcumler[].saglayici` alanları hangi sağlayıcının kullanıldığını kaydeder.
- Gemini otomatik model yedeği: seçili model 503/5xx, zaman aşımı veya 404 verirse istek sıradaki modelle (önce flash-lite, en çok 4 model) tekrarlanır. `ai.model` yanıtı veren modeldir; yalnız yedek kullanıldığında `ai.yedekModel: true`, `ai.istenenModel`, `ai.yedekNedeni` (ör. "gemini-3.5-flash-lite: 503 yoğun") yazılır. Tüm modeller yoğunsa `ai.hataKodu: "yogun"`.
- API anahtarları veritabanında **tutulmaz**; aynı klasördeki `anahtar.json` (`{"anthropic": "sk-ant-...", "gemini": "AIza..."}`; ikisi de isteğe bağlı) dosyasındadır ve yedeklere girmez.

## 4. Yapay zeka çıktısı (her gelen mesaj için)

Model, yapılandırılmış çıktı (JSON şema) ile şunu döndürür. `bilgiler` anahtarları profildeki `toplanacakBilgiler[].alan` listesinden ve standart alanlardan oluşur; bilinmeyen değer `null`.

```json
{
  "tur": "siparis",                       // profilin talepTurleri[].kod değerlerinden biri (enum)
  "ozet": "en fazla 12 kelime",
  "bilgiler": { "urun": "...", "adet": 1, "tarih": "2026-12-05", "saat": null },
  "eksik_bilgiler": ["saat"],             // bu tür için zorunlu olup mesajda olmayan alanlar
  "aciliyet": "dusuk",                     // "dusuk" | "orta" | "yuksek"
  "cevap_onerisi": "Profilin tonunda, yalnız profildeki bilgiye dayanan cevap",
  "hitap": "Ayşe Hanım",                   // müşteriye hitap (10.12.2026): ad + "Hanım"/"Bey"; addan cinsiyet açıkça anlaşılmıyorsa (Deniz, Umut, Evren...) "Sayın <ad soyad>"; ad bilinmiyorsa null
  "bilinmeyen_konu": null                  // müşterinin sorduğu ama profilde (katalog, SSS, kurallar) cevabı olmayan konu, kısa ad öbeği: "Fıstıklı pasta fiyatı"; profilde cevap varsa null (10.12.2026)
}
```

## 5. Etiketli test seti (`veri/test-seti/<profilId>.json`)

```json
{
  "profilId": "pastane",
  "aciklama": "Uydurma mesajlar; gerçek kişi verisi yok.",
  "ornekler": [
    {
      "id": "pastane-01",
      "zaman": "2026-12-03T10:15:00+03:00",
      "metin": "Merhaba cumartesi 15 kişilik çikolatalı pasta istiyorum üstüne İyi ki doğdun Ece yazsın",
      "beklenen": {
        "tur": "siparis",
        "bilgiler": { "urun": "Çikolatalı Yaş Pasta", "adet": 1, "tarih": "2026-12-05" },
        "eksik_bilgiler": ["saat"]
      },
      "zorluk": "kolay"                    // "kolay" | "orta" | "zor"
    }
  ]
}
```

- Her profil için **en az 30** örnek; tür dağılımı dengeli (her türden en az 3), %20–30'u zor (belirsiz, yazım hatalı, birden çok talep, argo/kısaltma, emoji).
- `beklenen.bilgiler` yalnız mesajda gerçekten bulunan standart alanları içerir (`urun`, `adet`, `tarih`); olmayan alan yazılmaz.
- Etiketleme kuralları (tür önceliği, sınır durumları): `veri/gereksinimler.md` Ek A. Aynı kurallar asistanın sistem istemine de girer.
- Ölçümde örneğin `zaman` alanı mesaj zamanı olarak modele verilir (göreli tarihler buna göre çözülür); gerçek saat kullanılmaz.
- Ölçüm kuralları (Admin > Test Ölçümü ve rapor aynı kuralı kullanır):
  - Sınıflandırma doğruluğu = `tur` eşleşen örnek / tüm örnekler.
  - Bilgi çıkarma doğruluğu = doğru alan / beklenen alan sayısı (yalnız `beklenen.bilgiler` içindeki alanlar; ölçülen alanlar yalnız `urun`, `adet`, `tarih`, `saat` ölçülmez). `urun`: büyük/küçük harf ve Türkçe karakter duyarsız, katalog eşlemesinden sonra beklenen ürün adı tam olarak eşleşirse doğru. Yalnız sonda parantez içindeki kişi sayısı gibi miktar bilgisi ayıklanır. `adet`: sayısal eşitlik. `tarih`: dize eşitliği.
- Ölçüm kaydı (`olcumler[]`): `{ "id", "zaman", "profilId", "surum", "setBoyutu", "deneme", "nihai", "profilOzeti", "saglayici", "model", "efor", "ornekSayisi", "toplamOrnek", "hataSayisi", "kismi", "ucretsizKatman", "durdurmaNedeni", "siniflandirmaDogrulugu", "bilgiDogrulugu", "ortSureMs", "toplamGirdiToken", "toplamCiktiToken", "sonuclar": [ { "id", "beklenenTur", "bulunanTur", "dogruAlan", "beklenenAlan", "alanlar", "sureMs", "model" } ] }`.
- Doğruluklar yalnız hatasız (API hatası almayan) örnekler üzerinden hesaplanır; hatalı örnekler `hataSayisi`'na yazılır. Ölçüm yarıda kalırsa `kismi: true` ve `durdurmaNedeni` dolar; "Devam Et" kalan örnekleri aynı kayda ekler. Kısmi bayrağı seçilen turdaki eksikleri gösterir. Sınırlı tur `deneme: true` olarak saklanır. `setBoyutu` tam setin büyüklüğüdür. Raporda yalnız `nihai: true` kayıtlar kullanılır. Bunun için setin tüm kimlikleri hatasız ve birer kez bulunmalıdır. Alan dökümleri `sonuclar[].alanlar` içinde saklanır. Önceki sürümlerdeki sonuçlar ayrı tutulur. Gemini kayıtlarında `efor` null'dır. `sonuclar[].model` örneği yanıtlayan modeldir; raporda ölçüm sonucu, kullanılan model(ler)le birlikte verilir.

## 6. Örnek konuşmalar (`veri/ornek-konusmalar.json`)

Yeni veritabanı "örnek verilerle" kurulurken yüklenir: müşteriler, gelen mesajlar, bir kısmı işlenmiş talepler (`ai` alanı `{"model": "ornek-veri"}`) ve bunlardan açılmış görevler (her görev durumundan örnek: bekliyor, yapılıyor, tamamlandı; birimden birime aktarılmış en az bir zincir), böylece API anahtarı girilmeden de panel dolu görünür.

```json
{ "musteriler": [ ... §3 ], "mesajlar": [ ... §3 ], "talepler": [ ... §3 ], "gorevler": [ ... §3 ] }
```

- **Tarih kaydırma:** dosyadaki tarihler sabit örnek tarihlerdir. Uygulama örnek veriyi yüklerken tüm tarihleri **tam gün** kaydırır: en son örnek mesaj, yükleme gününden bir önceki güne düşer (saatler korunur). Kaydırılan alanlar: `mesajlar[].zaman`, `talepler[].olusturma/guncelleme`, `talepler[].bilgiler.tarih`, `gorevler[].sonTarih/olusturma/guncelleme/tamamlanma/gecmis[].zaman`. Böylece örnek mesajlar yeni yazılan mesajlardan önce gelir ve "Bugün/Gecikti" hesapları anlamlı kalır. Yeni yüklemede örnek metinlerin Aralık 2026 tarihleri ve gün adları da kayar. Kimlik çakışmasında yükleme durur. Örnek yüklemeden ve sıfırlamadan önce güncel kayıt ve yedek başarıyla yazılmalıdır. Kullanıcının mevcut kayıtları değiştirilmez. Önceden kurulmuş veritabanında gelecek tarihli örnek kayıtlar varsa açılışta bir kez aynı kaydırma uygulanır.

## 7. Demo senaryosu (`veri/demo-senaryosu.md`)

Sunumdaki 3 dakikalık canlı demonun adım adım metni: hangi profil, hangi müşteri, hangi mesaj (kopyala-yapıştır), beklenen görünüm, kuaför profilinin canlı kurulumunda girilecek alanlar.

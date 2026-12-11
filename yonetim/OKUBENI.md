# yonetim/ — Proje yönetimi çıktıları (OKUBENI)

Kapsam: proje yönetimi işleri (WBS 1, faaliyet I). Ekipte rol ayrımı yoktur (karar 02.12.2026); belgelerde kişiler yalnız adlarıyla anılır. **Tek veri kaynağı `plan.json`'dur**; tablo ve şekillerdeki bütün sayılar betikle üretilir. Elle sayı düzeltmek yerine `plan.json`'u değiştirip betikleri yeniden çalıştırın.

Plan tarihi: 02.12.2026; plan değişiklikleri: 03.12.2026 (1: yapay zeka sağlayıcısı; 2: kapsam eklemesi, birimler ve görev takibi; bkz. `tablo14-degisiklik-kaydi`). Bu klasörde **yalnız planlanan değerler** vardır. Gerçekleşen veriler (saat, ilerleme, gider) yalnız `zaman-kaydi.xlsx`'e ekip tarafından girilir ve uydurulmaz.

## Yeniden üretme (proje kökünden)

```
.venv/bin/python yonetim/cpm.py                  # tüm tablolar, şekiller, risk kaydı, ozet.json, tutarlılık kontrolü
.venv/bin/python yonetim/s_egrisi.py             # S-eğrisi + kazanılmış değer tablosu (zaman-kaydi.xlsx'i okur)
.venv/bin/python yonetim/durum_raporu.py 2       # 2. hafta durum raporu şablonu (var olanın üzerine yazmaz)
.venv/bin/python yonetim/zaman_kaydi_olustur.py  # zaman kaydı şablonu (var olanın üzerine YAZMAZ; --zorla kayıtları siler)
```

Dikkat: `cpm.py` `risk-kaydi.xlsx`'i plan.json'dan yeniden yazar. Risklerin durumu xlsx'te güncellenmeye başlandıktan sonra risk değişikliklerini önce `plan.json → riskler`e işleyin ya da `cpm.py`'yi çalıştırmadan önce xlsx'in yedeğini alın.

## Dosyalar

### Veri ve betikler

| Dosya | İçerik |
|---|---|
| `plan.json` | Faaliyetler (A–I, R, T), 34 alt faaliyet (E4 03.12.2026'da eklendi), süre, öncül, iş gücü yüzdeleri, RACI, kaynaklar, API (varsayılan ve yedek sağlayıcı) ve ücret varsayımları, klasik (PERT) tahminler, KPI, riskler, değişiklik kaydı, PROJE_OZETI §8 beklenen değerleri |
| `planlama.py` | Hesap çekirdeği: takvim (haftada 5 iş günü), CPM ileri/geri geçiş, kritik yollar, dengelenmiş program (kaydırma ana faaliyette ya da alt faaliyette `kaydirma_gun` ile), günlük yük ve maliyet |
| `cpm.py` | Tabloları (`tablolar/`), şekilleri (`sekiller/`), risk kaydını, değişiklik kaydını ve `tablolar/ozet.json`'u üretir; PROJE_OZETI ile tutarlılığı denetler |
| `s_egrisi.py` | PV/EV/AC, SPI/CPI; gerçekleşen veri yoksa yalnız PV çizer |
| `durum_raporu.py` | `durum-raporlari/hafta-N.md` şablonu |
| `zaman_kaydi_olustur.py` | `zaman-kaydi.xlsx` şablonu |

### Tablolar (`tablolar/`, her biri `.csv` + `.md`)

CSV: UTF-8, virgül ayraçlı, hücreler rapordaki görünümüyle (Türkçe sayı biçimi `1.234,56`, tarih `GG.AA.YYYY`). MD'de kalın satırlar grup/toplam satırlarıdır. Notlar yalnız `.md` dosyasının altındadır (tablo altı açıklaması olarak kullanın). Ham sayılar: `tablolar/ozet.json`.

| Dosya adı (uzantısız) | Rapor bölümü | İçerik |
|---|---|---|
| `tablo01-faaliyet-listesi` | 4 · Tablo 1 | Aşama → ana faaliyet → alt faaliyet listesi (WBS) |
| `tablo02-onculler` | 5 · Tablo 2 | #, Kod, Faaliyetler, Öncüller (ana ve alt düzey) |
| `tablo03-sureler` | 6 · Tablo 3 | Süreler (iş günü) |
| `tablo04-zaman-hesabi` | 7 · Tablo 4 | #, ES, EF, LS, LF, toplam bolluk, başlangıç/bitiş tarihi, kritik (alt faaliyet düzeyi, örnek rapordaki sütunlar) |
| `tablo04b-zaman-hesabi-ana` | 7 | Ana faaliyet düzeyinde aynı hesap + öncül + sorumlu |
| `tablo05-is-gucu` | 9 · Tablo 5 | Faaliyet–kişi eşleştirmesi, "Mehmet Zafer Önder (%50)" biçimi, adam-saat |
| `tablo05b-raci` | 9 | RACI matrisi |
| `tablo05c-ekip-adam-saat` | 9 / 11 | Kişi başı adam-saat, varsayımsal ücret, işçilik maliyeti |
| `tablo06-kaynak-plani` | 10 · Tablo 6 | #, Faaliyetler, Kaynak |
| `tablo06b-kaynak-listesi` | 10 | Kaynak kataloğu (tür, sağlanma, maliyet, kullanıldığı faaliyetler) |
| `tablo07-butce-haftalik` | 11 · Tablo 7 | Haftalık işçilik / diğer / toplam / kümülatif |
| `tablo07b-butce-faaliyet` | 11 | Faaliyet bazında adam-saat, işçilik, API çağrısı, toplam |
| `tablo07c-api-maliyeti` | 11 | API maliyet hesabı: varsayılan Gemini (ücretsiz, bütçede) ve yedek Claude (bütçe dışı yedek tutar) yan yana |
| `tablo08-dengeleme-yuk` | 12 | Kişi başı günlük saat: dengeleme öncesi / sonrası |
| `tablo08b-dengeleme-degisiklikleri` | 12 | Devredilen ve kaydırılan işler, kalan bolluk, gerekçe |
| `tablo09-klasik-karsilastirma` | 6 (isteğe bağlı) / 17 | Klasik PERT tahmini ile yapay zeka destekli plan; gerçekleşen sütunları boş |
| `tablo10-kpi` | 13 | KPI'lar (PROJE_OZETI §10 + süre/bütçe kullanım göstergeleri + KPI-8 gözden kaçan iş, 03.12.2026); gerçekleşen boş |
| `tablo10b-basari-kriterleri` | 13 | Başarı, etkinlik, verimlilik kriterleri |
| `tablo11-varsayimlar` | 11 / ek | Ücret, kur, token, abonelik, tampon varsayımları |
| `tablo12-risk-kaydi` | risk bölümü / ek | Risk kaydı (20 risk; R17–R19 03.12.2026 sağlayıcı kararıyla, R20 aynı gün kapsam eklemesiyle eklendi; R02, R06, R07, R11 güncellendi) |
| `tablo14-degisiklik-kaydi` | 16 (Güncelleştirme) | Plan değişiklikleri: tarih, neden, etkilenen faaliyet/kaynak/risk, betikle hesaplanan bütçe ve süre etkisi, duyarlılık. Bütçe türü `api_saglayici` ya da `is_eklenmesi` (eklenen alt faaliyetlerin maliyeti); tutarlar bugünkü bütçeden geriye zincirlenir |
| `tablo13-kazanilmis-deger` | 14 | Günlük PV; EV, AC, SPI, CPI (`s_egrisi.py` üretir) |
| `tutarlilik-kontrolu` | — (iç kontrol) | PROJE_OZETI §8 ile karşılaştırma |

### Şekiller (`sekiller/`, 300 dpi PNG)

| Dosya | Rapor bölümü | İçerik |
|---|---|---|
| `gantt.png` | 8 · Şekil 1 | Alt faaliyet Gantt (erken başlama; kritik kırmızı, tampon taralı, bolluk gri çizgi) |
| `gantt-ozet.png` | 8 / sunum | Ana faaliyet Gantt |
| `gantt-dengelenmis.png` | 12 | Dengelenmiş (uygulanacak) program; kaydırılan I1–I4 ve E4'ün eski konumu kesikli |
| `ag-diyagrami.png` | 7 | AON ağ diyagramı (ES, süre, EF / LS, bolluk, LF), kritik yol kırmızı |
| `kaynak-yuku.png` | 12 | Kişi başı günlük yük, dengeleme öncesi / sonrası |
| `butce.png` | 11 · Şekil 2 | Haftalık harcama çubukları + kümülatif harcama (iki panel, tek eksenli) |
| `risk-matrisi.png` | risk bölümü | 5×5 olasılık × etki ısı haritası |
| `s-egrisi.png` | 14 · Şekil 3 | Planlanan (ve varsa gerçekleşen) kümülatif maliyet |

### Takip dosyaları (ekip doldurur)

| Dosya | İçerik |
|---|---|
| `zaman-kaydi.xlsx` | Kayıt (günlük saat), İlerleme (% tamamlanma), Giderler, Özet (faaliyet × kişi, SUMIFS formülleri ve planlanan saat), Açıklama |
| `risk-kaydi.xlsx` / `risk-kaydi.md` | Risk kaydı; Puan ve Düzey xlsx'te formüllü |
| `durum-raporlari/hafta-1.md` | 1. hafta durum raporu: plan + 03.12.2026'ya kadarki kayıtlı gerçekler ve kararlar; geri kalanı `[doldurulacak]` |

## Anahtar sonuçlar (plan.json'dan, 03.12.2026 akşamı)

Güncel değerler için `tablolar/ozet.json`'a bakın.

- Süre 15 iş günü (01.12.2026–21.12.2026), 2 gün tampon dahil. Kritik yol tampon hariç 13 gün: A → C → D → E → G → H ve A → C → D → E → G → R.
- Planlanan bütçe 165.800 TL (işçilik 161.000 TL = 230 adam-saat × 700 TL; API 0 TL, varsayılan Google Gemini ücretsiz katmanı; kodlama asistanı aboneliği 4.800 TL). Bu tutar varsayımsal ücretle hesaplanmıştır; gerçek para harcaması yalnız abonelik (ve Claude'a geçilirse API) kalemidir.
- Yedek bütçe (toplama dahil değil): Gemini kullanılamaz ve 625 planlı çağrının tümü Claude (`claude-opus-5-5`) ile yapılırsa tahmini 780 TL (risk R11, R17, R18).
- Değişiklik 1 (sağlayıcı): 165.180 TL → 164.400 TL (API 780 TL → 0 TL). Değişiklik 2 (kapsam: birimler ve görev takibi, E4 eklendi): 164.400 TL → 165.800 TL (+2 adam-saat). İkisinde de kritik yol, süre ve bitiş tarihi değişmedi, tampon tüketilmedi (tablo14).
- Klasik (yapay zekasız, PERT) tahminle aynı iş yaklaşık 33,5 iş günü ve 284.083 TL tutuyor (varsayım; E görevler ekranıyla 6/9/15 güne güncellendi; API iki senaryoda da 0 TL).
- Kişi başı planlanan adam-saat: Mehmet Zafer Önder 88, Mehmet Sait Erikel 72, Esra Dağ 70.

## Varsayımlar (ayrıntı: `tablo11-varsayimlar`)

Tek saatlik ücret (herkes için 700 TL), dolar kuru (48 TL), çağrı başına token (3.000 girdi + 700 çıktı), API çağrı sayısı (625), kodlama asistanı aboneliği (100 USD) ve klasik PERT tahminleri **varsayımdır**. Varsayılan sağlayıcı Google Gemini ücretsiz katmanıdır (0 TL; dakikalık ve günlük istek sınırı var). Yedek Claude birim fiyatı (4 / 20 USD / 1M token) ekibin verdiği değerdir ve yalnız yedek bütçe hesabında kullanılır.

## Ekip her gün ne yapmalı?

1. **Her gün sonunda (herkes):** `zaman-kaydi.xlsx → Kayıt` sayfasına o gün çalıştığınız her faaliyet için bir satır ekleyin: tarih, kişi, faaliyet, alt faaliyet, saat, kısa not. Yalnız gerçekte olanı yazın; hatırlanmıyorsa notta "tahmini" deyin.
2. **01.12–03.12.2026 satırları:** kişi ve saat alanları boş; ekip dolduracak (03.12 satırları plan değişiklikleri 1 ve 2 içindir).
3. **Bir alt faaliyet bittiğinde ve her Cuma (o faaliyette hesap veren kişi, bkz. RACI):** `İlerleme` sayfasına tamamlanma yüzdesini girin. Gemini ücretsiz katmanında API gideri yoktur; Claude yedeğine geçilirse kullanım ekranındaki gerçek tutarı `Giderler`'e yazın ve geçişi durum raporuna not edin.
4. **Her Cuma (I faaliyetinin hesap vereni Mehmet Sait Erikel ya da ekipçe belirlenen kişi):** `s_egrisi.py`'yi çalıştırın, `durum_raporu.py <hafta>` ile şablonu üretin, gerçekleşen kısımları doldurun; `risk-kaydi.xlsx`'te risk durumlarını güncelleyin.
5. **Plan değişirse:** `plan.json` güncellenir (değişiklik `degisiklik_kaydi`na yeni satır olarak eklenir), `cpm.py` yeniden çalıştırılır, değişiklik PROJE_OZETI.md karar kaydına yazılır (ana oturum). `tablo14` rapor bölüm 16'nın kaynağıdır.
6. **Proje sonunda:** `tablo09` ve `tablo10`'daki `[doldurulacak]` sütunları zaman kaydı ve ölçüm sonuçlarından doldurulur.

# CLAUDE.md

Kullanıcı Türkçe yazar; yanıtlar, arayüz metinleri, kod yorumları ve belgeler Türkçedir.

**Esnaf Asistanı**: KOBİ'ler için işletmeye göre uyarlanabilir, yapay zekâ destekli müşteri talep yönetimi asistanı (prototip). İTÜ ITY530 Proje Yönetimi dönem projesi, Grup 9. Ayrıntılı kapsam, plan ve kararlar: [PROJE_OZETI.md](PROJE_OZETI.md) (tek doğruluk kaynağı; karar değişince yerinde güncellenir, sonuna karar kaydı satırı eklenir).

## Ekip

| Kişi | Öğrenci no |
|---|---|
| Mehmet Zafer Önder | 417261144 |
| Mehmet Sait Erikel | 417261149 |
| Esra Dağ | 417261141 |

**Rol ayrımı yok** (kullanıcı kararı 02.12.2026): üçü de eşit "proje ekibi üyesi"dir; proje yöneticisi, analist gibi kişi unvanı belgelerde kullanılmaz. İş gücü planında faaliyetler kişilere atanır (yazılım geliştirme işleri Mehmet Zafer Önder'de), ama unvan verilmez; saatlik ücret varsayımı herkes için aynıdır. `.claude/agents/` altındaki ajan adları (proje-yoneticisi, analist…) yalnız Claude'un iş bölümüdür, kişi rolü değildir.

Ders: ITY530 Proje Yönetimi · İTÜ İşletme ve Teknoloji Yönetimi Tezsiz YL Programı · Danışman: Doç. Dr. Ayberk Soyer. Rapor kapağında Anabilim Dalı: İşletme Enstitüsü (kullanıcı kararı). Belgelerde yalnız ad-soyad (ve gerekirse öğrenci no) kullanılır; e-posta ve fotoğraf kullanılmaz.

## Klasörler

```
kaynak/          uygulama kaynağı (Rapor Sistemi yapısı), build.py → esnafasistani.html
veri/            işletme profilleri, örnek konuşmalar, etiketli test seti (analist ajanı)
yonetim/         CPM, Gantt, bütçe, RACI, risk, zaman kaydı, durum raporları (proje-yoneticisi ajanı)
teslim/rapor/    dönem raporu (.docx + .pdf)
teslim/sunum/    final sunumu (.pptx + .pdf)
kurulum/         Mac .command başlatıcısı + Windows paketi (kurulum/Windows/: Kurulum.bat, esnafasistani.html kopyası)
referans/        dersin örnek raporu/sunumu ve proje formu (salt okunur)
.claude/agents/  ajan tanımları; ortak kurallar .claude/ajan-ortak-kurallar.md
```

Veritabanı klasörü: **`~/Desktop/KobiYapayZekaProjesi`** (`/Users/beyzakap/Desktop/KobiYapayZekaProjesi`). Derlenen `esnafasistani.html` buraya da kopyalanır; `veritabani.json`, `yedek/` ve `anahtar.json` burada oluşur.

## Komutlar

```
python3 kaynak/build.py                  # kaynak/ → esnafasistani.html (+ masaüstü klasörüne kopya)
cd kaynak/test && npm test               # tarayıcı doğrulama betikleri (yerel Chrome, playwright-core) + Windows .bat statik denetimi
.venv/bin/python yonetim/cpm.py          # zaman planı tabloları ve Gantt
.venv/bin/python teslim/rapor/uret.py    # rapor .docx + .pdf
.venv/bin/python teslim/sunum/uret.py    # sunum .pptx + .pdf
```

Python belgeleri için `.venv` kullanılır (python-docx, python-pptx, matplotlib, openpyxl, pymupdf). Sistem Python'u 3.9'dur.

## Mimari (özet)

- Saf HTML/CSS/JS, `kaynak/js/*.js` ad sırasıyla tek global kapsamda birleşir; sunucu yok; yalnız Chrome/Edge (File System Access API).
- Arayüz görünümü `AA-Kaynak-Yonetimi-Sistemi_V2.0.0-main/frontend/src/styles/` (technical tema) dosyalarından saf CSS'e uyarlanır.
- Yapay zekâ: iki sağlayıcı, Admin'den seçilir (kullanıcı kararı 03.12.2026). Varsayılan **Google Gemini** (ücretsiz katman, doğrudan REST `generateContent` + `responseJsonSchema`); ikincisi **Claude** (resmi `@anthropic-ai/sdk` tarayıcı paketi `kaynak/lib/`'de, model `claude-opus-5-5`). Her ikisinde yapılandırılmış JSON çıktı. CSP `connect-src` yalnız `https://api.anthropic.com https://generativelanguage.googleapis.com`. API anahtarları HTML'e gömülmez; Admin ekranından girilir ve veritabanı klasöründeki `anahtar.json`'da durur (yedeğe girmez).
- Veri şekli ve yapay zekâ çıktı şeması: [veri/VERI_SOZLESMESI.md](veri/VERI_SOZLESMESI.md). Şekil değişirse önce sözleşme güncellenir.

## Kurallar

- Yalnız anonim/uydurma müşteri verisi (KVKK). Gerçek kişi adı, telefon, adres yok.
- Asistan müşteriye kendi başına cevap göndermez; her cevabı esnaf onaylar.
- Proje gerçekten yürütülüyor: rapordaki 14–17. bölümler `yonetim/zaman-kaydi.xlsx` ve `yonetim/durum-raporlari/` gerçek kayıtlarına dayanır. Gerçekleşen veri uydurulmaz; eksikse "doldurulacak" diye işaretlenir.

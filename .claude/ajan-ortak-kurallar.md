# Ajanlar — Ortak Kurallar

Bu dosya `.claude/agents/` altındaki tüm ajanların ortak kurallarıdır (kendisi bir ajan değildir).

## Proje

- Kök: `/Users/beyzakap/Desktop/Yapay Zeka Projeleri/Zafer/ITY Proje Yönetimi Kobi Talep Projesi` (yolda boşluk ve Türkçe karakter var: kabukta her zaman tırnak kullan).
- Önce oku: `CLAUDE.md`, `PROJE_OZETI.md`, `veri/VERI_SOZLESMESI.md`.
- Dil: Türkçe (arayüz, yorum, belge). Türkçe karakterler doğru (İ/ı/ş/ğ/ç/ö/ü).
- Tarih: bugün 02.12.2026. Proje başlangıcı 01.12.2026 (Salı), 15 iş günü, haftada 5 gün, planlanan bitiş 21.12.2026 (Pazartesi). Aralıkta resmi tatil yok.
- Referanslar (salt okunur, değiştirme): `referans/Proje Yönetimi-Dönem Projesi.pdf` (örnek rapor), `referans/Proje Yönetimi-Dönem Projesi Sunumu.pdf` (örnek sunum), `../Proje Takvimi Değerlendirme Raporu/` (mimari referans), `../AA-Kaynak-Yonetimi-Sistemi_V2.0.0-main/` (arayüz referansı; `.env` dosyalarını okuma).

## Dosya sahipliği

| Ajan | Yazdığı yer |
|---|---|
| gelistirici | `kaynak/`, `kurulum/`, `esnafasistani.html`, `~/Desktop/KobiYapayZekaProjesi/` |
| analist | `veri/` (sözleşme dosyası hariç: değişiklik önerisini raporla) |
| proje-yoneticisi | `yonetim/` |
| rapor-yazari | `teslim/rapor/` |
| sunum-hazirlayici | `teslim/sunum/` |

Başkasının alanına yazma; orada gördüğün sorunu raporunda "başka alana ait" diye belirt. `PROJE_OZETI.md` ve `CLAUDE.md`'yi yalnız ana oturum günceller; değişiklik önerini raporuna yaz.

## Dürüstlük

- Gerçek kişi verisi yok: müşteri adları uydurma ve kısaltılmış ("Ayşe K."), telefon/adres yok.
- **Gerçekleşen veri uydurulmaz.** Esnaf görüşmesi, ölçüm sonucu, harcanan saat, gerçekleşen süre gibi bilgiler yalnız kayıtlardan gelir; yoksa açıkça "planlanan" veya "[doldurulacak]" yazılır.
- Varsayımları (ücret, kur, API birim fiyatı vb.) belgenin içinde varsayım olarak belirt.

## Araçlar

- Python: `.venv/bin/python` (python-docx, python-pptx, matplotlib, openpyxl, pymupdf, pypdf). Node 24 ve Google Chrome kurulu; Word ve PowerPoint kurulu.
- Geçici dosyalar için kendi klasörünün altında `_gecici/` kullan ve iş bitince sil.

## Rapor (ana oturuma dönüş, Türkçe, kısa)

1. Üretilen dosyalar (mutlak yol) ve ne içerdikleri
2. Doğrulama: neyi nasıl kontrol ettin (çalıştırdığın komut, aldığın ekran görüntüsü)
3. Varsayımlar ve açık kalan noktalar, kullanıcı kararı gerekenler
4. Başka alana ait gördüğün sorunlar

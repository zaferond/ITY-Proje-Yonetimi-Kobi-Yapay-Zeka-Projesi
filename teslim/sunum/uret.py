# -*- coding: utf-8 -*-
"""Esnaf Asistanı final sunumu üreticisi (WBS 5.3).

Kullanım (proje kökünden):
    .venv/bin/python teslim/sunum/uret.py            # .pptx + .pdf (PowerPoint ile)
    .venv/bin/python teslim/sunum/uret.py --pdfsiz   # yalnız .pptx

Sayılar yonetim/tablolar/ (CSV + ozet.json) dosyalarından okunur; elle sayı yazılmaz.
Slayt sırası ve başlıklar dersteki örnek sunumu izler (20 slayt, yaklaşık 20 dakika).
Gerçekleşen değerler tablolarda "[doldurulacak]" ise sunumda da öyle kalır.
"""
import csv
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt
from lxml import etree

# ---------------------------------------------------------------- yollar
BURADA = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(os.path.join(BURADA, "..", ".."))
TABLO = os.path.join(KOK, "yonetim", "tablolar")
DURUM = os.path.join(KOK, "yonetim", "durum-raporlari")
PPTX = os.path.join(BURADA, "Esnaf_Asistani_Sunum.pptx")
PDF = os.path.join(BURADA, "Esnaf_Asistani_Sunum.pdf")

DOLDUR = "[doldurulacak]"

# Ekip (CLAUDE.md). Rol unvanı kullanılmaz: üç kişi eşit proje ekibi üyesidir.
EKIP = ["Mehmet Zafer Önder", "Mehmet Sait Erikel", "Esra Dağ"]
ZAFER, SAIT, ESRA = EKIP
# Eski tablo sürümlerinde rol etiketi geçerse kişi adına çevrilir (unvan gösterilmez).
ESKI_ETIKET = [("Analist / test", ESRA), ("Proje yöneticisi", SAIT), ("Geliştirici", ZAFER),
               ("Analist", ESRA)]

# ---------------------------------------------------------------- görünüm ("Esnaf Asistanı" kimliği)
FONT = "Aptos"
IKON_FONT = "Arial Unicode MS"
ZEMIN = RGBColor(0xFA, 0xF7, 0xF2)      # sıcak kırık beyaz
TEAL = RGBColor(0x0F, 0x4C, 0x5C)       # ana renk
TEAL_ORTA = RGBColor(0x3E, 0x7E, 0x8C)  # kritik olmayan / ikincil
TEAL_ACIK = RGBColor(0xDC, 0xEA, 0xEB)  # açık teal dolgu
TEAL_SOLUK = RGBColor(0xB9, 0xD3, 0xD6)  # teal panel üstünde soluk metin
YESIL = RGBColor(0x2A, 0x9D, 0x8F)      # iyi / hedef
KIREMIT = RGBColor(0xE3, 0x64, 0x14)    # vurgu, kritik yol, risk
KIREMIT_ACIK = RGBColor(0xFB, 0xE3, 0xD3)
KUM = RGBColor(0xF3, 0xE9, 0xDC)
KUM_KENAR = RGBColor(0xE2, 0xD3, 0xBF)
KUM_KOYU = RGBColor(0xC9, 0xB0, 0x8E)   # tampon, "öncesi"
METIN = RGBColor(0x2B, 0x2B, 0x2B)
GRI = RGBColor(0x6E, 0x69, 0x62)
BEYAZ = RGBColor(0xFF, 0xFF, 0xFF)

def yt(koyu=False, **ek):
    """Tek biçimli, göze batmayan yer tutucu: italik gri (koyu zeminde soluk teal) "[doldurulacak]"."""
    b = {"i": True, "b": False, "renk": TEAL_SOLUK if koyu else GRI}
    b.update(ek)
    return (DOLDUR, b)


L, R = 54, 930          # içerik kenarları (solda 25 pt teal bant)
W = R - L
UST, ALT = 88, 512      # içerik üst/alt sınırı (başlık bloğunun altı)


# ================================================================ veri okuma
def oku_csv(ad):
    with open(os.path.join(TABLO, ad + ".csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sayi(s):
    """'1.234,56' / '%54' / '8,50' → float; okunamazsa None."""
    if s is None:
        return None
    s = str(s).strip().replace("%", "").replace("TL", "").strip()
    if not s or "doldur" in s or s in ("\u2014", "-"):
        return None
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


# Yazım standardı (kullanıcı kararı 10.12.2026): şapkalı harf, uzun/en tire ve tek karakterlik üç nokta
# kullanılmaz. Tablolardan gelen metinler de yazılırken bu tabloyla düzeltilir.
DUZ_HARF = {"\u00e2": "a", "\u00ee": "i", "\u00fb": "u", "\u00c2": "A", "\u00ce": "\u0130", "\u00db": "U",
            "\u2014": "-", "\u2013": "-", "\u2026": "..."}


def duz(m):
    for a, b in DUZ_HARF.items():
        m = m.replace(a, b)
    return m


def tr_ilk_buyuk(k):
    """Türkçe ilk harf büyütme (i → İ, ı → I); kelimenin geri kalanı olduğu gibi kalır."""
    for i, c in enumerate(k):
        if c.isalpha():
            ilk = {"i": "\u0130", "ı": "I"}.get(c, c.upper())
            return k[:i] + ilk + k[i + 1:]
    return k


BAGLAC = {"ve", "ile", "veya", "ya", "da", "de", "ki", "mi", "mı", "mu", "mü"}


def baslik_duzeni(metin):
    """Başlık düzeni: her kelimenin ilk harfi büyük. Bağlaçlar küçük (ilk kelime hariç); kısaltma, kod ve
    sayılar olduğu gibi; kesme işaretinden sonraki ek ve kısa çizgiden sonraki parça küçük kalır.
    str.title()/upper() Türkçe i'yi yanlış çevirdiği için kullanılmaz."""
    kelimeler = duz(metin).split(" ")
    out = []
    for j, k in enumerate(kelimeler):
        cekirdek = k.strip("()“”\"'.,:;?!")
        bas = k.lstrip("(“\"'")
        if j > 0 and tr_kucuk(cekirdek) in BAGLAC:
            out.append(k)
        elif not bas or not bas[0].isalpha():
            out.append(k)  # sayı, yüzde, kod (0'a, %97'i, 0.4.3) olduğu gibi
        else:
            out.append(tr_ilk_buyuk(k))
    return " ".join(out)


def cumle_basi(metin):
    """Cümle düzeni: metin küçük harfle başlıyorsa yalnız ilk harf büyütülür (Türkçe i → İ)."""
    for i, c in enumerate(metin):
        if c.isspace():
            continue
        if c.isalpha() and c.islower():
            return metin[:i] + tr_ilk_buyuk(c) + metin[i + 1:]
        return metin
    return metin


OZEL_AD = ("Gemini", "Claude", "Google", "Esnaf", "Rapor", "Kaynak", "Chrome", "WhatsApp", "Instagram", "Telegram")


def iki_nokta_sonrasi(metin):
    """"Etiket: Değer" kalıbında iki noktadan sonraki cümle büyük harfle başlar (kullanıcı kararı 11.12.2026)."""
    return cumle_basi(metin)


def iki_nokta_buyut(onceki, metin):
    """Paragrafta iki nokta + boşluktan sonra gelen ilk harfi büyütür (Türkçe i → İ). "14:00" gibi boşluksuz
    iki nokta etkilenmez. onceki: aynı paragrafta bu parçadan önce yazılmış metin."""
    if re.search(r":\s*$", onceki):
        metin = cumle_basi(metin)
    return re.sub(r"(:\s+)([a-zçğıöşü])", lambda m: m.group(1) + tr_ilk_buyuk(m.group(2)), metin)


def tr_kucuk(m):
    return m.replace("I", "ı").replace("İ", "i").lower()


def tl(x):
    return f"{x:,.0f}".replace(",", ".") + " TL"


def ondalik(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def kisi_adi(metin):
    """Başlık/hücredeki kişi adını döndürür; yoksa eski rol etiketini ada çevirir."""
    for ad in EKIP:
        if ad in metin:
            return ad
    for etiket, ad in ESKI_ETIKET:
        if etiket.lower() in metin.lower():
            return ad
    return metin


def rol_temizle(metin):
    """Serbest metindeki eski rol etiketlerini kişi adına çevirir."""
    for etiket, ad in ESKI_ETIKET:
        metin = re.sub(re.escape(etiket), ad, metin, flags=re.IGNORECASE)
    return metin


def sutun(satir, *parcalar):
    """Başlığında verilen parçaların hepsi geçen ilk sütunun değeri."""
    for k, v in satir.items():
        if k and all(p.lower() in k.lower() for p in parcalar):
            return v
    return None


OZET = json.load(open(os.path.join(TABLO, "ozet.json"), encoding="utf-8"))
ANA = oku_csv("tablo04b-zaman-hesabi-ana")
ANA_K = {r["Kod"]: r for r in ANA}
WBS = oku_csv("tablo01-faaliyet-listesi")
ONCUL = oku_csv("tablo02-onculler")
RACI = oku_csv("tablo05b-raci")
EKIP_SAAT = oku_csv("tablo05c-ekip-adam-saat")
KAYNAK = oku_csv("tablo06b-kaynak-listesi")
BUTCE_H = oku_csv("tablo07-butce-haftalik")
API = oku_csv("tablo07c-api-maliyeti")
DEGISIKLIK = oku_csv("tablo14-degisiklik-kaydi") if os.path.exists(os.path.join(TABLO, "tablo14-degisiklik-kaydi.csv")) else []


def api_deger(kalem, yedek=False):
    """tablo07c: 'Kalem' satırından varsayılan (Gemini) ya da yedek (Claude) sağlayıcı sütunu; eski tek 'Değer' sütunu da okunur."""
    for r in API:
        if r.get("Kalem", "").strip() != kalem:
            continue
        if "Değer" in r:
            return r["Değer"].strip()
        anahtar = [k for k in r if ("yedek" if yedek else "varsayılan") in k.lower()]
        return r[anahtar[0]].strip() if anahtar else ""
    return ""


SAGLAYICI = OZET.get("api_saglayici_varsayilan", "Google Gemini (ücretsiz katman)")
YEDEK_SAGLAYICI = OZET.get("api_saglayici_yedek", "Anthropic Claude")
YEDEK_API_TL = OZET.get("yedek_api_tl_butce_disi", 0.0)
YUK = oku_csv("tablo08-dengeleme-yuk")
DENGE = oku_csv("tablo08b-dengeleme-degisiklikleri")
KLASIK = oku_csv("tablo09-klasik-karsilastirma")
KPI = oku_csv("tablo10-kpi")
BASARI = oku_csv("tablo10b-basari-kriterleri")
RISK = oku_csv("tablo12-risk-kaydi")
KD = oku_csv("tablo13-kazanilmis-deger")

# Sunumda faaliyet kodu (A, C1, R17, KPI-1...) gösterilmez: raporu okumamış dinleyici için yalnız kısa, açık adlar.
KISA = {  # kısa ana faaliyet adları (tam adlar tablolarda)
    "A": "Başlatma ve kapsam", "I": "Planlama belgeleri",
    "B": "Esnaf görüşmeleri", "C": "Yapay zeka talep analizi",
    "D": "İşletme profili", "E": "Ekranların geliştirilmesi",
    "F": "Test seti hazırlama", "G": "Test ve ölçüm", "H": "Sunum ve demo hazırlığı",
    "R": "Proje raporu", "T": "Yedek süre (tampon)",
}
ALT_KISA = {  # kısa alt faaliyet adları (tam adlar tablo01'de)
    "A1": "Fikir ve sektör seçimi", "A2": "Başlatma belgesi, kapsam", "A3": "İş bölümü ve zaman kaydı",
    "I1": "İş kırılım yapısı", "I2": "Zaman planı ve Gantt", "I3": "İş gücü, kaynak, bütçe", "I4": "Risk kaydı ve hedefler",
    "B1": "Görüşme formu", "B2": "Esnaf görüşmeleri", "B3": "Örnek mesaj toplama",
    "C1": "Altyapının uyarlanması", "C2": "Yapay zeka bağlantısı", "C3": "Talep analizi ve öneri",
    "D1": "Profil veri modeli", "D2": "Profil düzenleme ekranı", "D3": "Pastane ve butik profili",
    "E1": "Arayüz teması", "E2": "Müşteri ekranı", "E3": "Talep paneli ve detay", "E4": "Görev panosu, aktarım",
    "F1": "Etiketleme kılavuzu", "F2": "Pastane test seti", "F3": "Butik test seti", "F4": "Çapraz kontrol, KVKK",
    "G1": "Doğruluk ölçümü", "G2": "Hata düzeltme", "G3": "Süre ölçümleri",
    "H1": "Demo senaryosu", "H2": "Yedek demo videosu", "H3": "Final sunumu", "H4": "Sunum provası",
    "R1": "İzleme bölümleri", "R2": "Sonuç bölümü",
}


def kisa(kod):
    return KISA.get(kod, ALT_KISA.get(kod, ANA_K.get(kod, {}).get("Faaliyet", kod)))


def adlar(kodlar):
    """['I', 'B', 'F'] → 'yönetim dokümanları, esnaf görüşmeleri ve test seti hazırlama' (cümle içi)."""
    a = [tr_kucuk(kisa(k)[0]) + kisa(k)[1:] for k in kodlar]
    return ", ".join(a[:-1]) + " ve " + a[-1] if len(a) > 1 else (a[0] if a else "")


def kod_cevir(metin):
    """Kaynak metinlerdeki 'C ve I faaliyetleri' gibi kodlu ifadeleri faaliyet adına çevirir."""
    metin = re.sub(r"\b([A-IRT]) ve ([A-IRT]) faaliyetleri",
                   lambda m: f"{kisa(m.group(1))} ve {tr_kucuk(kisa(m.group(2))[0]) + kisa(m.group(2))[1:]} işleri", metin)
    return re.sub(r"\s*\((?:[A-Z]\d(?:[–-][A-Z]?\d)?(?:,\s*)?)+(?:,\s*demo)?\)", "", metin)


TARIHLER = [r["Tarih"] for r in YUK]             # 15 iş günü
GUN_SAYISI = int(OZET["toplam_sure_is_gunu"])

# ================================================================ ekran görüntüleri
# Görüntüler `npm test` çıktılarından (uygulama 0.4.3) elle seçildi; her biri açılıp gösterdiği şeyle
# slayt metninin uyuştuğu denetlendi. Test betiğinin yapay ek görev eklediği ya da animasyon ortasında
# alınmış (yarı saydam pencere) görüntüler kullanılmaz. Kırpma kutusu (x0, y0, x1, y1) piksel cinsindendir;
# kırpma yalnız ilgili bölgeyi büyütmek ve test bildirimlerini (toast) dışarıda bırakmak içindir.
TEST = os.path.join(KOK, "kaynak", "test")
EKRANLAR = {
    # slot: (dosya, kırpma kutusu ya da None, görselin ne gösterdiği)
    "musteri": ("cikti-ekranlar/01-musteri-acik-1366x768.png", None, "Müşteri ekranı"),
    "talepler": ("cikti-uctan-uca-gemini/03-gelen-talepler.png", None, "Gelen talepler"),
    "detay": ("cikti-uctan-uca-gemini/04-talep-detayi.png", None, "Talep detayı"),
    "gorevler": ("cikti-ekranlar/09-gorevler-acik-1366x768.png", None, "Görevler panosu"),
    "profil": ("cikti-ekranlar/04-isletme-profili-acik-1366x768.png", None, "İşletme profili"),
    "demo1": ("cikti-uctan-uca-gemini/04-talep-detayi.png", (760, 378, 1420, 818),
              "Eksik saat; aktarım için önce cevap"),
    "demo2": ("cikti-gorev-akisi/c1-aktarim-diyalogu.png", (441, 236, 999, 666),
              "“Birime Aktar” penceresi, saat 14:00"),
    "demo3": ("cikti-profil-akisi/01-islenmemis.png", (240, 0, 1432, 600),
              "Butik profili, örnek talepler"),
    "demo4": ("cikti-profil-akisi/02-kuafor-profili.png", (240, 60, 1432, 900),
              "Testte kurulan kuaför profili"),
}
EKRAN_ESLESME = {}
_KIRPIK = tempfile.mkdtemp(prefix="sunum_ekran_")


def ekran(slot):
    """Slotun görüntü dosyası (gerekirse kırpılmış geçici kopya); yoksa None (yer tutucu çizilir)."""
    ad, kutu, _ = EKRANLAR[slot]
    yol = os.path.join(TEST, ad)
    if not os.path.exists(yol):
        EKRAN_ESLESME[slot] = None
        return None
    EKRAN_ESLESME[slot] = ad + (f" kırpık {kutu}" if kutu else "")
    if not kutu:
        return yol
    hedef = os.path.join(_KIRPIK, slot + ".png")
    Image.open(yol).crop(kutu).save(hedef)
    return hedef


def ekran_aciklamasi(slot):
    return EKRANLAR[slot][2]


# ================================================================ çizim yardımcıları
def renk_dolgu(shape, renk):
    if renk is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = renk


def cizgi(shape, renk=None, kalinlik=1.0, kesik=False):
    if renk is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = renk
        shape.line.width = Pt(kalinlik)
        if kesik:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def golgesiz(shape):
    sppr = shape._element.spPr
    if sppr.find(qn("a:effectLst")) is None:
        etree.SubElement(sppr, qn("a:effectLst"))


def sekil(slide, tur, x, y, w, h, dolgu=BEYAZ, kenar=None, kalinlik=1.0, kesik=False, yuvarlak=None):
    s = slide.shapes.add_shape(tur, Pt(x), Pt(y), Pt(w), Pt(h))
    renk_dolgu(s, dolgu)
    cizgi(s, kenar, kalinlik, kesik)
    golgesiz(s)
    if yuvarlak is not None and tur == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = yuvarlak
    s.text_frame.text = ""
    return s


def _run_bicim(run, boyut, kalin, renk, italik=False, font=FONT, aralik=None):
    run.font.size = Pt(boyut)
    run.font.bold = kalin
    run.font.italic = italik
    run.font.color.rgb = renk
    run.font.name = font
    if aralik:
        run._r.get_or_add_rPr().set("spc", str(int(aralik)))


def yazi_cerceve(tf, paragraflar, boyut=13, renk=METIN, kalin=False, hiza=PP_ALIGN.LEFT,
                 dikey=MSO_ANCHOR.TOP, aralik=None, satir=None, font=FONT, italik=False, cumle=True):
    """paragraflar: str | [str | [(metin, {bicim})]]; bicim: b, renk, boyut, i, font, spc.
    cumle=True: her paragrafın ilk sözcüğü büyük harfle başlar (ayrıntı metinlerinde cümle düzeni).
    İki noktadan sonra gelen cümle her zaman büyük harfle başlar."""
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = dikey
    if isinstance(paragraflar, str):
        paragraflar = [paragraflar]
    for i, p in enumerate(paragraflar):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = hiza
        if aralik is not None and i > 0:
            par.space_before = Pt(aralik)
        if satir is not None:
            par.line_spacing = satir
        parcalar = [(p, {})] if isinstance(p, str) else p
        ilk = cumle
        onceki = ""
        for metin, b in parcalar:
            r = par.add_run()
            metin = duz(metin)
            if ilk and any(c.isalnum() for c in metin):
                metin, ilk = cumle_basi(metin), False
            metin = iki_nokta_buyut(onceki, metin)
            onceki += metin
            r.text = metin
            _run_bicim(r, b.get("boyut", boyut), b.get("b", kalin), b.get("renk", renk),
                       b.get("i", italik), b.get("font", font), b.get("spc"))
    return tf


def yazi(slide, x, y, w, h, paragraflar, **k):
    tb = slide.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    yazi_cerceve(tb.text_frame, paragraflar, **k)
    return tb


def kutu_yazi(shape, paragraflar, ic=6, **k):
    tf = shape.text_frame
    yazi_cerceve(tf, paragraflar, **k)
    tf.margin_left = tf.margin_right = Pt(ic)
    tf.margin_top = tf.margin_bottom = Pt(max(2, ic * 0.6))
    return shape


def ok_ucu(conn, bas=False):
    ln = conn.line._get_or_add_ln()
    el = etree.SubElement(ln, qn("a:headEnd" if bas else "a:tailEnd"))
    el.set("type", "triangle")
    el.set("w", "med")
    el.set("len", "med")


def hat(slide, x1, y1, x2, y2, renk=GRI, kalinlik=1.0, kesik=False, ok=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Pt(x1), Pt(y1), Pt(x2), Pt(y2))
    c.line.color.rgb = renk
    c.line.width = Pt(kalinlik)
    if kesik:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if ok:
        ok_ucu(c)
    return c


def ikon(slide, x, y, sembol, renk=TEAL, d=28, boyut=None, yazi_renk=BEYAZ, kalin=False, font=IKON_FONT):
    """Daire içinde sembol: dolu renkli zemin, beyaz sembol."""
    s = sekil(slide, MSO_SHAPE.OVAL, x, y, d, d, dolgu=renk)
    kutu_yazi(s, [[(sembol, {"font": font, "renk": yazi_renk, "boyut": boyut or max(12, round(d * 0.5)), "b": kalin})]],
              ic=0, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    return s


def kart(slide, x, y, w, h, dolgu=BEYAZ, kenar=KUM_KENAR, kalinlik=1.0, yuvarlak=0.06):
    return sekil(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, dolgu=dolgu, kenar=kenar, kalinlik=kalinlik,
                 yuvarlak=yuvarlak)


def etiket(slide, x, y, w, metin, renk=KIREMIT, hiza=PP_ALIGN.LEFT):
    """Küçük bölüm etiketi (başlık düzeninde)."""
    return yazi(slide, x, y, w, 16, [[(baslik_duzeni(metin), {"b": True, "renk": renk, "boyut": 12, "spc": 20})]], hiza=hiza)


def kart_baslik(slide, x, y, w, metin, renk=TEAL, boyut=15):
    return yazi(slide, x, y, w, 22, [[(baslik_duzeni(metin), {"b": True, "renk": renk, "boyut": boyut})]])


def nokta_listesi(slide, x, y, w, h, satirlar, boyut=13, renk=METIN, aralik=4, imge="•", imge_renk=KIREMIT):
    pars = []
    for s in satirlar:
        parca = s if isinstance(s, list) else [(s, {})]
        pars.append([(imge + "  ", {"renk": imge_renk, "b": True})] + parca)
    return yazi(slide, x, y, w, h, pars, boyut=boyut, renk=renk, aralik=aralik)


SAYFA = [0]


def baslik(slide, metin):
    """İçerik slaytı başlık bloğu (örnek sunumdaki gibi tek başlık, "Konu: açıklama"): sol teal bant + numara,
    teal başlık, kısa kiremit çizgi. Uzun başlıkta yazı boyutu küçülür; başlık her zaman tek satırdır."""
    sekil(slide, MSO_SHAPE.RECTANGLE, 0, 0, 25.2, 540, dolgu=TEAL)
    yazi(slide, 0, 16, 25.2, 18, [[(str(SAYFA[0]), {"b": True, "renk": BEYAZ, "boyut": 12})]], hiza=PP_ALIGN.CENTER)
    metin = baslik_duzeni(metin)
    boyut = 24 if len(metin) <= 56 else 22 if len(metin) <= 64 else 20 if len(metin) <= 74 else 18
    yazi(slide, L, 22, W, 44, [[(metin, {"b": True, "renk": TEAL, "boyut": boyut})]], dikey=MSO_ANCHOR.MIDDLE)
    sekil(slide, MSO_SHAPE.RECTANGLE, L, 71, 44, 3, dolgu=KIREMIT)


NOTLAR = {}  # sayfa no → (slayt, konuşmacı, metin); geçiş cümleleri üretim sonunda eklenir


def notlar(slide, kisi, metin):
    NOTLAR[SAYFA[0]] = (slide, kisi, metin)


def notlari_yaz():
    """Konuşmacı notlarını yazar; konuşmacı değişiyorsa sona geçiş satırı ekler."""
    for no, (sl, kisi, metin) in sorted(NOTLAR.items()):
        sonraki = NOTLAR.get(no + 1)
        gecis = f"\n\nGeçiş: sözü {sonraki[1]} devralır." if sonraki and sonraki[1] != kisi else ""
        sl.notes_slide.notes_text_frame.text = duz(f"Konuşmacı: {kisi}\n\n{metin}{gecis}")
    dagilim = {k: [n for n, v in sorted(NOTLAR.items()) if v[1] == k] for k in EKIP}
    print("Konuşmacı dağılımı:", json.dumps(dagilim, ensure_ascii=False))


def ekran_kutusu(slide, x, y, w, h, dosya, etiket_metni=None):
    """Ekran görüntüsü varsa çerçeveli resim, yoksa kesik çizgili yer tutucu."""
    if dosya:
        cer = sekil(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, dolgu=BEYAZ, kenar=KUM_KENAR, kalinlik=1)
        im = Image.open(dosya)
        oran = im.width / im.height
        iw, ih = (w - 4, (w - 4) / oran) if oran >= (w - 4) / (h - 4) else ((h - 4) * oran, h - 4)
        slide.shapes.add_picture(dosya, Pt(x + (w - iw) / 2), Pt(y + (h - ih) / 2), Pt(iw), Pt(ih))
        return cer
    s = sekil(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, dolgu=KUM, kenar=GRI, kalinlik=1, kesik=True)
    pars = [[("Ekran görüntüsü eklenecek", {"b": True, "renk": GRI})]]
    if etiket_metni:
        pars.append([(etiket_metni, {"renk": GRI})])
    kutu_yazi(s, pars, boyut=12, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    return s


def balon_motifi(slide, x, y, olcek=1.0, renk1=KUM, renk2=KIREMIT, nokta=TEAL):
    """Basit vektör sohbet balonu motifi (iki konuşma balonu)."""
    b1 = sekil(slide, MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT, x, y, 120 * olcek, 62 * olcek, dolgu=renk1, yuvarlak=None)
    b1.adjustments[0], b1.adjustments[1] = -0.30, 0.85
    for i in range(3):
        sekil(slide, MSO_SHAPE.OVAL, x + (34 + i * 20) * olcek, y + 25 * olcek, 11 * olcek, 11 * olcek, dolgu=nokta)
    b2 = sekil(slide, MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT, x + 78 * olcek, y + 72 * olcek, 92 * olcek, 46 * olcek,
               dolgu=renk2)
    b2.adjustments[0], b2.adjustments[1] = 0.30, 0.85
    ikon_k = yazi(slide, x + 78 * olcek, y + 72 * olcek, 92 * olcek, 46 * olcek,
                  [[("✓", {"font": IKON_FONT, "renk": BEYAZ, "boyut": round(20 * olcek), "b": True})]],
                  hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    return ikon_k


def onculler(k):
    return [p.strip() for p in ANA_K[k]["Öncüller"].split(",") if p.strip() and p.strip() != "\u2014"]


def kritik_mi(k):
    return ANA_K.get(k, {}).get("Kritik", "") == "Evet"


# ================================================================ slaytlar
def s01_kapak(prs, sl):
    pw = 432
    sekil(sl, MSO_SHAPE.RECTANGLE, 0, 0, pw, 540, dolgu=TEAL)
    sekil(sl, MSO_SHAPE.RECTANGLE, 56, 150, 48, 4, dolgu=KIREMIT)
    yazi(sl, 56, 166, pw - 96, 64, [[("Esnaf Asistanı", {"b": True, "renk": BEYAZ, "boyut": 44})]])
    yazi(sl, 56, 236, pw - 100, 70, [[("KOBİ'ler İçin Yapay Zeka Destekli Müşteri Talep Asistanı", {"renk": KUM, "boyut": 20})]])
    yazi(sl, 56, 448, pw - 96, 40, [[("ITY530 Proje Yönetimi · Dönem Projesi · Grup 9", {"renk": TEAL_SOLUK})],
                                    [("Aralık 2026", {"renk": TEAL_SOLUK})]], boyut=12, aralik=2)
    x = 492
    yazi(sl, x, 40, 380, 50, [[("İTÜ", {"b": True, "renk": TEAL, "boyut": 40})]])
    sekil(sl, MSO_SHAPE.RECTANGLE, x, 92, 30, 3, dolgu=KIREMIT)
    satirlar = [("Konu", ["Yapay Zeka Destekli Müşteri Talep Asistanı"]),
                ("Anabilim Dalı", ["İşletme Enstitüsü"]),
                ("Program", ["İşletme ve Teknoloji Yönetimi"]),
                ("Danışman", ["Doç. Dr. Ayberk Soyer"]),
                ("Hazırlayanlar", EKIP)]
    y = 110
    for e, degerler in satirlar:
        etiket(sl, x, y, 300, e)
        yazi(sl, x, y + 18, 380, 22 * len(degerler), [[(d, {})] for d in degerler], boyut=16, renk=METIN, aralik=2)
        y += 18 + 22 * len(degerler) + 14
    balon_motifi(sl, 760, 400, olcek=0.9)
    notlar(sl, ESRA, "Hocam, değerli arkadaşlar, hoş geldiniz. Grup 9 olarak KOBİ'ler için yapay zeka "
           "destekli müşteri talep asistanı, kısa adıyla Esnaf Asistanı projemizi sunacağız. "
           "Sunumu dersteki örnek çalışmanın bölüm sırasıyla, yaklaşık 20 dakikada anlatacağız. "
           "Projeyi 15 iş günlük gerçek bir proje olarak yürütüyoruz: izleme ve sonuç bölümleri kayıtlarımıza dayanıyor, "
           "henüz ölçülmemiş değerleri boş bıraktık.")


def bolum_maddeleri(slide, x, y, w, maddeler, ikonlar, renk, boyut=12, satir_h=17, karakter=112):
    """Sembollü, kalın etiketli madde satırları (etiket: açıklama). Döndürür: bitiş y."""
    for (etk, acik), s in zip(maddeler, ikonlar):
        n = satir_say(etk + ": " + acik, karakter)
        yazi(slide, x, y, 16, satir_h, [[(s, {"font": IKON_FONT, "renk": renk, "b": True})]], boyut=boyut)
        yazi(slide, x + 20, y, w - 20, satir_h * n, [[(etk + ": ", {"b": True, "renk": METIN}), (acik, {})]],
             boyut=boyut, cumle=False)
        y += satir_h * n + 5
    return y


def s02_yapilabilirlik(prs, sl):
    baslik(sl, "Proje Yapılabilirliği: Neden Bu Yatırım Stratejik Bir Zorunluluk?")
    sw = 548  # sol metin sütunu
    x, y = L, UST - 2

    def bolum(bas, yy, renk=TEAL):
        yazi(sl, x, yy, sw, 20, [[(baslik_duzeni(bas), {"b": True, "renk": renk, "boyut": 14})]])
        return yy + 22

    def ayrac(yy):
        hat(sl, x, yy, x + sw, yy, renk=KUM_KENAR, kalinlik=1)
        return yy + 8

    y = bolum("Mevcut durum ve problem", y)
    y = bolum_maddeleri(sl, x, y, sw, [
        ("Dağınık kanallar", "müşteri talepleri WhatsApp, Instagram, telefon ve e-postadan ayrı ayrı gelir."),
        ("Kaçan ve eksik sipariş", "talepler gözden kaçar; tarih, adet, adres gibi bilgiler sorulmadan kalır."),
        ("Geç yanıt", "esnaf işinin başındayken cevaplar saatler sonra gider.")],
        ["!", "!", "!"], KIREMIT)
    y = ayrac(y + 2)
    y = bolum("Projeyle sağlanacak katma değer", y)
    y = bolum_maddeleri(sl, x, y, sw, [
        ("Tek panel", "talepler türüne ayrılır, ürün, adet ve tarih bilgileri otomatik çıkarılır."),
        ("Hızlı ve doğru cevap", "işletmenin kurallarına uygun cevap önerilir; son onay esnafındır."),
        ("İzlenebilir iş", "talep ilgili birime aktarılır, tamamlanana kadar panoda izlenir."),
        ("Kolay uyarlama", "yeni bir işletme kod yazmadan, yalnız profil girilerek tanımlanır.")],
        ["✓", "✓", "✓", "✓"], YESIL)
    y = ayrac(y + 2)
    y = bolum("Eylemsizliğin riski: Yapmazsak ne olur?", y)
    yazi(sl, x, y, sw, 36, "Siparişler kaçmaya, yanıtlar gecikmeye devam eder; hızlı dönen rakiplere müşteri kaybedilir. "
         "İş büyüdükçe dağınıklık artar ve esnafın zamanı mesajlara gider.", boyut=12)
    y = ayrac(y + 42)
    y = bolum("Stratejik karar", y)
    yazi(sl, x, y, sw, ALT - y,
         [[(f"Proje {GUN_SAYISI} iş günü ve {tl(OZET['toplam_butce_tl'])} planlanan bütçeyle düşük riskli bir başlangıçtır: "
            f"bütçenin büyük kısmı ekibin varsayımsal emeğidir, gerçek harcama yalnız "
            f"{tl(OZET['diger_tl'] - OZET['api_tl'])} kodlama aboneliğidir. Bu gerekçelere dayanarak proje için ", {}),
           ("YAPMA KARARI", {"b": True, "renk": TEAL}), (" alınmıştır.", {})]], boyut=12)
    # sağ: terazi görseli (küçük yatırım ↔ kalıcı kazanım)
    hat(sl, L + sw + 22, UST, L + sw + 22, ALT, renk=KUM_KENAR, kalinlik=1)
    cx = (L + sw + 30 + R) / 2
    pv = 190                      # mafsal yüksekliği
    kol, egim = 100, 22           # kol yarı uzunluğu, sağa eğim
    sol_uc, sag_uc = (cx - kol, pv - egim), (cx + kol, pv + egim)
    sekil(sl, MSO_SHAPE.RECTANGLE, cx - 4, pv, 8, 268, dolgu=GRI)                     # direk
    sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, cx - 70, pv + 262, 140, 12, dolgu=GRI, yuvarlak=0.5)  # taban
    hat(sl, sol_uc[0], sol_uc[1], sag_uc[0], sag_uc[1], renk=GRI, kalinlik=4)          # kol
    sekil(sl, MSO_SHAPE.OVAL, cx - 8, pv - 8, 16, 16, dolgu=TEAL)                      # mafsal
    kefe_w = 116

    def kefe(uc, kefe_y):
        hat(sl, uc[0], uc[1], uc[0] - kefe_w / 2 + 6, kefe_y, renk=GRI, kalinlik=1)
        hat(sl, uc[0], uc[1], uc[0] + kefe_w / 2 - 6, kefe_y, renk=GRI, kalinlik=1)
        sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, uc[0] - kefe_w / 2, kefe_y, kefe_w, 9, dolgu=GRI, yuvarlak=0.5)

    sol_y, sag_y = sol_uc[1] + 118, sag_uc[1] + 196
    kefe(sol_uc, sol_y)
    kefe(sag_uc, sag_y)
    bw = 100
    k = sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, sol_uc[0] - bw / 2, sol_y - 74, bw, 74, dolgu=KIREMIT, yuvarlak=0.1)
    kutu_yazi(k, [[("Düşük başlangıç yatırımı", {"b": True, "renk": BEYAZ, "boyut": 11})],
                  [(tl(OZET["toplam_butce_tl"]), {"renk": BEYAZ, "boyut": 10})],
                  [(f"{GUN_SAYISI} iş günü", {"renk": BEYAZ, "boyut": 10})]],
              ic=4, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, cumle=False)
    for j, metin in enumerate(["Kolay uyarlama", "Kaçan sipariş yok", "Hızlı yanıt"]):
        by = sag_y - (j + 1) * 46
        k = sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, sag_uc[0] - bw / 2, by, bw, 43, dolgu=YESIL, yuvarlak=0.12)
        kutu_yazi(k, [[(baslik_duzeni(metin), {"b": True, "renk": BEYAZ, "boyut": 11})]],
                  ic=4, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, cumle=False)
    yazi(sl, L + sw + 30, ALT - 18, R - L - sw - 30, 18,
         [[("Küçük yatırım, kalıcı kazanım", {"i": True, "renk": GRI})]], boyut=11, hiza=PP_ALIGN.CENTER)
    notlar(sl, ESRA, "Küçük işletmelerde müşteri talepleri WhatsApp, Instagram, telefon ve e-posta gibi "
           "dağınık kanallardan geliyor; bu da kaçan sipariş, geç yanıt ve eksik bilgiyle alınan siparişe yol açıyor. "
           "Proje bunu tek panelle çözüyor: talepler türüne ayrılıyor, bilgileri çıkarılıyor, işletmeye uygun cevap "
           "öneriliyor ve iş ilgili birime aktarılıp bitene kadar izleniyor. Hiçbir şey yapmazsak sipariş kaybı ve geç "
           "yanıt sürer, müşteri hızlı dönen rakiplere gider. Sağdaki terazide gördüğünüz gibi yatırım küçük, kazanım "
           "kalıcı; bu nedenle yapma kararı aldık.")


def s03_amac(prs, sl):
    baslik(sl, "Proje Amacı: Hedeflenen Sonuçlar ve Karşılanacak İhtiyaçlar")
    K = {r["Kod"]: r.get("Hedef", "") for r in KPI}
    sw = 380
    yazi(sl, L, UST + 6, sw, 24, [[("Karşılanacak Temel İhtiyaç", {"b": True, "renk": TEAL, "boyut": 17})]])
    nokta_listesi(sl, L, UST + 52, sw - 10, ALT - UST - 60, [
        "Farklı kanallardan gelen müşteri taleplerini tek bir panelde toplamak ve türüne göre ayırmak.",
        "Siparişi eksiksiz almak, yanıtlanan işi ilgili birime aktarıp tamamlanana kadar izlemek."],
        boyut=16, aralik=26, imge_renk=TEAL)
    hat(sl, L + sw + 20, UST + 10, L + sw + 20, ALT - 10, renk=KUM_KENAR, kalinlik=1.5)
    x = L + sw + 44
    rw = R - x
    yazi(sl, x, UST + 6, rw, 24, [[("Projenin Ana Beklentileri", {"b": True, "renk": TEAL, "boyut": 17})]])
    hiz = K.get("KPI-5", "")
    beklentiler = [
        ("✦", "Verimlilik", f"Talepler elle işlemeye göre {hiz} işlenir; esnafın zamanı mesajlara değil işine kalır."),
        ("✓", "Doğruluk", f"Talepler doğru türe ayrılır ({K.get('KPI-1', '')}), sipariş bilgileri eksiksiz çıkarılır; "
                          "her cevabı esnaf onaylar."),
        ("⇄", "Uyarlanabilirlik", f"Yeni bir işletme kod yazmadan, "
                                  f"{''.join(c for c in K.get('KPI-3', '') if c.isdigit())} dakikanın altında tanımlanır."),
    ]
    y = UST + 56
    rh = (ALT - y) / len(beklentiler)
    for s, b, t in beklentiler:
        ikon(sl, x, y + 2, s, TEAL, d=46, boyut=21)
        yazi(sl, x + 62, y, rw - 62, rh - 8, [[(b + ": ", {"b": True, "renk": METIN}), (t, {})]], boyut=16, cumle=False)
        y += rh
    notlar(sl, ESRA, "Projenin karşılayacağı temel ihtiyaç: talepleri tek yerde toplamak, siparişi eksiksiz almak ve "
           "yanıtlanan işi bitene kadar izlemek. Beklentilerimiz verimlilik, doğruluk ve uyarlanabilirlik; "
           "bunları ölçülebilir hedeflere bağladık ve başarı kriterleri slaytında göstereceğiz.")


def s04_kapsam(prs, sl):
    baslik(sl, "Proje Kapsamı: Projenin Sınırları ve Temel Çıktıları")
    cx, cy, d = 480, 302, 418
    sekil(sl, MSO_SHAPE.OVAL, cx - d / 2, cy - d / 2, d, d, dolgu=BEYAZ, kenar=TEAL, kalinlik=5)
    yazi(sl, cx - 160, cy - 172, 320, 60, [[("Esnaf Asistanı", {"b": True, "renk": TEAL, "boyut": 26})],
                                           [("Prototip Projesi", {"b": True, "renk": TEAL, "boyut": 20})]],
         hiza=PP_ALIGN.CENTER, satir=0.95)
    yazi(sl, cx - 160, cy - 100, 320, 20, [[("Proje Kapsamına Dahil Olanlar", {"b": True, "renk": METIN})]],
         boyut=14, hiza=PP_ALIGN.CENTER)
    icler = [("5 Ekran", "Müşteri, talepler, talep detayı, işletme profili ve görev panosu."),
             ("Yapay Zeka", "Talebi sınıflandırma, sipariş bilgisi çıkarma ve cevap önerisi."),
             ("Görev Takibi", "Talebi ilgili birime aktarma ve tamamlanana kadar izleme."),
             ("İşletme Profilleri", "Pastane ve butik için hazır profil; demoda sıfırdan kuaför profili."),
             ("Ölçüm", "Örnek mesajlarla doğruluk ve işleme süresi ölçümü.")]
    nokta_listesi(sl, cx - 162, cy - 72, 324, 240, [[(b + ": ", {"b": True}), (t, {})] for b, t in icler],
                  boyut=12, aralik=5, imge_renk=TEAL)
    # sol: başlangıç, sağ: bitiş
    yw = 190
    for x, sem, renk, bas, metin in [
            (L, "▶", YESIL, f"Başlangıç: {OZET['baslangic']}", "Proje fikrinin netleşmesi, başlatma belgesi, kapsam ve sektör seçimi."),
            (R - yw, "■", KIREMIT, f"Bitiş: {OZET['bitis']}", "Çalışan prototip, canlı demo, rapor ve sunumun teslim edilmesiyle projenin tamamlanması.")]:
        ikon(sl, x + yw / 2 - 18, cy - 96, sem, renk, d=36, boyut=15)
        yazi(sl, x, cy - 50, yw, 110, [[(bas, {"b": True, "renk": renk})], [(metin, {})]], boyut=13, aralik=4,
             hiza=PP_ALIGN.CENTER)
    notlar(sl, ESRA, f"Kapsamı dar ve net tuttuk: beş ekran, yapay zeka ile talep ayrıştırma, birime aktarım ve görev takibi, "
           f"iki hazır işletme profili ve demoda sıfırdan kurulan üçüncü profil. Gerçek WhatsApp ve Instagram bağlantısı "
           f"kapsam dışında. Proje {OZET['baslangic']} tarihinde başladı, tampon dahil {OZET['bitis']} tarihinde bitecek.")


def wbs_yapisi():
    fazlar, faz, ana = [], None, None
    for r in WBS:
        w, kod, ad = r["WBS"].strip(), r["Kod"].strip(), r["Faaliyet"].strip()
        if not w and not kod:
            faz = {"ad": ad, "ana": []}
            fazlar.append(faz)
        elif w:
            ana = {"kod": kod, "ad": ad, "alt": []}
            faz["ana"].append(ana)
        else:
            ana["alt"].append(kod)
    return fazlar


def satir_say(metin, karakter):
    return max(1, -(-len(metin) // karakter))


def s06_wbs(prs, sl):
    fazlar = wbs_yapisi()
    gercek = [f for f in fazlar if tr_kucuk(f["ad"]) != "tampon"]
    ana_say = sum(len(f["ana"]) for f in gercek)
    alt_say = sum(len(a["alt"]) for f in gercek for a in f["ana"])
    baslik(sl, f"Proje Faaliyetleri: Projenin {len(gercek)} Ana Aşaması ve {alt_say} Detaylı Görevi")
    yazi(sl, L, UST - 2, W, 20, [[("İş Kırılım Yapısı: ", {"b": True, "renk": TEAL}),
                                  (f"Proje, baştan sona yönetimi kolaylaştırmak için {len(gercek)} ana aşamaya ve "
                                   f"{ana_say} ana faaliyete ayrılmıştır.", {})]], boyut=14)
    n = len(gercek)
    cw = W / n
    hy = UST + 34
    for i, f in enumerate(gercek):
        x = L + i * cw
        if i:
            hat(sl, x - 6, hy, x - 6, ALT, renk=KUM_KENAR, kalinlik=1.25)
        alts = sum(len(a["alt"]) for a in f["ana"])
        yazi(sl, x + 2, hy - 6, 40, 56, [[(str(i + 1), {"b": True, "renk": KUM_KOYU, "boyut": 44})]])
        yazi(sl, x + 40, hy + 2, cw - 48, 44, [[(baslik_duzeni(f["ad"]), {"b": True, "renk": TEAL, "boyut": 16})],
                                               [(f"({alts} görev)", {"renk": GRI})]], boyut=12, aralik=1)
        pars, bas_idx = [], []
        for a in f["ana"]:
            bas_idx.append(len(pars))
            pars.append([(kisa(a["kod"]), {"b": True, "renk": METIN}),
                         (f" ·\u00a0{ANA_K.get(a['kod'], {}).get('Süre', '')}\u00a0gün", {"renk": GRI})])
            pars += [[("•  ", {"renk": KIREMIT, "b": True}), (kisa(k), {})] for k in a["alt"]]
        tb = yazi(sl, x + 4, hy + 60, cw - 12, ALT - hy - 60, pars, boyut=12, aralik=1)
        for j in bas_idx[1:]:
            tb.text_frame.paragraphs[j].space_before = Pt(10)
    notlar(sl, ESRA, f"İş kırılım yapısını beş aşamaya böldük: proje yönetimi, analiz, geliştirme, test ve kapanış. "
           f"Toplam {ana_say} ana faaliyet ve {alt_say} detaylı görev var; her görev yaklaşık bir iş günü. "
           "Sonda ayrıca iki iş günlük bir proje tamponu bulunuyor.")


def seviyeler():
    sev = {}

    def bul(k):
        if k not in sev:
            on = onculler(k)
            sev[k] = 0 if not on else 1 + max(bul(p) for p in on)
        return sev[k]

    for k in ANA_K:
        bul(k)
    return sev


def s07_iliskiler(prs, sl):
    baslik(sl, "Faaliyetler Arası İlişkiler: Görevlerin Mantıksal Sırası ve Bağımlılıkları")
    sev = seviyeler()
    gruplar = {}
    for k in ANA_K:
        gruplar.setdefault(sev[k], []).append(k)
    nw, nh = 106, 54
    ns = max(gruplar) + 1
    adim = (W - nw) / (ns - 1)
    satir_y = {-1: UST + 2, 0: UST + 76, 1: UST + 150}
    satir = {}
    for s in sorted(gruplar):
        dolu = set()
        for k in sorted(gruplar[s], key=lambda k: (not kritik_mi(k), k)):
            if kritik_mi(k) and 0 not in dolu:
                r = 0
            else:
                miras = [satir[p] for p in onculler(k) if p in satir and satir[p] != 0]
                r = next(a for a in ([miras[0]] if miras else []) + [-1, 1, 0] if a not in dolu)
            dolu.add(r)
            satir[k] = r
    konum = {k: (L + sev[k] * adim, satir_y[satir[k]]) for k in ANA_K}
    for k, (x, y) in konum.items():
        for p in onculler(k):
            px, py = konum[p]
            kr = kritik_mi(k) and kritik_mi(p)
            renk, kal = (KIREMIT, 2.25) if kr else (TEAL_ORTA, 1.25)
            if sev[k] - sev[p] > 1 and py != y:
                hat(sl, px + nw, py + nh / 2, x - 24, py + nh / 2, renk=renk, kalinlik=kal)
                hat(sl, x - 24, py + nh / 2, x, y + nh / 2, renk=renk, kalinlik=kal, ok=True)
            else:
                hat(sl, px + nw, py + nh / 2, x, y + nh / 2, renk=renk, kalinlik=kal, ok=True)
    for k, (x, y) in konum.items():
        kr = kritik_mi(k)
        b = kart(sl, x, y, nw, nh, dolgu=KIREMIT if kr else BEYAZ, kenar=None if kr else TEAL_ORTA, kalinlik=1.25,
                 yuvarlak=0.12)
        kutu_yazi(b, [[(kisa(k), {"b": True, "boyut": 12, "renk": BEYAZ if kr else TEAL})],
                      [(f"{ANA_K[k]['Süre']} gün", {"boyut": 12, "renk": BEYAZ if kr else GRI})]], ic=4, hiza=PP_ALIGN.CENTER,
                  dikey=MSO_ANCHOR.MIDDLE)
    y0 = UST + 224
    hw = 360
    kart(sl, L, y0, hw, ALT - y0, dolgu=KUM, kenar=None)
    kart_baslik(sl, L + 18, y0 + 14, hw - 36, "Öncül-ardıl mantığı", TEAL)
    yazi(sl, L + 18, y0 + 44, hw - 36, ALT - y0 - 50, [
        "Her faaliyetin başlayabilmesi için hangi faaliyetlerin bitmesi gerektiği belirlendi; bu ilişkiler zaman "
        "planının ve kritik yolun temelidir.",
        [("Kiremit kutular ve oklar ", {"b": True, "renk": KIREMIT}), ("kritik zinciri gösterir. Örneğin proje raporu, "
                                                          "test ve ölçüm ile planlama belgeleri bitmeden tamamlanamaz.", {})]],
        boyut=13, aralik=8)
    tx = L + hw + 18
    tw = R - tx
    etiket(sl, tx, y0 + 2, tw, "Kritik bağımlılık zincirleri (örnekler)", renk=TEAL)
    satirlar = [(kisa(k), [kisa(p) for p in onculler(k)]) for k in ANA_K if len(onculler(k)) > 1]
    satirlar += [(kisa(r["Kod"]), [kisa(p.strip()) for p in r["Öncüller"].split(",")])
                 for r in ONCUL if r["#"].strip() and "," in r["Öncüller"] and r["Kod"] == "F4"]
    satirlar = satirlar[:5]
    yy = y0 + 24
    c1 = 190
    sekil(sl, MSO_SHAPE.RECTANGLE, tx, yy, tw, 24, dolgu=TEAL)
    yazi(sl, tx + 10, yy + 5, c1, 16, [[(baslik_duzeni("Faaliyet adı"), {"b": True, "renk": BEYAZ})]], boyut=12)
    yazi(sl, tx + c1 + 10, yy + 5, tw - c1 - 20, 16, [[("Öncül Faaliyet(ler)", {"b": True, "renk": BEYAZ})]], boyut=12)
    for i, (ad, on) in enumerate(satirlar):
        ry = yy + 24 + i * 28
        sekil(sl, MSO_SHAPE.RECTANGLE, tx, ry, tw, 28, dolgu=BEYAZ if i % 2 else KUM, kenar=KUM_KENAR, kalinlik=0.5)
        yazi(sl, tx + 10, ry + 6, c1, 18, [[(ad, {"b": True, "renk": TEAL})]], boyut=12)
        yazi(sl, tx + c1 + 10, ry + 6, tw - c1 - 20, 18, ", ".join(on), boyut=12)
    notlar(sl, ESRA, "Bu ağ diyagramı ana faaliyetler arasındaki öncül ilişkilerini gösteriyor. Başlatma bittikten sonra "
           "üç iş paralel başlıyor: proje yönetimi dokümanları, esnaf görüşmeleri ve yapay zeka talep analizi. Test ve ölçüm hem "
           "ekranların hem test setinin bitmesini bekliyor; proje raporu ise test ve ölçüm ile planlama belgelerine bağlı. "
           "Kiremit renkli oklar kritik yolu oluşturan bağımlılıklar.")


def s08_sureler(prs, sl):
    top_gel = next(r for r in KLASIK if "Geliştirme" in r["Faaliyet"])
    kl_g, yz_g = sayi(top_gel["Klasik te (PERT), gün"]), sayi(top_gel["YZ destekli plan, gün"])
    baslik(sl, "Faaliyet Süreleri: Her Bir Görevin Planlanan Tamamlanma Zamanı")
    fazlar = wbs_yapisi()
    alt_ad = {a["kod"]: a["alt"] for f in fazlar for a in f["ana"]}
    # sol: en uzun süren kritik faaliyetler
    sw = 390
    yazi(sl, L, UST, sw, 24, [[("En Uzun Süren Kritik Faaliyetler", {"b": True, "renk": TEAL, "boyut": 17})]])
    kritik = sorted([r for r in ANA if kritik_mi(r["Kod"]) and r["Kod"] != "T"], key=lambda r: -sayi(r["Süre"]))[:5]
    y = UST + 40
    for r in kritik:
        k = r["Kod"]
        altlar = ", ".join(tr_kucuk(ALT_KISA.get(a, a)[0]) + ALT_KISA.get(a, a)[1:] for a in alt_ad.get(k, []))
        yazi(sl, L, y, sw, 22, [[("•  ", {"b": True, "renk": KIREMIT}),
                                 (f"{ondalik(sayi(r['Süre']), 0)} gün", {"b": True, "renk": METIN, "boyut": 16}),
                                 (f" – {kisa(k)}", {"renk": METIN, "boyut": 16})]], boyut=16, cumle=False)
        n = satir_say(altlar, 70)
        yazi(sl, L + 18, y + 23, sw - 18, 16 * n, altlar, boyut=12, renk=GRI)
        y += 23 + 16 * n + 16
    # sağ: ana aşamaların toplam süreleri (aşamadaki ilk başlangıçtan son bitişe, iş günü)
    hat(sl, L + sw + 18, UST + 6, L + sw + 18, ALT - 6, renk=KUM_KENAR, kalinlik=1.5)
    X = L + sw + 40
    XW = R - X
    yazi(sl, X, UST, XW, 24, [[("Ana Aşamaların Toplam Süreleri", {"b": True, "renk": TEAL, "boyut": 17})]])
    satirlar = []
    for f in fazlar:
        kodlar = [a["kod"] for a in f["ana"]]
        es = min(sayi(ANA_K[c]["Erken Başlama"]) for c in kodlar)
        ef = max(sayi(ANA_K[c]["Erken Bitiş"]) for c in kodlar)
        satirlar.append((f["ad"], ef - es, ANA_K[kodlar[0]]["Başlangıç Tarihi"][:5],
                         max((ANA_K[c] for c in kodlar), key=lambda r: sayi(r["Erken Bitiş"]))["Bitiş Tarihi"][:5],
                         tr_kucuk(f["ad"]) == "tampon"))
    maxd = max(s[1] for s in satirlar)
    lx, bar_max = X + 118, XW - 118 - 90
    ey = UST + 42
    sh = (ALT - UST - 42 - 40) / len(satirlar)
    hat(sl, lx, ey - 4, lx, ey + sh * len(satirlar) - 6, renk=GRI, kalinlik=1)
    for i, (ad, gun, bas, bit, tmp) in enumerate(satirlar):
        y = ey + i * sh
        yazi(sl, X, y + 4, 112, 20, [[("Yedek Süre" if tmp else baslik_duzeni(ad), {"renk": METIN})]], boyut=13,
             hiza=PP_ALIGN.RIGHT)
        bw = bar_max * gun / maxd
        sekil(sl, MSO_SHAPE.RECTANGLE, lx, y, bw, sh - 14, dolgu=KUM_KOYU if tmp else TEAL)
        yazi(sl, lx + bw + 6, y - 1, 90, 18, [[(f"{ondalik(gun, 0)} gün", {"b": True, "renk": METIN})]], boyut=13)
    yazi(sl, X, ALT - 32, XW, 30, "Aşama süresi: aşamadaki ilk işin başlangıcından son işin bitişine kadar geçen iş günü; "
         "aşamalar kısmen paralel yürür.", boyut=11, renk=GRI)
    notlar(sl, ESRA, f"Faaliyet sürelerini iş günü olarak planladık. Solda kritik yoldaki en uzun işler var; en uzunu "
           f"{ondalik(sayi(kritik[0]['Süre']), 0)} günlük {tr_kucuk(kisa(kritik[0]['Kod']))}. Sağda beş aşamanın toplam "
           f"süreleri görünüyor; aşamalar kısmen paralel yürüdüğü için toplamları proje süresinden uzun. Süreleri yapay "
           f"zeka destekli geliştirmeye göre planladık: yazılım işleri klasik tahmindeki {ondalik(kl_g, 1)} iş günü yerine "
           f"{ondalik(yz_g, 0)} iş günü.")


BOLLUK_AD = {"I": "Planlama belgeleri", "B": "Görüşmeler", "F": "Test seti"}  # çubuk içine sığan adlar


def kritik_zincir_metni():
    """Kritik yolları tek cümlede: ortak kısım → paralel kısım → tampon."""
    yollar = OZET["kritik_yollar"]
    out, paralel = [], []
    for j, k in enumerate(yollar[0]):
        ayni = all(len(y) > j and y[j] == k for y in yollar)
        if ayni:
            if paralel:
                out.append(" ile ".join(paralel) + " (paralel)")
                paralel = []
            out.append(kisa(k))
        else:
            paralel = [kisa(y[j]) if i == 0 else tr_kucuk(kisa(y[j])[0]) + kisa(y[j])[1:] for i, y in enumerate(yollar)]
    if paralel:
        out.append(" ile ".join(paralel) + " (paralel)")
    return " → ".join(out) + "."


def s09_zaman(prs, sl):
    baslik(sl, f"Proje Zaman Planı: Kritik Yol ve {GUN_SAYISI} İş Günlük Yolculuk")
    kartlar = [("Toplam Proje Süresi", f"{GUN_SAYISI} iş günü", "◷"), ("Başlangıç Tarihi", OZET["baslangic"], "▶"),
               ("Planlanan Bitiş Tarihi", OZET["bitis"], "■")]
    cw = (W - 24) / 3
    for i, (b, d, s) in enumerate(kartlar):
        x = L + i * (cw + 12)
        kart(sl, x, UST - 4, cw, 62, dolgu=BEYAZ, kenar=TEAL, kalinlik=1.5)
        yazi(sl, x + 16, UST + 4, cw - 70, 18, [[(b, {"b": True, "renk": TEAL})]], boyut=13)
        yazi(sl, x + 16, UST + 24, cw - 70, 30, [[(d, {"b": True, "renk": METIN, "boyut": 22})]])
        ikon(sl, x + cw - 48, UST + 11, s, TEAL_ORTA, d=32, boyut=14)
    X0, X1 = L + 40, R - 10
    gx = (X1 - X0) / GUN_SAYISI
    ly = UST + 172
    # kritik yol açıklama kutusu
    k = kart(sl, L, UST + 76, 360, 52, dolgu=KIREMIT_ACIK, kenar=KIREMIT, kalinlik=1.25)
    kutu_yazi(k, [[("Kritik Yol: ", {"b": True, "renk": KIREMIT}),
                   ("Projenin toplam süresini belirleyen, gecikme payı olmayan (toplam bolluk = 0) faaliyetler zinciri.", {})]],
              boyut=12, ic=10, dikey=MSO_ANCHOR.MIDDLE)
    hat(sl, X0, ly, X1, ly, renk=KIREMIT, kalinlik=4)
    ayni = {}
    for r in ANA:
        if r["Kritik"] == "Evet":
            ayni.setdefault((r["Erken Başlama"], r["Erken Bitiş"]), []).append(r)
    for (es, ef), rs in ayni.items():
        mx = X0 + (sayi(es) + sayi(ef)) / 2 * gx
        for j, r in enumerate(rs):
            off = 0 if len(rs) == 1 else (-28 if j == 0 else 28)
            if off:
                hat(sl, X0 + sayi(es) * gx, ly, mx, ly + off, renk=KIREMIT, kalinlik=2.5)
                hat(sl, mx, ly + off, X0 + sayi(ef) * gx, ly, renk=KIREMIT, kalinlik=2.5)
            d = 18
            tamp = r["Kod"] == "T"
            sekil(sl, MSO_SHAPE.OVAL, mx - d / 2, ly + off - d / 2, d, d, dolgu=KUM_KOYU if tamp else KIREMIT, kenar=BEYAZ, kalinlik=2)
            ty = ly + 18 if off == 0 else (ly + off + 16 if off > 0 else ly + off - 50)
            yazi(sl, mx - 44, ty, 88, 36, kisa(r["Kod"]), boyut=12, hiza=PP_ALIGN.CENTER,
                 dikey=MSO_ANCHOR.BOTTOM if off < 0 else MSO_ANCHOR.TOP)
    ay = ly + 84
    hat(sl, X0, ay, X1, ay, renk=GRI)
    for g in range(0, GUN_SAYISI + 1):
        hat(sl, X0 + g * gx, ay - 3, X0 + g * gx, ay + 3, renk=GRI)
        yazi(sl, X0 + g * gx - 12, ay + 4, 24, 16, str(g), boyut=12, renk=GRI, hiza=PP_ALIGN.CENTER)
    yazi(sl, L - 6, ay - 8, 40, 16, "gün", boyut=12, renk=GRI, hiza=PP_ALIGN.RIGHT)
    # bolluğu olan faaliyetler
    kritik_degil = [r for r in ANA if r["Kritik"] != "Evet"]
    by = ay + 30
    yazi(sl, L, by, 100, 40, [[("Bolluğu olan işler", {"b": True, "renk": TEAL})]], boyut=12)
    for i, r in enumerate(kritik_degil):
        y = by + i * 24
        es, ef, lf = sayi(r["Erken Başlama"]), sayi(r["Erken Bitiş"]), sayi(r["Geç Bitiş"])
        sekil(sl, MSO_SHAPE.RECTANGLE, X0 + es * gx, y, (ef - es) * gx, 17, dolgu=TEAL_ORTA)
        hat(sl, X0 + ef * gx, y + 8.5, X0 + lf * gx, y + 8.5, renk=GRI, kesik=True)
        hat(sl, X0 + lf * gx, y + 2, X0 + lf * gx, y + 15, renk=GRI)
        yazi(sl, X0 + es * gx + 4, y + 1, (ef - es) * gx - 4, 16, [[(BOLLUK_AD.get(r["Kod"], kisa(r["Kod"])), {"b": True, "renk": BEYAZ})]],
             boyut=12)
        k = kart(sl, X0 + lf * gx + 8, y - 2, 104, 21, dolgu=TEAL_ACIK, kenar=None, yuvarlak=0.4)
        kutu_yazi(k, [[(f"{ondalik(sayi(r['Toplam Bolluk']), 0)} gün bolluk", {"b": True, "renk": TEAL})]],
                  boyut=12, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=1)
    sy = by + len(kritik_degil) * 24 + 8
    yazi(sl, L, sy, W, ALT - sy, [[("Bolluk (Slack) Kavramı ve Esneklik", {"b": True, "renk": TEAL, "boyut": 14})],
                                  [("Kritik yolda olmayan faaliyetler, projeyi geciktirmeden ertelenebilir. Bu esneklik iş "
                                    "yükünü dengelemede kullanıldı.", {})],
                                  [("Yedek Süre (Tampon): ", {"b": True, "renk": KUM_KOYU}),
                                   (f"Planın sonuna eklenen, hiçbir iş planlanmamış {OZET['tampon_is_gunu']} iş günü; kritik yoldaki "
                                    "olası bir gecikmeyi karşılar, teslim tarihi kaymaz.", {})]],
         boyut=12, aralik=2)
    notlar(sl, SAIT, f"Kritik yol yöntemiyle her işin en erken ve en geç başlama zamanını hesapladık. Proje {GUN_SAYISI} iş günü "
           f"sürüyor: {OZET['baslangic']} başlangıç, {OZET['bitis']} bitiş. Kritik yol tampon hariç "
           f"{OZET['kritik_yol_suresi_is_gunu']} iş günü: başlatma, yapay zeka talep analizi, profil modülü, ekranlar, test ve ardından "
           "paralel olarak sunum ile rapor. Planlama belgelerinin 5, esnaf görüşmeleri ile test setinin 2'şer gün bolluğu var.")


def asamalar():
    """WBS aşamaları: ad, erken başlama/bitiş günü, tarih aralığı, ana faaliyet kodları."""
    out = []
    for f in wbs_yapisi():
        kodlar = [a["kod"] for a in f["ana"]]
        rs = [ANA_K[c] for c in kodlar]
        ilk = min(rs, key=lambda r: sayi(r["Erken Başlama"]))
        son = max(rs, key=lambda r: sayi(r["Erken Bitiş"]))
        out.append({"ad": f["ad"], "es": sayi(ilk["Erken Başlama"]), "ef": sayi(son["Erken Bitiş"]),
                    "bas": ilk["Başlangıç Tarihi"], "bit": son["Bitiş Tarihi"], "kodlar": kodlar,
                    "tampon": tr_kucuk(f["ad"]) == "tampon"})
    return out


def yogun_hafta():
    """Dengelenmiş planda ekip toplam saatinin en yüksek olduğu hafta: (no, ilk tarih, son tarih, saat)."""
    tar, hafta_no = hafta_numaralari()
    son_k = [k for k in YUK[0] if "sonrası" in k.lower()]
    top = {}
    for r, n, d in zip(YUK, hafta_no, tar):
        t = top.setdefault(n, [d, d, 0.0])
        t[1] = d
        t[2] += sum(sayi(r[k]) or 0 for k in son_k)
    n = max(top, key=lambda k: top[k][2])
    return n, top[n][0].strftime("%d.%m"), top[n][1].strftime("%d.%m"), top[n][2]


def s08b_takvim(prs, sl):
    baslik(sl, "Proje Takvimine Genel Bakış: Gantt Şeması Analizi")
    yazi(sl, L, UST - 4, W, 20, [[("Projenin Ana Aşamaları ve Zaman Çizelgesi", {"b": True, "renk": TEAL, "boyut": 15})]])
    asm = asamalar()
    X0, X1 = L + 130, R
    gx = (X1 - X0) / GUN_SAYISI
    tar, hafta_no = hafta_numaralari()
    yn, yb, ys, ysaat = yogun_hafta()
    hy = UST + 24
    ry, rh = hy + 26, 32
    alt_y = ry + len(asm) * rh
    # en yoğun hafta vurgusu
    idx = [i for i, n in enumerate(hafta_no) if n == yn]
    sekil(sl, MSO_SHAPE.RECTANGLE, X0 + idx[0] * gx, hy, len(idx) * gx, alt_y - hy + 4, dolgu=KIREMIT_ACIK)
    for h in sorted(set(hafta_no)):
        ii = [i for i, n in enumerate(hafta_no) if n == h]
        b = sekil(sl, MSO_SHAPE.RECTANGLE, X0 + ii[0] * gx + 1, hy, len(ii) * gx - 2, 20, dolgu=KIREMIT if h == yn else TEAL)
        kutu_yazi(b, [[(f"{h}. Hafta", {"b": True})]], boyut=12 if len(ii) > 1 else 9, renk=BEYAZ,
                  hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=0)
    renkler = [TEAL, TEAL_ORTA, KIREMIT, YESIL, TEAL, KUM_KOYU]
    for i, a in enumerate(asm):
        y = ry + i * rh
        yazi(sl, L, y + 6, 124, 20, [[("Yedek Süre" if a["tampon"] else baslik_duzeni(a["ad"]), {"b": True, "renk": METIN})]],
             boyut=13)
        bw = (a["ef"] - a["es"]) * gx
        b = sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, X0 + a["es"] * gx + 1, y + 4, bw - 2, rh - 8,
                  dolgu=KUM_KOYU if a["tampon"] else renkler[i % len(renkler)], yuvarlak=0.5)
        etk = f"{hafta_araligi(a['es'], a['ef'])} · {ondalik(a['ef'] - a['es'], 0)} gün"
        if bw >= 150:
            kutu_yazi(b, [[(etk, {"b": True})]], boyut=12, renk=BEYAZ, dikey=MSO_ANCHOR.MIDDLE, ic=8)
        elif X0 + a["ef"] * gx + 140 <= X1:
            yazi(sl, X0 + a["ef"] * gx + 6, y + 6, 140, 20, [[(etk, {"b": True, "renk": METIN})]], boyut=12)
        else:
            yazi(sl, X0 + a["es"] * gx - 146, y + 6, 140, 20, [[(etk, {"b": True, "renk": METIN})]], boyut=12,
                 hiza=PP_ALIGN.RIGHT)
    # dört açıklama kartı (örnek sunumdaki çağrı kutuları)
    paralel = [r["Kod"] for r in ANA if r["Erken Başlama"] == ANA_K["C"]["Erken Başlama"]]
    hazirlik = [a for a in asm if not a["tampon"]][:2]
    kartlar = [
        ("✎", TEAL, "Hazırlık ve Analiz",
         f"Proje yönetimi ve analiz aşamaları "
         f"{hafta_araligi(min(h['es'] for h in hazirlik), max(h['ef'] for h in hazirlik))}: "
         "Başlatma, planlama belgeleri ve esnaf görüşmeleri."),
        ("◷", KIREMIT, "En Yoğun Dönem",
         f"{yn}. hafta: Kodlama, test seti ve planlama belgeleri aynı haftada; ekip toplam "
         f"{ondalik(ysaat, 0)} adam-saat."),
        ("⇉", TEAL_ORTA, "Paralel Yürütülen Faaliyetler",
         f"Başlatmanın hemen ardından {adlar(paralel)} birlikte başlıyor."),
        ("✓", YESIL, "Kritik Yol Teyidi",
         "Başlatmadan teste kadar yazılım işleri kesintisiz bir zincir; sunum ve rapor paralel, sonda yedek süre."),
    ]
    cy = alt_y + 18
    cw = (W - 36) / 4
    for i, (sem, renk, b, t) in enumerate(kartlar):
        x = L + i * (cw + 12)
        kart(sl, x, cy, cw, ALT - cy, dolgu=BEYAZ, kenar=renk, kalinlik=1.25)
        ikon(sl, x + 12, cy + 12, sem, renk, d=30, boyut=14)
        yazi(sl, x + 50, cy + 12, cw - 58, 34, [[(b, {"b": True, "renk": renk})]], boyut=13, dikey=MSO_ANCHOR.MIDDLE)
        yazi(sl, x + 12, cy + 52, cw - 24, ALT - cy - 56, t, boyut=12)
    notlar(sl, SAIT, f"Gantt şemasını aşamalar düzeyinde özetledik. İlk hafta hazırlık ve analiz, ardından geliştirme ve "
           f"test geliyor. En yoğun dönem {yn}. hafta: kodlama, test seti ve planlama belgeleri aynı haftaya düşüyor. "
           "Başlatmadan sonra üç iş paralel başlıyor; yazılım işleri ise kesintisiz bir kritik zincir oluşturuyor.")


def hafta_araligi(es, ef):
    """Gün aralığını (erken başlama/bitiş) hafta etiketine çevirir: "1. hafta" ya da "1.–2. hafta"."""
    _, hn = hafta_numaralari()
    a, b = hn[int(es)], hn[max(int(es), int(math.ceil(ef)) - 1)]
    return f"{a}. hafta" if a == b else f"{a}.–{b}. hafta"


def tarihin_haftasi(t):
    import datetime as dt
    tar, hn = hafta_numaralari()
    d = dt.datetime.strptime(t.strip()[:10], "%d.%m.%Y")
    return f"{((d - tar[0]).days + tar[0].weekday()) // 7 + 1}. hafta"


def hafta_numaralari():
    import datetime as dt
    tar = [dt.datetime.strptime(t, "%d.%m.%Y") for t in TARIHLER]
    return tar, [((d - tar[0]).days + tar[0].weekday()) // 7 + 1 for d in tar]


def s10_gantt(prs, sl):
    baslik(sl, "Proje Görsel Tasarımı: Gantt Şeması ile Proje Takvimine Genel Bakış")
    yazi(sl, L, UST - 6, W, 20, [[("Gantt Şeması: ", {"b": True, "renk": TEAL}),
                                  ("Faaliyetlerin zaman içindeki dağılımını, başlangıç ve bitiş tarihlerini, sürelerini ve "
                                   "birbirleriyle ilişkilerini gösteren görsel plan.", {})]], boyut=13)
    LX, X0, X1 = L, L + 236, R
    gx = (X1 - X0) / GUN_SAYISI
    hy = UST + 20
    tar, hafta_no = hafta_numaralari()
    for h in sorted(set(hafta_no)):
        idx = [i for i, n in enumerate(hafta_no) if n == h]
        x, w = X0 + idx[0] * gx, len(idx) * gx
        b = sekil(sl, MSO_SHAPE.RECTANGLE, x + 1, hy, w - 2, 20, dolgu=TEAL)
        kutu_yazi(b, [[(f"{h}. Hafta", {"b": True})]], boyut=12 if w > 50 else 9, renk=BEYAZ,
                  hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=0)
    for i, t in enumerate(TARIHLER):
        yazi(sl, X0 + i * gx, hy + 23, gx, 16, t[:5], boyut=11, hiza=PP_ALIGN.CENTER, renk=GRI)
    ry, rh = hy + 42, 22
    n = len(ANA)
    for i, r in enumerate(ANA):
        if i % 2 == 0:
            sekil(sl, MSO_SHAPE.RECTANGLE, LX, ry + i * rh, X1 - LX, rh, dolgu=KUM)
    for i in range(GUN_SAYISI + 1):
        hat(sl, X0 + i * gx, ry, X0 + i * gx, ry + n * rh, renk=KUM_KENAR, kalinlik=0.5)
    for i, r in enumerate(ANA):
        y = ry + i * rh
        kr = kritik_mi(r["Kod"])
        yazi(sl, LX + 8, y + 3, 226, 18, [[(kisa(r["Kod"]), {"b": kr, "renk": KIREMIT if kr else METIN})]], boyut=12)
        es, ef, lf = sayi(r["Erken Başlama"]), sayi(r["Erken Bitiş"]), sayi(r["Geç Bitiş"])
        tamp = r["Kod"] == "T"
        b = sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, X0 + es * gx + 1, y + 3, (ef - es) * gx - 2, rh - 6,
                  dolgu=KUM_KOYU if tamp else (KIREMIT if kr else TEAL_ORTA), yuvarlak=0.3)
        if not tamp and lf > ef:
            hat(sl, X0 + ef * gx, y + rh / 2, X0 + lf * gx, y + rh / 2, renk=GRI, kalinlik=1.25, kesik=True)
            hat(sl, X0 + lf * gx, y + 6, X0 + lf * gx, y + rh - 6, renk=GRI, kalinlik=1.25)
        kutu_yazi(b, [[(f"{r['Süre']} g", {"b": True})]], boyut=11, renk=BEYAZ, dikey=MSO_ANCHOR.MIDDLE, ic=4)
    ly = ry + n * rh + 6
    for i, (c, t) in enumerate([(KIREMIT, "Kritik faaliyet"), (TEAL_ORTA, "Kritik olmayan"), (KUM_KOYU, "Yedek süre (tampon)")]):
        sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, X0 + i * 140, ly + 3, 16, 12, dolgu=c, yuvarlak=0.3)
        yazi(sl, X0 + i * 140 + 22, ly, 116, 18, t, boyut=12)
    hat(sl, X0 + 420, ly + 9, X0 + 446, ly + 9, renk=GRI, kalinlik=1.25, kesik=True)
    yazi(sl, X0 + 452, ly, 120, 18, "Toplam bolluk", boyut=12)
    cy = ly + 24
    yn, yb, ys, _ = yogun_hafta()
    paralel = [r["Kod"] for r in ANA if r["Erken Başlama"] == ANA_K["C"]["Erken Başlama"]]
    yazi(sl, L, cy, W, 18, [[("Şemadan Önemli Çıkarımlar", {"b": True, "renk": TEAL, "boyut": 14})]])
    nokta_listesi(sl, L, cy + 20, W, ALT - cy - 20, [
        [("Yoğun Dönem: ", {"b": True}), (f"{yn}. hafta, kodlama işlerinin ve test hazırlığının en yoğun olduğu dönem.", {})],
        [("Paralel Faaliyetler: ", {"b": True}), (f"Başlatmanın hemen ardından {adlar(paralel)} birlikte başlıyor.", {})],
        [("Kritik Yolun Teyidi: ", {"b": True}), ("Kiremit renkli kesintisiz zincir, bir önceki slaytta hesaplanan kritik yolu görsel olarak doğruluyor.", {})]],
        boyut=12, aralik=1)
    notlar(sl, SAIT, "Gantt şeması aynı planı takvim üzerinde gösteriyor. Kiremit renkli çubuklar kritik yol, teal çubukların "
           "sağındaki kesikli çizgiler bolluk. Kodlama işleri kesintisiz bir zincir oluşturuyor; bu yüzden en yoğun dönem "
           "ikinci hafta. Sondaki kum renkli blok yedek süre, yani tampon: gecikme olursa kullanılacak, iş planlanmamış iki gün.")


def is_dagilimi():
    """RACI'den kişi başına R (yapan) olduğu ana faaliyetler."""
    kisiler = [k for k in RACI[0].keys() if k not in ("Kod", "Faaliyet")]
    return {kisi_adi(k): {"sutun": k, "R": [r["Kod"] for r in RACI if "R" in r[k]]} for k in kisiler}


# Kişilerin ağırlıklı iş alanı (RACI'de hesap veren oldukları faaliyetlerden; unvan değildir)
AGIRLIKLI_ALAN = {ZAFER: "Yazılım geliştirme", SAIT: "Planlama, sunum ve demo", ESRA: "Analiz, test ve rapor"}


def s11_isgucu(prs, sl):
    baslik(sl, "Proje İş Gücü Planlaması: Ekibin Görev ve Sorumlulukları")
    ilk = list(EKIP_SAAT[0].keys())[0]
    saat = {kisi_adi(r[ilk]): r for r in EKIP_SAAT if kisi_adi(r[ilk]) in EKIP}
    toplam_saat = sum(sayi(sutun(r, "adam-saat")) or 0 for r in saat.values())
    # sol: ekip yapısı (örnek sunumdaki organizasyon şeması)
    bx, bw = L + 20, 210
    d = kart(sl, bx, UST, bw, 50, dolgu=BEYAZ, kenar=GRI, kalinlik=1.25)
    kutu_yazi(d, [[("Proje Danışmanı", {"b": True, "renk": METIN})], [("Doç. Dr. Ayberk Soyer", {"renk": GRI})]],
              boyut=13, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    hat(sl, bx + bw / 2, UST + 50, bx + bw / 2, UST + 80, renk=TEAL, kalinlik=1.5)
    e = kart(sl, bx, UST + 80, bw, 50, dolgu=TEAL, kenar=None)
    kutu_yazi(e, [[("Proje Ekibi", {"b": True, "renk": BEYAZ})], [("3 eşit üye, ortak karar", {"renk": TEAL_SOLUK})]],
              boyut=13, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    sx = bx + bw + 30
    hat(sl, bx + bw, UST + 105, sx, UST + 105, renk=TEAL, kalinlik=1.5)
    s = kart(sl, sx, UST + 80, 150, 50, dolgu=BEYAZ, kenar=TEAL_ORTA, kalinlik=1.25, yuvarlak=0.1)
    s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    kutu_yazi(s, [[("Dış Destek", {"b": True, "renk": TEAL})], [("Yapay zeka araçları", {"renk": GRI})]],
              boyut=12, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    lx = bx + 24
    hat(sl, lx, UST + 130, lx, UST + 160 + 2 * 62 + 26, renk=TEAL, kalinlik=1.5)
    renkler = [TEAL, KIREMIT, YESIL]
    for i, ad in enumerate(EKIP):
        y = UST + 160 + i * 62
        hat(sl, lx, y + 26, lx + 26, y + 26, renk=TEAL, kalinlik=1.5)
        r = saat.get(ad, {})
        hs = sayi(sutun(r, "adam-saat")) if r else None
        kart(sl, lx + 26, y, 330, 52, dolgu=BEYAZ, kenar=renkler[i], kalinlik=1.5)
        yazi(sl, lx + 40, y + 7, 310, 20, [[(ad, {"b": True, "boyut": 14})]])
        yazi(sl, lx + 40, y + 28, 310, 18, [[(AGIRLIKLI_ALAN.get(ad, ""), {"renk": METIN}),
                                            (f"  ·  {ondalik(hs, 0)} adam-saat" if hs is not None else "", {"renk": GRI})]], boyut=12)
    yazi(sl, L, ALT - 20, 420, 18, [[(f"Toplam {ondalik(toplam_saat, 0)} adam-saat; ekipte unvan ayrımı yok.", {"renk": GRI})]], boyut=12)
    # sağ: aşamalara göre görev dağılımı
    X = L + 450
    TW = R - X
    yazi(sl, X, UST, TW, 22, [[("Aşamalara Göre Görev Dağılımı", {"b": True, "renk": TEAL, "boyut": 16})]])
    kol = [("Faaliyet Aşaması", 130), ("Ana Sorumlu", 140), ("Destek Veren", TW - 270)]
    y = UST + 34
    x = X
    for b, w in kol:
        h = sekil(sl, MSO_SHAPE.RECTANGLE, x, y, w, 30, dolgu=TEAL, kenar=ZEMIN, kalinlik=0.75)
        kutu_yazi(h, [[(b, {"b": True})]], boyut=13, renk=BEYAZ, dikey=MSO_ANCHOR.MIDDLE, ic=8)
        x += w
    raci = {r["Kod"]: r for r in RACI}
    asm = [a for a in asamalar() if not a["tampon"]]
    rh = (ALT - y - 30 - 8) / len(asm)
    for i, a in enumerate(asm):
        sorumlu = [k for k in EKIP if any("A" in raci.get(c, {}).get(k, "") for c in a["kodlar"])]
        destek = [k for k in EKIP if k not in sorumlu and any("R" in raci.get(c, {}).get(k, "") for c in a["kodlar"])]
        yy = y + 30 + i * rh
        x = X
        for j, (deg, w) in enumerate([(baslik_duzeni(a["ad"]), kol[0][1]), ("\n".join(sorumlu), kol[1][1]),
                                      ("\n".join(destek) or "-", kol[2][1])]):
            c = sekil(sl, MSO_SHAPE.RECTANGLE, x, yy, w, rh, dolgu=KUM if i % 2 == 0 else BEYAZ, kenar=KUM_KENAR, kalinlik=0.5)
            kutu_yazi(c, [[(p, {"b": j == 0})] for p in deg.split("\n")], boyut=12, dikey=MSO_ANCHOR.MIDDLE, ic=8)
            x += w
    notlar(sl, SAIT, "Ekipte unvan ayrımı yok; üç kişi eşit proje ekibi üyesi olarak çalışıyor ve kararlar ortak alınıyor. "
           "Solda ekip yapısını ve her birimizin ağırlıklı iş alanıyla planlanan adam-saatini görüyorsunuz. Sağdaki tablo "
           "her aşamada sonuçtan sorumlu olan ve destek veren ekip üyelerini gösteriyor; her aşamada sorumluluk net.")


def kullanildigi_isler(kod_listesi):
    """'C1, C2, D3, G1' → ana faaliyet kısa adları (plan sırasıyla)."""
    harfler = {k.strip()[0] for k in kod_listesi.split(",") if k.strip()}
    return [kisa(r["Kod"]) for r in ANA if r["Kod"] in harfler]


def s12_kaynak(prs, sl):
    baslik(sl, "Proje Kaynak Planlaması: Gerekli Yazılım, Hizmet ve Veri Kaynakları")
    K = {r["Kod"]: r for r in KAYNAK}
    sifir = [r for r in KAYNAK if r["Maliyet"].startswith("0 TL")]
    abonelik = OZET["diger_tl"] - OZET["api_tl"]
    yazi(sl, L, UST - 4, W, 20, [[("Kaynak Stratejisi", {"b": True, "renk": TEAL, "boyut": 15})]])
    yazi(sl, L, UST + 18, W, 40, [[("Ek maliyeti en aza indirmek için ekibin kendi bilgisayarları ve daha önce geliştirdiği iki "
                                    "sistem yeniden kullanıldı; yapay zeka için Gemini'nin ücretsiz katmanı seçildi. ", {}),
                                   (f"{len(KAYNAK)} kaynaktan {len(sifir)}'i ek maliyetsiz; ", {"b": True}),
                                   ("para harcanan tek kalem kodlama asistanı aboneliği.", {"b": True, "renk": KIREMIT})]],
         boyut=13)
    # (kod(lar), ad, sembol, maliyet, renk, amaç)
    kartlar = [("K8", "Kodlama Asistanı", "✎", tl(abonelik), KIREMIT,
                "Yapay zeka destekli geliştirmeyle yazılım işlerini hızlandırmak."),
               ("K2", "Gemini API (Claude yedek)", "✦", tl(OZET["api_tl"]), YESIL,
                "Talebi sınıflandırmak, bilgi çıkarmak ve cevap önermek; Claude yalnız Gemini kullanılamazsa."),
               ("K3,K4", "Yeniden Kullanılan Kod", "⇄", tl(0), TEAL,
                "Ekibin önceki iki sisteminden mimari, veri saklama ve arayüz bileşenleri."),
               ("K6", "Test Verisi", "☑", "İşçilik içinde", TEAL,
                "Doğruluk ölçümü için uydurma ve anonim, etiketli müşteri mesajları (KVKK).")]
    kartlar = [k for k in kartlar if k[0].split(',')[0] in K]
    y0 = UST + 66
    gap = 14
    cw, ch = (W - gap) / 2, (ALT - y0 - gap) / 2
    for i, (kod, ad, sem, maliyet, renk, amac) in enumerate(kartlar):
        x, y = L + (i % 2) * (cw + gap), y0 + (i // 2) * (ch + gap)
        kart(sl, x, y, cw, ch, dolgu=BEYAZ, kenar=KUM_KENAR)
        ikon(sl, x + 18, y + 18, sem, renk, d=58, boyut=26)
        yazi(sl, x + 92, y + 14, cw - 210, 24, [[(baslik_duzeni(ad), {"b": True, "renk": TEAL, "boyut": 16})]])
        m = kart(sl, x + cw - 118, y + 14, 104, 24, dolgu=KIREMIT_ACIK if renk == KIREMIT else TEAL_ACIK, kenar=None, yuvarlak=0.4)
        kutu_yazi(m, [[(maliyet, {"b": True, "renk": KIREMIT if renk == KIREMIT else TEAL})]], boyut=12,
                  hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=2)
        kodlar = [k for k in kod.split(",") if k in K]
        isler = kullanildigi_isler(", ".join(K[k]["Kullanıldığı faaliyetler"] for k in kodlar))
        nokta_listesi(sl, x + 92, y + 46, cw - 106, ch - 52,
                      [[("Amaç: ", {"b": True}), (amac, {})],
                       [("Sağlanma: ", {"b": True}), (K[kodlar[0]]["Sağlanma"] + ".", {})],
                       [("Kullanıldığı işler: ", {"b": True}), (", ".join(isler) + ".", {})]],
                      boyut=12, aralik=5, imge_renk=renk)
    notlar(sl, SAIT, "Bu projede makinelerin yerini yazılım ve veri alıyor. Stratejimiz ek maliyeti en aza indirmekti: "
           "ekibin kendi bilgisayarlarını ve daha önce geliştirdiğimiz iki sistemi yeniden kullandık. Yapay zeka için "
           f"Gemini'nin ücretsiz katmanını kullandığımızdan API maliyeti {tl(OZET['api_tl'])}; Claude yalnız yedek. "
           f"Para harcanan tek kalem aylık 20 dolarlık kodlama asistanı aboneliği, yani {tl(abonelik)}.")


def s13_butce(prs, sl):
    toplam = OZET["toplam_butce_tl"]
    isc, dig = OZET["iscilik_tl"], OZET["diger_tl"]
    baslik(sl, f"Proje Bütçe Planlaması: {tl(toplam)}'lik Bütçenin Haftalık Dağılımı")
    k = kart(sl, L, UST - 6, W, 34, dolgu=BEYAZ, kenar=TEAL, kalinlik=2, yuvarlak=0.1)
    kutu_yazi(k, [[("Toplam Proje Bütçesi: ", {"b": True, "renk": TEAL}), (tl(toplam), {"b": True, "renk": TEAL})]],
              boyut=18, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    hw = (W - 16) / 2
    for i, (b, v) in enumerate([("Toplam İşçilik Maliyeti", isc), ("Toplam Diğer Maliyetler", dig)]):
        k = kart(sl, L + i * (hw + 16), UST + 36, hw, 26, dolgu=BEYAZ, kenar=KUM_KOYU, kalinlik=1, yuvarlak=0.1)
        kutu_yazi(k, [[(b + ": ", {"b": True}), (f"{tl(v)} (~%{max(1, round(100 * v / toplam))})", {})]],
                  boyut=13, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE)
    yazi(sl, L, UST + 72, W, 18, [[("Haftalık Nakit Akışı Planı", {"b": True, "renk": TEAL, "boyut": 14})]])
    haftalar = [r for r in BUTCE_H if r["Hafta"].strip() and "Toplam" not in r["Hafta"]]
    cd = CategoryChartData()
    cd.categories = [r["Hafta"] for r in haftalar]
    vals = [sayi(sutun(r, "haftalık toplam")) for r in haftalar]
    cd.add_series("Haftalık toplam, TL", vals)
    gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Pt(L), Pt(UST + 90), Pt(W), Pt(ALT - 86 - (UST + 90)), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.size = Pt(12)
    ch.font.name = FONT
    ch.font.color.rgb = METIN
    plot = ch.plots[0]
    plot.gap_width = 90
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = '#,##0" TL"'
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(12)
    dl.font.bold = True
    ser = plot.series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = TEAL
    imax = vals.index(max(vals))
    pt = ser.points[imax]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = KIREMIT
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = KUM_KENAR
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.number_format = '#,##0" TL"'
    va.tick_labels.number_format_is_linked = False
    va.maximum_scale = max(vals) * 1.2
    va.minimum_scale = 0
    va.major_unit = 20000
    va.format.line.fill.background()
    ch.category_axis.tick_labels.font.size = Pt(12)
    ch.category_axis.format.line.color.rgb = KUM_KOYU
    ay = ALT - 80
    yazi(sl, L, ay, W, 18, [[("Bütçe Analizi", {"b": True, "renk": TEAL, "boyut": 14})]])
    yazi(sl, L, ay + 24, W, 56, [
        [("▲  ", {"renk": KIREMIT, "font": IKON_FONT}), ("En Yüksek Harcama Dönemi: ", {"b": True}),
         (f"Kodlama işlerinin yoğunlaştığı {haftalar[imax]['Hafta']}: ", {}),
         (tl(vals[imax]), {"b": True, "renk": KIREMIT}), (".", {})],
        [("■  ", {"renk": TEAL, "font": IKON_FONT}), ("Maliyet Yapısı: ", {"b": True}),
         (f"Bütçenin büyük kısmı ekibin varsayımsal işçilik maliyeti; gerçek para harcaması yalnız {tl(dig - OZET['api_tl'])} "
          f"kodlama asistanı aboneliği. Gemini ücretsiz katmanı: {tl(OZET['api_tl'])}.", {})]], boyut=12, aralik=4)
    d2 = OZET.get("degisiklik_kaydi", {}).get("degisiklikler", {}).get("2", {})
    notlar(sl, SAIT, f"Planlanan toplam bütçe {tl(toplam)}; ilk haftadaki görev takibi eklemesi bütçeyi "
           f"{tl(abs(d2.get('fark_tl', 0)))} artırdı. Bütçenin büyük kısmı adam-saatin varsayımsal ücretle çarpılmasından "
           f"gelen işçilik maliyeti; gerçek para harcaması yalnız kodlama asistanı aboneliği. En yüksek harcama, kodlama "
           f"işlerinin yoğunlaştığı {haftalar[imax]['Hafta']}; son haftada yalnız tampon olduğu için harcama yok.")


def gun_araligi(gunler):
    """[3, 4, 5, 6, 9] → '3-6 ve 9. gün'."""
    parca, bas = [], None
    for i, g in enumerate(gunler):
        if bas is None:
            bas = g
        if i + 1 == len(gunler) or gunler[i + 1] != g + 1:
            parca.append(f"{bas}-{g}" if g != bas else str(bas))
            bas = None
    return (", ".join(parca[:-1]) + " ve " + parca[-1] if len(parca) > 1 else parca[0]) + ". gün"


def s14_dengeleme(prs, sl):
    on = [k for k in YUK[0] if "öncesi" in k.lower()]
    kisi_kolon = {}
    for k in on:
        ad = kisi_adi(k)
        son = next((s for s in YUK[0] if "sonrası" in s.lower() and kisi_adi(s) == ad), None)
        kisi_kolon[ad] = (k, son)
    asim = {ad: [int(r["Gün"]) for r in YUK if (sayi(r[c[0]]) or 0) > 8] for ad, c in kisi_kolon.items()}
    asim_son = {ad: [int(r["Gün"]) for r in YUK if c[1] and (sayi(r[c[1]]) or 0) > 8] for ad, c in kisi_kolon.items()}
    hedef = max(kisi_kolon, key=lambda a: max(sayi(r[kisi_kolon[a][0]]) or 0 for r in YUK))
    maxh = max(sayi(r[kisi_kolon[hedef][0]]) or 0 for r in YUK)
    kaydirilan = list(dict.fromkeys(r["Kod"][0] for r in DENGE if (sayi(r["Kaydırma (gün)"]) or 0) > 0))
    devredilen = list(dict.fromkeys(r["Kod"][0] for r in DENGE if r["Öncesi iş gücü"] != r["Sonrası iş gücü"]))
    kayd_gun = max([sayi(r["Kaydırma (gün)"]) or 0 for r in DENGE] or [0])
    once_say = sum(len(v) for v in asim.values())
    son_say = sum(len(v) for v in asim_son.values())
    baslik(sl, "Proje Optimizasyonu: Kaynak Yığılmasını Önlemek İçin Dengeleme ve Düzgünleştirme")
    gunler = asim.get(hedef, [])
    sw = 372
    y = UST - 4

    def bolum(b, yy):
        yazi(sl, L, yy, sw, 20, [[(b, {"b": True, "renk": TEAL, "boyut": 15})]])
        return yy + 22

    y = bolum("Karşılaşılan Planlama Zorluğu", y)
    yazi(sl, L, y, sw, 66, [[(f"Erken başlama programında {hedef}, kritik yoldaki yazılım işlerinin yanında başka "
                              f"görevler de aldığı için {len(gunler)} günde ", {}),
                             (f"{ondalik(maxh, 0)} saate kadar", {"b": True, "renk": KIREMIT}),
                             (" yükleniyordu; kapasite günde 8 saat.", {})]], boyut=12)
    y = bolum("Uygulanan Optimizasyon Stratejisi", y + 72)
    yazi(sl, L, y, sw, 50, "Kritik yolda olmayan ve bolluğu olan işlerin zamanlaması ve iş paylaşımı, iş gücü dağılımını "
                           "dengelemek için yeniden ayarlandı.", boyut=12)
    y = bolum("Somut Ayarlamalar", y + 54)
    nokta_listesi(sl, L, y, sw, 110, [
        [("Kaydırma: ", {"b": True}), (f"{' ile '.join(kisa(k) if j == 0 else tr_kucuk(kisa(k)[0]) + kisa(k)[1:] for j, k in enumerate(kaydirilan))} işleri bolluk içinde en çok "
                                        f"{ondalik(kayd_gun, 0)} gün ileri alındı.", {})],
        [("Devretme: ", {"b": True}), (f"{cumle_basi(adlar(devredilen))} işlerinde {hedef} üzerindeki pay diğer iki "
                                        "ekip üyesine verildi.", {})]], boyut=12, aralik=6, imge_renk=TEAL)
    # sağ: önce/sonra grafik
    GX = L + sw + 24
    kart(sl, GX, UST - 4, R - GX, ALT - 52 - (UST - 4), dolgu=KUM, kenar=None)
    yazi(sl, GX + 14, UST + 4, R - GX - 28, 20, [[(f"{hedef}: Günlük İş Yükü (Saat)", {"b": True, "renk": TEAL, "boyut": 13})]])
    lx = GX + 14
    for i, (c, t) in enumerate([(KUM_KOYU, "Dengeleme öncesi"), (TEAL, "Dengeleme sonrası"), (KIREMIT, "8 saati aşan")]):
        sekil(sl, MSO_SHAPE.RECTANGLE, lx + i * 140, UST + 30, 12, 12, dolgu=c)
        yazi(sl, lx + i * 140 + 17, UST + 27, 120, 18, t, boyut=12)
    gx0, gx1 = GX + 40, R - 12
    taban, ust = ALT - 52 - 26, UST + 60
    olcek = (taban - ust) / 12
    for v in (0, 4, 8, 12):
        yazi(sl, gx0 - 30, taban - v * olcek - 8, 24, 16, str(v), boyut=11, renk=GRI, hiza=PP_ALIGN.RIGHT)
        if v:
            hat(sl, gx0, taban - v * olcek, gx1, taban - v * olcek, renk=KUM_KENAR, kalinlik=0.5)
    hat(sl, gx0, taban, gx1, taban, renk=GRI)
    hat(sl, gx0, taban - 8 * olcek, gx1, taban - 8 * olcek, renk=KIREMIT, kesik=True, kalinlik=1.5)
    yazi(sl, gx1 - 110, taban - 8 * olcek - 17, 110, 16, [[("Kapasite 8 saat", {"renk": KIREMIT, "b": True})]], boyut=11,
         hiza=PP_ALIGN.RIGHT)
    gw = (gx1 - gx0) / len(YUK)
    bw = (gw - 6) / 2
    k0, k1 = kisi_kolon[hedef]
    for i, r in enumerate(YUK):
        x = gx0 + i * gw + 3
        v0 = sayi(r[k0]) or 0
        v1 = (sayi(r[k1]) or 0) if k1 else 0
        if v0:
            sekil(sl, MSO_SHAPE.RECTANGLE, x, taban - v0 * olcek, bw, v0 * olcek, dolgu=KIREMIT if v0 > 8 else KUM_KOYU)
        if v1:
            sekil(sl, MSO_SHAPE.RECTANGLE, x + bw, taban - v1 * olcek, bw, v1 * olcek, dolgu=KIREMIT if v1 > 8 else TEAL)
        yazi(sl, gx0 + i * gw, taban + 4, gw, 16, str(r["Gün"]), boyut=11, renk=GRI, hiza=PP_ALIGN.CENTER)
    yazi(sl, GX, ALT - 42, R - GX, 40, [[("Fayda: ", {"b": True, "renk": YESIL}),
                                        (f"Günde 8 saati aşan gün sayısı {once_say} → {son_say}; aşırı iş yükü önlendi. "
                                         "Toplam adam-saat, kritik yol ve proje süresi değişmedi.", {})]], boyut=12)
    ben = hedef == ZAFER
    notlar(sl, ZAFER, (f"Erken başlama programında ben kritik yoldaki kodlama işlerinin yanında görüşme, test seti ve proje "
                       f"yönetimi dokümanlarında da görevliydim; bu yüzden {len(gunler)} günde 8 saatin üzerine çıkıyordum. "
                       if ben else
                       f"Erken başlama programında {hedef} kritik yoldaki işlerin yanında başka faaliyetlerde de görevliydi; "
                       f"bu yüzden {len(gunler)} günde 8 saatin üzerine çıkıyordu. ") +
           "Bolluğu olan işleri bolluk içinde ileri kaydırdık ve bu işlerdeki payı diğer iki ekip üyesine devrettik. "
           "Sonuçta planda kapasite aşımı kalmadı; toplam iş, kritik yol ve tampon değişmedi.")


KPI_KISA_OLCUM = {"KPI-1": "Etiketli örnek mesajlarla",
                  "KPI-2": "Etiketli örnek mesajlarla",
                  "KPI-3": "Demoda kronometreyle",
                  "KPI-4": "Yeni profil için değişen kod",
                  "KPI-5": "20 mesaj: önce elle, sonra asistanla",
                  "KPI-6": "Gerçekleşen / planlanan süre",
                  "KPI-7": "Gerçekleşen / planlanan maliyet",
                  "KPI-8": "Takipsiz kalan yanıtlanmış talep"}
KPI_GRUP = {"KPI-6": "Proje hedefi", "KPI-7": "Proje hedefi"}  # diğerleri ürün hedefi
# Slaytta kısa gösterge adları (tam adlar tablo10-kpi'de)
KPI_KISA_AD = {"KPI-1": "Sınıflandırma doğruluğu", "KPI-2": "Bilgi çıkarma doğruluğu",
               "KPI-3": "Yeni işletme kurulumu", "KPI-4": "Gereken kod değişikliği",
               "KPI-5": "İşleme süresi", "KPI-6": "Süre kullanımı", "KPI-7": "Bütçe kullanımı",
               "KPI-8": "Gözden kaçan iş"}
# Başarı kriterlerinin kısa biçimi: tablo10b'deki metnin başıyla eşlenir (tam metin tabloda)
KRITER_KISA = [("Planlanan sürede", "Planlanan sürede bitmesi"),
               ("Planlanan bütçenin", "Bütçenin aşılmaması"),
               ("MVP kapsamındaki", "5 ekran ve 2 profilin çalışır teslimi"),
               ("Talep sınıflandırma", "Doğruluk hedeflerine ulaşılması"),
               ("Demoda sıfırdan", "3. profilin kodsuz kurulması"),
               ("Asistanın hiçbir", "Onaysız cevap gönderilmemesi"),
               ("Yanıtlanan talebin", "Gözden kaçan iş olmaması"),
               ("Yalnız anonim", "Yalnız anonim veri (KVKK)"),
               ("İş gücü verimliliği", "İş gücü verimliliği"),
               ("Yapay zeka destekli", "Klasik tahmine göre süre ve maliyet kazancı"),
               ("API maliyetinin", "Yapay zeka maliyetinin plan içinde kalması")]


def kpi_ad(r):
    return KPI_KISA_AD.get(r["Kod"], r["Gösterge"].split(" (")[0])


def kriter_kisa(k):
    return next((kisa for bas, kisa in KRITER_KISA if k.startswith(bas)), re.sub(r"\s*\([^)]{13,}\)", "", k))


KPI_ANA = ["KPI-6", "KPI-7", "KPI-1", "KPI-3"]  # slaytta kart olarak gösterilen ölçülebilir hedefler; diğerleri madde


def s15_kpi(prs, sl):
    baslik(sl, "Başarı Kriterleri: Proje Performansını Tanımlayan Göstergeler")
    K = {r["Kod"]: r for r in KPI}
    # üst: zaman / maliyet / kalite (örnek sunumdaki üç simge)
    ust = [("◷", "Zaman", f"projenin planlanan {GUN_SAYISI} iş gününde tamamlanması."),
           ("₺", "Maliyet", f"{tl(OZET['toplam_butce_tl'])} bütçenin aşılmaması."),
           ("✓", "Kalite", "5 ekran ve 2 profilin çalışır teslimi; müşteriye onaysız cevap gitmemesi.")]
    cw = (W - 40) / 3
    for i, (sem, b, t) in enumerate(ust):
        x = L + i * (cw + 20)
        ikon(sl, x, UST + 4, sem, TEAL, d=36, boyut=18)
        yazi(sl, x + 46, UST, cw - 46, 60, [[(b + ": ", {"b": True}), (t, {})]], boyut=13)
    hat(sl, L, UST + 76, R, UST + 76, renk=KUM_KENAR, kalinlik=1)
    # orta: operasyonel hedefler (kart dışındaki göstergeler, hedefleriyle)
    yazi(sl, L, UST + 88, W, 22, [[("Operasyonel Hedefler", {"b": True, "renk": TEAL, "boyut": 16})]])
    maddeler = [[(baslik_duzeni(kpi_ad(K[k])) + ": ", {"b": True}), (K[k]["Hedef"], {"b": True, "renk": KIREMIT}),
                 (f"  ({tr_kucuk(KPI_KISA_OLCUM.get(k, '')[:1]) + KPI_KISA_OLCUM.get(k, '')[1:]})", {"renk": GRI})]
                for k in K if k not in KPI_ANA]
    yarim = (len(maddeler) + 1) // 2
    for j, grup in enumerate([maddeler[:yarim], maddeler[yarim:]]):
        nokta_listesi(sl, L + j * (W / 2), UST + 116, W / 2 - 10, 70, grup, boyut=13, aralik=6, imge_renk=TEAL)
    hat(sl, L, UST + 194, R, UST + 194, renk=KUM_KENAR, kalinlik=1)
    # alt: ölçülebilir hedefler (KPI kartları)
    yazi(sl, L, UST + 206, W, 22, [[("Ölçülebilir Hedefler (KPI)", {"b": True, "renk": TEAL, "boyut": 16})]])
    gap = 12
    kw = (W - 3 * gap) / 4
    ky = UST + 236
    for i, kod in enumerate([k for k in KPI_ANA if k in K]):
        r = K[kod]
        x = L + i * (kw + gap)
        kart(sl, x, ky, kw, ALT - ky, dolgu=KUM, kenar=None)
        yazi(sl, x + 14, ky + 12, kw - 28, 16, [[(KPI_GRUP.get(kod, "Ürün hedefi"), {"b": True, "renk": KIREMIT})]], boyut=12)
        yazi(sl, x + 14, ky + 30, kw - 28, 22, [[(baslik_duzeni(kpi_ad(r)), {"b": True, "boyut": 15})]])
        yazi(sl, x + 14, ky + 60, kw - 28, 50, [[(r["Hedef"], {"b": True, "renk": TEAL, "boyut": 30})]], dikey=MSO_ANCHOR.MIDDLE)
        yazi(sl, x + 14, ky + 118, kw - 28, ALT - ky - 122, KPI_KISA_OLCUM.get(kod, ""), boyut=12, renk=GRI)
    notlar(sl, ZAFER, "Başarıyı üç başlıkta tanımladık: projenin planlanan sürede ve bütçede bitmesi, ürünün de çalışır ve "
           "güvenli teslim edilmesi. Ortadaki operasyonel hedefler ürünün günlük kullanımdaki etkisini ölçüyor. Alttaki dört "
           "kart ana göstergelerimiz: süre ve bütçe kullanımı birin altında kalmalı, talepler en az yüzde 85 doğrulukla "
           "ayrılmalı ve yeni bir işletme 15 dakikadan kısa sürede kurulabilmeli.")


def durum_sapmalari():
    """Haftalık durum raporlarındaki 'Sorunlar ve sapmalar' maddelerinin ilk cümleleri (rol içerenler hariç)."""
    out = []
    for f in sorted(glob.glob(os.path.join(DURUM, "hafta-*.md"))):
        metin = open(f, encoding="utf-8").read()
        m = re.search(r"##\s*\d*\.?\s*Sorunlar ve sapmalar\s*\n(.*?)(\n## |\Z)", metin, re.S)
        if not m:
            continue
        for satir in m.group(1).splitlines():
            satir = satir.strip()
            if not satir.startswith("- "):
                continue
            s = satir[2:].strip()
            if "doldurulacak" in s.split(".")[0] or re.search(r"yönetici|analist|geliştirici|\brol(ü|ler)?\b", s, re.I):
                continue
            ilk = re.split(r"(?<=\))\.\s|(?<=[a-zçğıöşü])\.\s", s)[0].rstrip(".") + "."
            hafta = re.search(r"hafta-(\d+)", f).group(1)
            out.append([(f"{hafta}. hafta: ", {"b": True}), (iki_nokta_sonrasi(kod_cevir(ilk)), {})])
    return out


def s17_izleme(prs, sl):
    baslik(sl, "Projenin İzlenmesi: Planlanan ve Gerçekleşen İlerlemenin Karşılaştırılması")
    bac = sayi(KD[-1]["PV kümülatif, TL"])
    pv = [round(100 * sayi(r["PV kümülatif, TL"]) / bac, 1) for r in KD]
    ev = [sayi(r["EV kümülatif, TL"]) for r in KD]
    ev_var = any(v is not None for v in ev)
    sw = 372
    y = UST - 4
    yazi(sl, L, y, sw, 22, [[("İzleme Metodolojisi", {"b": True, "renk": TEAL, "boyut": 16})]])
    yazi(sl, L, y + 26, sw, 80, [[("Her ekip üyesi ", {}), ("günlük zaman kaydına", {"b": True}),
                                  (" faaliyet ve saat girer; ", {}), ("haftalık durum raporlarıyla", {"b": True}),
                                  (" plan ve gerçekleşen karşılaştırılır. Yapılan işin değeri (kazanılmış değer) planlanan "
                                   "değer ve harcamayla ölçülür.", {})]], boyut=13)
    y += 120
    yazi(sl, L, y, sw, 22, [[("İzleme Sırasında Tespit Edilen Sapma", {"b": True, "renk": TEAL, "boyut": 16})]])
    nokta_listesi(sl, L, y + 30, sw, ALT - y - 30, [
        [("Sapma: ", {"b": True}), ("Yazılım ve planlama belgeleri işleri plandan önce başladı (olumlu yönde sapma); "
                                    "ilk hafta iki plan değişikliği işlendi.", {})],
        [("Kök Neden: ", {"b": True}), ("Yapay zeka destekli geliştirme işleri hızlandırdı; ücretli API ve görev takibi "
                                        "ihtiyacı plan değişikliği gerektirdi.", {})],
        [("Etkilenen Dönem: ", {"b": True}), ("1. hafta.", {})],
        [("Gerçekleşen İlerleme ve Maliyet: ", {"b": True}), yt()]],
        boyut=13, aralik=8, imge="✱", imge_renk=KIREMIT)
    # sağ: S-eğrisi
    GX = L + sw + 24
    GW = R - GX
    yazi(sl, GX, UST - 4, GW, 22, [[("Planlanan ve Gerçekleşen İlerleme (S-Eğrisi)", {"b": True, "renk": TEAL, "boyut": 15})]],
         hiza=PP_ALIGN.CENTER)
    cd = CategoryChartData()
    cd.categories = [str(i + 1) for i in range(len(KD))]
    cd.add_series("Planlanan ilerleme", pv)
    if ev_var:
        cd.add_series("Gerçekleşen ilerleme", [round(100 * v / bac, 1) if v is not None else None for v in ev])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Pt(GX), Pt(UST + 22), Pt(GW), Pt(ALT - 64 - (UST + 22)), cd)
    ch = gf.chart
    ch.has_title = False
    ch.font.size = Pt(11)
    ch.font.name = FONT
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.TOP
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(12)
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale, va.major_unit = 100, 0, 25
    va.tick_labels.number_format = '0"%"'
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(11)
    va.major_gridlines.format.line.color.rgb = KUM_KENAR
    va.format.line.fill.background()
    ch.category_axis.tick_labels.font.size = Pt(10)
    ch.category_axis.format.line.color.rgb = KUM_KOYU
    ch.category_axis.has_title = True
    ch.category_axis.axis_title.text_frame.text = "İş günü"
    ch.category_axis.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(11)
    ch.category_axis.axis_title.text_frame.paragraphs[0].runs[0].font.bold = False
    for i, s in enumerate(ch.plots[0].series):
        c = TEAL if i == 0 else KIREMIT
        s.format.line.color.rgb = c
        s.format.line.width = Pt(2.75)
        s.smooth = True
        s.marker.size = 5
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = c
        s.marker.format.line.color.rgb = c
        if i == 1:
            s.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    son = KD[-1]
    k = kart(sl, GX, ALT - 54, GW, 54, dolgu=TEAL, kenar=None, yuvarlak=0.1)
    kutu_yazi(k, [[("Zaman performansı (SPI): ", {"renk": TEAL_SOLUK}),
                   (son["SPI"], {"b": True, "renk": BEYAZ}) if son["SPI"] else yt(True),
                   ("    Maliyet performansı (CPI): ", {"renk": TEAL_SOLUK}),
                   (son["CPI"], {"b": True, "renk": BEYAZ}) if son["CPI"] else yt(True)],
                  [("1 ve üstü: Plana uygun · Planlanan bütçe ", {"renk": TEAL_SOLUK, "i": True}),
                   (tl(bac), {"b": True, "renk": BEYAZ})]], boyut=12, ic=14, dikey=MSO_ANCHOR.MIDDLE, aralik=2)
    notlar(sl, ZAFER, "İlerlemeyi günlük zaman kaydı ve haftalık durum raporlarıyla izliyoruz. Sağdaki teal eğri planlanan "
           "kümülatif ilerleme; gerçekleşen eğri zaman kaydı tamamlanınca eklenecek. İlk haftada yazılım ve planlama "
           "belgeleri işleri plandan önce başladı; bu olumlu yönde bir sapma. Nedeni yapay zeka destekli geliştirme. "
           "Aynı hafta iki plan değişikliği de işlendi. Proje sonunda SPI ve CPI değerlerini buradan okuyacağız.")


# Plan değişikliklerinin slayttaki kısa başlıkları ve ek maddeleri (tam metin: tablo14-degisiklik-kaydi)
DEGISIKLIK_SLAYT = {
    "1": ("Yapay zeka sağlayıcısı: Gemini varsayılan, Claude yedek",
          lambda dd: [[("Claude yedeği: ", {"b": True}), (f"{tl(dd.get('yedek_api_tl', 0))}, toplama dahil değil", {})],
                      [("Yeni risk: ", {"b": True}), ("Gemini ücretsiz kotası aşılabilir (yüksek)", {"renk": KIREMIT})]]),
    "2": ("Kapsam: birimler ve görev takibi (5. ekran)",
          lambda dd: [[("Tampon: ", {"b": True}), ("bu değişiklikte kullanılmadı", {})],
                      [("Risk: ", {"b": True}), ("kapsam kayması gerçekleşti; demo süresi riski eklendi", {"renk": KIREMIT})]]),
}


def risk_adi(r):
    return re.sub(r"\s*\([^)]*\)", "", rol_temizle(r["Risk"])).split(":")[0].strip()


def s18_raporlama(prs, sl):
    baslik(sl, "Proje İlerlemesinin Raporlanması: Şeffaf ve Periyodik Bilgilendirme")
    yazi(sl, L, UST - 4, W, 22, [[("Raporlama Stratejisi", {"b": True, "renk": TEAL, "boyut": 16})]])
    yazi(sl, L, UST + 22, W, 40, "Proje ekibi, şeffaflığı sağlamak ve plandan sapmaları erken görmek için her hafta sonunda "
         "durum raporu hazırlar; proje, rapor ve sunumla kapanır.", boyut=14)
    # örnek sunumdaki gibi: aşama etiketi çizginin üstünde, rapor adı altında; tarih ve durum yazılmaz
    olaylar = [("Başlatma ve Analiz", "1. Hafta Durum Raporu"), ("Geliştirme", "2. Hafta Durum Raporu"),
               ("Test ve Kapanış Hazırlığı", "3. Hafta Durum Raporu"), ("Proje Sonu", "Kapanış Raporu")]
    ty = UST + 170
    x0, x1 = L + 90, R - 90
    hat(sl, L, ty, R, ty, renk=TEAL_ORTA, kalinlik=3)
    dx = (x1 - x0) / (len(olaylar) - 1)
    for i, (asama, ad) in enumerate(olaylar):
        x = x0 + i * dx
        son = i == len(olaylar) - 1
        d = 52 if son else 42
        yazi(sl, x - 100, ty - d / 2 - 30, 200, 22, [[(asama, {"b": True, "renk": METIN})]], boyut=14, hiza=PP_ALIGN.CENTER)
        ikon(sl, x - d / 2, ty - d / 2, "☰", KIREMIT if son else TEAL, d=d, boyut=20 if son else 17)
        yazi(sl, x - 100, ty + d / 2 + 8, 200, 24, [[(ad, {"b": True, "renk": KIREMIT if son else TEAL})]], boyut=14,
             hiza=PP_ALIGN.CENTER)
    dy = ALT - 96
    hat(sl, L, dy - 14, R, dy - 14, renk=KUM_KENAR, kalinlik=1)
    yazi(sl, L, dy, W, ALT - dy,
         [[("Değerlendirme Süreci", {"b": True, "renk": TEAL, "boyut": 16})],
          [("Raporlar ekip toplantısında birlikte incelenir; sapma varsa nedeni ve süreye ya da bütçeye etkisi yazılır. "
            "Plan değişikliği gerekiyorsa karar kaydına işlenip zaman planı ve bütçe yeniden hesaplanır.", {})]],
         boyut=14, aralik=6)
    notlar(sl, ZAFER, "Her hafta sonunda plan ve gerçekleşeni karşılaştıran bir durum raporu hazırlıyoruz; proje bir kapanış "
           "raporuyla bitiyor. Her raporda ilerleme yüzdesi, sapmalar, risklerin güncel durumu ve varsa plan "
           f"değişiklikleri yer alıyor. Toplam {len(RISK)} riski her hafta güncelliyoruz. Proje, rapor ve sunumla kapanacak.")


# Değişiklik nedenlerinin slayttaki kısa hali (tam metin: tablo14-degisiklik-kaydi, "Neden")
DEGISIKLIK_NEDEN = {"1": "Claude API ücretli; ücretsiz bir anahtarla çalışmak ve API maliyetini sıfırlamak gerekiyordu.",
                    "2": "Yanıtlanan talebin ilgili birime aktarılması ve sipariş hazırlığı gibi işlerin unutulmaması gerekiyordu."}


def s19_guncelleme(prs, sl):
    baslik(sl, "Proje Güncelleştirilmesi: Plan Değişiklikleri ve Alınan Düzeltici Önlemler")
    dd_hepsi = OZET.get("degisiklik_kaydi", {})
    dd_k = dd_hepsi.get("degisiklikler", {})
    degs = DEGISIKLIK[:2]
    lw = 330
    by = ALT - 78  # alt bant
    # sol: tespit edilen durum
    yazi(sl, L, UST, lw, 24, [[("Tespit Edilen Sorun", {"b": True, "renk": KIREMIT, "boyut": 17})]])
    y = UST + 40
    for dk in degs:
        no = str(dk["No"]).strip()
        ikon(sl, L, y, "!", KIREMIT, d=26, boyut=13, kalin=True)
        yazi(sl, L + 36, y - 2, lw - 36, 80, [[(baslik_duzeni(tarihin_haftasi(dk['Tarih'])), {"b": True, "renk": GRI})],
                                            [(DEGISIKLIK_NEDEN.get(no, iki_nokta_sonrasi(dk["Neden"]).split(".")[0] + "."), {})]],
             boyut=14, aralik=2)
        y += 140
    hat(sl, L + lw + 18, UST + 4, L + lw + 18, by - 16, renk=KUM_KENAR, kalinlik=1.5)
    # sağ: alınan düzeltici aksiyonlar
    X = L + lw + 40
    XW = R - X
    yazi(sl, X, UST, XW, 24, [[("Alınan Düzeltici Aksiyonlar", {"b": True, "renk": YESIL, "boyut": 17})]])
    y = UST + 40
    for i, dk in enumerate(degs):
        no = str(dk["No"]).strip()
        dd = dd_k.get(no, {})
        bas = DEGISIKLIK_SLAYT.get(no, (re.split(r"[.:]", dk["Değişiklik"])[0], None))[0]
        ikon(sl, X, y, str(i + 1), YESIL, d=26, boyut=13, font=FONT, kalin=True)
        yazi(sl, X + 36, y, XW - 36, 22, [[(baslik_duzeni(bas), {"b": True, "renk": TEAL, "boyut": 15})]])
        if dd:
            fark = dd.get("yeni_toplam_tl", 0) - dd.get("onceki_toplam_tl", 0)
            maddeler = [[("Bütçe: ", {"b": True}), (f"{tl(dd.get('onceki_toplam_tl', 0))} → {tl(dd.get('yeni_toplam_tl', 0))} ", {}),
                         (f"({'−' if fark < 0 else '+'}{tl(abs(fark))})", {"b": True, "renk": YESIL if fark < 0 else KIREMIT})],
                        [("Süre ve kritik yol: ", {"b": True}), ("değişmedi", {}) if dd.get("kritik_yol_degismedi") else yt()]]
        else:
            maddeler = [[("Etki: ", {"b": True}), yt()]]
        nokta_listesi(sl, X + 36, y + 28, XW - 36, 60, maddeler, boyut=13, aralik=4, imge_renk=YESIL)
        y += 140
    if not degs:
        yazi(sl, X, UST + 40, XW, 30, [[("Plan değişikliği: ", {"b": True}), yt()]], boyut=13)
    # alt: stratejik yaklaşım
    k = kart(sl, L, by, W, ALT - by, dolgu=KUM, kenar=KUM_KENAR)
    kutu_yazi(k, [[("Stratejik Yaklaşım", {"b": True, "renk": TEAL, "boyut": 15})],
                  [("Her değişiklik kontrol sürecinden geçti: karar kaydı → plan → zaman hesabı → bütçe. Değişiklikler ilk "
                    "haftada erken yakalandı; proje süresi ve kritik yol korundu, güncel bütçe ", {}),
                   (tl(dd_hepsi.get("guncel_toplam_tl", OZET["toplam_butce_tl"])), {"b": True}), (".", {})]],
              boyut=13, ic=16, dikey=MSO_ANCHOR.MIDDLE, aralik=3)
    d1, d2 = dd_k.get("1", {}), dd_k.get("2", {})
    notlar(sl, ZAFER, "İlk haftada iki plan değişikliğini değişiklik kontrolünden geçirdik. Birincisi yapay zeka sağlayıcısı: "
           f"Gemini'nin ücretsiz katmanına geçmek bütçeyi {tl(abs(d1.get('fark_tl', 0)))} azalttı. İkincisi kapsam: birimler ve "
           f"görev takibi eklendi, bütçe {tl(abs(d2.get('fark_tl', 0)))} artarak "
           f"{tl(d2.get('yeni_toplam_tl', OZET['toplam_butce_tl']))} oldu. İkisinde de süre ve kritik yol değişmedi.")


def s19_sonuclar(prs, sl):
    baslik(sl, "Proje Sonuçları: Hedefler, Gerçekleşenler ve Kurumsal Kazanımlar")
    K = {r["Kod"]: r for r in KPI}
    gap = 12
    cw, ch = (W - gap) / 2, 96
    for i, kod in enumerate([k for k in KPI_ANA if k in K]):
        r = K[kod]
        x, y = L + (i % 2) * (cw + gap), UST + (i // 2) * (ch + gap)
        ger, dur = r["Gerçekleşen"].strip(), r["Durum"].strip()
        dolu = bool(ger) and "doldur" not in ger
        basarili = dolu and re.search(r"ulaş|başar|evet|✓|tamam", dur, re.I) and not re.search(r"ulaşılmad|değil|hayır", dur, re.I)
        renk = (YESIL if basarili else KIREMIT) if dolu else GRI
        kart(sl, x, y, cw, ch, dolgu=BEYAZ, kenar=renk if dolu else KUM_KENAR)
        yazi(sl, x + 16, y + 10, cw - 80, 20, [[(baslik_duzeni(kpi_ad(r)), {"b": True, "renk": METIN})]], boyut=13)
        yazi(sl, x + 16, y + 32, cw - 80, 34, [[(ger, {"b": True, "renk": renk, "boyut": 26})] if dolu else
                                              [yt(boyut=20)]], dikey=MSO_ANCHOR.MIDDLE)
        yazi(sl, x + 16, y + 70, cw - 32, 20, [[("Hedef: ", {"renk": GRI}), (r["Hedef"], {"b": True, "renk": TEAL})]], boyut=13)
        if dolu:
            ikon(sl, x + cw - 56, y + 26, "✓" if basarili else "✗", renk, d=40, boyut=20, kalin=True)
    top_gel = next(r for r in KLASIK if "Geliştirme" in r["Faaliyet"])
    kl, yz = sayi(top_gel["Klasik te (PERT), gün"]), sayi(top_gel["YZ destekli plan, gün"])
    gr = sayi(top_gel["Gerçekleşen süre, gün"])
    satirlar = [("Genel Değerlendirme", [yt(), ("  proje sonunda ekipçe yazılacak.", {"renk": GRI})]),
                ("Kurumsal Kazanım", [("Ekip, yapay zeka destekli geliştirme deneyimi kazandı: Yazılım işleri klasik tahminde ", {}),
                             (f"{ondalik(kl, 1)} iş günü", {"b": True}), (", planda ", {}),
                             (f"{ondalik(yz, 0)} iş günü", {"b": True, "renk": KIREMIT}), ("; gerçekleşen ", {}),
                             (f"{ondalik(gr, 1 if gr % 1 else 0)} iş günü", {"b": True}) if gr is not None else yt(), (".", {})])]
    y = UST + 2 * ch + gap + 18
    rh = (ALT - y) / len(satirlar)
    for i, (b, runs) in enumerate(satirlar):
        yy = y + i * rh
        hat(sl, L, yy, R, yy, renk=KUM_KENAR, kalinlik=1)
        yazi(sl, L, yy, 190, rh, [[(b, {"b": True, "renk": TEAL})]], boyut=14, dikey=MSO_ANCHOR.MIDDLE)
        yazi(sl, L + 200, yy, W - 200, rh, [runs], boyut=13, dikey=MSO_ANCHOR.MIDDLE)
    notlar(sl, ZAFER, "Sonuçları dört ana göstergeyle özetliyoruz: süre, bütçe, sınıflandırma doğruluğu ve "
           "yeni işletme kurulum süresi. Ölçülmemiş hiçbir değeri yazmadık; gerçekleşenler test ölçümü, kronometre ve zaman "
           f"kaydı tamamlanınca dolacak. Projenin özgün kazanımı yapay zeka destekli geliştirme: klasik tahminde {ondalik(kl, 1)} "
           f"iş günü süren yazılım işlerini {ondalik(yz, 0)} iş gününe planladık; bu, ekip için kalıcı bir kazanım.")


def s21_tesekkur(prs, sl):
    sekil(sl, MSO_SHAPE.RECTANGLE, 0, 0, 960, 540, dolgu=TEAL)
    sekil(sl, MSO_SHAPE.RECTANGLE, 72, 140, 48, 4, dolgu=KIREMIT)
    yazi(sl, 72, 154, 560, 70, [[("Teşekkürler", {"b": True, "renk": BEYAZ, "boyut": 54})]])
    etiket(sl, 72, 260, 300, "Proje ekibi", renk=TEAL_SOLUK)
    yazi(sl, 72, 280, 400, 80, [[(a, {"renk": BEYAZ})] for a in EKIP], boyut=18, aralik=3)
    etiket(sl, 72, 384, 300, "Proje danışmanı", renk=TEAL_SOLUK)
    yazi(sl, 72, 404, 400, 24, [[("Doç. Dr. Ayberk Soyer", {"renk": BEYAZ})]], boyut=18)
    yazi(sl, 72, 488, 600, 20, [[("Esnaf Asistanı · ITY530 Proje Yönetimi · Grup 9", {"renk": TEAL_SOLUK})]], boyut=12)
    balon_motifi(sl, 640, 190, olcek=1.6, renk1=KUM, renk2=KIREMIT, nokta=TEAL)
    notlar(sl, ZAFER, "Dinlediğiniz için teşekkür ederiz. Esnaf Asistanı'nı üç kişilik bir ekip olarak, gerçek bir proje "
           "gibi planlayıp yürüttük. Sorularınızı memnuniyetle yanıtlarız.")


SLAYTLAR = [s01_kapak, s02_yapilabilirlik, s03_amac, s04_kapsam, s06_wbs, s07_iliskiler, s08_sureler, s08b_takvim,
            s09_zaman, s10_gantt, s11_isgucu, s12_kaynak, s13_butce, s14_dengeleme, s15_kpi,
            s17_izleme, s18_raporlama, s19_guncelleme, s19_sonuclar, s21_tesekkur]


# ================================================================ üretim
def zemin_ayarla(duzen):
    """Boş düzenin arka planı: düz sıcak kırık beyaz (doku yok)."""
    csld = duzen._element.find(qn("p:cSld"))
    for eski in csld.findall(qn("p:bg")):
        csld.remove(eski)
    renk = str(ZEMIN)
    bg = etree.fromstring(
        '<p:bg xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'<p:bgPr><a:solidFill><a:srgbClr val="{renk}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>')
    csld.insert(0, bg)


def pptx_uret():
    prs = Presentation()
    prs.slide_width = Pt(960)
    prs.slide_height = Pt(540)
    duzen = prs.slide_layouts[6]  # boş
    zemin_ayarla(duzen)
    for i, f in enumerate(SLAYTLAR, start=1):
        SAYFA[0] = i
        sl = prs.slides.add_slide(duzen)
        f(prs, sl)
    notlari_yaz()
    prs.save(PPTX)
    import shutil
    shutil.rmtree(_KIRPIK, ignore_errors=True)  # kırpılmış geçici görüntüler pptx'e gömüldü
    print("Yazıldı:", PPTX)
    print("Ekran görüntüsü eşleşmeleri:", json.dumps(EKRAN_ESLESME, ensure_ascii=False))


def pdf_uret():
    if os.path.exists(PDF):
        os.remove(PDF)
    betik = f'''
    set girdi to POSIX file "{PPTX}"
    set cikti to "{PDF}"
    tell application "Microsoft PowerPoint"
        -- aynı dosyanın eski hali açıksa PDF ondan alınır; önce kaydetmeden kapat
        repeat with p in (get every presentation)
            try
                if full name of p is "{PPTX}" then close p saving no
            end try
        end repeat
        open girdi
        set sunum to active presentation
        save sunum in (POSIX file cikti) as save as PDF
        close sunum saving no
    end tell
    '''
    r = subprocess.run(["osascript", "-e", betik], capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not os.path.exists(PDF):
        print("PDF üretilemedi:", r.stderr.strip() or r.stdout.strip())
        sys.exit(1)
    print("Yazıldı:", PDF)


if __name__ == "__main__":
    pptx_uret()
    if "--pdfsiz" not in sys.argv:
        pdf_uret()

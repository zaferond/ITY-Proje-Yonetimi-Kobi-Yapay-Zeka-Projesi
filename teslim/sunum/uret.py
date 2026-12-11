# -*- coding: utf-8 -*-
"""Esnaf Asistanı final sunumu üreticisi (WBS 5.3).

Kullanım (proje kökünden):
    .venv/bin/python teslim/sunum/uret.py            # .pptx + .pdf (PowerPoint ile)
    .venv/bin/python teslim/sunum/uret.py --pdfsiz   # yalnız .pptx

Sayılar yonetim/tablolar/ (CSV + ozet.json) dosyalarından okunur; elle sayı yazılmaz.
Ekran görüntüleri kaynak/test/ altındaki npm test çıktılarından elle seçilir (bkz. EKRANLAR);
bulunamazsa yer tutucu kutu çizilir.
Yedek demo videosu teslim/sunum/<VIDEO_ADI> varsa 16. slayta gömülür.
Gerçekleşen değerler tablolarda "[doldurulacak]" ise sunumda da öyle kalır.
"""
import csv
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw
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
VIDEO_ADI = "Esnaf_Asistani_Demo_Yedek.mp4"
VIDEO = os.path.join(BURADA, VIDEO_ADI)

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
    """"Etiket: Değer" kalıbında iki noktadan sonraki cümle içi kelimenin ilk harfi küçültülür (özel ad ve kısaltma hariç)."""
    if len(metin) > 1 and metin[0].isupper() and metin[1].islower() and not metin.startswith(OZEL_AD):
        return tr_kucuk(metin[0]) + metin[1:]
    return metin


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
    "B": "Esnaf görüşmeleri", "C": "Çekirdek asistan",
    "D": "İşletme profili", "E": "Ekranlar ve görevler",
    "F": "Test seti hazırlama", "G": "Test ve ölçüm", "H": "Sunum ve demo",
    "R": "Proje raporu", "T": "Proje tamponu",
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
    cumle=True: her paragrafın ilk sözcüğü büyük harfle başlar (ayrıntı metinlerinde cümle düzeni)."""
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
        for metin, b in parcalar:
            r = par.add_run()
            metin = duz(metin)
            if ilk and any(c.isalnum() for c in metin):
                metin, ilk = cumle_basi(metin), False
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
    boyut = 24 if len(metin) <= 56 else 22 if len(metin) <= 64 else 20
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
    yazi(sl, x, 56, 380, 50, [[("İTÜ", {"b": True, "renk": TEAL, "boyut": 40})]])
    sekil(sl, MSO_SHAPE.RECTANGLE, x, 108, 30, 3, dolgu=KIREMIT)
    satirlar = [("Anabilim Dalı", ["İşletme Enstitüsü"]),
                ("Program", ["İşletme ve Teknoloji Yönetimi"]),
                ("Danışman", ["Doç. Dr. Ayberk Soyer"]),
                ("Hazırlayanlar", EKIP)]
    y = 132
    for e, degerler in satirlar:
        etiket(sl, x, y, 300, e)
        yazi(sl, x, y + 18, 360, 22 * len(degerler), [[(d, {})] for d in degerler], boyut=16, renk=METIN, aralik=2)
        y += 18 + 22 * len(degerler) + 18
    balon_motifi(sl, 760, 400, olcek=0.9)
    notlar(sl, ESRA, "Hocam, değerli arkadaşlar, hoş geldiniz. Grup 9 olarak KOBİ'ler için yapay zeka "
           "destekli müşteri talep asistanı, kısa adıyla Esnaf Asistanı projemizi sunacağız. "
           "Sunumu dersteki örnek çalışmanın bölüm sırasıyla anlatacağız; ortada canlı bir demo var. "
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
    baslik(sl, "Proje Yapılabilirliği: Neden Bu Proje Stratejik Bir Zorunluluk?")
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
        "Siparişi eksiksiz almak: ürün, adet, tarih gibi bilgileri çıkarıp eksik olanı hemen göstermek.",
        "Yanıtlanan işi ilgili birime aktarıp tamamlanana kadar izlemek; hiçbir işin unutulmamasını sağlamak."],
        boyut=15, aralik=22, imge_renk=TEAL)
    hat(sl, L + sw + 20, UST + 10, L + sw + 20, ALT - 10, renk=KUM_KENAR, kalinlik=1.5)
    x = L + sw + 44
    rw = R - x
    yazi(sl, x, UST + 6, rw, 24, [[("Projenin Ana Beklentileri", {"b": True, "renk": TEAL, "boyut": 17})]])
    hiz = K.get("KPI-5", "")
    beklentiler = [
        ("✦", "Verimlilik", f"talepler elle işlemeye göre {hiz} işlenir; esnafın zamanı mesajlara değil işine kalır."),
        ("✓", "Doğruluk", f"talepler doğru türe ayrılır ({K.get('KPI-1', '')}), sipariş bilgileri doğru çıkarılır "
                          f"({K.get('KPI-2', '')})."),
        ("⇄", "Uyarlanabilirlik", f"yeni bir işletme kod yazmadan, "
                                  f"{''.join(c for c in K.get('KPI-3', '') if c.isdigit())} dakikanın altında tanımlanır."),
        ("☰", "Güven", "hiçbir iş gözden kaçmaz; müşteriye giden her cevabı esnaf onaylar, yalnız anonim veri kullanılır."),
    ]
    y = UST + 50
    rh = (ALT - y) / len(beklentiler)
    for s, b, t in beklentiler:
        ikon(sl, x, y + 2, s, TEAL, d=40, boyut=19)
        yazi(sl, x + 56, y, rw - 56, rh - 8, [[(b + ": ", {"b": True, "renk": METIN}), (t, {})]], boyut=15, cumle=False)
        y += rh
    notlar(sl, ESRA, "Projenin karşılayacağı temel ihtiyaç üç başlıkta: talepleri tek yerde toplamak, siparişi "
           "eksiksiz almak ve yanıtlanan işi bitene kadar izlemek. Beklentilerimiz verimlilik, doğruluk, "
           "uyarlanabilirlik ve güven. Bunları ölçülebilir hedeflere bağladık; hedeflerin tamamını başarı kriterleri "
           "slaytında, sonuçlarını da sunumun sonunda göstereceğiz.")


def s04_kapsam(prs, sl):
    baslik(sl, "Proje Kapsamı: Projenin Sınırları ve Temel Çıktıları")
    # üst: başlangıç → bitiş bandı
    y = UST + 4
    kart(sl, L, y, W, 64, dolgu=KUM, kenar=None)
    ikon(sl, L + 16, y + 16, "▶", YESIL, d=32, boyut=14)
    yazi(sl, L + 58, y + 10, 330, 46, [[("Başlangıç · ", {"b": True, "renk": TEAL}), (OZET["baslangic"], {"b": True, "renk": TEAL})],
                                      [("Başlatma belgesi, kapsam, sektör seçimi", {"renk": GRI})]], boyut=13, aralik=2)
    hat(sl, L + 380, y + 32, L + 500, y + 32, renk=KIREMIT, kalinlik=2, ok=True)
    ikon(sl, L + 512, y + 16, "■", KIREMIT, d=32, boyut=13)
    yazi(sl, L + 554, y + 10, 310, 46, [[("Bitiş · ", {"b": True, "renk": KIREMIT}), (OZET["bitis"], {"b": True, "renk": KIREMIT})],
                                       [("Prototip, canlı demo, rapor ve sunum teslimi", {"renk": GRI})]], boyut=13, aralik=2)
    # orta: kapsam içi kartları
    y2 = y + 84
    etiket(sl, L, y2, W, "Kapsama dahil olanlar", renk=TEAL)
    icler = [("▣", "5 ekran", "Müşteri, talepler, detay, profil, görevler"),
             ("✦", "Yapay zeka", "Sınıflandırma, bilgi çıkarma, cevap önerisi"),
             ("⇥", "Görev takibi", "Birime aktarım, iş panosu, bildirim"),
             ("☰", "2 hazır profil", "Pastane ve butik, örnek konuşmalarla"),
             ("+", "Canlı uyarlama", "Demoda sıfırdan 3. profil (kuaför)"),
             ("✓", "Ölçüm", "Örnek mesajlarla doğruluk ve süre ölçümü")]
    cw, gap = (W - 50) / 6, 10
    for i, (s, b, t) in enumerate(icler):
        x = L + i * (cw + gap)
        kart(sl, x, y2 + 22, cw, 148)
        ikon(sl, x + 14, y2 + 36, s, TEAL, d=30, boyut=15)
        yazi(sl, x + 14, y2 + 74, cw - 28, 20, [[(baslik_duzeni(b), {"b": True, "renk": METIN})]], boyut=14)
        yazi(sl, x + 14, y2 + 96, cw - 28, 72, t, boyut=12, renk=GRI)
    # alt: kapsam dışı ve kısıtlar
    y3 = y2 + 184
    hw = (W - 16) / 2
    for i, (bas, renk, maddeler) in enumerate([
        ("Kapsam dışı (2. faz)", KIREMIT, ["Gerçek WhatsApp / Instagram / e-posta bağlantısı",
                                           "Sunucu, kullanıcı girişi, çoklu kullanıcı", "Ödeme, stok, raporlama; gerçek pilot"]),
        ("Kısıtlar", TEAL, [f"{GUN_SAYISI} iş günü, 3 kişilik ekip", "Yerel çalışma (macOS ve Windows): tek HTML",
                            "Yalnız uydurma/anonim müşteri verisi"])]):
        x = L + i * (hw + 16)
        kart(sl, x, y3, hw, ALT - y3)
        sekil(sl, MSO_SHAPE.RECTANGLE, x, y3 + 14, 4, ALT - y3 - 28, dolgu=renk)
        kart_baslik(sl, x + 20, y3 + 12, hw - 40, bas, renk, 15)
        nokta_listesi(sl, x + 20, y3 + 44, hw - 40, ALT - y3 - 50, maddeler, boyut=14, aralik=6, imge_renk=renk)
    notlar(sl, ESRA, f"Kapsam dar tutuldu: beş ekran, iki hazır işletme profili ve demoda canlı "
           f"kurulan üçüncü bir profil. 3 Aralık'ta değişiklik kontrolünden geçirerek birimler ve görev takibini ekledik; "
           f"10 Aralık'ta bu kapsam aktarım koşulu ve müşteri durum bildirimleriyle ayrıntılandırıldı, plandaki süre ve bütçe değişmedi. "
           f"Gerçek WhatsApp entegrasyonu Meta onayı gerektirdiği için kritik yolu belirsizleştirirdi; bu yüzden 2. faza bıraktık. "
           f"Uygulama sunucusuz, macOS ve Windows'ta yerel çalışıyor; proje {OZET['baslangic']} tarihinde başladı, "
           f"tampon dahil {OZET['bitis']} tarihinde bitecek şekilde planlandı.")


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
    tampon = [f for f in fazlar if tr_kucuk(f["ad"]) == "tampon"]
    ana_say = sum(len(f["ana"]) for f in gercek)
    alt_say = sum(len(a["alt"]) for f in gercek for a in f["ana"])
    baslik(sl, f"Proje Faaliyetleri: Projenin {len(gercek)} Ana Aşaması ve {alt_say} Alt Faaliyeti")
    yazi(sl, L, UST - 2, W, 20, [[("İş kırılım yapısı: ", {"b": True, "renk": TEAL}),
                                  (f"proje, yönetimi kolaylaştırmak için {len(gercek)} aşamaya, {ana_say} ana faaliyete ve "
                                   f"yaklaşık birer iş günlük {alt_say} alt faaliyete ayrıldı.", {})]], boyut=13)
    n = len(gercek)
    gap = 10
    cw = (W - gap * (n - 1)) / n
    hy = UST + 28
    alt_y = ALT - 30
    for i, f in enumerate(gercek):
        x = L + i * (cw + gap)
        alts = sum(len(a["alt"]) for a in f["ana"])
        h = kart(sl, x, hy, cw, 46, dolgu=TEAL, kenar=None)
        kutu_yazi(h, [[(f"{i + 1}  ", {"b": True, "renk": KIREMIT, "boyut": 18}), (baslik_duzeni(f["ad"]), {"b": True, "boyut": 15})],
                      [(f"{alts} alt faaliyet", {"renk": TEAL_SOLUK})]], boyut=12, renk=BEYAZ, ic=10,
                  dikey=MSO_ANCHOR.MIDDLE)
        kart(sl, x, hy + 52, cw, alt_y - hy - 60, dolgu=BEYAZ)
        pars, bas_idx = [], []
        for a in f["ana"]:
            kr = kritik_mi(a["kod"])
            bas_idx.append(len(pars))
            pars.append([(kisa(a["kod"]), {"b": True, "renk": KIREMIT if kr else TEAL}),
                         (f" · {ANA_K.get(a['kod'], {}).get('Süre', '')} gün", {"renk": GRI})])
            pars += [[("•  ", {"renk": KUM_KOYU, "b": True}), (kisa(k), {})] for k in a["alt"]]
        tb = yazi(sl, x + 10, hy + 60, cw - 16, alt_y - hy - 72, pars, boyut=12, aralik=1)
        for j in bas_idx[1:]:
            tb.text_frame.paragraphs[j].space_before = Pt(10)
    t = tampon[0]["ana"][0] if tampon and tampon[0]["ana"] else None
    k = kart(sl, L, alt_y, W, ALT - alt_y, dolgu=KUM, kenar=None)
    kutu_yazi(k, [[("Kiremit renkli faaliyetler kritik yol üzerindedir: biri gecikirse proje gecikir.", {"renk": KIREMIT}),
                   (f"   Sonda {ANA_K.get(t['kod'], {}).get('Süre', '')} iş günlük proje tamponu var." if t else "", {})]],
              boyut=12, dikey=MSO_ANCHOR.MIDDLE, ic=14)
    notlar(sl, SAIT, f"İş kırılım yapısını beş aşamaya böldük: proje yönetimi, analiz, geliştirme, test ve kapanış. "
           f"Toplam {ana_say} ana faaliyet ve {alt_say} alt faaliyet var; her alt faaliyet yaklaşık bir iş günü. "
           "Kiremit renkli başlıklar kritik yoldaki faaliyetler. Tamponu faaliyetlere dağıtmadık, sonda tek blok olarak tuttuk.")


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
    etiket(sl, tx, y0 + 2, tw, "Birden çok öncülü olan faaliyetler (örnekler)", renk=TEAL)
    satirlar = [(kisa(k), [kisa(p) for p in onculler(k)]) for k in ANA_K if len(onculler(k)) > 1]
    satirlar += [(kisa(r["Kod"]), [kisa(p.strip()) for p in r["Öncüller"].split(",")])
                 for r in ONCUL if r["#"].strip() and "," in r["Öncüller"] and r["Kod"] == "F4"]
    satirlar = satirlar[:5]
    yy = y0 + 24
    c1 = 190
    sekil(sl, MSO_SHAPE.RECTANGLE, tx, yy, tw, 24, dolgu=TEAL)
    yazi(sl, tx + 10, yy + 5, c1, 16, [[(baslik_duzeni("Faaliyet"), {"b": True, "renk": BEYAZ})]], boyut=12)
    yazi(sl, tx + c1 + 10, yy + 5, tw - c1 - 20, 16, [[("Başlamadan önce bitmesi gerekenler", {"b": True, "renk": BEYAZ})]], boyut=12)
    for i, (ad, on) in enumerate(satirlar):
        ry = yy + 24 + i * 28
        sekil(sl, MSO_SHAPE.RECTANGLE, tx, ry, tw, 28, dolgu=BEYAZ if i % 2 else KUM, kenar=KUM_KENAR, kalinlik=0.5)
        yazi(sl, tx + 10, ry + 6, c1, 18, [[(ad, {"b": True, "renk": TEAL})]], boyut=12)
        yazi(sl, tx + c1 + 10, ry + 6, tw - c1 - 20, 18, ", ".join(on), boyut=12)
    notlar(sl, SAIT, "Bu ağ diyagramı ana faaliyetler arasındaki öncül ilişkilerini gösteriyor. Başlatma bittikten sonra "
           "üç iş paralel başlıyor: proje yönetimi dokümanları, esnaf görüşmeleri ve çekirdek asistan. Test ve ölçüm hem "
           "ekranların hem test setinin bitmesini bekliyor; proje raporu ise test ve ölçüm ile planlama belgelerine bağlı. "
           "Kiremit renkli oklar kritik yolu oluşturan bağımlılıklar.")


def s08_sureler(prs, sl):
    top_gel = next(r for r in KLASIK if "Geliştirme" in r["Faaliyet"])
    top_pro = next(r for r in KLASIK if "Proje toplamı" in r["Faaliyet"])
    kl_g, yz_g = sayi(top_gel["Klasik te (PERT), gün"]), sayi(top_gel["YZ destekli plan, gün"])
    kl_p, yz_p = sayi(top_pro["Klasik te (PERT), gün"]), sayi(top_pro["YZ destekli plan, gün"])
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
    hat(sl, L + sw + 18, UST + 6, L + sw + 18, UST + 330, renk=KUM_KENAR, kalinlik=1.5)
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
    sh = (330 - 42) / len(satirlar)
    hat(sl, lx, ey - 4, lx, ey + sh * len(satirlar) - 6, renk=GRI, kalinlik=1)
    for i, (ad, gun, bas, bit, tmp) in enumerate(satirlar):
        y = ey + i * sh
        yazi(sl, X, y + 4, 112, 20, [[(baslik_duzeni(ad), {"renk": METIN})]], boyut=13, hiza=PP_ALIGN.RIGHT)
        bw = bar_max * gun / maxd
        sekil(sl, MSO_SHAPE.RECTANGLE, lx, y, bw, sh - 14, dolgu=KUM_KOYU if tmp else TEAL)
        yazi(sl, lx + bw + 6, y - 1, 90, 18, [[(f"{ondalik(gun, 0)} gün", {"b": True, "renk": METIN})]], boyut=13)
        yazi(sl, lx + bw + 6, y + 15, 90, 16, f"{bas}–{bit}", boyut=11, renk=GRI)
    yazi(sl, X, UST + 334, XW, 16, "Aşama süresi: aşamadaki ilk işin başlangıcından son işin bitişine kadar geçen iş günü; "
         "aşamalar kısmen paralel yürür.", boyut=11, renk=GRI)
    # alt bant: yapay zeka destekli planın süreye etkisi
    by = UST + 362
    k = kart(sl, L, by, W, ALT - by, dolgu=TEAL, kenar=None)
    kutu_yazi(k, [[("Yapay zeka destekli plan: ", {"b": True, "renk": BEYAZ}),
                   (f"yazılım geliştirme, klasik tahmindeki {ondalik(kl_g, 1)} iş günü yerine ", {"renk": BEYAZ}),
                   (f"{ondalik(yz_g, 0)} iş günü", {"b": True, "renk": KUM}),
                   (f"; proje toplamı {ondalik(kl_p, 1)} yerine ", {"renk": BEYAZ}),
                   (f"{ondalik(yz_p, 0)} iş günü", {"b": True, "renk": KUM}),
                   (f" ({OZET['tampon_is_gunu']} gün tampon dahil).", {"renk": BEYAZ})]],
              boyut=14, dikey=MSO_ANCHOR.MIDDLE, ic=18, cumle=False)
    notlar(sl, SAIT, f"Faaliyet sürelerini iş günü olarak planladık. Solda kritik yoldaki en uzun işler var; en uzunu "
           f"{ondalik(sayi(kritik[0]['Süre']), 0)} günlük {tr_kucuk(kisa(kritik[0]['Kod']))}. Sağda beş aşamanın toplam "
           f"süreleri görünüyor; aşamalar kısmen paralel yürüdüğü için toplamları proje süresinden uzun. Sürelerimizi yapay "
           f"zeka destekli geliştirmeye göre planladık; aynı işi klasik yöntemle, PERT'in üç noktalı tahminiyle de "
           f"hesapladık: geliştirme {ondalik(kl_g, 1)} iş günü yerine {ondalik(yz_g, 0)} iş günü görünüyor. Gerçekleşen "
           f"süreleri proje sonunda ekleyeceğiz.")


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
    baslik(sl, f"Proje Zaman Planı: Kritik Yol ve {GUN_SAYISI} İş Günlük Takvim")
    pw = 196
    kart(sl, L, UST, pw, ALT - UST, dolgu=TEAL, kenar=None, yuvarlak=0.04)
    istat = [(str(GUN_SAYISI), "İş günü: toplam süre"), (str(OZET["kritik_yol_suresi_is_gunu"]), "İş günü: kritik yol"),
             (str(OZET["tampon_is_gunu"]), "İş günü: proje tamponu")]
    for i, (s, a) in enumerate(istat):
        y = UST + 18 + i * 98
        yazi(sl, L + 20, y, pw - 40, 54, [[(s, {"b": True, "renk": BEYAZ if i != 1 else KUM, "boyut": 44})]])
        yazi(sl, L + 20, y + 56, pw - 40, 20, [[(a, {"renk": TEAL_SOLUK})]], boyut=13)
    yazi(sl, L + 20, ALT - 84, pw - 40, 70, [[("Başlangıç", {"renk": TEAL_SOLUK})], [(OZET["baslangic"], {"b": True, "renk": BEYAZ, "boyut": 15})],
                                           [("Planlanan bitiş", {"renk": TEAL_SOLUK})], [(OZET["bitis"], {"b": True, "renk": BEYAZ, "boyut": 15})]],
         boyut=12)
    X0, X1 = L + pw + 40, R - 14
    gx = (X1 - X0) / GUN_SAYISI
    etiket(sl, L + pw + 24, UST, 520, "Bolluğu olan faaliyetler (projeyi geciktirmeden kayabilir)", renk=TEAL)
    kritik_degil = [r for r in ANA if r["Kritik"] != "Evet"]
    for i, r in enumerate(kritik_degil):
        y = UST + 24 + i * 26
        es, ef, lf = sayi(r["Erken Başlama"]), sayi(r["Erken Bitiş"]), sayi(r["Geç Bitiş"])
        sekil(sl, MSO_SHAPE.RECTANGLE, X0 + es * gx, y, (ef - es) * gx, 17, dolgu=TEAL_ORTA)
        hat(sl, X0 + ef * gx, y + 8.5, X0 + lf * gx, y + 8.5, renk=GRI, kesik=True)
        hat(sl, X0 + lf * gx, y + 2, X0 + lf * gx, y + 15, renk=GRI)
        yazi(sl, X0 + es * gx + 4, y + 1, (ef - es) * gx - 4, 16, [[(BOLLUK_AD.get(r["Kod"], kisa(r["Kod"])), {"b": True, "renk": BEYAZ})]],
             boyut=12)
        k = kart(sl, X0 + lf * gx + 8, y - 2, 104, 21, dolgu=TEAL_ACIK, kenar=None, yuvarlak=0.4)
        kutu_yazi(k, [[(f"{ondalik(sayi(r['Toplam Bolluk']), 0)} gün bolluk", {"b": True, "renk": TEAL})]],
                  boyut=12, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=1)
    ly = UST + 196
    etiket(sl, L + pw + 24, ly - 78, 300, "Kritik zincir", renk=KIREMIT)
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
            yazi(sl, mx - 40, ty, 80, 36, kisa(r["Kod"]), boyut=12, hiza=PP_ALIGN.CENTER,
                 dikey=MSO_ANCHOR.BOTTOM if off < 0 else MSO_ANCHOR.TOP)
    ay = ly + 92
    hat(sl, X0, ay, X1, ay, renk=GRI)
    for g in range(0, GUN_SAYISI + 1):
        hat(sl, X0 + g * gx, ay - 3, X0 + g * gx, ay + 3, renk=GRI)
        yazi(sl, X0 + g * gx - 12, ay + 4, 24, 16, str(g), boyut=12, renk=GRI, hiza=PP_ALIGN.CENTER)
    yazi(sl, X0 - 44, ay - 8, 36, 16, "gün", boyut=12, renk=GRI, hiza=PP_ALIGN.RIGHT)
    cy = ay + 30
    cw = (R - (L + pw + 16) - 12) / 2
    for i, (bas, renk, metin) in enumerate([
        ("Kritik Yol", KIREMIT, ["Projenin süresini belirleyen, gecikmeye payı olmayan iş zinciri: " + kritik_zincir_metni()]),
        ("Bolluk ve Tampon", TEAL, [f"{cumle_basi(adlar([r['Kod'] for r in kritik_degil]))} projeyi geciktirmeden "
                                    "ertelenebilir; bu esneklik iş yükünü dengelemede kullanıldı. Tampon sonda tek blok."])]):
        x = L + pw + 16 + i * (cw + 12)
        kart(sl, x, cy, cw, ALT - cy, dolgu=BEYAZ)
        sekil(sl, MSO_SHAPE.RECTANGLE, x, cy + 12, 4, ALT - cy - 24, dolgu=renk)
        kart_baslik(sl, x + 16, cy + 8, cw - 28, bas, renk, 14)
        yazi(sl, x + 16, cy + 30, cw - 28, ALT - cy - 34, [[(m, {})] for m in metin], boyut=12, aralik=2)
    notlar(sl, SAIT, f"Kritik yol yöntemiyle (CPM) her işin en erken ve en geç başlama zamanını hesapladık. Kritik yol tampon hariç {OZET['kritik_yol_suresi_is_gunu']} iş günü: "
           f"başlatma, çekirdek asistan, profil modülü, ekranlar, test ve ardından paralel olarak sunum ile rapor. "
           f"Proje yönetimi dokümanlarının 5, esnaf görüşmeleri ile test setinin 2'şer gün bolluğu var. "
           f"Sona {OZET['tampon_is_gunu']} günlük tek bir tampon koyduk; toplam süre {GUN_SAYISI} iş günü.")


def hafta_numaralari():
    import datetime as dt
    tar = [dt.datetime.strptime(t, "%d.%m.%Y") for t in TARIHLER]
    return tar, [((d - tar[0]).days + tar[0].weekday()) // 7 + 1 for d in tar]


def s10_gantt(prs, sl):
    baslik(sl, "Proje Görsel Tasarımı: Gantt Şeması ile Proje Takvimine Genel Bakış")
    LX, X0, X1 = L, L + 236, R
    gx = (X1 - X0) / GUN_SAYISI
    hy = UST
    tar, hafta_no = hafta_numaralari()
    for h in sorted(set(hafta_no)):
        idx = [i for i, n in enumerate(hafta_no) if n == h]
        x, w = X0 + idx[0] * gx, len(idx) * gx
        b = sekil(sl, MSO_SHAPE.RECTANGLE, x + 1, hy, w - 2, 20, dolgu=TEAL)
        kutu_yazi(b, [[(f"{h}. Hafta", {"b": True})]], boyut=12 if w > 50 else 9, renk=BEYAZ,
                  hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=0)
    for i, t in enumerate(TARIHLER):
        yazi(sl, X0 + i * gx, hy + 24, gx, 16, t[:5], boyut=12, hiza=PP_ALIGN.CENTER, renk=GRI)
    ry, rh = hy + 46, 24
    n = len(ANA)
    for i, r in enumerate(ANA):
        y = ry + i * rh
        if i % 2 == 0:
            sekil(sl, MSO_SHAPE.RECTANGLE, LX, y, X1 - LX, rh, dolgu=KUM)
    for i in range(GUN_SAYISI + 1):
        hat(sl, X0 + i * gx, ry, X0 + i * gx, ry + n * rh, renk=KUM_KENAR, kalinlik=0.5)
    for i, r in enumerate(ANA):
        y = ry + i * rh
        kr = kritik_mi(r["Kod"])
        yazi(sl, LX + 8, y + 4, 226, 18, [[(kisa(r["Kod"]), {"b": kr, "renk": KIREMIT if kr else METIN})]], boyut=12)
        es, ef, lf = sayi(r["Erken Başlama"]), sayi(r["Erken Bitiş"]), sayi(r["Geç Bitiş"])
        tamp = r["Kod"] == "T"
        b = sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, X0 + es * gx + 1, y + 4, (ef - es) * gx - 2, rh - 8,
                  dolgu=KUM_KOYU if tamp else (KIREMIT if kr else TEAL_ORTA), yuvarlak=0.3)
        if not tamp and lf > ef:
            hat(sl, X0 + ef * gx, y + rh / 2, X0 + lf * gx, y + rh / 2, renk=GRI, kalinlik=1.25, kesik=True)
            hat(sl, X0 + lf * gx, y + 7, X0 + lf * gx, y + rh - 7, renk=GRI, kalinlik=1.25)
        kutu_yazi(b, [[(f"{r['Süre']} g", {"b": True})]], boyut=12, renk=BEYAZ, dikey=MSO_ANCHOR.MIDDLE, ic=4)
    ly = ry + n * rh + 8
    for i, (c, t) in enumerate([(KIREMIT, "Kritik faaliyet"), (TEAL_ORTA, "Kritik olmayan"), (KUM_KOYU, "Proje tamponu")]):
        sekil(sl, MSO_SHAPE.ROUNDED_RECTANGLE, X0 + i * 140, ly + 3, 16, 12, dolgu=c, yuvarlak=0.3)
        yazi(sl, X0 + i * 140 + 22, ly, 116, 18, t, boyut=12)
    hat(sl, X0 + 420, ly + 9, X0 + 446, ly + 9, renk=GRI, kalinlik=1.25, kesik=True)
    yazi(sl, X0 + 452, ly, 120, 18, "Toplam bolluk", boyut=12)
    cy = ly + 28
    paralel = [r["Kod"] for r in ANA if r["Erken Başlama"] == ANA_K["C"]["Erken Başlama"]]
    kartlar = [("Paralel Başlangıç", f"{cumle_basi(adlar(paralel))} {ANA_K['C']['Başlangıç Tarihi']} tarihinde birlikte başlıyor."),
               ("Kesintisiz Kritik Zincir", "Yazılım işleri başlatmadan teste kadar kesintisiz; ardından sunum ve rapor paralel. "
                                            "En yoğun dönem 2. hafta."),
               ("Tampon", f"{ANA_K['T']['Başlangıç Tarihi']}-{ANA_K['T']['Bitiş Tarihi']} arası; planlanmış iş yok.")]
    cw = (W - 24) / 3
    for i, (b, t) in enumerate(kartlar):
        x = L + i * (cw + 12)
        kart(sl, x, cy, cw, ALT - cy, dolgu=BEYAZ)
        yazi(sl, x + 14, cy + 8, cw - 28, ALT - cy - 12, [[(b, {"b": True, "renk": TEAL})], [(t, {})]], boyut=12, aralik=2)
    notlar(sl, SAIT, "Gantt şeması aynı planı takvim üzerinde gösteriyor. Kiremit renkli çubuklar kritik yol, teal çubukların "
           "sağındaki kesikli çizgiler bolluk. Kodlama işleri kesintisiz bir zincir oluşturuyor; bu yüzden en yoğun dönem "
           "ikinci hafta. Sondaki kum renkli blok proje tamponu.")


def is_dagilimi():
    """RACI'den kişi başına R (yapan) olduğu ana faaliyetler."""
    kisiler = [k for k in RACI[0].keys() if k not in ("Kod", "Faaliyet")]
    return {kisi_adi(k): {"sutun": k, "R": [r["Kod"] for r in RACI if "R" in r[k]]} for k in kisiler}


def s11_isgucu(prs, sl):
    baslik(sl, "Proje İş Gücü Planlaması: Ekibin Görev ve Sorumlulukları")
    dag = is_dagilimi()
    ilk = list(EKIP_SAAT[0].keys())[0]
    saat = {kisi_adi(r[ilk]): r for r in EKIP_SAAT if kisi_adi(r[ilk]) in EKIP}
    toplam_saat = sum(sayi(sutun(r, "adam-saat")) or 0 for r in saat.values())
    cw = 386
    renkler = [TEAL, KIREMIT, YESIL]
    ch = (ALT - UST - 2 * 12) / 3
    for i, ad in enumerate(EKIP):
        y = UST + i * (ch + 12)
        r = saat.get(ad, {})
        hs = sayi(sutun(r, "adam-saat")) if r else None
        kart(sl, L, y, cw, ch, dolgu=BEYAZ)
        bas = "".join(p[0] for p in [ad.split()[0], ad.split()[-1]])
        ikon(sl, L + 14, y + 14, bas, renkler[i], d=40, boyut=14, font=FONT, kalin=True)
        yazi(sl, L + 64, y + 12, cw - 80, 22, [[(ad, {"b": True, "boyut": 16})]])
        if hs is not None:
            yazi(sl, L + 64, y + 34, cw - 80, 18, [[(f"{ondalik(hs, 0)} adam-saat", {"b": True, "renk": renkler[i]}),
                                                    (f"  ·  toplamın %{round(100 * hs / toplam_saat)}'i" if toplam_saat else "",
                                                     {"renk": GRI})]], boyut=12)
        kodlar = [k for k in dag.get(ad, {"R": []})["R"] if k != "T"]
        etiket(sl, L + 14, y + 58, cw - 28, f"Yürüttüğü {len(kodlar)} faaliyet", renk=GRI)
        runs = []
        for j, k in enumerate(kodlar):
            runs.append((kisa(k).replace(" ", "\u00a0"), {"b": kritik_mi(k), "renk": KIREMIT if kritik_mi(k) else METIN}))
            if j < len(kodlar) - 1:
                runs.append(("  ·  ", {"renk": KUM_KOYU}))
        yazi(sl, L + 14, y + 76, cw - 28, ch - 80, [runs], boyut=12)
    X = L + cw + 20
    TW = R - X
    cw0 = 214
    pc = (TW - cw0) / 3
    y0 = UST
    hdr = sekil(sl, MSO_SHAPE.RECTANGLE, X, y0, cw0, 40, dolgu=TEAL)
    kutu_yazi(hdr, [[(baslik_duzeni("Faaliyet (RACI)"), {"b": True})]], boyut=12, renk=BEYAZ, dikey=MSO_ANCHOR.MIDDLE, ic=8)
    kisiler = list(dag.keys())
    for j, ad in enumerate(kisiler):
        h = sekil(sl, MSO_SHAPE.RECTANGLE, X + cw0 + j * pc, y0, pc, 40, dolgu=TEAL, kenar=ZEMIN, kalinlik=0.75)
        parca = ad.split()
        kutu_yazi(h, [[(" ".join(parca[:-1]), {"b": True})], [(parca[-1], {"b": True})]], boyut=12, renk=BEYAZ,
                  hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=1)
    renk_harf = {"R": TEAL_ACIK, "A": KIREMIT_ACIK, "C": KUM, "I": BEYAZ}
    rh = 27
    for i, r in enumerate(RACI):
        y = y0 + 40 + i * rh
        c = sekil(sl, MSO_SHAPE.RECTANGLE, X, y, cw0, rh, dolgu=BEYAZ, kenar=KUM_KENAR, kalinlik=0.5)
        kutu_yazi(c, [[(kisa(r["Kod"]), {"b": kritik_mi(r["Kod"]), "renk": KIREMIT if kritik_mi(r["Kod"]) else METIN})]], boyut=12,
                  dikey=MSO_ANCHOR.MIDDLE, ic=8)
        for j, ad in enumerate(kisiler):
            v = r[dag[ad]["sutun"]].strip()
            dol = renk_harf.get("A" if "A" in v else v[:1], BEYAZ)
            c = sekil(sl, MSO_SHAPE.RECTANGLE, X + cw0 + j * pc, y, pc, rh, dolgu=dol, kenar=KUM_KENAR, kalinlik=0.5)
            kutu_yazi(c, [[(v, {"b": True})]], boyut=12, hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=1)
    ly = y0 + 40 + len(RACI) * rh + 8
    yazi(sl, X, ly, TW, ALT - ly, [[("R: işi yapan · A: onaylayan (hesap veren) · C: danışılan · I: bilgilendirilen. ", {"renk": GRI}),
                                    (f"Toplam {ondalik(toplam_saat, 0)} adam-saat. Kiremit: kritik yoldaki faaliyet.",
                                     {"renk": GRI})]],
         boyut=12)
    notlar(sl, ESRA, "Ekipte unvan ayrımı yok; üç kişi eşit proje ekibi üyesi olarak çalıştı. Soldaki kartlarda "
           "her birimizin planlanan adam-saatini ve yapan olarak üstlendiği işleri görüyorsunuz. Sağdaki RACI matrisi "
           "her faaliyette kimin yaptığını, kimin onayladığını, kime danışıldığını ve kimin bilgilendirildiğini gösteriyor. "
           "Her faaliyette tek bir onaylayan olması sorumluluk karmaşasını önlüyor.")


def s12_kaynak(prs, sl):
    baslik(sl, "Proje Kaynak Planlaması: Gerekli Yazılım, Hizmet ve Veri Kaynakları")
    K = {r["Kod"]: r for r in KAYNAK}
    sifir = [r for r in KAYNAK if r["Maliyet"].startswith("0 TL")]
    abonelik = OZET["diger_tl"] - OZET["api_tl"]
    cagri = api_deger("Planlanan çağrı sayısı")
    etiket(sl, L, UST, 600, "Yapay zeka ve ücretli kaynaklar", renk=KIREMIT)
    # (kod, ad, sembol, ana değer, açıklama, kenar rengi)
    ucretli = [("K2", "Gemini API", "✦", tl(OZET["api_tl"]),
                f"Varsayılan, ücretsiz · {cagri} yapay zeka çağrısı", YESIL),
               ("K11", "Claude (Yedek)", "⇄", tl(0),
                f"Yalnız yedek; {tl(YEDEK_API_TL)}, bütçe dışı", TEAL),
               ("K8", "Kodlama Asistanı", "✎", tl(abonelik), f"1 ay · {K.get('K8', {}).get('Maliyet', '')}", KIREMIT)]
    ucretli = [u for u in ucretli if u[0] in K]
    tw = 196
    cw = (W - tw - 12 * len(ucretli)) / max(1, len(ucretli))
    chh = 150
    for i, (kod, ad, sem, deger, acik, renk) in enumerate(ucretli):
        r = K[kod]
        x = L + i * (cw + 12)
        kart(sl, x, UST + 20, cw, chh, dolgu=BEYAZ, kenar=renk, kalinlik=1.25)
        ikon(sl, x + 14, UST + 34, sem, renk, d=34, boyut=17)
        yazi(sl, x + 56, UST + 34, cw - 66, 40, [[(ad, {"b": True, "boyut": 15})], [(r["Tür"], {"renk": GRI})]], boyut=12)
        yazi(sl, x + 14, UST + 80, cw - 28, 34, [[(deger, {"b": True, "renk": renk, "boyut": 24}),
                                                  ("  planlanan" if kod != "K8" else "", {"renk": GRI, "boyut": 12})]])
        yazi(sl, x + 14, UST + 116, cw - 28, 52, [[(acik, {"renk": GRI})]], boyut=12)
    tx = L + len(ucretli) * (cw + 12)
    kart(sl, tx, UST + 20, R - tx, chh, dolgu=TEAL, kenar=None)
    yazi(sl, tx + 18, UST + 34, R - tx - 36, 50, [[(f"{len(sifir)} / {len(KAYNAK)}", {"b": True, "renk": BEYAZ, "boyut": 36})]])
    yazi(sl, tx + 18, UST + 86, R - tx - 36, 76, [[(f"{len(KAYNAK)} kaynaktan {len(sifir)}'i ek maliyetsiz; ekibin önceki iki "
                                                   "sistemi yeniden kullanıldı", {"renk": BEYAZ})]],
         boyut=13)
    y2 = UST + 186
    etiket(sl, L, y2, 500, "Ek maliyetsiz kaynaklar", renk=TEAL)
    ucretsiz = [("K1", "Bilgisayarlar", "▣", "3 dizüstü, ekibin kendi"),
                ("K3", "Yeniden Kullanılan Kod", "⇄", "Rapor Sistemi ve Kaynak Yönetimi V2.0.0"),
                ("K6", "Test Verisi", "☑", "Uydurma mesajlar, etiketli test seti"),
                ("K5", "Tarayıcı ve Araçlar", "◉", "Chrome/Edge, Office, Python")]
    cw2 = (W - 36) / 4
    for i, (kod, ad, s, ozel) in enumerate(ucretsiz):
        if kod not in K:
            continue
        r = K[kod]
        x = L + i * (cw2 + 12)
        kart(sl, x, y2 + 20, cw2, ALT - y2 - 20, dolgu=KUM, kenar=None)
        ikon(sl, x + 14, y2 + 34, s, TEAL, d=32, boyut=16)
        yazi(sl, x + 54, y2 + 36, cw2 - 64, 40, [[(ad, {"b": True, "boyut": 14})], [(r["Tür"], {"renk": GRI})]], boyut=12)
        n = len([a for a in r["Kullanıldığı faaliyetler"].split(",") if a.strip()])
        nokta_listesi(sl, x + 14, y2 + 84, cw2 - 28, ALT - y2 - 90, [
            ozel or r["Kaynak"], [("Maliyet: ", {"b": True}), (iki_nokta_sonrasi(r["Maliyet"]).split(" (")[0], {})],
            f"{n} alt faaliyette"],
            boyut=12, aralik=5, imge_renk=TEAL)
    notlar(sl, ESRA, "Bu projede makinelerin yerini yazılım ve veri alıyor; en önemli kaynak, ekibin daha önce geliştirdiği iki "
           "sistemin yeniden kullanımı: mimari Rapor Sistemi'nden, arayüz Kaynak Yönetimi Sistemi'nden geliyor. Yapay zeka "
           f"için varsayılan olarak Google Gemini'nin ücretsiz katmanını kullandığımızdan planlanan API maliyeti "
           f"{tl(OZET['api_tl'])}; Claude yalnız yedek ve onun için toplama dahil olmayan {tl(YEDEK_API_TL)} ayırdık. "
           "Para harcanan tek kalem kodlama asistanı aboneliği; test verisini ekip kendisi uydurma ve anonim olarak üretti.")


def s13_butce(prs, sl):
    toplam = OZET["toplam_butce_tl"]
    isc, dig = OZET["iscilik_tl"], OZET["diger_tl"]
    baslik(sl, "Proje Bütçe Planlaması: Bütçenin Kalemlere ve Haftalara Dağılımı")
    pw = 250
    kart(sl, L, UST, pw, ALT - UST, dolgu=TEAL, kenar=None, yuvarlak=0.04)
    ix, iw = L + 20, pw - 40
    yazi(sl, ix, UST + 18, iw, 18, [[("Toplam planlanan bütçe", {"renk": TEAL_SOLUK})]], boyut=13)
    yazi(sl, ix, UST + 38, iw, 44, [[(tl(toplam), {"b": True, "renk": BEYAZ, "boyut": 30})]])
    by = UST + 94
    sekil(sl, MSO_SHAPE.RECTANGLE, ix, by, iw * isc / toplam, 14, dolgu=KUM)
    sekil(sl, MSO_SHAPE.RECTANGLE, ix + iw * isc / toplam, by, max(3, iw * dig / toplam), 14, dolgu=KIREMIT)
    yazi(sl, ix, by + 24, iw, 80, [[("■ ", {"renk": KUM, "font": IKON_FONT}), ("İşçilik ", {"b": True, "renk": BEYAZ}),
                                    (f"{tl(isc)} (%{round(100 * isc / toplam)})", {"renk": BEYAZ})],
                                   [("■ ", {"renk": KIREMIT, "font": IKON_FONT}), ("Diğer ", {"b": True, "renk": BEYAZ}),
                                    (f"{tl(dig)} (%{round(100 * dig / toplam)})", {"renk": BEYAZ})],
                                   [(f"Yapay zeka {tl(OZET['api_tl'])} · kodlama aboneliği {tl(dig - OZET['api_tl']).replace(' ', chr(160))}", {"renk": TEAL_SOLUK})]],
         boyut=12, aralik=4)
    ucret_k = [k for k in EKIP_SAAT[0] if "ücret" in k.lower()]
    ucret = sorted({r[ucret_k[0]] for r in EKIP_SAAT if ucret_k and r[ucret_k[0]].strip()})
    etiket(sl, ix, UST + 222, iw, "Varsayımlar", renk=KUM)
    yazi(sl, ix, UST + 242, iw, ALT - UST - 250,
         [[(f"Saatlik ücret {', '.join(ucret)} TL (herkes için aynı, ödeme yapılmaz)" if ucret else "Saatlik ücret varsayımsal", {})],
          [(f"1 USD = {ondalik(OZET['usd_tl_varsayim'], 0)} TL", {})],
          [(f"Claude yedeği {tl(YEDEK_API_TL)}: toplama dahil değil", {})],
          [("Yapay zeka kullanım miktarı varsayımdır; abonelik aylık 20 USD.", {})]], boyut=12, renk=BEYAZ, aralik=4)
    # grafik
    GX = L + pw + 20
    GW = R - GX
    etiket(sl, GX, UST, GW, "Haftalık nakit akışı planı", renk=TEAL)
    haftalar = [r for r in BUTCE_H if r["Hafta"].strip() and "Toplam" not in r["Hafta"]]
    cd = CategoryChartData()
    cd.categories = [r["Hafta"] + "\n" + duz(r["Tarih aralığı"]).split("-")[0][:5] for r in haftalar]
    vals = [sayi(sutun(r, "haftalık toplam")) for r in haftalar]
    cd.add_series("Haftalık toplam, TL", vals)
    gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Pt(GX), Pt(UST + 20), Pt(GW), Pt(262), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.size = Pt(12)
    ch.font.name = FONT
    ch.font.color.rgb = METIN
    plot = ch.plots[0]
    plot.gap_width = 70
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
    va.tick_labels.font.size = Pt(12)
    va.tick_labels.number_format = '#,##0'
    va.tick_labels.number_format_is_linked = False
    va.maximum_scale = max(vals) * 1.2
    va.minimum_scale = 0
    va.major_unit = 20000
    va.format.line.fill.background()
    ch.category_axis.tick_labels.font.size = Pt(12)
    ch.category_axis.format.line.color.rgb = KUM_KOYU
    kum = [sayi(sutun(r, "kümülatif")) for r in haftalar]
    cy = UST + 296
    cw = (GW - 24) / 3
    kartlar = [("En Yüksek Harcama", f"{haftalar[imax]['Hafta']}: {tl(vals[imax])}; kodlama bu haftada.", KIREMIT),
               ("Kümülatif", " → ".join(dict.fromkeys(f"{round(k / 1000)}" for k in kum)) + " bin TL"
                + ("; son hafta harcama yok." if vals[-1] == 0 else "."), TEAL),
               ("Yapay Zeka Maliyeti", f"Gemini ücretsiz: {tl(OZET['api_tl'])}. Claude yedeği {tl(YEDEK_API_TL)}, bütçe dışı.", TEAL)]
    for i, (b, t, c) in enumerate(kartlar):
        x = GX + i * (cw + 12)
        kart(sl, x, cy, cw, ALT - cy, dolgu=KUM, kenar=None)
        yazi(sl, x + 14, cy + 12, cw - 28, ALT - cy - 16, [[(b, {"b": True, "renk": c, "boyut": 14})], [(t, {})]], boyut=12, aralik=4)
    d2 = OZET.get("degisiklik_kaydi", {}).get("degisiklikler", {}).get("2", {})
    notlar(sl, ESRA, f"Planlanan toplam bütçe {tl(toplam)}; 3 Aralık'taki görev takibi eklemesi bütçeyi "
           f"{tl(abs(d2.get('fark_tl', 0)))} artırdı. Bütçenin büyük kısmı adam-saatin varsayımsal ücretle çarpılmasından "
           f"gelen işçilik maliyeti; gerçek para harcaması yalnız kodlama asistanı aboneliği, çünkü yapay zeka için "
           f"Gemini'nin ücretsiz katmanını kullandığımızdan API maliyeti {tl(OZET['api_tl'])}. Claude'a geçmek gerekirse "
           f"{tl(YEDEK_API_TL)} yedek bütçe var ama toplama dahil değil. En yüksek harcama, kodlama işlerinin "
           f"yoğunlaştığı {haftalar[imax]['Hafta']}.")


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
    tek_kisi = sum(1 for v in asim.values() if v) <= 1
    birim = "gün" if tek_kisi else "kişi-gün"
    baslik(sl, "Proje Optimizasyonu: Kaynak Yığılmasını Önlemek İçin Dengeleme")
    gunler = asim.get(hedef, [])
    cw = (W - 24) / 3
    ch = 118
    kartlar = [
        ("!", KIREMIT, "Planlama zorluğu", [[(f"Erken başlama programında {hedef} ", {}),
                                             (f"{len(gunler)} günde ({gun_araligi(gunler)}) {ondalik(maxh, 0)} saate kadar"
                                              if gunler else "", {"b": True, "renk": KIREMIT}),
                                             (" yükleniyor; kapasite günde 8 saat.", {})]]),
        ("⇄", TEAL, "Uygulanan strateji", [[("Kaydırma: ", {"b": True}), (f"bolluklu işler en çok {ondalik(kayd_gun, 0)} gün ileri alındı.", {})],
                                          [("Devretme: ", {"b": True}), (f"kritik olmayan {len(devredilen)} işteki pay diğer iki üyeye verildi.", {})]]),
        ("✓", YESIL, "Sonuç", [[(f"Günde 8 saati aşan {birim}: ", {}), (str(once_say), {"b": True, "renk": KIREMIT}), (" → ", {}),
                                (str(son_say), {"b": True, "renk": YESIL}), (". Toplam adam-saat, tampon ve kritik yol aynı.", {})]]),
    ]
    for i, (s, c, b, pars) in enumerate(kartlar):
        x = L + i * (cw + 12)
        kart(sl, x, UST, cw, ch, dolgu=BEYAZ)
        ikon(sl, x + 14, UST + 14, s, c, d=30, boyut=15, kalin=True)
        kart_baslik(sl, x + 52, UST + 18, cw - 64, b, METIN, 15)
        yazi(sl, x + 14, UST + 54, cw - 28, ch - 58, pars, boyut=12, aralik=4)
    # alt: önce/sonra birleşik grafik
    py = UST + ch + 14
    kart(sl, L, py, W, ALT - py, dolgu=KUM, kenar=None)
    yazi(sl, L + 18, py + 10, 600, 20, [[(baslik_duzeni(f"{hedef}: günlük iş yükü (saat)"), {"b": True, "renk": TEAL, "boyut": 14})]])
    lx = L + 520
    for i, (c, t) in enumerate([(KUM_KOYU, "Dengeleme öncesi"), (TEAL, "Dengeleme sonrası"), (KIREMIT, "8 saati aşan")]):
        sekil(sl, MSO_SHAPE.RECTANGLE, lx + i * 125, py + 14, 12, 12, dolgu=c)
        yazi(sl, lx + i * 125 + 17, py + 11, 108, 18, t, boyut=12)
    gx0, gx1 = L + 56, R - 20
    taban, ust = ALT - 34, py + 44
    olcek = (taban - ust) / 12
    for v in (0, 4, 8, 12):
        yazi(sl, gx0 - 34, taban - v * olcek - 8, 26, 16, str(v), boyut=12, renk=GRI, hiza=PP_ALIGN.RIGHT)
        if v:
            hat(sl, gx0, taban - v * olcek, gx1, taban - v * olcek, renk=KUM_KENAR, kalinlik=0.5)
    hat(sl, gx0, taban, gx1, taban, renk=GRI)
    hat(sl, gx0, taban - 8 * olcek, gx1, taban - 8 * olcek, renk=KIREMIT, kesik=True, kalinlik=1.5)
    yazi(sl, gx1 - 110, taban - 8 * olcek - 18, 110, 16, [[("kapasite 8 saat", {"renk": KIREMIT, "b": True})]], boyut=12,
         hiza=PP_ALIGN.RIGHT)
    gw = (gx1 - gx0) / len(YUK)
    bw = (gw - 8) / 2
    k0, k1 = kisi_kolon[hedef]
    for i, r in enumerate(YUK):
        x = gx0 + i * gw + 4
        v0 = sayi(r[k0]) or 0
        v1 = (sayi(r[k1]) or 0) if k1 else 0
        if v0:
            sekil(sl, MSO_SHAPE.RECTANGLE, x, taban - v0 * olcek, bw, v0 * olcek, dolgu=KIREMIT if v0 > 8 else KUM_KOYU)
        if v1:
            sekil(sl, MSO_SHAPE.RECTANGLE, x + bw, taban - v1 * olcek, bw, v1 * olcek, dolgu=KIREMIT if v1 > 8 else TEAL)
        yazi(sl, gx0 + i * gw, taban + 4, gw, 16, str(r["Gün"]), boyut=12, renk=GRI, hiza=PP_ALIGN.CENTER)
    ben = hedef == ZAFER  # bu slaytı yükü aşan kişi anlatıyorsa birinci tekil şahıs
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


def s15_kpi(prs, sl):
    baslik(sl, "Başarı Kriterleri: Proje Performansını Tanımlayan Göstergeler")
    gruplar = []
    for r in BASARI:
        if r["Başlık"].strip():
            gruplar.append((r["Başlık"], []))
        # slaytta kısa: uzun parantez içi açıklamalar atılır (tam metin tablo10b'de)
        gruplar[-1][1].append(kriter_kisa(r["Kriter"]))
    pw = 340
    kart(sl, L, UST, pw, ALT - UST, dolgu=KUM, kenar=None, yuvarlak=0.04)
    simge = ["★", "✓", "↑"]
    # tek metin kutusu: başlık ve maddeler PowerPoint'te doğal akar (satır tahmini gerekmez)
    pars, baslik_idx = [], []
    for i, (b, ks) in enumerate(gruplar):
        baslik_idx.append(len(pars))
        pars.append([(simge[i % 3] + "  ", {"font": IKON_FONT, "renk": KIREMIT, "b": True}),
                     (baslik_duzeni(b), {"b": True, "renk": TEAL, "boyut": 14})])
        pars += [[("•  ", {"renk": TEAL, "b": True}), (rol_temizle(k), {})] for k in ks]
    tb = yazi(sl, L + 16, UST + 18, pw - 32, ALT - UST - 28, pars, boyut=13, aralik=5)
    for j in baslik_idx[1:]:
        tb.text_frame.paragraphs[j].space_before = Pt(22)
    X = L + pw + 16
    GW = R - X
    gap = 10
    kw = (GW - 3 * gap) / 4
    kh = (ALT - UST - gap) / 2
    for i, r in enumerate(KPI):
        x = X + (i % 4) * (kw + gap)
        yy = UST + (i // 4) * (kh + gap)
        kart(sl, x, yy, kw, kh, dolgu=BEYAZ)
        yazi(sl, x + 12, yy + 10, kw - 24, 16, [[(KPI_GRUP.get(r["Kod"], "Ürün hedefi"), {"b": True, "renk": KIREMIT})]], boyut=12)
        yazi(sl, x + 12, yy + 28, kw - 24, 44, [[(baslik_duzeni(kpi_ad(r)), {"b": True})]], boyut=13)
        hb = 22 if len(r["Hedef"]) <= 7 else 14
        yazi(sl, x + 8, yy + 84, kw - 16, 40, [[(r["Hedef"], {"b": True, "renk": TEAL, "boyut": hb})]], hiza=PP_ALIGN.CENTER,
             dikey=MSO_ANCHOR.MIDDLE)
        olcum = KPI_KISA_OLCUM.get(r["Kod"], kod_cevir(rol_temizle(r["Nasıl ölçülür"])))
        yazi(sl, x + 12, yy + 130, kw - 24, kh - 134, olcum, boyut=12, renk=GRI)
    if len(KPI) < 8:
        i = len(KPI)
        x = X + (i % 4) * (kw + gap)
        yy = UST + (i // 4) * (kh + gap)
        kart(sl, x, yy, kw, kh, dolgu=TEAL, kenar=None)
        yazi(sl, x + 14, yy + 16, kw - 28, kh - 30, [[("Ölçüm", {"b": True, "renk": KUM, "boyut": 15})],
                                                    [("Doğruluk: etiketli test seti. Kurulum: kronometre. Süre ve bütçe: "
                                                      "zaman kaydı.", {"renk": BEYAZ})]], boyut=12, aralik=6)
    notlar(sl, ZAFER, "Başarıyı üç başlıkta tanımladık: projenin zamanında ve bütçesinde bitmesi, ürünün etkinliği ve "
           "verimlilik. Sağda sekiz ölçülebilir hedef var: ürünle ilgili beş gösterge, dersteki örnekteki süre ve bütçe "
           "kullanım göstergeleri ve kapsam eklemesiyle gelen 'gözden kaçan iş sayısı', hedefi sıfır. Doğruluk hedeflerini "
           "etiketli test setiyle, kurulum süresini kronometreyle, gözden kaçan işi test betikleri ve demo provasıyla ölçüyoruz.")


def s16_demo(prs, sl):
    baslik(sl, "Canlı Demo: Esnaf Asistanının Uygulamada Gösterimi")
    rozet = kart(sl, R - 150, 26, 150, 30, dolgu=KIREMIT, kenar=None, yuvarlak=0.5)
    kutu_yazi(rozet, [[("● ", {"font": IKON_FONT}), (baslik_duzeni("Canlı demo"), {"b": True, "spc": 20})]], boyut=13, renk=BEYAZ,
              hiza=PP_ALIGN.CENTER, dikey=MSO_ANCHOR.MIDDLE, ic=2)
    # veri/demo-senaryosu.md sürüm 3 (10.12.2026). Süre iddiası yazılmaz: toplam süre ve kısaltma ekip kararı bekliyor.
    adimlar = [
        ("demo1", "1", "Pastane · Sipariş",
         "“Cumartesi 15 kişilik çikolatalı pasta istiyorum, üstüne 'İyi ki doğdun Ece' yazılsın.”",
         ["Tür: Sipariş; eksik: saat", "Onaysız mesaj gitmez"]),
        ("demo2", "2", "Pastane · Aktarım ve takip",
         "“Saat 14:00'te gelip alırım.”",
         ["Saat gelmeden aktarım yok", "Bildirimler esnaf onayıyla"]),
        ("demo3", "3", "Butik · İade",
         "“...keten gömlek elbiseyi iade etmek istiyorum... Sipariş numaram KB-10415.”",
         ["Tür: İade; sipariş no", "Kurumsal ton, 14 gün kuralı"]),
        ("demo4", "4", "Kuaför · Canlı kurulum",
         "“Yarın akşamüstü fön için yeriniz var mı? 6 gibi gelebilirim”",
         ["Profil sıfırdan, birimleriyle", "Tür: Randevu; kod değişmez"]),
    ]
    gap = 10
    cw = (W - 3 * gap) / 4
    kh = 276
    iw, ih = cw - 16, 112
    for i, (slot, n, ad, mesaj, beklenen) in enumerate(adimlar):
        x = L + i * (cw + gap)
        kart(sl, x, UST, cw, kh, dolgu=BEYAZ, kenar=KIREMIT if n == "2" else KUM_KENAR, kalinlik=1.25 if n == "2" else 1)
        ikon(sl, x + 10, UST + 10, n, KIREMIT if n == "2" else TEAL, d=24, boyut=13, font=FONT, kalin=True)
        yazi(sl, x + 40, UST + 10, cw - 46, 24, [[(baslik_duzeni(ad), {"b": True, "boyut": 13})]], dikey=MSO_ANCHOR.MIDDLE)
        ekran_kutusu(sl, x + 8, UST + 42, iw, ih, ekran(slot), f"Demo adım {n}")
        yazi(sl, x + 10, UST + 42 + ih + 3, cw - 20, 16, [[(ekran_aciklamasi(slot), {"i": True, "renk": GRI})]], boyut=12)
        my = UST + 42 + ih + 24
        m = kart(sl, x + 8, my, cw - 16, 58, dolgu=KUM, kenar=None, yuvarlak=0.12)
        kutu_yazi(m, [[(mesaj, {"i": True})]], boyut=12, dikey=MSO_ANCHOR.MIDDLE, ic=7)
        nokta_listesi(sl, x + 10, my + 64, cw - 20, UST + kh - my - 66, beklenen, boyut=12, aralik=1, imge="✓",
                      imge_renk=YESIL)
    # Adım 2 ayrıntısı: zincir
    zy = UST + kh + 12
    etiket(sl, L, zy, 520, "Adım 2 ayrıntısı: saat gelmeden iş birime gitmez", renk=KIREMIT)
    yazi(sl, R - 330, zy, 330, 16, [[("✉ ", {"font": IKON_FONT, "renk": KIREMIT, "b": True}),
                                     ("müşteriye giden mesaj; her biri esnaf onayıyla", {"renk": GRI})]],
         boyut=12, hiza=PP_ALIGN.RIGHT)
    zincir = [("Bilgi bekleniyor: Saat", "uyari"), ("Müşteri saati yazar", "gelen"),
              ("Teyit cevabı onaylanır", "giden"), ("Birime aktarım: Üretim Mutfağı", "ic"),
              ("Yapılıyor · “başladı” bildirimi", "giden"), ("Paketleme ve Teslimat", "ic"),
              ("Tamamlandı · “hazır” bildirimi", "giden")]
    zg = 14
    zw = (W - zg * (len(zincir) - 1)) / len(zincir)
    zh = 48
    cy = zy + 22
    stil = {"uyari": (KUM, KIREMIT, METIN), "gelen": (KUM, None, METIN), "giden": (KIREMIT_ACIK, None, METIN),
            "ic": (TEAL_ACIK, None, METIN)}
    for j, (metin, tur) in enumerate(zincir):
        x = L + j * (zw + zg)
        dol, ken, rk = stil[tur]
        c = kart(sl, x, cy, zw, zh, dolgu=dol, kenar=ken, kalinlik=1.25, yuvarlak=0.18)
        parca = ([("✉ ", {"font": IKON_FONT, "renk": KIREMIT, "b": True})] if tur == "giden" else
                 [("! ", {"renk": KIREMIT, "b": True})] if tur == "uyari" else [])
        kutu_yazi(c, [parca + [(metin, {"b": tur in ("uyari", "ic")})]], boyut=12, renk=rk, hiza=PP_ALIGN.CENTER,
                  dikey=MSO_ANCHOR.MIDDLE, ic=5)
        if j < len(zincir) - 1:
            hat(sl, x + zw + 2, cy + zh / 2, x + zw + zg - 2, cy + zh / 2, renk=TEAL, kalinlik=1.75, ok=True)
    # alt bant: bölünmüş ekran ve yedek video
    vy = cy + zh + 12
    vh = ALT - vy
    if os.path.exists(VIDEO):
        yazi(sl, L, vy + 8, 420, 30, [[("Yedek demo videosu ", {"b": True, "renk": TEAL}), (VIDEO_ADI, {"renk": GRI})]], boyut=12)
        sl.shapes.add_movie(VIDEO, Pt(L + 430), Pt(vy), Pt(70), Pt(vh), mime_type="video/mp4")
    else:
        v = kart(sl, L, vy, W, vh, dolgu=ZEMIN, kenar=GRI, yuvarlak=0.3)
        v.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        kutu_yazi(v, [[("Ekran ikiye bölünür: ", {"b": True, "renk": TEAL}),
                       ("solda müşteri telefonu, sağda esnaf paneli", {}),
                       ("      ▶  ", {"font": IKON_FONT, "renk": KIREMIT}),
                       ("Yedek video: ", {"b": True, "renk": TEAL}), (VIDEO_ADI + " ", {"renk": GRI}), yt()]],
                  boyut=12, dikey=MSO_ANCHOR.MIDDLE, ic=12)
    notlar(sl, ZAFER, "Bu bölümde canlı demo yapılacak; ekran ikiye bölünmüş durumda, solda müşteri telefonu, sağda esnaf paneli. "
           "Pastaneye gelen siparişte asistan teslim saatinin eksik olduğunu yakalar; saat gelmeden iş mutfağa aktarılmaz, "
           "müşteri saati yazınca teyit gider, iş Üretim Mutfağı'ndan Paketleme ve Teslimat'a ilerler ve 'başladı' ile "
           "'hazır' mesajları yine esnaf onayıyla müşteriye iletilir. Ardından butikte aynı asistanın iade kuralını ve kurumsal "
           "tonunu kullandığını gösterip sıfırdan, birimleriyle bir kuaför profili kuracağız. İnternet, API ya da Gemini "
           f"kotası sorun çıkarırsa yedek video {VIDEO_ADI} oynatılır; senaryonun 3. sürümü yaklaşık 3 dakika 15 saniye "
           "sürdüğü için kısaltılacak adımı ekip olarak sunumdan önce belirleyeceğiz.")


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
    gh = 250
    kart(sl, L, UST, W, gh, dolgu=BEYAZ)
    cd = CategoryChartData()
    cd.categories = [r["Tarih"][:5] for r in KD]
    cd.add_series("Planlanan ilerleme", pv)
    if ev_var:
        cd.add_series("Gerçekleşen ilerleme", [round(100 * v / bac, 1) if v is not None else None for v in ev])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Pt(L + 10), Pt(UST + 8), Pt(W - 230), Pt(gh - 14), cd)
    ch = gf.chart
    ch.has_title = False
    ch.font.size = Pt(12)
    ch.font.name = FONT
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.TOP
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(12)
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale, va.major_unit = 100, 0, 25
    va.tick_labels.number_format = '0"%"'
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(12)
    va.major_gridlines.format.line.color.rgb = KUM_KENAR
    va.format.line.fill.background()
    ch.category_axis.tick_labels.font.size = Pt(12)
    ch.category_axis.format.line.color.rgb = KUM_KOYU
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
    # sağ: göstergeler sütunu
    sx = R - 206
    kart(sl, sx, UST + 12, 194, gh - 24, dolgu=TEAL, kenar=None)
    son = KD[-1]
    yazi(sl, sx + 14, UST + 24, 166, gh - 46,
         [[("Planlanan bütçe", {"renk": TEAL_SOLUK})], [(tl(bac), {"b": True, "renk": BEYAZ, "boyut": 18})],
          [("Zaman performansı (SPI)", {"renk": TEAL_SOLUK})],
          [(son["SPI"], {"b": True, "renk": BEYAZ, "boyut": 15}) if son["SPI"] else yt(True, boyut=13)],
          [("Maliyet performansı (CPI)", {"renk": TEAL_SOLUK})],
          [(son["CPI"], {"b": True, "renk": BEYAZ, "boyut": 15}) if son["CPI"] else yt(True, boyut=13)],
          [("1 ve üstü: plana uygun", {"renk": TEAL_SOLUK, "i": True})]], boyut=12, aralik=3)
    cy = UST + gh + 14
    cw = (W - 12) / 2
    kart(sl, L, cy, cw, ALT - cy, dolgu=KUM, kenar=None)
    kart_baslik(sl, L + 16, cy + 10, cw - 32, "İzleme metodolojisi", TEAL, 14)
    nokta_listesi(sl, L + 16, cy + 36, cw - 32, ALT - cy - 40, [
        [("Günlük: ", {"b": True}), ("her ekip üyesi zaman kaydına faaliyet ve saat girer.", {})],
        [("Haftalık: ", {"b": True}), ("ilerleme yüzdesi, durum raporu, risk güncellemesi.", {})],
        [("Kazanılmış değer: ", {"b": True}), ("yapılan işin değeri, plan ve harcamayla karşılaştırılır.", {})],
        [("Kalite: ", {"b": True}), ("her sürüm tarayıcı test betikleri ve ekran görüntüleriyle denetlenir.", {})]],
        boyut=12, aralik=3, imge_renk=TEAL)
    x2 = L + cw + 12
    kart(sl, x2, cy, cw, ALT - cy, dolgu=BEYAZ)
    kart_baslik(sl, x2 + 16, cy + 10, cw - 32, "İzleme sırasında tespit edilen sapma", KIREMIT, 14)
    sap = []
    for p in durum_sapmalari():
        m = tr_kucuk(p[1][0])
        if m.startswith("plan değişikliği 2"):
            p = [p[0], ("kapsama birimler ve görev takibi eklendi.", {})]
        elif m.startswith("plan değişikliği"):
            p = [p[0], ("yapay zeka sağlayıcısı Gemini oldu.", {})]
        sap.append(p)
    nokta_listesi(sl, x2 + 16, cy + 36, cw - 32, ALT - cy - 40, sap[:3] + [
        [("Gerçekleşen ilerleme ve maliyet: ", {"b": True}), yt()]], boyut=12, aralik=3)
    notlar(sl, SAIT, "İlerlemeyi günlük zaman kaydı ve haftalık durum raporlarıyla izliyoruz. Teal eğri dengelenmiş plana göre "
           "planlanan kümülatif ilerleme; gerçekleşen eğri zaman kaydındaki saatler ve tamamlanma yüzdelerinden hesaplanıp "
           "buraya eklenecek. İlk haftada geliştirme ve proje yönetimi dokümanları plandan önce başladı, bu olumlu yönde bir "
           "sapma; aynı hafta iki plan değişikliği de işlendi ve planlanan eğri güncel bütçeye göre çizildi. "
           "Proje sonunda SPI ve CPI değerlerini bu slayttan okuyacağız.")


# Plan değişikliklerinin slayttaki kısa başlıkları ve ek maddeleri (tam metin: tablo14-degisiklik-kaydi)
DEGISIKLIK_SLAYT = {
    "1": ("Yapay zeka sağlayıcısı: Gemini varsayılan, Claude yedek",
          lambda dd: [[("Claude yedeği: ", {"b": True}), (f"{tl(dd.get('yedek_api_tl', 0))}, toplama dahil değil", {})],
                      [("Yeni risk: ", {"b": True}), ("Gemini ücretsiz kotası aşılabilir (yüksek)", {"renk": KIREMIT})]]),
    "2": ("Kapsam: birimler ve görev takibi (5. ekran)",
          lambda dd: [[("Tampon: ", {"b": True}), ("bu değişiklikte kullanılmadı", {})],
                      [("Risk: ", {"b": True}), ("kapsam kayması gerçekleşti; demo süresi riski eklendi", {"renk": KIREMIT})]]),
}


# Karar kaydındaki 10.12.2026 satırları (PROJE_OZETI.md): plan rakamları değişmedi, maliyet etkisi zaman kaydından gelecek.
EK_SAPMALAR = [
    [("10.12: ", {"b": True}), ("kapsam ayrıntılandırıldı; plan değişmedi, maliyet etkisi ", {}), yt()],
    [("10.12: ", {"b": True}), ("testte “miktar” alanı boş kaldı; hata giderildi", {})],
]


def risk_adi(r):
    return re.sub(r"\s*\([^)]*\)", "", rol_temizle(r["Risk"])).split(":")[0].strip()


def s18_raporlama(prs, sl):
    baslik(sl, "Proje İlerlemesinin Raporlanması: Şeffaf ve Periyodik Bilgilendirme")
    etiket(sl, L, UST, W, "Raporlama stratejisi", renk=TEAL)
    yazi(sl, L, UST + 20, W, 40, "Her hafta sonunda plan ile gerçekleşen karşılaştırılır; durum raporu ekipçe değerlendirilir "
         "ve gerekirse plan güncellenir. Proje, rapor ve sunumla kapanır.", boyut=14)
    tar, hafta_no = hafta_numaralari()
    hafta_son = {}
    for d, n in zip(tar, hafta_no):
        hafta_son[n] = d
    olaylar = []
    for n, d in sorted(hafta_son.items()):
        var = os.path.exists(os.path.join(DURUM, f"hafta-{n}.md"))
        olaylar.append((f"{n}. hafta durum raporu", d.strftime("%d.%m.%Y"), var))
    olaylar[-1] = ("Kapanış: rapor ve sunum", olaylar[-1][1], False)
    ty = UST + 112
    x0, x1 = L + 70, R - 70
    hat(sl, L, ty, R, ty, renk=TEAL_ORTA, kalinlik=3)
    dx = (x1 - x0) / (len(olaylar) - 1)
    for i, (ad, t, var) in enumerate(olaylar):
        x = x0 + i * dx
        son = i == len(olaylar) - 1
        d = 40 if son else 32
        ikon(sl, x - d / 2, ty - d / 2, "☰", KIREMIT if son else (YESIL if var else TEAL), d=d, boyut=16 if son else 14)
        yazi(sl, x - 90, ty + 26, 180, 60, [[(baslik_duzeni(ad), {"b": True})], [(t, {"renk": GRI})],
                                            [("rapor hazır" if var else "planlandı", {"renk": YESIL if var else GRI, "i": not var})]],
             boyut=13, hiza=PP_ALIGN.CENTER, aralik=1)
    yuksek = [r for r in RISK if r["Düzey"] == "Yüksek"]
    gerceklesen = [r for r in RISK if "gerçekleşti" in r.get("Durum", "").lower()]
    cy = ty + 104
    etiket(sl, L, cy, W, "Her durum raporunda", renk=TEAL)
    kartlar = [("▲", "İlerleme", "Zaman kaydındaki saatler ve tamamlanma yüzdesi; planlanan ve gerçekleşen eğri."),
               ("!", "Sapmalar", "Plandan farklar, nedenleri ve süreye ya da bütçeye etkisi."),
               ("◆", "Riskler", f"{len(RISK)} risk izleniyor, {len(yuksek)} tanesi yüksek. Gerçekleşen: "
                               + (", ".join(tr_kucuk(risk_adi(r)) for r in gerceklesen) or "yok") + "."),
               ("⇄", "Değişiklikler", "Her değişiklik kontrolden geçer: karar kaydı → plan → zaman hesabı → bütçe.")]
    cw = (W - 36) / 4
    for i, (sem, b, t) in enumerate(kartlar):
        x = L + i * (cw + 12)
        kart(sl, x, cy + 22, cw, ALT - cy - 22, dolgu=KUM if i % 2 == 0 else BEYAZ, kenar=None if i % 2 == 0 else KUM_KENAR)
        ikon(sl, x + 14, cy + 36, sem, TEAL, d=30, boyut=14)
        kart_baslik(sl, x + 52, cy + 40, cw - 64, b, METIN, 15)
        yazi(sl, x + 14, cy + 76, cw - 28, ALT - cy - 80, t, boyut=12)
    notlar(sl, SAIT, "Her hafta sonunda plan ve gerçekleşeni karşılaştıran bir durum raporu hazırlıyoruz; ilk haftanın raporu "
           "hazır, diğerleri takvimde. Her raporda ilerleme yüzdesi, sapmalar, risklerin güncel durumu ve varsa plan "
           f"değişiklikleri yer alıyor. Toplam {len(RISK)} riski her hafta güncelliyoruz; kapsam kayması riski gerçekleşmiş "
           "olarak işaretlendi. Proje, rapor ve sunumla kapanacak.")


def s19_guncelleme(prs, sl):
    baslik(sl, "Proje Güncelleştirilmesi: Plan Değişiklikleri ve Alınan Düzeltici Önlemler")
    X, XW = L, W
    dd_hepsi = OZET.get("degisiklik_kaydi", {})
    dd_k = dd_hepsi.get("degisiklikler", {})
    dh = 168
    gap = 14
    dw = (XW - gap) / 2
    for i, dk in enumerate(DEGISIKLIK[:2]):
        x = X + i * (dw + gap)
        no = str(dk["No"]).strip()
        dd = dict(dd_k.get(no, {}))
        if no == "1":
            dd.setdefault("yedek_api_tl", dd_hepsi.get("yedek_api_tl", 0))
        kart(sl, x, UST, dw, dh, dolgu=BEYAZ, kenar=KIREMIT, kalinlik=1.25)
        etiket(sl, x + 16, UST + 14, dw - 32, f"Plan değişikliği {no} · {dk['Tarih']}", renk=KIREMIT)
        bas, ekler = DEGISIKLIK_SLAYT.get(no, (re.split(r"[.:]", dk["Değişiklik"])[0], lambda _: []))
        yazi(sl, x + 16, UST + 34, dw - 32, 24, [[(baslik_duzeni(bas), {"b": True, "renk": TEAL})]], boyut=15)
        if dd:
            fark = dd.get("yeni_toplam_tl", 0) - dd.get("onceki_toplam_tl", 0)
            maddeler = [
                [("Bütçe: ", {"b": True}), (f"{tl(dd.get('onceki_toplam_tl', 0))} → {tl(dd.get('yeni_toplam_tl', 0))} ", {}),
                 (f"({'−' if fark < 0 else '+'}{tl(abs(fark))})", {"b": True, "renk": YESIL if fark < 0 else KIREMIT})],
                [("Süre ve kritik yol: ", {"b": True}),
                 ("değişmedi", {}) if dd.get("kritik_yol_degismedi") else yt()]] + ekler(dd)
        else:
            maddeler = [[("Etki: ", {"b": True}), yt()]]
        nokta_listesi(sl, x + 16, UST + 66, dw - 32, dh - 70, maddeler, boyut=13, aralik=5, imge_renk=KIREMIT)
    if not DEGISIKLIK:
        yazi(sl, X + 16, UST + 16, XW - 32, dh - 30, [[("Plan değişikliği: ", {"b": True}), yt()]], boyut=13)
    cw = (XW - gap) / 2
    cy = UST + dh + 14
    sap = durum_sapmalari()
    sap_kisa = [p for p in sap if not tr_kucuk(p[1][0]).startswith("plan değişikliği")][:2] + EK_SAPMALAR
    kart(sl, X, cy, cw, ALT - cy, dolgu=BEYAZ)
    sekil(sl, MSO_SHAPE.RECTANGLE, X + 16, cy, 40, 4, dolgu=KIREMIT)
    kart_baslik(sl, X + 16, cy + 12, cw - 32, "Tespit edilen sapmalar", KIREMIT)
    nokta_listesi(sl, X + 16, cy + 42, cw - 32, ALT - cy - 46, sap_kisa, boyut=13, aralik=5, imge="✱")
    x2 = X + cw + gap
    kart(sl, x2, cy, cw, ALT - cy, dolgu=BEYAZ)
    sekil(sl, MSO_SHAPE.RECTANGLE, x2 + 16, cy, 40, 4, dolgu=YESIL)
    kart_baslik(sl, x2 + 16, cy + 12, cw - 32, "Alınan düzeltici önlemler", YESIL)
    nokta_listesi(sl, x2 + 16, cy + 42, cw - 32, ALT - cy - 46, [
        [("Plan güncellendi: ", {"b": True}),
         (f"yeni bütçe {tl(dd_hepsi.get('guncel_toplam_tl', OZET['toplam_butce_tl']))}", {}) if DEGISIKLIK else yt()],
        [("Değişiklik kontrolü: ", {"b": True}), ("karar kaydı → plan → zaman hesabı → bütçe", {})],
        [("Hata düzeltmesi: ", {"b": True}), ("bilgi alanları birleştirildi", {})],
        [("Ertelenen istekler (2. faz): ", {"b": True}), yt()],
        [("Kullanılan tampon: ", {"b": True}), yt(), (f" / {OZET['tampon_is_gunu']} gün", {})],
    ], boyut=13, aralik=3, imge="✓", imge_renk=YESIL)
    d1, d2 = dd_k.get("1", {}), dd_k.get("2", {})
    notlar(sl, SAIT, "3 Aralık'ta iki plan değişikliğini değişiklik kontrolünden geçirdik: "
           f"sağlayıcıyı Gemini'nin ücretsiz katmanına almak bütçeyi {tl(abs(d1.get('fark_tl', 0)))} azalttı, birimler ve "
           f"görev takibi eklemesi {tl(abs(d2.get('fark_tl', 0)))} artırarak "
           f"{tl(d2.get('yeni_toplam_tl', OZET['toplam_butce_tl']))}'ye çıkardı; ikisinde de süre ve kritik yol değişmedi. "
           "10 Aralık'taki kapsam ayrıntılandırmasında plan rakamlarını değiştirmedik, maliyet etkisini gerçek zaman kaydı "
           "gelince yazacağız; aynı gün testte bulunan bir hata da standart bilgi alanlarının birleştirilmesiyle giderildi.")


def s19_sonuclar(prs, sl):
    baslik(sl, "Proje Sonuçları: Hedefler, Gerçekleşenler ve Kazanımlar")
    sira = ["KPI-6", "KPI-7", "KPI-1", "KPI-2", "KPI-3", "KPI-4", "KPI-5"]
    K = {r["Kod"]: r for r in KPI}
    sira = [k for k in sira if k in K] + [k for k in K if k not in sira]
    gap = 10
    cw, ch = (W - 3 * gap) / 4, 92
    for i, kod in enumerate(sira[:8]):
        r = K[kod]
        x, y = L + (i % 4) * (cw + gap), UST + (i // 4) * (ch + gap)
        ger, dur = r["Gerçekleşen"].strip(), r["Durum"].strip()
        dolu = bool(ger) and "doldur" not in ger
        basarili = dolu and re.search(r"ulaş|başar|evet|✓|tamam", dur, re.I) and not re.search(r"ulaşılmad|değil|hayır", dur, re.I)
        renk = (YESIL if basarili else KIREMIT) if dolu else GRI
        kart(sl, x, y, cw, ch, dolgu=BEYAZ, kenar=renk if dolu else KUM_KENAR)
        yazi(sl, x + 12, y + 8, cw - (50 if dolu else 24), 32, [[(baslik_duzeni(kpi_ad(r)), {"b": True})]], boyut=13)
        yazi(sl, x + 12, y + 40, cw - 24, 26, [[("Hedef  ", {"renk": GRI}), (r["Hedef"], {"b": True, "renk": TEAL, "boyut": 18})]],
             boyut=12, dikey=MSO_ANCHOR.MIDDLE)
        yazi(sl, x + 12, y + 68, cw - 24, 18, [[("Gerçekleşen  ", {"renk": GRI}),
                                                (ger, {"b": True, "renk": renk}) if dolu else yt()]], boyut=12)
        if dolu:
            ikon(sl, x + cw - 34, y + 8, "✓" if basarili else "✗", renk, d=24, boyut=13, kalin=True)
    if len(sira) < 8:
        x, y = L + 3 * (cw + gap), UST + (ch + gap)
        kart(sl, x, y, cw, ch, dolgu=KUM, kenar=None)
        yazi(sl, x + 12, y + 10, cw - 24, ch - 16, [[("Gerçekleşen Değerler", {"b": True, "renk": TEAL})],
                                                  [("ölçüm ve zaman kaydından gelir; uydurulmaz.", {"renk": GRI})]],
             boyut=12, aralik=2)
    top_gel = next(r for r in KLASIK if "Geliştirme" in r["Faaliyet"])
    kl, yz = sayi(top_gel["Klasik te (PERT), gün"]), sayi(top_gel["YZ destekli plan, gün"])
    gr = sayi(top_gel["Gerçekleşen süre, gün"])
    y0 = UST + 2 * (ch + gap) + 6
    ph = 142
    kart(sl, L, y0, W, ph, dolgu=TEAL, kenar=None)
    etiket(sl, L + 20, y0 + 14, W - 40, "Yapay zeka etkisi: yazılım geliştirme süresi (iş günü)", renk=KUM)
    bar_x, bar_w = L + 230, W - 330
    olc = bar_w / max(kl, yz, gr or 0)
    for i, (ad, v, c, tc) in enumerate([("Klasik tahmin", kl, TEAL_SOLUK, TEAL_SOLUK),
                                        ("Yapay zeka destekli plan", yz, KUM, KUM), ("Gerçekleşen", gr, KIREMIT, BEYAZ)]):
        y = y0 + 40 + i * 32
        yazi(sl, L + 20, y + 3, 200, 20, [[(baslik_duzeni(ad), {"b": True, "renk": BEYAZ})]], boyut=13, hiza=PP_ALIGN.RIGHT)
        if v is not None:
            sekil(sl, MSO_SHAPE.RECTANGLE, bar_x, y, v * olc, 24, dolgu=c)
            yazi(sl, bar_x + v * olc + 8, y + 3, 100, 20, [[(ondalik(v, 1 if v % 1 else 0) + " gün", {"b": True, "renk": tc})]],
                 boyut=13)
        else:
            b = sekil(sl, MSO_SHAPE.RECTANGLE, bar_x, y, bar_w, 24, dolgu=None, kenar=TEAL_SOLUK, kesik=True)
            yazi(sl, bar_x + 10, y + 3, 400, 20, [[yt(True), (" zaman kaydından gelecek", {"renk": TEAL_SOLUK})]], boyut=13)
    ey = y0 + ph + 10
    kart(sl, L, ey, W, ALT - ey, dolgu=KUM, kenar=None)
    yazi(sl, L + 18, ey, W - 36, ALT - ey, [[("Genel değerlendirme: ", {"b": True, "renk": TEAL}), yt(),
                                             ("      Kazanım: ", {"b": True, "renk": TEAL}), yt(),
                                             ("      Proje sonunda ekipçe yazılacak.", {"renk": GRI})]],
         boyut=13, dikey=MSO_ANCHOR.MIDDLE)
    notlar(sl, ZAFER, "Proje sonuçlarını hedef ve gerçekleşen olarak gösteriyoruz; ölçülmemiş hiçbir değeri yazmadık, "
           "gerçekleşen satırlar Test Ölçümü, kronometre ve zaman kaydı tamamlanınca doldurulacak. Sekizinci kart kapsam "
           "eklemesiyle gelen gözden kaçan iş sayısı. Alttaki çubuklar projenin özgün katkısını gösteriyor: klasik PERT tahmini, yapay zeka "
           "destekli plan ve gerçekleşen geliştirme süresi; gerçekleşen değer, yapay zekanın tahmini ne kadar değiştirdiğini "
           "ve planın gerçekçi olup olmadığını gösterecek.")


def s20_dersler(prs, sl):
    baslik(sl, "Öğrenilen Dersler: Proje Deneyimi ve Sonraki Adımlar")
    kat = [("✎", "Planlama ve tahmin"), ("✦", "Yapay zeka ile geliştirme"),
           ("⇄", "Ekip çalışması ve iletişim"), ("☑", "Kalite, test ve KVKK")]
    lw = 430
    cw, chh = (lw - 12) / 2, (ALT - UST - 12) / 2
    for i, (s, a) in enumerate(kat):
        x, y = L + (i % 2) * (cw + 12), UST + (i // 2) * (chh + 12)
        kart(sl, x, y, cw, chh, dolgu=KUM if i in (0, 3) else BEYAZ, kenar=None if i in (0, 3) else KUM_KENAR)
        ikon(sl, x + 16, y + 16, s, TEAL, d=36, boyut=18)
        yazi(sl, x + 16, y + 64, cw - 32, chh - 70, [[(baslik_duzeni(a), {"b": True, "boyut": 15})],
                                                    [yt()],
                                                    [("proje sonunda ekip toplantısında yazılacak", {"renk": GRI})]],
             boyut=12, aralik=4)
    X = L + lw + 24
    etiket(sl, X, UST, R - X, "2. faz yol haritası (planlanan)", renk=TEAL)
    adim = [("Faz 1 · Bugün (prototip 0.4.3)", "5 ekran, görev takibi ve durum bildirimi, 3 profil, Gemini/Claude, "
                                                "macOS ve Windows", KIREMIT),
            ("Kanal bağlayıcısı (deneme)", "Telegram botu: ücretsiz, onaysız, gerçek telefondan mesaj", TEAL),
            ("Gerçek kanallar", "WhatsApp Business Platform ve Instagram DM bağlayıcıları", TEAL),
            ("Gerçek işletmede pilot", "Bir pastane veya butikte kontrollü deneme", TEAL),
            ("Ürünleşme", "Sunucu, kullanıcı girişi, çoklu kullanıcı, raporlama", TEAL_ORTA),
            ("Yerel model seçeneği", "Bilgisayarda çalışan model (ör. Ollama): veri dışarı çıkmaz", TEAL_ORTA)]
    yx = X + 14
    y0 = UST + 40
    dy = (ALT - 40 - y0) / (len(adim) - 1)
    hat(sl, yx, y0, yx, y0 + dy * (len(adim) - 1), renk=KUM_KENAR, kalinlik=6)
    for i, (a, b, c) in enumerate(adim):
        y = y0 + i * dy
        ikon(sl, yx - 13, y - 13, str(i + 1), c, d=26, boyut=12, font=FONT, kalin=True)
        yazi(sl, yx + 26, y - 13, R - yx - 26, 50, [[(baslik_duzeni(a), {"b": True, "renk": c if c != TEAL_ORTA else TEAL, "boyut": 14})],
                                                   [(b, {})]], boyut=12)
    notlar(sl, ZAFER, "Öğrenilen dersleri proje sonunda ekip olarak yazacağız; şimdilik başlıklarını belirledik. Sağda 2. faz "
           "yol haritası var: önce ücretsiz bir Telegram bağlayıcısı, sonra WhatsApp ve Instagram, ardından gerçek bir "
           "işletmede pilot. Uzun vadede sunucuya taşıma ve verinin bilgisayardan çıkmadığı yerel model seçeneği düşünülüyor.")


def s21_tesekkur(prs, sl):
    sekil(sl, MSO_SHAPE.RECTANGLE, 0, 0, 960, 540, dolgu=TEAL)
    sekil(sl, MSO_SHAPE.RECTANGLE, 72, 132, 48, 4, dolgu=KIREMIT)
    yazi(sl, 72, 146, 560, 70, [[("Teşekkürler", {"b": True, "renk": BEYAZ, "boyut": 54})]])
    yazi(sl, 72, 220, 560, 36, [[("Sorular?", {"renk": KUM, "boyut": 24})]])
    etiket(sl, 72, 300, 300, "Proje ekibi", renk=TEAL_SOLUK)
    yazi(sl, 72, 320, 400, 80, [[(a, {"renk": BEYAZ})] for a in EKIP], boyut=16, aralik=3)
    etiket(sl, 72, 410, 300, "Danışman", renk=TEAL_SOLUK)
    yazi(sl, 72, 430, 400, 24, [[("Doç. Dr. Ayberk Soyer", {"renk": BEYAZ})]], boyut=16)
    yazi(sl, 72, 488, 600, 20, [[("Esnaf Asistanı · ITY530 Proje Yönetimi · Grup 9", {"renk": TEAL_SOLUK})]], boyut=12)
    balon_motifi(sl, 640, 190, olcek=1.6, renk1=KUM, renk2=KIREMIT, nokta=TEAL)
    notlar(sl, ZAFER, "Dinlediğiniz için teşekkür ederiz. Esnaf Asistanı'nı üç kişilik bir ekip olarak, gerçek bir proje "
           "gibi planlayıp yürüttük. Sorularınızı memnuniyetle yanıtlarız.")


SLAYTLAR = [s01_kapak, s02_yapilabilirlik, s03_amac, s04_kapsam, s06_wbs, s07_iliskiler, s08_sureler,
            s09_zaman, s10_gantt, s11_isgucu, s12_kaynak, s13_butce, s14_dengeleme, s15_kpi, s16_demo,
            s17_izleme, s18_raporlama, s19_guncelleme, s19_sonuclar, s20_dersler, s21_tesekkur]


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

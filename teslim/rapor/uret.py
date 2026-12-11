#!/usr/bin/env python3
"""Esnaf Asistanı dönem raporu üreticisi (WBS 5.2).

Çalıştırma (proje kökünden):
    .venv/bin/python teslim/rapor/uret.py            # .docx + .pdf (Word ile), sayfa numaraları iki+ geçişte doğrulanır
    .venv/bin/python teslim/rapor/uret.py --yalniz-docx

Biçim, dersin örnek raporunu (referans/Proje Yönetimi-Dönem Projesi.pdf) izler: A4, kenar boşlukları
üst 1,5 / alt 2,5 / sol-sağ 2,5 cm; gövde Calibri 12, 1,5 satır, iki yana yaslı; başlıklar Times New Roman
kalın 14/12; tablolar Calibri 11 (geniş tablolarda 9–10), siyah ızgara; alt yazılar Calibri 9 kalın italik
lacivert (#0E2841), ortalı; sayfa numarası altta sağda, kapakta yok.

Sayılar yalnız yonetim/tablolar/ (CSV/MD, ozet.json), yonetim/sekiller/, veri/ ve yonetim/zaman-kaydi.xlsx'ten
okunur. Henüz gerçekleşmemiş değerler sarı vurgulu "[doldurulacak]" olarak basılır.
İçindekiler ve listeler Word alanı değildir: PDF üretilip okunur, sayfa numaraları değişmeyene dek yeniden yazılır.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_TAB_ALIGNMENT, WD_TAB_LEADER, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

KOK = Path(__file__).resolve().parents[2]
RAPOR = KOK / "teslim" / "rapor"
GECICI = RAPOR / "_gecici"
SEKIL_CIKTI = RAPOR / "sekiller"
TAB = KOK / "yonetim" / "tablolar"
SEK = KOK / "yonetim" / "sekiller"
VERI = KOK / "veri"
EKRANLAR = KOK / "kaynak" / "test" / "cikti-ekranlar"
DOCX = RAPOR / "Esnaf_Asistani_Donem_Raporu.docx"
PDF = RAPOR / "Esnaf_Asistani_Donem_Raporu.pdf"
SAYFA_ONBELLEK = GECICI / "sayfalar.json"

DOLDUR = "[doldurulacak]"

# Yazım sadeleştirme (kullanıcı kararı 10.12.2026): şapkalı harf, uzun/orta tire ve tek karakter üç nokta
# kullanılmaz. yonetim/ ve veri/ kaynaklarından gelen metinler de üretim sırasında dönüştürülür.
SADE = str.maketrans({"â": "a", "î": "i", "û": "u", "Â": "A", "Î": "I", "Û": "U", "—": "-", "–": "-", "…": "..."})


def sade(metin: str) -> str:
    return metin.translate(SADE)
ALT_YAZI_RENK = RGBColor(0x0E, 0x28, 0x41)
ICERIK_GENISLIK_CM = 15.98  # 21,0 − 2 × 2,5 cm (örnekte 71–524 pt)

# ---------------------------------------------------------------- kapak bilgileri
PROJE_ADI = ("KOBİ'ler İçin İşletmeye Göre Uyarlanabilir, Yapay Zekâ Destekli Müşteri Talep Yönetimi "
             "Asistanı: Prototip Geliştirme Projesi")
EKIP = ["Mehmet Zafer Önder", "Mehmet Sait Erikel", "Esra Dağ"]
ANABILIM = "İşletme Enstitüsü"
PROGRAM = "İşletme ve Teknoloji Yönetimi"
DANISMAN = "Doç. Dr. Ayberk Soyer"


# ================================================================ veri okuma
def md_tablo(ad: str):
    """yonetim/tablolar/<ad>.md → (başlık, sütunlar, [(hücreler, kalın_mı)], notlar)."""
    metin = (TAB / f"{ad}.md").read_text(encoding="utf-8").splitlines()
    baslik, sutun, satirlar, notlar = "", None, [], []
    for s in metin:
        if s.startswith("# "):
            baslik = s[2:].strip()
        elif s.startswith("|"):
            hucre = [h.strip() for h in s.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", h) for h in hucre):
                continue
            if sutun is None:
                sutun = hucre
                continue
            kalin = any(h.startswith("**") and h.endswith("**") and len(h) > 4 for h in hucre)
            hucre = [h[2:-2] if h.startswith("**") and h.endswith("**") and len(h) > 4 else h for h in hucre]
            satirlar.append((hucre, kalin))
        elif s.startswith("- "):
            notlar.append(s[2:].strip())
    return baslik, sutun, satirlar, notlar


def csv_tablo(ad: str):
    with open(TAB / f"{ad}.csv", encoding="utf-8") as f:
        r = list(csv.reader(f))
    return r[0], r[1:]


def sutun(sutunlar, *adaylar):
    for a in adaylar:
        for i, s in enumerate(sutunlar):
            if s.lower().startswith(a.lower()):
                return i
    raise KeyError(f"Sütun yok: {adaylar} / {sutunlar}")


OZET = json.loads((TAB / "ozet.json").read_text(encoding="utf-8"))


def tl(x: float, ondalik: int = 0) -> str:
    s = f"{x:,.{ondalik}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def sayi(x: float) -> str:
    return tl(x, 0) if abs(x - round(x)) < 1e-9 else tl(x, 2).rstrip("0").rstrip(",")


def bulunma(n: int) -> str:
    """Türkçe bulunma eki: 1'de, 3'te, 6'da, 10'da, 40'ta ..."""
    birler = {1: "de", 2: "de", 3: "te", 4: "te", 5: "te", 6: "da", 7: "de", 8: "de", 9: "da"}
    onlar = {1: "da", 2: "de", 3: "da", 4: "ta", 5: "de", 6: "ta", 7: "te", 8: "de", 9: "da"}
    if n % 10:
        return "'" + birler[n % 10]
    if n % 100:
        return "'" + onlar[(n // 10) % 10]
    return "'de"


def tarihte(tarih: str) -> str:
    """'03.12.2026' → "03.12.2026'da" (bulunma eki yılın okunuşuna göre)."""
    m = re.search(r"(\d{4})$", tarih.strip())
    return tarih + (bulunma(int(m.group(1))) if m else "'de")


def dosya_adsiz(x: str) -> str:
    """Risk kaydı hücrelerindeki çalışma dosyası adlarını rapor diline çevirir (anlam değişmez)."""
    x = x.replace(" (PROJE_OZETI)", "")
    x = re.sub(r"plan\.json → degisiklik_kaydi'na işlenir ve cpm\.py ile", "plan verisine işlenir ve betikle", x)
    x = re.sub(r"\(tablo(\d+)\)", r"(tablo \1)", x)
    return x


def liste_ve(ogeler):
    ogeler = list(ogeler)
    if len(ogeler) <= 1:
        return "".join(ogeler)
    return ", ".join(ogeler[:-1]) + " ve " + ogeler[-1]


# ================================================================ docx yardımcıları
def yazi_tipi(rpr_sahibi, ad: str):
    """rPr'deki tema yazı tiplerini silip ad'ı tüm betiklere uygular."""
    rpr = rpr_sahibi.get_or_add_rPr() if hasattr(rpr_sahibi, "get_or_add_rPr") else rpr_sahibi
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for k in list(rf.attrib):
        del rf.attrib[k]
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), ad)


def dil_tr(rpr):
    lang = rpr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rpr.append(lang)
    lang.set(qn("w:val"), "tr-TR")


def stil_ayarla(stil, font, boyut, kalin=False, italik=False, renk=RGBColor(0, 0, 0)):
    stil.font.size = Pt(boyut)
    stil.font.bold = kalin
    stil.font.italic = italik
    stil.font.color.rgb = renk
    yazi_tipi(stil.element, font)
    dil_tr(stil.element.get_or_add_rPr())


def calistir(p, metin: str, kalin=None, italik=None, boyut=None, font=None):
    """Metni ekler; '[doldurulacak]' parçalarını sarı vurgular."""
    parcalar = re.split(r"(\[doldurulacak[^\]]*\])", metin)
    son = None
    for parca in parcalar:
        if not parca:
            continue
        r = p.add_run(parca)
        if kalin is not None:
            r.bold = kalin
        if italik is not None:
            r.italic = italik
        if boyut is not None:
            r.font.size = Pt(boyut)
        if font is not None:
            yazi_tipi(r._element, font)
        if parca.startswith("[doldurulacak"):
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        son = r
    return son


def hucre_kenar(tablo):
    tblPr = tablo._tbl.tblPr
    kenar = OxmlElement("w:tblBorders")
    for k in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        kenar.append(e)
    tblPr.append(kenar)


def satir_bolunmesin(satir, baslik=False):
    trPr = satir._tr.get_or_add_trPr()
    e = OxmlElement("w:cantSplit")
    trPr.append(e)
    if baslik:
        h = OxmlElement("w:tblHeader")
        trPr.append(h)


class Rapor:
    def __init__(self, sayfalar: dict):
        self.sayfalar = sayfalar
        self.doc = Document()
        self.tablolar: list[tuple[str, str]] = []   # (anahtar, başlık) — sıra = numara
        self.sekiller: list[tuple[str, str]] = []
        self.basliklar: list[tuple[int, str, str]] = []  # (düzey, numara, başlık)
        self._stiller()
        self._sayfa()

    # ---------------------------------------------------------- numaralar
    def tno(self, anahtar):
        for i, (k, _) in enumerate(self.tablolar, 1):
            if k == anahtar:
                return i
        raise KeyError(anahtar)

    def sno(self, anahtar):
        for i, (k, _) in enumerate(self.sekiller, 1):
            if k == anahtar:
                return i
        raise KeyError(anahtar)

    def tref(self, anahtar, ek="de"):
        """'tablo 3'te' / 'tablo 1'deki' biçiminde atıf."""
        n = self.tno(anahtar)
        return f"tablo {n}{bulunma(n)}" + ("ki" if ek == "deki" else "")

    def sref(self, anahtar, ek="de"):
        n = self.sno(anahtar)
        return f"şekil {n}{bulunma(n)}" + ("ki" if ek == "deki" else "")

    # ---------------------------------------------------------- stiller
    def _stiller(self):
        d = self.doc
        st = d.styles
        # belge varsayılanı
        rpr_def = d.styles.element.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
        yazi_tipi(rpr_def, "Calibri")
        dil_tr(rpr_def)
        n = st["Normal"]
        stil_ayarla(n, "Calibri", 12)
        pf = n.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(3)
        pf.widow_control = True

        h1 = st["Heading 1"]
        stil_ayarla(h1, "Times New Roman", 14, kalin=True)
        h1.paragraph_format.space_before = Pt(12)
        h1.paragraph_format.space_after = Pt(3)
        h1.paragraph_format.line_spacing = 1.15
        h1.paragraph_format.keep_with_next = True
        h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h2 = st["Heading 2"]
        stil_ayarla(h2, "Times New Roman", 12, kalin=True)
        h2.paragraph_format.space_before = Pt(4)
        h2.paragraph_format.space_after = Pt(0)
        h2.paragraph_format.line_spacing = 1.5
        h2.paragraph_format.keep_with_next = True
        h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        cap = st["Caption"]
        stil_ayarla(cap, "Calibri", 9, kalin=True, italik=True, renk=ALT_YAZI_RENK)
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(2)
        cap.paragraph_format.space_after = Pt(10)
        cap.paragraph_format.line_spacing = 1.0

        from docx.enum.style import WD_STYLE_TYPE
        tm = st.add_style("Tablo Metni", WD_STYLE_TYPE.PARAGRAPH)
        tm.base_style = n
        stil_ayarla(tm, "Calibri", 11)
        tm.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        tm.paragraph_format.line_spacing = 1.0
        tm.paragraph_format.space_after = Pt(0)
        tm.paragraph_format.space_before = Pt(0)

        im = st.add_style("Madde", WD_STYLE_TYPE.PARAGRAPH)
        im.base_style = n
        im.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        im.paragraph_format.space_after = Pt(0)

    def _sayfa(self):
        s = self.doc.sections[0]
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.top_margin = Cm(1.5)
        s.bottom_margin = Cm(2.5)
        s.left_margin = s.right_margin = Cm(2.5)
        s.header_distance = Cm(1.25)
        s.footer_distance = Cm(1.5)
        s.different_first_page_header_footer = True
        p = s.footer.paragraphs[0]
        p.style = self.doc.styles["Normal"]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run()
        for tur, metin in (("begin", None), (None, " PAGE "), ("separate", None), (None, "2"), ("end", None)):
            if tur:
                f = OxmlElement("w:fldChar")
                f.set(qn("w:fldCharType"), tur)
                r._element.append(f)
            elif metin.strip() == "PAGE":
                t = OxmlElement("w:instrText")
                t.set(qn("xml:space"), "preserve")
                t.text = metin
                r._element.append(t)
            else:
                t = OxmlElement("w:t")
                t.text = metin
                r._element.append(t)

    # ---------------------------------------------------------- içerik öğeleri
    def paragraf(self, metin="", stil="Normal", hiza=None, **kw):
        p = self.doc.add_paragraph(style=stil)
        if hiza is not None:
            p.alignment = hiza
        if metin:
            calistir(p, metin, **kw)
        return p

    def baslik1(self, no, metin, yeni_sayfa=False):
        p = self.doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = yeni_sayfa
        if yeni_sayfa:
            p.paragraph_format.space_before = Pt(0)
        if no:
            p.paragraph_format.left_indent = Cm(1.27)
            p.paragraph_format.first_line_indent = Cm(-0.635)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(1.27))
            p.paragraph_format.tab_stops.add_tab_stop(Cm(1.6))
            p.add_run(f"{no}.\t{metin}")
        else:
            p.add_run(metin)
        self.basliklar.append((1, str(no) if no else "", metin))
        return p

    def baslik2(self, no, metin):
        p = self.doc.add_paragraph(style="Heading 2")
        p.add_run(f"{no}. {metin}")
        self.basliklar.append((2, no, metin))
        return p

    def alt_yazi(self, tur, anahtar, baslik):
        liste = self.tablolar if tur == "Tablo" else self.sekiller
        liste.append((anahtar, baslik))
        n = len(liste)
        p = self.doc.add_paragraph(style="Caption")
        p.add_run(f"{tur} {n} {baslik}")
        return p

    def sekil(self, anahtar, baslik, yol: Path, genislik_cm=15.98):
        p = self.doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(yol), width=Cm(genislik_cm))
        self.alt_yazi("Şekil", anahtar, baslik)

    def sekiller_yan_yana(self, ogeler, bosluk=0.4, toplam_cm=ICERIK_GENISLIK_CM):
        """Ekran görüntülerini kenarlıksız bir tabloda yan yana, eşit ölçekte (piksel başına aynı genişlik,
        böylece yazı boyutları eşit) ve her biri kendi alt yazısıyla koyar. ogeler: [(anahtar, başlık, yol, oran)]."""
        from PIL import Image
        pikseller = [Image.open(yol).size[0] for _, _, yol, _ in ogeler]
        olcek = (min(toplam_cm, ICERIK_GENISLIK_CM) - bosluk * len(ogeler)) / sum(pikseller)
        genislikler = [px * olcek for px in pikseller]
        hucreler = [g + (ICERIK_GENISLIK_CM - sum(genislikler)) / len(ogeler) for g in genislikler]
        t = self.doc.add_table(rows=1, cols=len(ogeler))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for gc, hg in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), hucreler):
            gc.set(qn("w:w"), str(int(hg / 2.54 * 1440)))
        satir_bolunmesin(t.rows[0])
        for c, hg, gen, (anahtar, baslik, yol, _) in zip(t.rows[0].cells, hucreler, genislikler, ogeler):
            c.width = Cm(hg)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = c.paragraphs[0]
            p.style = self.doc.styles["Normal"]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(yol), width=Cm(gen))
            self.sekiller.append((anahtar, baslik))
            ap = c.add_paragraph(style="Caption")
            ap.add_run(f"Şekil {len(self.sekiller)} {baslik}")
        bos = self.doc.add_paragraph(style="Normal")
        bos.paragraph_format.space_after = Pt(0)
        bos.paragraph_format.line_spacing = 0.5
        return t

    def madde(self, metin, duzey=1, isaret="o"):
        p = self.doc.add_paragraph(style="Madde")
        sol = 1.27 if duzey == 1 else 2.54
        p.paragraph_format.left_indent = Cm(sol)
        p.paragraph_format.first_line_indent = Cm(-0.635)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(sol))
        r = p.add_run(isaret)
        if isaret == "o":
            yazi_tipi(r._element, "Courier New")
        p.add_run("\t")
        calistir(p, metin)
        return p

    def tablo(self, anahtar, baslik, sutunlar, satirlar, genislikler, boyut=11, hizalar=None,
              baslik_ortala=True, bolunebilir=False):
        """satirlar: [(hücreler, kalın_mı)]. genislikler cm; toplam içerik genişliğine ölçeklenir."""
        top = sum(genislikler)
        genislikler = [g * ICERIK_GENISLIK_CM / top for g in genislikler]
        t = self.doc.add_table(rows=1 + len(satirlar), cols=len(sutunlar))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        hucre_kenar(t)
        tblW = t._tbl.tblPr.find(qn("w:tblW"))
        if tblW is None:
            tblW = OxmlElement("w:tblW")
            t._tbl.tblPr.append(tblW)
        tblW.set(qn("w:type"), "dxa")
        tblW.set(qn("w:w"), str(int(ICERIK_GENISLIK_CM / 2.54 * 1440)))
        lay = OxmlElement("w:tblLayout")
        lay.set(qn("w:type"), "fixed")
        t._tbl.tblPr.append(lay)
        grid = t._tbl.tblGrid
        for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(int(genislikler[i] / 2.54 * 1440)))
        hizalar = hizalar or ["L"] * len(sutunlar)
        hz = {"L": WD_ALIGN_PARAGRAPH.LEFT, "C": WD_ALIGN_PARAGRAPH.CENTER, "R": WD_ALIGN_PARAGRAPH.RIGHT}
        for ri, (hucreler, kalin) in enumerate([(sutunlar, True)] + list(satirlar)):
            row = t.rows[ri]
            satir_bolunmesin(row, baslik=(ri == 0))
            n_sat = len(satirlar)
            son_satir = ri == n_sat
            # kısa tablo (≤ 6 satır) bölünmez; uzun tabloda başlık + ilk iki satır ve son iki satır (alt yazıyla) birlikte
            # bolunebilir: kısa ama satırları uzun tablo (ör. risk kaydı) sayfa sonunda bölünebilir
            birlikte = (n_sat <= 6 and not bolunebilir) or ri <= (1 if bolunebilir else 2) or ri >= n_sat - 1
            for ci, deger in enumerate(hucreler):
                c = row.cells[ci]
                c.width = Cm(genislikler[ci])
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER if ri == 0 else WD_CELL_VERTICAL_ALIGNMENT.TOP
                p = c.paragraphs[0]
                p.style = self.doc.styles["Tablo Metni"]
                p.alignment = hz["C"] if (ri == 0 and baslik_ortala) else hz[hizalar[ci]]
                if birlikte:
                    p.paragraph_format.keep_with_next = True
                calistir(p, str(deger), kalin=True if kalin else None, boyut=boyut)
        self.alt_yazi("Tablo", anahtar, baslik)
        return t

    # ---------------------------------------------------------- ön sayfalar
    def on_sayfalar(self, isaret):
        """İçindekiler, Tablo Listesi, Şekil Listesi: isaret paragrafının önüne, statik metin olarak."""
        sag = Cm(ICERIK_GENISLIK_CM)

        def satir(metin, sayfa, sol_girinti=0.0, numara=None, kalin_kisim=None, icerik=True):
            p = isaret.insert_paragraph_before(style="Normal")
            pf = p.paragraph_format
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.left_indent = Cm(sol_girinti)
            if icerik:
                pf.line_spacing = 1.5
                pf.space_after = Pt(0)
            else:
                pf.line_spacing = 1.0
                pf.space_after = Pt(2.5)
            pf.tab_stops.add_tab_stop(sag, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            if numara is not None:
                konum = 0.78 if len(numara) <= 2 else 1.16
                pf.tab_stops.add_tab_stop(Cm(konum))
                p.add_run(f"{numara}\t")
            if kalin_kisim:
                p.add_run(kalin_kisim).bold = True
                p.add_run(metin)
            else:
                p.add_run(metin)
            p.add_run(f"\t{sayfa}")
            return p

        def baslik(metin, stil_calibri=False):
            p = isaret.insert_paragraph_before(style="Normal" if stil_calibri else "Heading 1")
            p.paragraph_format.page_break_before = True
            if stil_calibri:
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(30)
                r = p.add_run(metin)
                r.bold = True
                r.font.size = Pt(16)
            else:
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(6)
                p.add_run(metin)
            return p

        sf = self.sayfalar
        baslik("İçindekiler", stil_calibri=True)
        for anahtar in ("Tablo Listesi", "Şekil Listesi"):
            satir(anahtar, sf.get(f"B|{anahtar}", 0))
        for duzey, no, metin in self.basliklar:
            s = sf.get(f"B|{metin}", 0)
            if duzey == 1 and not no:
                satir(metin, s)
            elif duzey == 1:
                satir(metin, s, numara=f"{no}.")
            else:
                satir(f"{no}. {metin}", s, sol_girinti=0.42)
        baslik("Tablo Listesi")
        for i, (_, b) in enumerate(self.tablolar, 1):
            satir(f" {b}", sf.get(f"T|{i}", 0), kalin_kisim=f"Tablo {i}", icerik=False)
        baslik("Şekil Listesi")
        for i, (_, b) in enumerate(self.sekiller, 1):
            satir(f" {b}", sf.get(f"S|{i}", 0), kalin_kisim=f"Şekil {i}", icerik=False)

    def sadelestir(self):
        """Belgedeki tüm metin düğümlerine (gövde, tablolar, üst/alt bilgi) sade() uygular."""
        parcalar = [self.doc.element.body]
        for b in self.doc.sections:
            for hf in (b.header, b.footer, b.first_page_header, b.first_page_footer):
                if not hf.is_linked_to_previous:  # olmayan üst/alt bilgiyi oluşturmamak için
                    parcalar.append(hf._element)
        for kok in parcalar:
            for t in kok.iter(qn("w:t")):
                if t.text:
                    t.text = sade(t.text)

    def kaydet(self, yol: Path):
        self.sadelestir()
        self.doc.core_properties.title = "Esnaf Asistanı Dönem Projesi Raporu"
        self.doc.core_properties.author = ", ".join(EKIP)
        self.doc.core_properties.language = "tr-TR"
        self.doc.save(str(yol))


# ================================================================ şekil: nihai değerlendirme özeti
def nihai_ozet_sekli(kpi_satirlari) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.patches import FancyBboxPatch

    for f in ("Calibri.ttf", "Calibrib.ttf"):
        yol = Path("/Applications/Microsoft Word.app/Contents/Resources/DFonts") / f
        if yol.exists():
            font_manager.fontManager.addfont(str(yol))
    plt.rcParams["font.family"] = ["Calibri", "DejaVu Sans"]

    kisa = {"KPI-1": "SINIFLANDIRMA", "KPI-2": "BİLGİ ÇIKARMA", "KPI-3": "KURULUM SÜRESİ",
            "KPI-4": "KOD DEĞİŞİKLİĞİ", "KPI-5": "İŞLEME SÜRESİ", "KPI-6": "SÜRE", "KPI-7": "BÜTÇE",
            "KPI-8": "GÖZDEN KAÇAN İŞ"}
    sira = ["KPI-6", "KPI-7", "KPI-1", "KPI-2", "KPI-3", "KPI-4", "KPI-5", "KPI-8"]
    satir = {r[0]: r for r in kpi_satirlari}
    sira = [k for k in sira if k in satir] + [k for k in satir if k not in sira]
    sutun_sayisi = 4
    satir_sayisi = (len(sira) + sutun_sayisi - 1) // sutun_sayisi
    fig = plt.figure(figsize=(8.0, 1.7 * satir_sayisi), dpi=250)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, sutun_sayisi)
    ax.set_ylim(0, satir_sayisi)
    ax.axis("off")
    murekkep, ikincil, cizgi = "#1F2937", "#4B5563", "#C9CED6"
    for i, kod in enumerate(sira):
        r = satir[kod]
        x = i % sutun_sayisi
        y = satir_sayisi - 1 - i // sutun_sayisi
        if i // sutun_sayisi == satir_sayisi - 1:
            kalan = len(sira) - (satir_sayisi - 1) * sutun_sayisi
            x += (sutun_sayisi - kalan) / 2
        ax.add_patch(FancyBboxPatch((x + 0.06, y + 0.07), 0.88, 0.86, boxstyle="round,pad=0,rounding_size=0.04",
                                    facecolor="#F7F8FA", edgecolor=cizgi, linewidth=1))
        ax.text(x + 0.5, y + 0.78, kisa.get(kod, kod), ha="center", va="center", fontsize=11.5,
                fontweight="bold", color=murekkep)
        ax.text(x + 0.5, y + 0.62, f"Hedef: {r[3]}", ha="center", va="center", fontsize=9, color=ikincil)
        gercek = r[4].strip()
        if not gercek or gercek.startswith("[doldurulacak"):
            ax.text(x + 0.5, y + 0.38, DOLDUR, ha="center", va="center", fontsize=12, color=murekkep,
                    bbox=dict(boxstyle="square,pad=0.15", facecolor="#FFFF00", edgecolor="none"))
        else:
            ax.text(x + 0.5, y + 0.38, gercek, ha="center", va="center", fontsize=20, fontweight="bold",
                    color=murekkep)
        durum = r[5].strip() if len(r) > 5 else ""
        if durum and not durum.startswith("[doldurulacak"):
            ax.text(x + 0.5, y + 0.17, durum, ha="center", va="center", fontsize=9, color=ikincil)
        else:
            ax.text(x + 0.5, y + 0.17, "Gerçekleşen", ha="center", va="center", fontsize=8.5, color=ikincil)
    SEKIL_CIKTI.mkdir(parents=True, exist_ok=True)
    yol = SEKIL_CIKTI / "nihai-degerlendirme-ozeti.png"
    fig.savefig(yol, facecolor="white")
    plt.close(fig)
    return yol


# ================================================================ rapor içeriği
# Bölüm 3.1 ekran görüntüleri: `npm test` (kaynak/test/) çıktıları, sahte API yanıtlı test ortamı, 1440×900.
# Okunabilirlik için yalnız ilgili bölge kırpılır (oran: 0–1, sol-üst-sağ-alt). Seçim ölçütü: görüntüdeki talep,
# görev ve durumların birbiriyle tutarlı olması (ekranlar.mjs'in yapay ek görevleri bulunan görüntüler kullanılmaz).
EKRAN_SECIMI = [
    ("ekran-talep", "Talep Detayı: Çıkarılan Bilgiler, Cevap Önerisi ve Aktarım Koşulu",
     KOK / "kaynak/test/cikti-uctan-uca-gemini/04-talep-detayi.png", (756, 129, 1422, 833)),
    ("ekran-aktarim", "Cevap Gönderildikten Sonra Açılan Birime Aktarım Penceresi",
     KOK / "kaynak/test/cikti-gorev-akisi/c1-aktarim-diyalogu.png", (439, 233, 1001, 667)),
    ("ekran-gorevler", "Görevler Panosu: Birimler ve Bekliyor, Yapılıyor, Tamamlandı Sütunları",
     KOK / "kaynak/test/cikti-gorev-akisi/c3-gorevler-panosu.png", (250, 72, 1422, 484)),
]


def ekran_goruntuleri():
    """EKRAN_SECIMI'ndeki görüntüleri kırpıp ince gri çerçeveyle teslim/rapor/sekiller/ altına yazar.
    Dönüş: [(anahtar, başlık, yol, en/boy oranı)]; dosyası olmayanlar atlanır."""
    from PIL import Image, ImageOps
    SEKIL_CIKTI.mkdir(parents=True, exist_ok=True)
    sonuc = []
    for anahtar, baslik, kaynak, kutu in EKRAN_SECIMI:
        if not kaynak.exists():
            print(f"UYARI: ekran görüntüsü yok: {kaynak}")
            continue
        im = Image.open(kaynak).convert("RGB").crop(kutu)
        im = ImageOps.expand(im, border=2, fill=(201, 206, 214))
        yol = SEKIL_CIKTI / f"{anahtar}.png"
        im.save(yol)
        sonuc.append((anahtar, baslik, yol, im.width / im.height))
    return sonuc


ADMIN_SEKLI = False  # 03.12.2026: sayfa sınırı için Admin şekli yerine 3.1'de Görevler panosu şekli kullanılır


def ekran_admin():
    """Admin ekranı (sağlayıcı seçimi) görüntüsü; ölçüm değeri içermeyen açık tema 1366 sürümü."""
    if not ADMIN_SEKLI or not EKRANLAR.is_dir():
        return None
    aday = sorted(p for p in EKRANLAR.glob("*admin-acik-1366*.png") if "claude" not in p.stem.lower())
    return aday[0] if aday else None


def zaman_kaydi_ozeti():
    """zaman-kaydi.xlsx: saat girilmiş satır sayısı, toplam saat ve tarihli faaliyet satırı sayısı."""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(KOK / "yonetim" / "zaman-kaydi.xlsx", data_only=True)
        ws = wb["Kayıt"]
        n, toplam, acik = 0, 0.0, 0
        for r in ws.iter_rows(min_row=2, values_only=True):
            if r and r[0] and len(r) > 2 and r[2]:
                acik += 1
            if r and len(r) > 4 and isinstance(r[4], (int, float)) and r[1]:
                n += 1
                toplam += float(r[4])
        return n, toplam, acik
    except Exception:
        return 0, 0.0, 0


def uygulama_surumu():
    """kaynak/build.py → (sürüm, tarih). Tarih, PROJE_OZETI karar kaydının son satırından alınır."""
    try:
        b = (KOK / "kaynak" / "build.py").read_text(encoding="utf-8")
        surum = re.search(r'^VERSION\s*=\s*"([^"]+)"', b, re.M).group(1)
    except Exception:
        return "", ""
    ozet = (KOK / "PROJE_OZETI.md").read_text(encoding="utf-8")
    tarihler = re.findall(r"^\| (\d{2}\.\d{2}\.\d{4}) \|", ozet, re.M)
    return surum, (tarihler[-1] if tarihler else "")


def gereksinim_sayilari():
    metin = (VERI / "gereksinimler.md").read_text(encoding="utf-8")
    return len(re.findall(r"^\| İG-\d+", metin, re.M)), len(re.findall(r"^\| İOG-\d+", metin, re.M))


def test_seti_sayilari():
    s = {}
    for f in sorted((VERI / "test-seti").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        s[f.stem] = len(d.get("ornekler", []))
    return s


def demo_adim_sayisi() -> int:
    """veri/demo-senaryosu.md özet tablosundaki adımlar (kapanış hariç)."""
    metin = (VERI / "demo-senaryosu.md").read_text(encoding="utf-8")
    return len(re.findall(r"^\| \d+ \| (?!Kapanış)[^|]+\| ≈", metin, re.M))


def durum_raporlari():
    klasor = KOK / "yonetim" / "durum-raporlari"
    sonuc = {}
    if klasor.is_dir():
        for f in klasor.glob("hafta-*.md"):
            m = re.match(r"hafta-(\d+)", f.stem)
            if m:
                sonuc[int(m.group(1))] = f.read_text(encoding="utf-8")
    return sonuc


def bas_harf(ad: str) -> str:
    return "".join(x[0] for x in ad.split())


def kisalt(satirlar):
    """Tablo hücrelerinde ekip üyesi adlarını baş harflerle yazar (MZÖ, MSE, ED)."""
    sonuc = []
    for hc, k in satirlar:
        yeni = []
        for x in hc:
            for ad in EKIP:
                x = x.replace(ad, bas_harf(ad))
            yeni.append(x)
        sonuc.append((yeni, k))
    return sonuc


def kisa_faaliyet(satirlar):
    """Tablo 1 dışındaki tablolarda uzun alt faaliyet adlarını ilk iki noktaya kadar kısaltır
    (ör. E4: "Görevler ekranı ve birime aktarım: ..." → "Görevler ekranı ve birime aktarım")."""
    return [([x.split(": ")[0] if len(x) > 70 and ": " in x else x for x in hc], k) for hc, k in satirlar]


def kisaltma_notu():
    return "; ".join(f"{bas_harf(a)}: {a}" for a in EKIP)


def kritik_yol_metni(yol):
    return " – ".join(k for k in yol if k != "T")


def icerik(R: Rapor):
    o = OZET
    bas, bit = o["baslangic"], o["bitis"]
    sure, tampon, kritik = o["toplam_sure_is_gunu"], o["tampon_is_gunu"], o["kritik_yol_suresi_is_gunu"]
    toplam_butce, iscilik, diger = o["toplam_butce_tl"], o["iscilik_tl"], o["diger_tl"]
    api_tl = o.get("api_tl", 0.0)
    yedek_tl = o.get("yedek_api_tl_butce_disi", 0.0)
    saglayici = re.sub(r"\s*\(.*", "", o.get("api_saglayici_varsayilan", "yapay zekâ sağlayıcısı"))
    ucretsiz = "ücretsiz" in o.get("api_saglayici_varsayilan", "").lower()
    yedek_tam = o.get("api_saglayici_yedek", "")
    yedek_ad = re.sub(r"^Anthropic\s+", "", re.sub(r"\s*\(.*", "", yedek_tam))
    m_ym = re.search(r"\(([^)]*)\)", yedek_tam)
    yedek_model = m_ym.group(1) if m_ym else ""
    ana = o["ana_faaliyetler"]
    rapor_tarihi = dt.date.today().strftime("%d.%m.%Y")
    dk = o.get("degisiklik_kaydi", {})
    dk_ler = dk.get("degisiklikler", {})
    sayi_ad = {1: "bir", 2: "iki", 3: "üç", 4: "dört", 5: "beş", 6: "altı"}

    _, kpi_sut, kpi_satir, _ = md_tablo("tablo10-kpi")
    kpi = {h[0]: h for h, _ in kpi_satir}

    # ------------------------------------------------------------ kapak
    d = R.doc

    def kapak(metin, boyut, kalin=False, once=0.0, sonra=0.0, alti_cizili=False):
        p = d.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.line_spacing = 1.0
        pf.space_before = Pt(once)
        pf.space_after = Pt(sonra)
        r = p.add_run(metin)
        r.bold = kalin
        r.underline = alti_cizili
        r.font.size = Pt(boyut)
        return p

    kapak("İSTANBUL TEKNİK ÜNİVERSİTESİ İŞLETME ENSTİTÜSÜ", 14, True, once=62, alti_cizili=True)
    kapak(PROJE_ADI, 14, True, once=95)
    kapak("Proje Yönetimi", 16, True, once=62)
    kapak("Dönem Projesi", 14, True, once=17)
    for i, ad in enumerate(EKIP):
        kapak(ad, 12, once=14 if i == 0 else 15.3)
    kapak(f"Anabilim Dalı: {ANABILIM}", 12, True, once=105)
    kapak(f"Program: {PROGRAM}", 12, True, once=15.3)
    kapak(f"Proje Danışmanı: {DANISMAN}", 12, True, once=15.3)
    isaret = d.add_paragraph(style="Normal")

    # ------------------------------------------------------------ Giriş
    R.baslik1(None, "Giriş", yeni_sayfa=True)
    R.paragraf("Küçük ve orta büyüklükteki işletmeler, özellikle pastane, butik ve kuaför gibi esnaf işletmeleri, "
               "müşteri taleplerini WhatsApp, Instagram, telefon ve e-posta gibi dağınık kanallardan almaktadır. Bu "
               "dağınıklık siparişlerin gözden kaçmasına, müşteriye geç yanıt verilmesine ve tarih, adet, adres gibi "
               "bilgilerin eksik alınmasına yol açmaktadır. Talep sayısı arttıkça hangi müşterinin ne istediği ve "
               "hangi talebin hangi aşamada olduğu elle izlenemez hâle gelmektedir.")
    R.paragraf("Büyük dil modelleri, serbest metin hâlindeki müşteri mesajlarını sınıflandırma, mesajdaki bilgileri "
               "yapılandırılmış biçimde çıkarma ve işletmenin kurallarına uygun cevap taslağı hazırlama konusunda "
               "küçük işletmeler için erişilebilir bir imkân sunmaktadır. Bu proje, tek bir çekirdek yapay zekâ "
               "asistanının her işletme tarafından kod değiştirilmeden, yalnızca kendi katalog, kural ve üslup "
               "bilgileri girilerek uyarlanabildiği bir prototipin geliştirilmesini kapsamaktadır. Asistan cevabı "
               "yalnızca önerir; müşteriye giden her cevabı esnaf onaylar.")
    R.paragraf("Bu rapor kapsamında Esnaf Asistanı prototip geliştirme projesinin proje yönetimi çerçevesinde nasıl "
               "planlandığı, yürütüldüğü ve kontrol edildiği ele alınmaktadır. Proje ders süresince gerçekten "
               "yürütüldüğünden planlama bölümleri (1–13) proje planına, izleme ve tamamlanma bölümleri (14–17) ise "
               f"rapor tarihi olan {rapor_tarihi} itibarıyla tutulan kayıtlara dayanmaktadır. Henüz gerçekleşmemiş "
               f"değerler {DOLDUR} olarak işaretlenmiştir.")

    # ------------------------------------------------------------ 1
    R.baslik1(1, "Proje Yapılabilirliği", yeni_sayfa=True)
    R.baslik2("1.1", "Projeyi Neden Yapıyoruz?")
    R.paragraf("Esnaf işletmelerinde müşteri talepleri birden fazla kanaldan, düzensiz saatlerde ve serbest metin "
               "olarak gelmektedir. Talepleri kaydeden, sınıflandıran ve takip eden bir yapı bulunmadığından siparişler "
               "unutulmakta, eksik bilgiyle sipariş alınmakta ve müşteriye geç dönülmektedir. Genel amaçlı sohbet "
               "araçları ise işletmenin kendi ürün, fiyat ve kurallarını bilmediği için bu soruna doğrudan çözüm "
               "sunmamaktadır.")
    R.baslik2("1.2", "Gerekçeler Nelerdir?")
    R.paragraf("Büyük dil modelleri Türkçe serbest metinden talep türünü ve sipariş bilgilerini çıkarabilecek düzeye "
               "gelmiştir; bu proje söz konusu yeteneği ölçülebilir hedeflerle sınamaktadır. "
               + (f"{saglayici} API'si ücretsiz katmanda prototip ölçeğindeki kullanımı ücretsiz karşılamakta ve "
                  if ucretsiz else "Yapay zekâ API'sinin mesaj başına maliyeti düşüktür ve ")
               + "sunucu kurulumu gerektirmeden kullanılabilmektedir. Ekibin daha önce "
               "geliştirdiği yerel çalışan rapor sistemi mimarisi ve kaynak yönetimi sistemi arayüzü yeniden "
               "kullanılarak prototip kısa sürede geliştirilebilecektir.")
    R.baslik2("1.3", "Projenin Organizasyona Katma Değeri Nedir?")
    k5 = kpi.get("KPI-5", ["", "", "", "%50 daha hızlı"])[3]
    R.paragraf("Proje, esnafın tüm talepleri tek ekranda, türüne göre gruplanmış ve eksik bilgileri işaretlenmiş "
               f"olarak görmesini sağlar. Hedeflenen işleme süresi kazancı (asistanla {k5}) gerçekleşirse esnafın "
               "mesajlara ayırdığı zaman azalır ve sipariş kaçırma riski düşer. İşletme profili yaklaşımı sayesinde "
               "aynı çekirdek, kod değiştirilmeden farklı sektörlere uyarlanabilir. Proje ekibi için ise yapay zekâ "
               "destekli geliştirmenin süre ve maliyet tahminine etkisini ölçme imkânı sunar.")
    R.baslik2("1.4", "Projeyi Yapmalım mı?")
    R.paragraf(f"Projenin planlanan bütçesi {tl(toplam_butce)} TL'dir; bunun {tl(iscilik)} TL'si varsayımsal ücretle "
               f"hesaplanan ekip emeği, yalnızca {tl(diger)} TL'si "
               + ("kodlama asistanı aboneliği için yapılacak doğrudan harcamadır; yapay zekâ API'si ücretsiz katmanda "
                  "kullanıldığından API maliyeti planlanmamıştır. " if api_tl == 0 else
                  "yapay zekâ API kullanımı ve kodlama asistanı aboneliği için yapılacak doğrudan harcamadır. ")
               + "Teknik risk, mevcut sistemlerin yeniden kullanılması ve "
               "kapsamın beş ekranla sınırlandırılmasıyla düşürülmüştür. Kanal entegrasyonu ve gerçek işletmede pilot "
               "gibi dış onay gerektiren işler ikinci faza bırakılmıştır. Bu nedenlerle proje için yapılma kararı "
               "alınmıştır.")
    R.baslik2("1.5", "Yapmazsak Ne Eksik Kalır?")
    R.paragraf("Esnaf, talepleri dağınık kanallarda elle izlemeye devam eder; sipariş kaçırma, geç yanıt ve eksik "
               "bilgiyle sipariş alma sorunları sürer. Talep yönetimi, işletmeye özgü bilgiyi kullanamayan genel "
               "araçlarla sınırlı kalır. Yapay zekânın küçük işletme süreçlerine katkısını ölçülmüş verilerle gösterme "
               "fırsatı da değerlendirilmemiş olur.")

    # ------------------------------------------------------------ 2
    n_ig, n_iog = gereksinim_sayilari()
    R.baslik1(2, "Proje Amacı")
    R.baslik2("2.1", "Hangi İhtiyacı Karşılayacak?")
    R.paragraf("Proje, küçük işletmenin müşteri taleplerini tek yerde toplayan, her mesajı sipariş, soru, şikâyet, "
               "iade ve işletmeye özgü türlere ayıran, ürün, adet ve tarih gibi bilgileri çıkaran, eksik bilgiyi "
               "belirten ve işletmenin kurallarına ve üslubuna uygun cevap öneren bir asistan ihtiyacını "
               "karşılayacaktır. Yanıtlanan talebin işi (ör. sipariş hazırlığı), gerekli bilgiler tamamlandıktan sonra "
               "işletmenin ilgili birimine aktarılarak bitene kadar izlenir ve işin durumu müşteriye esnaf onayıyla "
               "bildirilir; böylece yanıt sonrası işler de unutulmaz. Asistanın davranışı; katalog, "
               "sık sorulan sorular, kurallar, talep türleri, birimler, konuşma tonu ve toplanacak bilgilerden oluşan "
               f"işletme profiliyle belirlenir. İhtiyaçlar {n_ig} işlevsel ve {n_iog} işlevsel olmayan gereksinim "
               "olarak tanımlanmıştır.")
    R.baslik2("2.2", "Beklentiler nelerdir?")

    def h(kod, yedek=""):
        """KPI hedefini düz metne çevirir: '≥ %85' → 'en az %85', '< 15 dk' → '15 dakikanın altında'."""
        x = kpi[kod][3] if kod in kpi else yedek
        x = re.sub(r"^≥\s*", "en az ", x)
        x = re.sub(r"^≤\s*", "en çok ", x)
        m = re.match(r"^<\s*(\d+)\s*dk$", x)
        return f"{m.group(1)} dakikanın altında" if m else x

    R.paragraf("Beklentiler ölçülebilir ve süreye bağlı hedefler olarak tanımlanmıştır: etiketli test setinde talep "
               f"sınıflandırma doğruluğunun {h('KPI-1')}, bilgi çıkarma doğruluğunun {h('KPI-2')} olması; yeni bir "
               f"işletme profilinin {h('KPI-3')} bir sürede ve {h('KPI-4')} kod değişikliğiyle kurulması; 20 mesajlık "
               f"deneyde asistanla işlemenin elle işlemeye göre {h('KPI-5')} olması"
               + (f"; yanıtlanıp birime aktarılmayan ve uyarı da almayan, yani gözden kaçan iş sayısının "
                  f"{h('KPI-8')} olması" if "KPI-8" in kpi else "")
               + f". Bu hedeflere {bit} tarihine "
               f"kadar ve {tl(toplam_butce)} TL planlanan bütçe içinde ulaşılması beklenmektedir.")

    # ------------------------------------------------------------ 3
    ts = test_seti_sayilari()
    R.baslik1(3, "Proje Kapsamı")
    R.baslik2("3.1", "Proje İçine Neler Girmektedir?")
    ts_metin = liste_ve(f"{k} için {v}" for k, v in ts.items())
    ekranlar = ekran_goruntuleri()
    R.paragraf("Proje; çekirdek yapay zekâ asistanının (talep sınıflandırma, bilgi çıkarma, eksik bilgi tespiti ve "
               "cevap önerisi), işletme profili modülünün ve beş ekranın (müşteri ekranı, gelen talepler, talep "
               "detayı, işletme profili, görevler) geliştirilmesini kapsar. Pastane ve butik olmak üzere iki hazır "
               f"işletme profili, etiketli test seti ({ts_metin} mesaj) ve doğruluk ile süre ölçümleri de kapsam "
               "içindedir. Demoda üçüncü bir işletme profili (kuaför) birimleriyle birlikte canlı olarak oluşturulur. "
               f"Asistan varsayılan olarak {saglayici} API'sini {'ücretsiz katmanda ' if ucretsiz else ''}kullanır; "
               f"model Admin ekranındaki listeden seçilir, {yedek_ad} ({yedek_model}) ise yedek sağlayıcı olarak "
               "kodda hazır tutulur.")
    surum, surum_tarihi = uygulama_surumu()
    R.paragraf("Sistemde müşteri mesajı talebe dönüşür; asistan talebi analiz eder, esnaf cevap önerisini düzenleyip "
               "onaylar. Talep, müşteriye cevap gönderildikten ve profilde o tür için zorunlu işaretlenen bilgiler (ör. "
               "siparişte teslim tarihi ve saati) alındıktan sonra türün varsayılan birimine (ör. üretim mutfağı) "
               "aktarılır; aktarım, cevabın onaylanmasının ardından önerilir. Zorunlu bilgisi eksik talep \"Bilgi "
               "bekleniyor: Saat\" gibi eksik alanın adıyla, cevaplanmış ancak aktarılmamış talep \"Aktarım "
               "bekliyor\" uyarısıyla izlenir.")
    sekil_ilk = len(R.sekiller) + 1
    sekil_son = len(R.sekiller) + len(ekranlar)
    sekil_ref = (f"şekil {sekil_ilk}–{sekil_son}{bulunma(sekil_son)}ki" if len(ekranlar) > 2 else
                 liste_ve(f"şekil {i}" for i in range(sekil_ilk, sekil_son + 1)) + bulunma(sekil_son) + "ki")
    R.paragraf("Görevler ekranı, birimlerin ve Bekliyor, Yapılıyor, Tamamlandı sütunlarının yer aldığı bir kanban "
               "panosudur; kartlar sürükle-bırakla sütunlar ve birimler arasında taşınır, son tarihi geçen işler "
               "\"Gecikti\" olarak işaretlenir. Görev başladığında ve talebin son görevi bittiğinde müşteriye \"siparişiniz "
               "hazırlanmaya başladı\" ve \"siparişiniz hazır\" gibi durum bildirimleri önerilir; bu metinler "
               "profilde talep türü başına tanımlanır, yapay zekâ kullanılmadan şablondan doldurulur ve yalnız esnaf "
               "onayıyla gönderilir. Birim eşlemesi ve bildirimler profilden geldiği için yapay zekâ çıktı şeması "
               "değişmemiştir."
               + (f" Anlatılan işleyiş prototipin {surum_tarihi} tarihli {surum} sürümüne aittir" if surum else "")
               + ((("; " if surum else " ") + f"{sekil_ref} görüntüler örnek verilerle test ortamında alınmış olup "
                   "ölçüm sonucu niteliği taşımamaktadır.") if ekranlar else ("." if surum else "")))
    yan = [e for e in ekranlar if e[0] != "ekran-gorevler"]
    if yan:
        R.sekiller_yan_yana(yan, toplam_cm=12.4)
    for anahtar, baslik, yol, _ in ekranlar:
        if anahtar == "ekran-gorevler":
            R.sekil(anahtar, baslik, yol, genislik_cm=13.5)
    R.baslik2("3.2", "Proje Kapsamına Giren Konu ve Alanlar")
    R.paragraf("Kapsama giren alanlar; yapay zekâ ile metin sınıflandırma ve bilgi çıkarma, yanıt sonrası işlerin "
               "birim bazlı takibi, yerel veri saklama "
               "(masaüstündeki klasörde tek veritabanı dosyası), arayüz tasarımı, test verisi hazırlama ve ölçüm, "
               "proje yönetimi belgeleri ile final raporu ve sunumudur. WhatsApp, Instagram ve e-posta entegrasyonu, "
               "sunucuya yayın ve çoklu kullanıcı, ödeme ve stok entegrasyonu, raporlama ekranları ve gerçek işletmede "
               "pilot uygulama kapsam dışıdır ve ikinci faza bırakılmıştır. Prototipte WhatsApp, benzer görünümlü bir "
               "müşteri ekranıyla simüle edilir. Uygulama Chrome veya Edge tarayıcısıyla macOS ve Windows'ta çalışır. "
               + ("Ücretsiz katmanda gönderilen istemler Google'ın ürün geliştirmesinde kullanılabildiğinden KVKK "
                  "gereği prototipte yalnızca uydurma veya anonimleştirilmiş müşteri mesajları ve işletme profilleri "
                  "kullanılır." if ucretsiz else
                  "KVKK gereği prototipte yalnızca uydurma veya anonimleştirilmiş müşteri mesajları kullanılır."))
    R.baslik2("3.3", "Başlangıç ve Bitiş Noktaları")
    R.paragraf(f"Proje {bas} tarihinde proje fikrinin netleştirilmesi ve sektör seçimiyle başlamaktadır. Prototipin "
               "test edilmesi, final sunumu ile demonun hazırlanması ve bu raporun tamamlanmasının ardından, "
               f"{tampon} iş günlük proje tamponu dahil {sure} iş günü sonunda, {bit} tarihinde proje "
               "tamamlanmaktadır.")

    # ------------------------------------------------------------ 4
    _, s1, r1, _ = md_tablo("tablo01-faaliyet-listesi")
    gruplar = [h_[2] for h_, k in r1 if k and not h_[0] and not h_[1]]
    asamalar = [g for g in gruplar if g.lower() != "tampon"]
    n_ana = sum(1 for h_, k in r1 if k and h_[1])
    n_alt = sum(1 for h_, k in r1 if not k)
    R.baslik1(4, "Proje Faaliyetleri")
    R.paragraf(f"Proje faaliyetleri, iş kırılım yapısına göre {liste_ve(g.lower() for g in asamalar)} olarak "
               f"{len(asamalar)} aşamaya ayrılmış; proje tamponu dahil {n_ana} ana faaliyet ve {n_alt} alt faaliyet "
               f"olarak {R_tref_next(R, 'deki')} gibi listelenmiştir.")
    R.tablo("faaliyet", "Faaliyet Listesi", s1, r1, [1.4, 1.2, 13.4], boyut=11, hizalar=["L", "L", "L"])

    # ------------------------------------------------------------ 5
    _, s2, r2, _ = md_tablo("tablo02-onculler")
    R.baslik1(5, "Faaliyetler Arası İlişkiler")
    R.paragraf(f"Faaliyetlerin birbirlerine göre öncüllük durumları alt faaliyet düzeyinde {R_tref_next(R)} "
               "verilmiştir. Kalın satırlar ana faaliyet düzeyindeki öncülleri göstermektedir. Raporun izleme ve sonuç "
               "bölümleri (R), planlama bölümleri (I) tamamlanmadan yazılamayacağı için R faaliyetinin öncüllerine I "
               "de eklenmiştir.")
    R.tablo("oncul", "Faaliyetler", s2, kisa_faaliyet(r2), [0.9, 1.1, 11.4, 2.6], boyut=11)

    # ------------------------------------------------------------ 6
    _, s3, r3, _ = md_tablo("tablo03-sureler")
    R.baslik1(6, "Faaliyet Süreleri")
    R.paragraf(f"Faaliyetlerin süreleri iş günü cinsinden {R_tref_next(R)} verilmiştir. Süreler, yazılım "
               "geliştirmenin yapay zekâ destekli kodlama araçlarıyla yapılacağı varsayımıyla planlanmıştır. Ana "
               "faaliyet süresi, paralel yürüyen alt faaliyetler toplanmadan, alt faaliyetlerin ağ üzerindeki toplam "
               "açıklığı olarak alınmıştır. Aynı işin yapay zekâ desteği olmadan klasik yöntemle (PERT) tahmini "
               f"{sayi(round(o['klasik_proje_suresi_is_gunu'], 1))} iş günü ve {tl(o['klasik_butce_tl'])} TL olup "
               "ekip onayı bekleyen bir varsayımdır; karşılaştırma Bölüm 17'de verilmiştir.")
    R.tablo("sure", "Faaliyet Süreleri", s3, kisa_faaliyet(r3), [1.2, 12.4, 2.4], boyut=11, hizalar=["L", "L", "C"])

    # ------------------------------------------------------------ 7
    _, s4, r4, _ = md_tablo("tablo04-zaman-hesabi")
    yollar = o["kritik_yollar"]
    R.baslik1(7, "Proje Zamanının Hesaplanması")
    R.paragraf(f"Proje toplam süresi, {tampon} iş günlük proje tamponu dahil {sure} iş günü olarak hesaplanmaktadır. "
               f"Tampon hariç {kritik} iş günü süren "
               + ("iki kritik yol bulunmaktadır: " + " ve ".join(kritik_yol_metni(y) for y in yollar)
                  if len(yollar) > 1 else "kritik yol " + kritik_yol_metni(yollar[0]))
               + ". Kritik yolların sonunda proje tamponu (T) yer almaktadır.")
    R.paragraf("Faaliyetlerin erken başlama, erken bitiş, geç başlama, geç bitiş ve toplam bollukları, projenin "
               f"başlangıç tarihi olan {bas} baz alınarak haftada 5 gün çalışma ile takvimlendirilmiştir; proje "
               f"süresince resmi tatil bulunmamaktadır. Proje zamanı hesaplaması {R_tref_next(R)} verilmiştir.")
    s4k = ["#", "Kod", "Erken Başlama", "Erken Bitiş", "Geç Başlama", "Geç Bitiş", "Toplam Bolluk",
           "Başlangıç Tarihi", "Bitiş Tarihi", "Kritik"]
    R.tablo("zaman", "Proje Zamanının Hesaplanması", s4k if len(s4k) == len(s4) else s4, r4,
            [0.8, 1.0, 1.5, 1.4, 1.5, 1.3, 1.4, 2.3, 2.3, 1.3], boyut=9, hizalar=["L"] * 10)

    # ------------------------------------------------------------ 8
    R.baslik1(8, "Proje Görsel Tasarımı")
    R.paragraf("Proje Gantt şeması aşağıdaki gibi oluşmaktadır. Kırmızı çubuklar kritik faaliyetleri, mavi çubuklar "
               "kritik olmayan faaliyetleri, gri çizgiler toplam bolluğu, taralı alan ise proje tamponunu "
               "göstermektedir.")
    R.sekil("gantt", "Proje Görsel Tasarımı", SEK / "gantt.png", genislik_cm=15.5)

    # ------------------------------------------------------------ 9
    _, s5, r5, _ = md_tablo("tablo05-is-gucu")
    is_sutun = sutun(s5, "İş Gücü")
    # kritik iş gücü kaynağı: kritik ana faaliyetlerin tüm alt faaliyetlerinde görev alan kişi
    kritik_ana = [k for k, v in ana.items() if v["tb"] == 0 and k != "T"]
    alt_satir = {}
    mevcut = None
    for hc, k in r5:
        if k and hc[1]:
            mevcut = hc[1]
        elif not k and mevcut:
            alt_satir.setdefault(mevcut, []).append(hc[is_sutun])
    kisi_faal = {}
    for kisi in EKIP:
        kisi_faal[kisi] = [k for k in kritik_ana if alt_satir.get(k) and all(kisi in x for x in alt_satir[k])]
    kritik_kisi = max(EKIP, key=lambda x: len(kisi_faal[x]))
    adam = o.get("adam_saat", {})
    toplam_saat = sum(adam.values())
    R.baslik1(9, "Proje İş Gücü Planlanması")
    R.paragraf(f"Proje ekibi {liste_ve(EKIP)}'dan oluşmaktadır; ekipte unvan ayrımı yoktur ve işler faaliyet "
               f"bazında kişilere atanmıştır. Faaliyetlere göre iş gücü dağılımı {R_tref_next(R)} gösterilmektedir; "
               "parantez içindeki yüzdeler kişinin 8 saatlik iş gününün ilgili faaliyete ayrılan payıdır. Kritik iş "
               f"gücü kaynağı, kritik yoldaki {liste_ve(kisi_faal[kritik_kisi])} faaliyetlerinin tüm alt "
               f"faaliyetlerinde görev alan ve yazılım geliştirme işlerini yürüten {kritik_kisi}'dir. Toplam planlanan "
               f"iş gücü {sayi(toplam_saat)} adam-saattir ("
               + ", ".join(f"{k} {sayi(v)}" for k, v in adam.items()) + " adam-saat). Tablolarda ekip üyeleri baş "
               f"harfleriyle gösterilmiştir ({kisaltma_notu()}).")
    R.tablo("isgucu", "Proje İş Gücünün Planlanması", s5, kisa_faaliyet(kisalt(r5)), [0.8, 1.0, 9.0, 4.4, 1.4], boyut=9,
            hizalar=["L", "L", "L", "L", "C"])
    _, s5b, r5b, n5b = md_tablo("tablo05b-raci")
    R.paragraf(f"Faaliyetlerin sorumluluk dağılımı {R_tref_next(R)} RACI matrisi ile verilmiştir. R yapan, A hesap "
               "veren ve onaylayan, C danışılan, I bilgilendirilen kişiyi göstermektedir; her faaliyette tek bir "
               "hesap veren bulunmaktadır.")
    gen5b = [1.0, 6.4] + [2.9] * (len(s5b) - 2)
    R.tablo("raci", "Sorumluluk Dağılımı (RACI) Matrisi", s5b, r5b, gen5b, boyut=10,
            hizalar=["L", "L"] + ["C"] * (len(s5b) - 2))

    # ------------------------------------------------------------ 10
    _, s6, r6, _ = md_tablo("tablo06-kaynak-plani")
    _, s6b, r6b, _ = md_tablo("tablo06b-kaynak-listesi")
    R.baslik1(10, "Proje Kaynak Planlaması")
    R.paragraf("Proje kapsamında fiziksel makine yerine yazılım, veri ve bulut hizmeti kaynakları kullanılmaktadır. "
               "Ekip üyelerinin bilgisayarları, ekibin daha önce geliştirdiği Rapor Sistemi (mimari ve veri saklama) "
               "ve Kaynak Yönetimi Sistemi (arayüz) kodları ile tarayıcılar ek maliyet oluşturmamaktadır. "
               + (f"Yapay zekâ API'si olarak {saglayici} ücretsiz katmanda kullanıldığından para harcaması gerektiren "
                  "tek kaynak yapay zekâ kodlama asistanı aboneliğidir; "
                  f"{yedek_ad} API'si yalnız {saglayici} kullanılamazsa devreye girecek yedek kaynaktır. "
                  + (f"Sağlayıcı seçiminin yapıldığı Admin ekranı {R_sref_next(R)} verilmiştir. " if ekran_admin() else "")
                  if ucretsiz else
                  "Para harcaması gerektiren kaynaklar yapay zekâ API kullanımı ve kodlama asistanı aboneliğidir. ")
               + "Yalnız bilgisayar, ofis yazılımı, Python ortamı ve test verisi kullanan faaliyetler dışındaki "
               f"faaliyet ve kaynak eşleştirmesi {R_tref_next(R)}, kaynak listesi {R_tref_next(R, ofset=1)} "
               "verilmiştir.")
    i_kay = sutun(s6, "Kaynak")
    sade = {"bilgisayarlar", "word/powerpoint/excel", "python ortamı", "test verisi"}
    r6f = [(h_, k) for h_, k in r6 if {x.strip().lower() for x in h_[i_kay].split(",")} - sade]
    R.tablo("kaynak", "Proje Kaynak Planlaması", s6, kisa_faaliyet(r6f), [0.8, 1.0, 7.2, 7.0], boyut=9)
    admin = ekran_admin()
    if admin and ucretsiz:
        R.sekil("admin", "Admin Ekranı: Yapay Zekâ Sağlayıcısı Seçimi", admin, genislik_cm=9.5)
    i_k = [sutun(s6b, x) for x in ("Kod", "Kaynak", "Tür", "Sağlanma", "Maliyet")]
    R.tablo("kaynaklistesi", "Kaynak Listesi", [s6b[i] for i in i_k],
            [([h_[i].split("; ")[0] if i == i_k[-1] else h_[i] for i in i_k], k) for h_, k in r6b],
            [1.0, 7.0, 2.6, 2.8, 2.6], boyut=10)

    # ------------------------------------------------------------ 11
    _, s7, r7, _ = md_tablo("tablo07-butce-haftalik")
    _, s7b, r7b, _ = md_tablo("tablo07b-butce-faaliyet")
    s7c, r7c = csv_tablo("tablo07c-api-maliyeti")
    api = {r[0]: r[1] for r in r7c}
    s11, r11 = csv_tablo("tablo11-varsayimlar")
    ucret = next((r[1] for r in r11 if r[0].lower().startswith("saatlik ücret")), "")
    m_u = re.search(r"([\d.]+)\s*TL/saat", ucret)
    ucret_metin = (f"tüm ekip üyeleri için {m_u.group(1)} TL/saat" if m_u and "her ekip" in ucret.lower()
                   else re.sub(r"\s*\([^)]*\)", "", ucret).rstrip("."))
    R.baslik1(11, "Proje Bütçe Planlaması")
    R.paragraf("Proje bütçesi, faaliyetlerin adam-saatleri ile varsayımsal saatlik ücretin çarpımı olan işçilik ile "
               "yapay zekâ API kullanımı ve kodlama asistanı aboneliğinden oluşan diğer maliyetler toplamı olarak "
               f"hesaplanmış ve haftalık olarak planlanmıştır. "
               + (f"03.12.2026'daki {sayi_ad.get(len(dk_ler), str(len(dk_ler)))} plan değişikliğinden sonra (Bölüm 16) "
                  + "planlanan" if dk_ler else "Planlanan")
               + f" toplam bütçe {tl(toplam_butce)} TL olup bunun "
               f"{tl(iscilik)} TL'si işçilik, {tl(diger)} TL'si diğer maliyettir. "
               + (f"{saglayici} ücretsiz katmanda kullanıldığından API maliyeti {tl(api_tl)} TL'dir; {saglayici} "
                  f"kullanılamaz ve planlanan {o['api_cagri']} çağrının tümü {yedek_ad} ile yapılırsa oluşacak "
                  f"{tl(yedek_tl)} TL yedek bütçe olarak ayrılmış, toplama eklenmemiştir. " if ucretsiz else
                  f"API maliyeti {o['api_cagri']} çağrı ve çağrı başına {api.get('Çağrı başına girdi', '')} girdi ile "
                  f"{api.get('Çağrı başına çıktı', '')} çıktı varsayımıyla {tl(api_tl)} TL hesaplanmıştır. ")
               + f"Saatlik ücret ({ucret_metin}) ve dolar "
               f"kuru (1 USD = {tl(o['usd_tl_varsayim'], 2)} TL) varsayımdır. Bütçe planlaması {R_tref_next(R)} "
               "verilmiştir.")
    R.tablo("butce", "Proje Bütçe Planlaması", s7, r7, [1.7, 3.6, 1.2, 2.5, 2.4, 2.4, 2.4], boyut=10,
            hizalar=["L", "L", "C", "R", "R", "R", "R"])
    R.sekil("butce", "Proje Bütçe Planlaması", SEK / "butce.png", genislik_cm=9.0)

    # ------------------------------------------------------------ 12
    s8, r8 = csv_tablo("tablo08-dengeleme-yuk")
    _, s8b, r8b, _ = md_tablo("tablo08b-dengeleme-degisiklikleri")
    asim = {}
    for ci, ad in enumerate(s8):
        m = re.match(r"(.+?) öncesi", ad)
        if m:
            gunler = [r[0] for r in r8 if float(r[ci].replace(",", ".") or 0) > 8]
            if gunler:
                asim[m.group(1)] = gunler
    i_ks = sutun(s8b, "Kaydırma")
    i_once, i_sonra = sutun(s8b, "Öncesi"), sutun(s8b, "Sonrası")
    kaydirma = {}  # kayma günü → [alt faaliyetler]
    for h_, _ in r8b:
        if h_[i_ks] not in ("0", "", "—"):
            kaydirma.setdefault(h_[i_ks], []).append(h_[0])
    devredilen = [h_[0] for h_, _ in r8b if h_[i_once] != h_[i_sonra]]

    def kod_araligi(kodlar):
        return f"{kodlar[0]}–{kodlar[-1]}" if len(kodlar) > 2 else liste_ve(kodlar)

    def kaydirma_metni():
        parcalar = [f"{kod_araligi(k)} alt faaliyet{'leri' if len(k) > 1 else 'i'} {g} gün"
                    for g, k in sorted(kaydirma.items(), key=lambda x: -len(x[1]))]
        return ", ".join(parcalar) + " bolluk içinde ileri kaydırılmıştır. "
    R.baslik1(12, "Proje Dengeleme ve Düzgünleştirme")
    asim_metin = "; ".join(f"{k} için {', '.join(v)}. günlerde" for k, v in asim.items())
    R.paragraf("Proje, tek kişinin yürüttüğü yazılım geliştirme işlerine bağlı ve kritik yolu gecikmeye duyarlı bir "
               "projedir. "
               + (f"Erken başlama programında {asim_metin} günlük 8 saatlik kapasite aşılmaktadır. " if asim else "")
               + "Bu yığılmayı gidermek için kritik yol dışındaki işlerde "
               + (f"{liste_ve(devredilen)} alt faaliyetlerindeki paylar diğer ekip üyelerine devredilmiş, " if devredilen else "")
               + (kaydirma_metni() if kaydirma else "")
               + "Toplam iş içeriği korunmuş, proje süresi değişmemiştir. Proje tamponu kritik zincir yaklaşımıyla "
               "faaliyetlere dağıtılmamış, proje sonunda tek blok olarak tutulmuştur. Dengeleme değişiklikleri "
               f"{R_tref_next(R)} verilmiştir.")
    i8 = [sutun(s8b, x) for x in ("Kod", "Faaliyet", "Öncesi", "Sonrası", "Kaydırma", "Başlangıç", "Kalan")]
    s8k = ["Kod", "Faaliyet", "Öncesi iş gücü", "Sonrası iş gücü", "Kayma (gün)", "Başlangıç", "Kalan bolluk (gün)"]
    R.tablo("dengeleme", "Dengeleme ve Düzgünleştirme Değişiklikleri", s8k if len(i8) == len(s8k) else [s8b[i] for i in i8],
            kisa_faaliyet(kisalt([([h_[i] for i in i8], k) for h_, k in r8b])), [1.0, 4.8, 2.7, 2.7, 1.45, 2.6, 1.45], boyut=9,
            hizalar=["L", "L", "L", "L", "C", "L", "C"])

    # ------------------------------------------------------------ 13
    _, s10b, r10b, _ = md_tablo("tablo10b-basari-kriterleri")
    R.baslik1(13, "Proje Performansının Tanımlanması")
    R.paragraf("Proje, esnafın müşteri taleplerini tek ekranda yönetmesini sağlayan, işletmeye göre kod "
               "değiştirmeden uyarlanabilen ve ölçülen doğruluk hedeflerini karşılayan çalışır bir prototip "
               "geliştirmeyi hedeflemektedir.")
    grup = {}
    son = None
    for hc, _ in r10b:
        if hc[0]:
            son = hc[0]
        grup.setdefault(son, []).append(hc[1])
    girisler = {"Proje başarısı": "Proje başarısı {n} ana başlık altında ele alınmıştır:",
                "Proje etkinliği": "Proje etkinliği için ise izlenen kriterler:",
                "Proje verimliliği": "Proje verimliliği takibi için ise takip edilen başlıklar:"}
    for g, ogeler in grup.items():
        R.madde(girisler.get(g, g + ":").format(n=len(ogeler)), 1)
        for x in ogeler:
            R.madde(x, 2)
    R.madde("Proje gösterge ve hedefleri:", 1)
    # örnek rapordaki gibi süre ve bütçe kullanım göstergeleri madde olarak; prototip göstergeleri tabloda
    ozel_kpi = [k for k in ("KPI-6", "KPI-7") if k in kpi]
    for kod in ozel_kpi:
        R.madde(f"{kpi[kod][1]}: {kpi[kod][3]}", 2)
    diger_kpi = [k for k in kpi if k not in ozel_kpi]
    if diger_kpi:
        R.madde(f"Prototip göstergeleri: {R_tref_next(R)} verilen hedefler", 2)
    R.paragraf(f"Göstergelerin ölçüm yöntemleri {R_tref_next(R)} verilmiştir. Doğruluk göstergeleri etiketli test seti "
               "üzerinde, uygulamanın test ölçümü ekranıyla, süre göstergeleri kronometreyle, süre ve bütçe kullanım "
               "göstergeleri ise zaman kaydından ölçülecektir. Doğruluk yalnız API hatası almayan örnekler üzerinden "
               "hesaplanmakta, hatalı örnekler ayrıca sayılmakta ve yalnız yarıda kalmamış (kısmi olmayan) ölçümler "
               "nihai sonuç olarak kabul edilmektedir."
               + (" Ücretsiz katmanın istek sınırı nedeniyle ölçüm istekleri hız sınırıyla gönderilmektedir."
                  if ucretsiz else ""))
    i10 = [sutun(kpi_sut, x) for x in ("Kod", "Gösterge", "Nasıl", "Hedef")]
    R.tablo("kpi", "Proje Performans Göstergeleri", [kpi_sut[i] for i in i10],
            [([re.sub(r"\s*\(yanıtlanıp.*\)$", "", h_[i]) if i == i10[1] else h_[i] for i in i10], k)
             for h_, k in kpi_satir], [1.5, 5.0, 7.0, 2.5], boyut=9,
            hizalar=["L", "L", "L", "C"])

    # ------------------------------------------------------------ 14
    n_kayit, kayit_saat, n_acik = zaman_kaydi_ozeti()
    _, s4b, r4b, _ = md_tablo("tablo04b-zaman-hesabi-ana")
    ana_bas = {h_[0]: h_[sutun(s4b, "Başlangıç")] for h_, _ in r4b}
    i_bas_deng = next((h_[sutun(s8b, "Başlangıç")].split("→")[-1].strip() for h_, _ in r8b if h_[0] == "I1"),
                      ana_bas.get("I", ""))
    R.baslik1(14, "Projenin İzlenmesi")
    R.paragraf("Proje ilerlemesi, her ekip üyesinin iş günü sonunda girdiği zaman kaydı ve haftalık durum "
               "raporlarıyla izlenmektedir. Planlanan değer (PV), kazanılmış değer (EV) ve gerçekleşen maliyet (AC) bu "
               "kayıtlardan hesaplanarak S-eğrisi ile zaman (SPI) ve maliyet (CPI) performans endeksleri "
               "üretilmektedir.")
    e4_bas = next((h_[sutun(s8b, "Başlangıç")].split("→")[-1].strip() for h_, _ in r8b if h_[0] == "E4"),
                  ana_bas.get("E", ""))
    def gun(x):
        return dt.datetime.strptime(x.strip(), "%d.%m.%Y").date()
    bugun = gun(rapor_tarihi)
    hafta_no = 1
    for h_, _ in r7:
        if h_[0].endswith("hafta") and gun(h_[1].split("–")[0]) <= bugun:
            hafta_no = int(re.match(r"(\d+)", h_[0]).group(1))
    hafta_ad = {1: "birinci", 2: "ikinci", 3: "üçüncü", 4: "dördüncü"}.get(hafta_no, f"{hafta_no}.")
    son_surum = (f" {tarihte(surum_tarihi)} birime aktarım koşulları ve müşteri durum bildirimleri eklenmiş, "
                 f"uygulama {surum} sürümüne getirilmiştir (Bölüm 16)." if surum and surum_tarihi != "03.12.2026" else "")
    R.paragraf(f"Rapor tarihi ({rapor_tarihi}) itibarıyla proje {hafta_ad} haftasındadır. A faaliyeti kapsamında "
               "01–02.12.2026'da proje konusu, kapsam ve mimari kararlar alınmış; planda "
               f"{tarihte(ana_bas.get('C', ''))} başlaması öngörülen çekirdek asistan geliştirmesi (C) ile dengelenmiş "
               f"planda {tarihte(i_bas_deng)} başlaması öngörülen proje yönetimi belgeleri (I), yapay zekâ destekli "
               "geliştirme araçlarıyla paralel çalışılarak 02.12.2026'da başlamıştır. "
               + (f"03.12.2026'da {sayi_ad.get(len(dk_ler), str(len(dk_ler)))} plan değişikliği yapılmış, "
                  f"dengelenmiş planda {tarihte(e4_bas)} başlaması öngörülen E4 alt faaliyetinin geliştirmesi aynı akşam "
                  "yapay zekâ desteğiyle yapılarak otomatik kontrollerden geçmiştir." + son_surum + " "
                  if len(dk_ler) >= 2 else "")
               + ((f"Zaman kaydında {n_acik} faaliyet satırı açılmış, ancak kişi ve saatler henüz girilmediğinden "
                   if n_acik else "Ekip üyelerinin harcadığı saatler henüz zaman kaydına girilmediğinden ")
                  + f"kazanılmış değer hesaplanamamıştır; S-eğrisinde (şekil {len(R.sekiller) + 1}) yalnızca "
                  f"planlanan değer gösterilmekte, hafta sonu değerleri {R_tref_next(R)} verilmektedir."
                  if n_kayit == 0 else
                  f"Zaman kaydına {n_kayit} satırda toplam {sayi(kayit_saat)} saat girilmiştir. Planlanan ve "
                  f"gerçekleşen ilerleme {R_sref_next(R)}, hafta sonu değerleri {R_tref_next(R)} verilmiştir."))
    R.sekil("segrisi", "Projenin İzlenmesi", SEK / "s-egrisi.png", genislik_cm=9.5)
    s13, r13 = csv_tablo("tablo13-kazanilmis-deger")
    i13 = [sutun(s13, x) for x in ("Gün", "Tarih", "PV kümülatif", "Planlanan", "EV", "AC", "SPI", "CPI")]
    hafta_sonlari = {h_[1].split("–")[-1].strip() for h_, _ in r7 if h_[0].endswith("hafta")}
    r13s = []
    for r in r13:
        if r[i13[1]] not in hafta_sonlari:
            continue
        hc = [r[i] for i in i13]
        hc = [x if x.strip() else DOLDUR for x in hc]
        r13s.append((hc, False))
    s13k = ["Gün", "Tarih", "PV kümülatif, TL", "İlerleme (plan)", "EV kümülatif, TL", "AC kümülatif, TL", "SPI", "CPI"]
    R.tablo("ilerleme", "Planlanan ve Gerçekleşen İlerleme (Hafta Sonları)", s13k, r13s,
            [1.1, 1.85, 1.95, 1.75, 2.35, 2.35, 2.35, 2.35], boyut=9, hizalar=["C", "L", "R", "C", "C", "C", "C", "C"])

    # ------------------------------------------------------------ 15
    raporlar = durum_raporlari()
    R.baslik1(15, "Proje İlerlemesinin Raporlanması")
    R.paragraf("Proje ilerlemesi her hafta sonunda haftalık durum raporuyla raporlanmaktadır. Rapor; haftanın planı, "
               "gerçekleşen işler ve adam-saatler, PV, EV, AC, SPI ve CPI göstergeleri, sorunlar ve sapmalar, alınan "
               "kararlar, riskler ve gelecek haftanın planından oluşmaktadır. Raporların durumu "
               f"{R_tref_next(R)} verilmiştir.")
    rap_satir = []
    for h_, k in r7:
        if not h_[0].endswith("hafta"):
            continue
        no = int(re.match(r"(\d+)", h_[0]).group(1))
        metin = raporlar.get(no)
        if metin:
            ara = re.search(r"Ara güncelleme:\*\*\s*([0-9.]+)", metin)
            tarih = re.search(r"Rapor tarihi:\*\*\s*([^·\n]+)", metin)
            tarih_d = tarih.group(1).strip() if tarih else ""
            durum = ("Hafta sonu raporu " + (DOLDUR if "doldurulacak" in tarih_d else tarih_d)
                     + (f"; ara güncelleme {ara.group(1).rstrip('.')}" if ara else ""))
        elif no == len([x for x in r7 if x[0][0].endswith("hafta")]) and h_[2] == "1":
            durum = "Tampon günü; ayrı rapor yok, 3. hafta raporuna eklenir"
        else:
            durum = DOLDUR
        rap_satir.append(([h_[0], h_[1], durum], False))
    R.tablo("raporlar", "Haftalık Durum Raporları", ["Hafta", "Dönem", "Durum"], rap_satir, [2.0, 4.6, 9.4],
            boyut=10)

    # ------------------------------------------------------------ 16
    _, s12, r12, _ = md_tablo("tablo12-risk-kaydi")
    i_puan = sutun(s12, "Puan")
    en_yuksek = max(int(h_[i_puan]) for h_, _ in r12)
    def risk_adi(x):
        x = re.sub(r"\s*\([^)]*\)", "", x).split(":")[0].strip()
        ozel = ("Gemini", "Claude", "Google", "KVKK", "API")
        return x if x.startswith(ozel) else x[:1].lower() + x[1:]
    yuksekler = [risk_adi(h_[1]) for h_, _ in r12 if int(h_[i_puan]) == en_yuksek]
    i_tb = ana.get("I", {}).get("tb", "")
    R.baslik1(16, "Proje Güncelleştirilmesi")
    R.paragraf("Sapmalar zaman kaydı ve durum raporlarıyla tespit edilmektedir. Plan değişiklikleri gerekçesiyle "
               "karar kaydına yazılmakta, plan verisine işlenmekte, kritik yol hesabı ve Gantt şeması betikle yeniden "
               "üretilmekte, bütçe, risk kaydı ve göstergeler güncellenmektedir. Proje tamponunu tüketecek bir "
               f"değişiklik ekip onayı olmadan alınmamaktadır; kullanılan tampon {DOLDUR} / {tampon} iş günüdür.")
    _, s14, r14, n14 = md_tablo("tablo14-degisiklik-kaydi")
    i14 = {x: sutun(s14, x) for x in ("No", "Tarih", "Değişiklik", "Neden", "Süre etkisi")}
    plan_degisiklik = [h_ for h_, _ in r14 if h_[i14["Tarih"]].strip()]

    def ilk(x):
        """İlk cümle ('ör. ' kısaltmasında bölmez)."""
        return re.split(r"(?<!ör)(?<=[a-zçğıöşü)])\. ", x.strip(), maxsplit=1)[0].rstrip(".")

    def dg(no):
        return dk_ler.get(str(no), {})

    def butce_metni(no):
        d = dg(no)
        return f"{tl(d['onceki_toplam_tl'])} TL'den {tl(d['yeni_toplam_tl'])} TL'ye" if d else ""

    duyarli = {}
    for n in n14:
        m = re.match(r"Değişiklik (\d+) duyarlılık", n)
        if m:
            duyarli[m.group(1)] = re.findall(r"([A-Z]\d) \(bolluk 0\)", n)

    # PROJE_OZETI karar kaydındaki 10.12.2026 kapsam ayrıntılandırması (plan verisine işlenmedi; bütçe ve plan aynı)
    ayrinti = "Birime aktarım koşulları" in (KOK / "PROJE_OZETI.md").read_text(encoding="utf-8")
    n_deg = 2 + len(plan_degisiklik) + (1 if ayrinti else 0)
    R.paragraf(f"Rapor tarihine kadar kaydedilen {sayi_ad.get(n_deg, str(n_deg))} değişiklik {R_tref_next(R)} "
               "verilmiştir. İlki, planlama bölümleri bitmeden izleme bölümleri yazılamayacağı için R'nin öncülüne "
               f"I'nın eklenmesidir; böylece I'nın bolluğu {i_tb} gün olmuş ve R ikinci kritik yola girmiştir. "
               "İkincisi, C ve I faaliyetlerinin plandan önce başlamasıdır; planın gerçekleşen başlangıçlara göre "
               "yeniden temellendirilmesi ekip kararına bırakılmıştır.")
    degisiklik = [
        (["02.12.2026", "R faaliyetinin öncülü G yerine G, I olarak düzeltildi",
          "Planlama bölümleri (I) bitmeden izleme ve sonuç bölümleri (R) yazılamaz",
          f"I bolluğu {i_tb} gün; R ikinci kritik yolda; proje süresi değişmedi"], False),
        (["02.12.2026", f"C ({ana_bas.get('C', '')} yerine) ve I ({i_bas_deng} yerine) 02.12.2026'da başladı",
          "Yapay zekâ destekli araçlarla paralel çalışma", f"Olumlu sapma; yeniden temellendirme kararı {DOLDUR}"], False),
    ]
    sira_ad = {1: "Üçüncüsü", 2: "Dördüncüsü", 3: "Beşincisi", 4: "Altıncısı"}
    for h_ in plan_degisiklik:
        no = h_[i14["No"]].strip()
        d = dg(no)
        sabit = "süre ve kritik yol " + ("değişmedi" if d.get("kritik_yol_degismedi") else "değişti")
        m_alt = re.search(r"Yeni alt faaliyet (\w+) \([^;]*; (\d+) gün, [^=]*= (\d+) adam-saat", h_[i14["Süre etkisi"]])
        if m_alt:
            fark = d.get("fark_tl", 0)
            oran = sayi(round(100 * fark / d["onceki_toplam_tl"], 2)) if d else ""
            etki = (f"{m_alt.group(1)} eklendi ({m_alt.group(2)} gün, {m_alt.group(3)} adam-saat); bütçe "
                    f"{tl(d['onceki_toplam_tl'])} → {tl(d['yeni_toplam_tl'])} TL (+{tl(fark)} TL); {sabit}, "
                    "tampon kullanılmadı")
            kritik_ek = duyarli.get(no, [])
            R.paragraf(f"{sira_ad.get(int(no), 'Sonraki')}, aynı akşam yapılan kapsam eklemesidir: yanıtlanan talebin "
                       "ilgili birime aktarılabilmesi ve yanıt sonrası işlerin unutulmaması için işletme profiline "
                       "birimler, beşinci ekran olarak Görevler panosu ve talep durumlarına \"İşlemde\" eklenmiştir. "
                       f"Plan verisine E2 ve E3'e paralel {m_alt.group(2)} günlük {m_alt.group(1)} alt faaliyeti "
                       f"({m_alt.group(3)} adam-saat), kayda gözden kaçan iş göstergesi (KPI-8) ve demo süresi riski "
                       "(R20) eklenmiştir. E'nin süresi 2 gün kaldığından proje süresi ve kritik yol değişmemiş, tampon "
                       f"kullanılmamış; bütçe {butce_metni(no)} çıkmıştır (+{tl(fark)} TL, %{oran}).")
        else:
            etki = (f"Bütçe {tl(d['onceki_toplam_tl'])} → {tl(d['yeni_toplam_tl'])} TL; yedek "
                    f"{tl(dk.get('yedek_api_tl', yedek_tl))} TL toplam dışı; {sabit}") if d else ""
            kritik_ek = duyarli.get(no, [])
            R.paragraf(f"{sira_ad.get(int(no), 'Sonraki')}, {h_[i14['Tarih']]} tarihinde yapay zekâ sağlayıcısının "
                       f"seçilebilir yapılmasıdır; varsayılan sağlayıcı ücretsiz katmanıyla {saglayici} olmuş, "
                       f"{yedek_ad} yedekte bırakılmıştır. Planlanan bütçe {butce_metni(no)} düşmüş, {yedek_ad}'a "
                       f"geçiş için ayrılan {tl(dk.get('yedek_api_tl', yedek_tl))} TL yedek bütçe toplama "
                       "eklenmemiştir; ek iş mevcut süreler içinde karşılandığından proje süresi ve kritik yol "
                       + ("değişmemiştir" if d.get("kritik_yol_degismedi") else "yeniden hesaplanmıştır")
                       + ".")
        degisiklik.append(([h_[i14["Tarih"]], ilk(h_[i14["Değişiklik"]]), ilk(h_[i14["Neden"]]), etki], False))
    if ayrinti:
        no = len(plan_degisiklik) + 1
        R.paragraf(f"{sira_ad.get(no, 'Sonraki')}, 10.12.2026 tarihli kapsam ayrıntılandırmasıdır. Talep artık yalnız "
                   "müşteriye cevap gönderildikten ve zorunlu bilgiler alındıktan sonra birime aktarılmakta; görev "
                   "başladığında ve talebin son görevi bittiğinde müşteriye esnaf onayıyla durum bildirimi "
                   "gönderilmektedir. Standart bilgi "
                   "alanlarının silinemez yapılması ve aynı bilgi için açılan alanların bunlarla birleştirilmesi, testte "
                   "bulunan bir kusurun düzeltmesidir: yapay zekâ \"1 adet\" bilgisini standart adet alanına yazmış, "
                   "ayrıca zorunlu tanımlanan \"miktar\" alanı boş kaldığı için sipariş birime aktarılamamıştır. Plan "
                   "verisine yeni faaliyet eklenmemiş, bütçe ve kritik yol değiştirilmemiştir; ek işin maliyet etkisi "
                   f"zaman kaydından hesaplanacaktır: {DOLDUR}.")
        degisiklik.append((["10.12.2026", "Kapsam ayrıntılandırması: aktarım koşulları, standart bilgi alanları, "
                            "müşteri durum bildirimleri",
                            "Eksik bilgiyle hazırlığa başlanmaması; testte bulunan alan kusuru; müşteriye iş durumunun "
                            "bildirilmesi",
                            f"Plan, bütçe ve kritik yol değiştirilmedi; maliyet etkisi {DOLDUR}"], False))
    R.tablo("degisiklik", "Değişiklik ve Düzeltici Önlem Kaydı", ["Tarih", "Değişiklik", "Gerekçe", "Etki"],
            degisiklik, [2.1, 4.7, 4.6, 4.6], boyut=9, bolunebilir=True)
    esik = 12  # "Yüksek" düzey (puan 12 ve üzeri)
    r12f = [(h_, k) for h_, k in r12 if int(h_[i_puan]) >= esik]
    _, _, _, n12 = md_tablo("tablo12-risk-kaydi")
    i_rk = sutun(s12, "Kaynak")
    i_onlem, i_durum = sutun(s12, "Önlem"), sutun(s12, "Durum")
    i_sg = sutun(s12, "Son güncelleme")
    risk_guncel = max((h_[i_sg] for h_, _ in r12 if re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", h_[i_sg].strip())),
                      key=lambda x: dt.datetime.strptime(x.strip(), "%d.%m.%Y"), default=DOLDUR)
    yeni_r = sorted(h_[0] for h_, _ in r12 if re.search(r"eklendi \(\d", h_[i_rk].lower()))
    kapsam_r = [k for k in yeni_r if any(n.startswith(k) and "Plan değişikliği 2" in n for n in n12)]
    sag_r = [k for k in yeni_r if k not in kapsam_r]
    r06 = next((h_ for h_, _ in r12 if h_[0] == "R06"), None)
    dondurma = ""
    if r06:
        tarihler = re.findall(r"\d{2}\.\d{2}\.\d{4}", r06[i_onlem])
        gerceklesti = r06[i_durum].lower().startswith("gerçekleşti")
        oneri = "onayı bekliyor" in r06[i_onlem].lower()
        dondurma = ((f"Kapsam kayması riski (R06) 03.12.2026'da gerçekleşmiş ve değişiklik kontrolüyle ele "
                     "alınmıştır. " if gerceklesti else "")
                    + (f"Yapay zekâ çıktı şemasını veya ölçümü değiştiren eklemelerin {tarihler[0]}, yeni ekran "
                       f"veya özelliklerin {tarihler[1]} tarihlerinden sonra alınmaması (kapsam dondurma) "
                       + ("öneri olarak ekip kararını beklemektedir. " if oneri else "kararlaştırılmıştır. ")
                       if len(tarihler) >= 2 else ""))
    R.paragraf(f"Projede {len(r12)} risk tanımlanmış ve 5'li olasılık ve etki ölçeğiyle puanlanmıştır; risk kaydının "
               f"son güncellemesi {risk_guncel} tarihlidir. "
               + (f"Sağlayıcı değişikliğiyle {kod_araligi(sag_r)}, kapsam eklemesiyle {liste_ve(kapsam_r)} "
                  "(demo süresinin aşılması) riskleri eklenmiştir. " if sag_r and kapsam_r else "")
               + dondurma
               + f"En yüksek puanlı ({en_yuksek}) {sayi_ad.get(len(yuksekler), str(len(yuksekler)))} risk {liste_ve(yuksekler)} riskleridir; bu "
               f"risklerin durumu {R_tref_next(R)} verilmiştir.")
    i12 = [sutun(s12, x) for x in ("Kod", "Risk", "Olasılık", "Etki", "Puan", "Önlem", "Durum")]
    s12k = ["Kod", "Risk", "O", "E", "Puan", "Önlem", "Durum"]
    R.tablo("risk", "Risk Kaydı (Puanı Yüksek Riskler)", s12k,
            [([dosya_adsiz(ilk(h_[i])) if i == i_onlem else h_[i] for i in i12], k) for h_, k in r12f],
            [1.1, 4.2, 0.7, 0.7, 1.15, 6.05, 2.1], boyut=9, hizalar=["L", "L", "C", "C", "C", "L", "L"],
            bolunebilir=True)

    # ------------------------------------------------------------ 17
    R.baslik1(17, "Projenin Tamamlanması")
    R.paragraf(f"Projenin {bit} tarihinde tamamlanması planlanmıştır; gerçekleşen bitiş tarihi {DOLDUR}. Proje "
               "performansı Bölüm 13'teki hedef ve yöntemlerle değerlendirilecek, doğruluk sonuçları ölçümde "
               "kullanılan sağlayıcı ve modelle birlikte verilecektir. Göstergelerin hedef ve gerçekleşen değerleri "
               f"{R_sref_next(R)} özetlenmiştir.")
    kpi_csv_s, kpi_csv_r = csv_tablo("tablo10-kpi")
    R.sekil("nihai", "Nihai Değerlendirme Özeti", nihai_ozet_sekli(kpi_csv_r), genislik_cm=10.5)
    # Hedef ve gerçekleşen değerler şekildeki kartlardan okunur (kaynak tablo10-kpi; gerçekleşen sütunu dolunca
    # kartlar da dolar). Örnek rapordaki madde stili yalnız bölüm 13'te kullanılır.
    _, s9, r9, _ = md_tablo("tablo09-klasik-karsilastirma")
    i9 = [sutun(s9, x) for x in ("Kod", "Faaliyet", "Klasik te", "Klasik işçilik", "YZ destekli plan",
                                 "YZ destekli işçilik", "Planlanan süre kazancı", "Gerçekleşen süre",
                                 "Gerçekleşen maliyet")]
    s9k = ["Kod", "Faaliyet", "Klasik süre (PERT), gün", "Klasik işçilik, TL", "YZ destekli süre, gün",
           "YZ destekli işçilik, TL", "Süre kazancı (plan)", "Gerçekleşen süre, gün", "Gerçekleşen maliyet, TL"]
    i9a = [sutun(s9, x) for x in ("a (", "m (", "b (")]
    e9 = next((h_ for h_, _ in r9 if h_[0] == "E"), None)
    R.paragraf("Yapay zekâ destekli geliştirmenin süre ve maliyet tahminine etkisi "
               f"{R_tref_next(R)} verilmiştir. Klasik süreler PERT yöntemiyle (te = (a + 4m + b) / 6) hesaplanmış, ekip "
               "onayı bekleyen tahminlerdir"
               + (f"; E faaliyetinin süreleri kapsam eklemesiyle {'/'.join(e9[i] for i in i9a)} güne güncellenmiştir"
                  if e9 else "")
               + ". Gerçekleşen değerler zaman kaydından alınacaktır.")
    R.tablo("klasik", "Klasik Tahmin ile Yapay Zekâ Destekli Planın Karşılaştırılması", s9k,
            [([h_[i] for i in i9], k) for h_, k in r9], [0.95, 2.6, 1.35, 1.45, 1.6, 1.6, 1.55, 2.5, 2.5], boyut=9,
            hizalar=["L", "L", "C", "R", "C", "R", "C", "C", "C"], bolunebilir=True)
    n_adim = demo_adim_sayisi()
    adim_ad = {3: "üç", 4: "dört", 5: "beş"}
    demo_md = (VERI / "demo-senaryosu.md").read_text(encoding="utf-8")
    m_top = re.search(r"\*\*Toplam\*\*\s*\|\s*\*\*≈\s*([^*]+?)\*\*", demo_md)
    m_srm = re.search(r"Sürüm (\d+) · (\d{2}\.\d{2}\.\d{4})", demo_md)
    demo_sure = m_top.group(1).strip() if m_top else "3 dk"
    R.paragraf("Demo; pastane siparişinde eksik saatin müşteriden alınması, siparişin birime aktarılıp tamamlanması "
               "ve müşteriye bildirilmesi, butik iadesi ve canlı kuaför profili kurulumundan oluşan "
               f"{adim_ad.get(n_adim, str(n_adim))} adımlı bir senaryoyla yapılacaktır. "
               + (f"Senaryonun {m_srm.group(2)} tarihli sürümü yaklaşık {demo_sure} sürerek üç dakikalık hedefi "
                  "aşmaktadır; kısaltılacak adım ekip kararını beklemektedir (R20). "
                  if m_srm and demo_sure not in ("3 dk", "3 dk 0 sn") else "")
               + f"Demo sonuçları: {DOLDUR}. Öğrenilen dersler, testte bulunan standart bilgi alanı kusuru (Bölüm 16) "
               f"dahil, proje sonunda derlenecektir: {DOLDUR}.")
    R.paragraf("İkinci faz için WhatsApp Business Platform ve Instagram bağlayıcıları, gerçek bir işletmede pilot "
               "uygulama, sunucu üzerinde çok kullanıcılı çalışma, raporlama ekranları ve verinin bilgisayardan "
               "çıkmadığı yerel model seçeneği önerilmektedir.")
    return isaret


# Metin içinde, henüz eklenmemiş bir sonraki tablo/şeklin numarasıyla atıf yapmak için
def R_tref_next(R: Rapor, ek="de", ofset=0):
    n = len(R.tablolar) + 1 + ofset
    return f"tablo {n}{bulunma(n)}" + ("ki" if ek == "deki" else "")


def R_sref_next(R: Rapor, ofset=0):
    n = len(R.sekiller) + 1 + ofset
    return f"şekil {n}{bulunma(n)}"


# ================================================================ üretim ve PDF
def docx_uret(sayfalar: dict) -> Rapor:
    R = Rapor(sayfalar)
    isaret = icerik(R)
    R.on_sayfalar(isaret)
    isaret._element.getparent().remove(isaret._element)
    R.kaydet(DOCX)
    return R


def word_pdf(docx: Path, pdf: Path):
    """Microsoft Word (AppleScript) ile PDF. Word kum havuzu için dosyalar kapsayıcı klasöründe işlenir."""
    kap = Path.home() / "Library/Containers/com.microsoft.Word/Data/tmp/esnaf_rapor"
    kap.mkdir(parents=True, exist_ok=True)
    gd, gp = kap / "rapor.docx", kap / "rapor.pdf"
    shutil.copy2(docx, gd)
    if gp.exists():
        gp.unlink()
    betik = '''
on run argv
  set girdi to item 1 of argv
  set cikti to item 2 of argv
  tell application "Microsoft Word"
    set belge to missing value
    repeat 180 times
      try
        set belge to document "rapor.docx"
        exit repeat
      end try
      delay 1
    end repeat
    if belge is missing value then error "Belge Word'de açılamadı"
    save as belge file name cikti file format format PDF
    close belge saving no
  end tell
end run
'''
    # AppleScript 'open' bu Word sürümünde belgeyi açmıyor; LaunchServices ile açılır, AppleScript yalnız kaydeder.
    # Word belgeyi bazen ilk denemede geç açar: üç denemeye kadar, aralarda açık belgeyi kapatıp yeniden açılır.
    import time
    for deneme in range(3):
        subprocess.run(["open", "-a", "Microsoft Word", str(gd)], check=True, timeout=60)
        time.sleep(3)
        r = subprocess.run(["osascript", "-e", betik, str(gd), str(gp)], capture_output=True, text=True, timeout=300)
        if r.returncode == 0 and gp.exists():
            break
        subprocess.run(["osascript", "-e", 'tell application "Microsoft Word" to close every document saving no'],
                       capture_output=True, timeout=60)
        time.sleep(3)
    if r.returncode != 0 or not gp.exists():
        raise RuntimeError(f"Word PDF dönüşümü başarısız: {r.stderr.strip() or r.stdout.strip()}")
    shutil.copy2(gp, pdf)
    shutil.rmtree(kap, ignore_errors=True)


def pdf_sayfalari(pdf: Path, R: Rapor) -> dict:
    import fitz
    d = fitz.open(str(pdf))
    sonuc = {}
    basliklar = {}
    for duzey, no, metin in R.basliklar:
        anahtarlar = {re.sub(r"\s+", "", sade(metin))}
        if no:
            anahtarlar.add(re.sub(r"\s+", "", sade(f"{no}.{metin}")))
        basliklar[metin] = anahtarlar
    for anahtar in ("Tablo Listesi", "Şekil Listesi"):
        basliklar[anahtar] = {re.sub(r"\s+", "", anahtar)}
    for pi, sayfa in enumerate(d, 1):
        for b in sayfa.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spanlar = [s for s in l["spans"] if s["text"].strip()]
                if not spanlar:
                    continue
                metin = "".join(s["text"] for s in spanlar)
                duz = re.sub(r"\s+", "", metin)
                f0 = spanlar[0]
                if "Times" in f0["font"] and "Bold" in f0["font"]:
                    for k, adaylar in basliklar.items():
                        if duz in adaylar and f"B|{k}" not in sonuc:
                            sonuc[f"B|{k}"] = pi
                if abs(f0["size"] - 9) < 0.6 and "Bold" in f0["font"] and "Italic" in f0["font"]:
                    m = re.match(r"(Tablo|Şekil)\s*(\d+)", metin.strip())
                    if m:
                        k = ("T|" if m.group(1) == "Tablo" else "S|") + m.group(2)
                        sonuc.setdefault(k, pi)
    # Satır bölünmüş başlıklar için: Times kalın satırları birleştirip yeniden dene
    return sonuc, d.page_count


def main():
    GECICI.mkdir(parents=True, exist_ok=True)
    yalniz_docx = "--yalniz-docx" in sys.argv
    sayfalar = {}
    if SAYFA_ONBELLEK.exists():
        sayfalar = json.loads(SAYFA_ONBELLEK.read_text(encoding="utf-8"))
    R = docx_uret(sayfalar)
    if yalniz_docx:
        print(f"DOCX: {DOCX}")
        return
    for gecis in range(1, 5):
        word_pdf(DOCX, PDF)
        yeni, sayfa_sayisi = pdf_sayfalari(PDF, R)
        beklenen = {f"B|{m}" for _, _, m in R.basliklar} | {"B|Tablo Listesi", "B|Şekil Listesi"} \
            | {f"T|{i}" for i in range(1, len(R.tablolar) + 1)} | {f"S|{i}" for i in range(1, len(R.sekiller) + 1)}
        eksik = sorted(beklenen - set(yeni))
        print(f"Geçiş {gecis}: {sayfa_sayisi} sayfa; bulunamayan: {eksik or 'yok'}")
        if yeni == sayfalar:
            break
        sayfalar = yeni
        SAYFA_ONBELLEK.write_text(json.dumps(sayfalar, ensure_ascii=False, indent=1), encoding="utf-8")
        R = docx_uret(sayfalar)
    else:
        print("UYARI: sayfa numaraları 4 geçişte sabitlenemedi.")
    shutil.rmtree(GECICI, ignore_errors=True)  # geçici sayfa önbelleği; yeniden çalıştırmada iki geçişte yeniden bulunur
    print(f"DOCX: {DOCX}\nPDF:  {PDF}")


if __name__ == "__main__":
    main()

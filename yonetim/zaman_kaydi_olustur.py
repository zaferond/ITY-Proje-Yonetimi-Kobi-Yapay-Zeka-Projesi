#!/usr/bin/env python3
"""zaman-kaydi.xlsx şablonunu plan.json'dan oluşturur.

Ekip bu dosyayı her gün elle doldurur; bu yüzden betik VAR OLAN DOSYANIN ÜZERİNE YAZMAZ.
Yeniden oluşturmak için (kayıtlar silinir!):  .venv/bin/python yonetim/zaman_kaydi_olustur.py --zorla

Sayfalar:
  Kayıt     : Tarih | Kişi | Faaliyet | Alt faaliyet | Saat | Not      (günlük giriş)
  İlerleme  : Tarih | Alt faaliyet | Tamamlanma (%) | Not              (kazanılmış değer için)
  Giderler  : Tarih | Kalem | Tutar (TL) | Not                          (API faturası vb.)
  Özet      : faaliyet × kişi gerçekleşen saat (SUMIFS) ve planlanan saat
  Listeler  : açılır listelerin kaynağı
  Açıklama  : nasıl doldurulur
"""
import datetime as dt
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from planlama import KOK, Model  # noqa: E402

HEDEF = KOK / "zaman-kaydi.xlsx"
SATIR = 1000  # formül ve doğrulama aralığı
BASLIK = PatternFill("solid", fgColor="1F3864")
PLAN = PatternFill("solid", fgColor="EEF2F7")


def baslik_yaz(ws, sutunlar, genislik):
    ws.append(sutunlar)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = BASLIK
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, g in enumerate(genislik):
        ws.column_dimensions[chr(65 + i)].width = g
    ws.freeze_panes = "A2"


def main():
    if HEDEF.exists() and "--zorla" not in sys.argv:
        print(f"{HEDEF.name} zaten var; üzerine yazılmadı (ekip kayıtları korunur). Yeniden oluşturmak için --zorla.")
        return
    m = Model()
    wb = Workbook()

    # ---- Listeler
    ls = wb.active
    ls.title = "Listeler"
    ls.append(["Kişi", "Kişi kodu", "Faaliyet", "Faaliyet adı", "Alt faaliyet", "Alt faaliyet adı"])
    kisiler = [k["ad"] for k in m.plan["ekip"]]
    ana = [f for f in m.plan["faaliyetler"] if not f.get("tampon")] + [f for f in m.plan["faaliyetler"] if f.get("tampon")]
    alt = m.alt
    for i in range(max(len(kisiler), len(ana), len(alt))):
        ls.append([
            kisiler[i] if i < len(kisiler) else None,
            m.plan["ekip"][i]["kod"] if i < len(kisiler) else None,
            ana[i]["kod"] if i < len(ana) else None,
            ana[i]["ad"] if i < len(ana) else None,
            alt[i]["kod"] if i < len(alt) else None,
            alt[i]["ad"] if i < len(alt) else None,
        ])
    for col, w in zip("ABCDEF", [22, 18, 9, 48, 12, 60]):
        ls.column_dimensions[col].width = w
    n_k, n_a, n_alt = len(kisiler) + 1, len(ana) + 1, len(alt) + 1

    # ---- Kayıt
    ws = wb.create_sheet("Kayıt", 0)
    baslik_yaz(ws, ["Tarih", "Kişi", "Faaliyet", "Alt faaliyet", "Saat", "Not"], [12, 22, 10, 13, 8, 70])
    d1 = dt.date(2026, 12, 1)
    d2 = dt.date(2026, 12, 2)
    d3 = dt.date(2026, 12, 3)
    satirlar = [
        [d1, None, "A", None, None, "[ekip dolduracak] Kişi ve saat girilecek."],
        [d2, None, "A", None, None, "[ekip dolduracak] Kişi ve saat girilecek."],
        [d2, None, "C", None, None, "Yapay zeka ile geliştirme başlatıldı (planda C 03.12.2026'da başlıyor; erken başlangıç). "
                                    "Kişi ve saat [ekip dolduracak]."],
        [d3, None, "C", "C2", None, "Plan değişikliği 1: yapay zeka sağlayıcısı seçilebilir yapıldı (varsayılan Gemini, yedek Claude). "
                                    "Kişi ve saat [ekip dolduracak]."],
        [d3, None, "E", "E4", None, "Plan değişikliği 2 (kapsam eklemesi, kullanıcı kararı): birimler, birime aktarım, görev panosu, "
                                    "gecikme ve 'aktarım bekliyor' uyarıları; sohbet sıralama hatası düzeltildi. Yapay zeka destekli "
                                    "geliştirme yaklaşık 20:19–20:43 (~24 dk) ve bir düzeltme turu; 336 otomatik kontrol geçti. "
                                    "Planda E4 14.12.2026'da (erken yapıldı). Kişi ve saat [ekip dolduracak]."],
        [d3, None, "D", "D3", None, "Plan değişikliği 2 veri işi: profillere birimler ve örnek görevler eklendi. "
                                    "Kişi ve saat [ekip dolduracak]."],
        [d3, None, "B", "B2", None, "Plan değişikliği 2: gereksinimler v2 (26 işlevsel + 10 işlevsel olmayan gereksinim). "
                                    "Kişi ve saat [ekip dolduracak]."],
        [d3, None, "H", "H1", None, "Plan değişikliği 2: demo senaryosu v2 (4 adım; birime aktarım ve iş takibi adımı eklendi). "
                                    "Kişi ve saat [ekip dolduracak]."],
    ]
    for s in satirlar:
        ws.append(s)
    for r in range(2, SATIR + 2):
        ws[f"A{r}"].number_format = "DD.MM.YYYY"
        ws[f"E{r}"].number_format = "0.0"
        ws[f"F{r}"].alignment = Alignment(wrap_text=True, vertical="top")
    dv_k = DataValidation(type="list", formula1=f"=Listeler!$A$2:$A${n_k}", allow_blank=True)
    dv_f = DataValidation(type="list", formula1=f"=Listeler!$C$2:$C${n_a}", allow_blank=True)
    dv_a = DataValidation(type="list", formula1=f"=Listeler!$E$2:$E${n_alt}", allow_blank=True)
    dv_s = DataValidation(type="decimal", operator="between", formula1="0", formula2="16", allow_blank=True,
                          error="Saat 0–16 arasında olmalı")
    dv_t = DataValidation(type="date", operator="greaterThanOrEqual", formula1="DATE(2026,12,1)", allow_blank=True)
    for dv, rng in ((dv_k, "B"), (dv_f, "C"), (dv_a, "D"), (dv_s, "E"), (dv_t, "A")):
        ws.add_data_validation(dv)
        dv.add(f"{rng}2:{rng}{SATIR + 1}")
    ws.auto_filter.ref = f"A1:F{SATIR + 1}"

    # ---- İlerleme
    il = wb.create_sheet("İlerleme", 1)
    baslik_yaz(il, ["Tarih", "Alt faaliyet", "Tamamlanma (%)", "Not"], [12, 13, 15, 70])
    for r in range(2, SATIR + 2):
        il[f"A{r}"].number_format = "DD.MM.YYYY"
    dv_a2 = DataValidation(type="list", formula1=f"=Listeler!$E$2:$E${n_alt}", allow_blank=True)
    dv_p = DataValidation(type="decimal", operator="between", formula1="0", formula2="100", allow_blank=True)
    il.add_data_validation(dv_a2)
    il.add_data_validation(dv_p)
    dv_a2.add(f"B2:B{SATIR + 1}")
    dv_p.add(f"C2:C{SATIR + 1}")

    # ---- Giderler
    gd = wb.create_sheet("Giderler", 2)
    baslik_yaz(gd, ["Tarih", "Kalem", "Tutar (TL)", "Not"], [12, 40, 12, 60])
    for r in range(2, SATIR + 2):
        gd[f"A{r}"].number_format = "DD.MM.YYYY"
        gd[f"C{r}"].number_format = "#,##0.00"

    # ---- Özet
    oz = wb.create_sheet("Özet", 3)
    oz["A1"] = "Faaliyet × kişi: gerçekleşen saat (Kayıt sayfasından, formülle) ve planlanan saat (plan.json, dengelenmiş plan)"
    oz["A1"].font = Font(bold=True)
    bas = ["Faaliyet", "Faaliyet adı"] + kisiler + ["Gerçekleşen toplam", "Planlanan toplam", "Fark (gerç. − plan)"]
    oz.append(bas)
    for c in oz[2]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = BASLIK
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    kisi_sut = [chr(67 + i) for i in range(len(kisiler))]  # C, D, E
    top_sut = chr(67 + len(kisiler))
    plan_sut = chr(68 + len(kisiler))
    fark_sut = chr(69 + len(kisiler))
    r0 = 3
    for i, fa in enumerate(ana):
        r = r0 + i
        plan_saat = sum(sum(m.adam_saat(a).values()) for a in fa["alt"])
        oz.append([fa["kod"], fa["ad"]])
        for j, s in enumerate(kisi_sut):
            oz[f"{s}{r}"] = (f"=SUMIFS(Kayıt!$E$2:$E${SATIR + 1},Kayıt!$C$2:$C${SATIR + 1},$A{r},"
                             f"Kayıt!$B$2:$B${SATIR + 1},{s}$2)")
        oz[f"{top_sut}{r}"] = f"=SUM({kisi_sut[0]}{r}:{kisi_sut[-1]}{r})"
        oz[f"{plan_sut}{r}"] = plan_saat
        oz[f"{plan_sut}{r}"].fill = PLAN
        oz[f"{fark_sut}{r}"] = f"={top_sut}{r}-{plan_sut}{r}"
    rt = r0 + len(ana)
    oz[f"A{rt}"] = "Toplam"
    oz[f"A{rt}"].font = Font(bold=True)
    for s in kisi_sut + [top_sut, plan_sut, fark_sut]:
        oz[f"{s}{rt}"] = f"=SUM({s}{r0}:{s}{rt - 1})"
        oz[f"{s}{rt}"].font = Font(bold=True)
    # kişi bazında planlanan
    rp = rt + 1
    oz[f"A{rp}"] = "Planlanan (kişi)"
    yuk = m.gunluk_yuk()
    for j, p in enumerate(m.ekip_kodlari):
        oz[f"{kisi_sut[j]}{rp}"] = sum(yuk[p])
        oz[f"{kisi_sut[j]}{rp}"].fill = PLAN
    rr = rp + 2
    oz[f"A{rr}"] = "Gerçekleşen işçilik maliyeti (TL, varsayımsal ücretle)"
    for j, p in enumerate(m.ekip_kodlari):
        oz[f"{kisi_sut[j]}{rr}"] = f"={kisi_sut[j]}{rt}*{m.ekip[p]['ucret_tl_saat']}"
        oz[f"{kisi_sut[j]}{rr}"].number_format = "#,##0"
    oz[f"{top_sut}{rr}"] = f"=SUM({kisi_sut[0]}{rr}:{kisi_sut[-1]}{rr})"
    oz[f"{top_sut}{rr}"].number_format = "#,##0"
    oz[f"A{rr + 1}"] = "Gerçekleşen diğer giderler (TL)"
    oz[f"{top_sut}{rr + 1}"] = f"=SUM(Giderler!$C$2:$C${SATIR + 1})"
    oz[f"{top_sut}{rr + 1}"].number_format = "#,##0.00"
    oz[f"A{rr + 3}"] = "Gölgeli hücreler plan.json'dan yazılmış planlanan değerlerdir; diğerleri formüldür."
    oz[f"A{rr + 3}"].font = Font(italic=True, color="6B7684")
    for col, w in zip("ABCDEFGH", [10, 52, 20, 20, 16, 16, 16, 18]):
        oz.column_dimensions[col].width = w

    # ---- Açıklama
    ac = wb.create_sheet("Açıklama", 4)
    metin = [
        "ZAMAN KAYDI — NASIL DOLDURULUR",
        "",
        "1. Her ekip üyesi her iş günü sonunda Kayıt sayfasına o gün çalıştığı her faaliyet için bir satır ekler.",
        "2. Tarih: GG.AA.YYYY. Kişi, Faaliyet, Alt faaliyet: açılır listeden. Saat: ondalıklı (ör. 1,5).",
        "3. Not: ne yapıldı, sorun/sapma varsa kısaca. Plan dışı iş için Faaliyet boş bırakılmaz; en yakın faaliyet seçilip notta belirtilir.",
        "4. Yalnız gerçekte olan girilir. Hatırlanmayan değer tahmin edilmez; 'tahmini' diye notta işaretlenir.",
        "5. İlerleme sayfası: haftanın sorumlusu her Cuma (ve bir alt faaliyet bittiğinde) alt faaliyetlerin tamamlanma yüzdesini girer.",
        "6. Giderler sayfası: API faturası/kullanım ekranındaki gerçek tutar (TL'ye çevrilmiş) ve abonelik ödemeleri. Varsayılan Gemini ücretsiz katmanında API gideri yoktur; Claude yedeğine geçilirse tutarı buraya yazın.",
        "7. Özet sayfası kendiliğinden hesaplanır. S-eğrisi için: .venv/bin/python yonetim/s_egrisi.py",
        "",
        "İlk satırlar: 01.12–03.12.2026 satırlarında (A faaliyeti, C ile 03.12 plan değişiklikleri 1 ve 2) kişi ve saat ekip tarafından doldurulacaktır; notlardaki süreler yalnız bilinen olay bilgisidir.",
    ]
    for t in metin:
        ac.append([t])
    ac["A1"].font = Font(bold=True, size=12)
    ac.column_dimensions["A"].width = 130

    wb.save(HEDEF)
    print(f"{HEDEF} oluşturuldu.")


if __name__ == "__main__":
    main()

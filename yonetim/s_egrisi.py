#!/usr/bin/env python3
"""Planlanan ve gerçekleşen kümülatif ilerleme (kazanılmış değer) — S-eğrisi.

Girdi : yonetim/plan.json (PV, BAC) + yonetim/zaman-kaydi.xlsx (AC: Kayıt + Giderler, EV: İlerleme)
Çıktı : yonetim/sekiller/s-egrisi.png, yonetim/tablolar/tablo13-kazanilmis-deger.csv/.md
Çalıştırma: .venv/bin/python yonetim/s_egrisi.py      (proje sonunda yeniden çalıştırılır)

Tanımlar (gün sonu, TL):
  PV  planlanan değer: dengelenmiş plana göre o güne kadar planlanan maliyet
  EV  kazanılmış değer: Σ (alt faaliyet bütçesi × tamamlanma %) — İlerleme sayfasından
  AC  gerçekleşen maliyet: Σ (saat × varsayımsal saatlik ücret) + Giderler
  SPI = EV / PV,  CPI = EV / AC
Gerçekleşen veri yoksa yalnız PV çizilir; hiçbir gerçekleşen değer tahmin edilmez.
"""
import datetime as dt
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from planlama import KOK, Model, tarih_tr, tl  # noqa: E402
import cpm as C  # noqa: E402  (stil, renk ve tablo yazıcı ortak)

KAYIT = KOK / "zaman-kaydi.xlsx"


def tarih_al(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str) and v.strip():
        for f in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                return dt.datetime.strptime(v.strip(), f).date()
            except ValueError:
                pass
    return None


def sayi_al(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def gun_dizini(m, d):
    """Takvim tarihini en yakın önceki (veya aynı) iş günü dizinine çevirir."""
    gunler = [m.tk.gun(i) for i in range(m.sure)]
    if d < gunler[0]:
        return 0
    i = 0
    while i + 1 < len(gunler) and gunler[i + 1] <= d:
        i += 1
    if d > gunler[-1]:
        return None  # proje süresi dışı
    return i


def gerceklesen_oku(m):
    """(ac_gunluk, ilerleme_kayitlari, uyarilar)"""
    ac = [0.0] * m.sure
    ilerleme = []
    uyari = []
    if not KAYIT.exists():
        uyari.append("zaman-kaydi.xlsx yok; yalnız planlanan eğri çizildi.")
        return ac, ilerleme, uyari, False
    from openpyxl import load_workbook
    wb = load_workbook(KAYIT, data_only=True)
    ucret = {k["ad"]: k["ucret_tl_saat"] for k in m.plan["ekip"]}
    veri_var = False
    if "Kayıt" in wb.sheetnames:
        for row in wb["Kayıt"].iter_rows(min_row=2, values_only=True):
            d, kisi, _fa, _alt, saat = (list(row) + [None] * 5)[:5]
            d, saat = tarih_al(d), sayi_al(saat)
            if d is None or saat is None or not kisi:
                continue
            if kisi not in ucret:
                uyari.append(f"Kayıt: bilinmeyen kişi '{kisi}' ({d}); atlandı.")
                continue
            g = gun_dizini(m, d)
            if g is None:
                uyari.append(f"Kayıt: {tarih_tr(d)} proje takvimi dışında; son güne eklendi.")
                g = m.sure - 1
            ac[g] += saat * ucret[kisi]
            veri_var = True
    if "Giderler" in wb.sheetnames:
        for row in wb["Giderler"].iter_rows(min_row=2, values_only=True):
            d, _k, tutar = (list(row) + [None] * 3)[:3]
            d, tutar = tarih_al(d), sayi_al(tutar)
            if d is None or tutar is None:
                continue
            g = gun_dizini(m, d)
            ac[m.sure - 1 if g is None else g] += tutar
            veri_var = True
    if "İlerleme" in wb.sheetnames:
        for row in wb["İlerleme"].iter_rows(min_row=2, values_only=True):
            d, kod, pct = (list(row) + [None] * 3)[:3]
            d, pct = tarih_al(d), sayi_al(pct)
            if d is None or pct is None or not kod:
                continue
            if kod not in m.alt_s:
                uyari.append(f"İlerleme: bilinmeyen alt faaliyet '{kod}'; atlandı.")
                continue
            g = gun_dizini(m, d)
            ilerleme.append((m.sure - 1 if g is None else g, kod, max(0.0, min(100.0, pct))))
    return ac, ilerleme, uyari, veri_var


def main():
    m = C.Model() if hasattr(C, "Model") else Model()
    isc, dig = m.gunluk_maliyet()
    pv_g = [a + b for a, b in zip(isc, dig)]
    pv = []
    t = 0
    for v in pv_g:
        t += v
        pv.append(t)
    bac = pv[-1]
    ac_g, ilerleme, uyari, ac_var = gerceklesen_oku(m)

    # durum tarihi: son kayıtlı gün (AC veya ilerleme)
    son_ac = max((i for i, v in enumerate(ac_g) if v), default=None)
    son_il = max((g for g, _, _ in ilerleme), default=None)
    adaylar = [x for x in (son_ac, son_il) if x is not None]
    durum = max(adaylar) if adaylar else None

    ac_k, ev_k = [None] * m.sure, [None] * m.sure
    if durum is not None:
        t = 0
        for i in range(durum + 1):
            t += ac_g[i]
            ac_k[i] = t
        if ilerleme:
            genel = {g["gun"]: m.diger_gider_tl(g) for g in m.plan.get("diger_giderler", [])}
            for i in range(durum + 1):
                son = {}
                for g, kod, pct in sorted(ilerleme):
                    if g <= i:
                        son[kod] = pct
                ev = sum(m.butce_alt(m.alt_s[k]) * p / 100 for k, p in son.items())
                ev += sum(v for g, v in genel.items() if g <= i)  # genel gider planlı gününde kazanılmış sayılır
                ev_k[i] = ev

    # tablo
    sat = []
    for i in range(m.sure):
        spi = (ev_k[i] / pv[i]) if (ev_k[i] is not None and pv[i]) else None
        cpi = (ev_k[i] / ac_k[i]) if (ev_k[i] is not None and ac_k[i]) else None
        sat.append([i + 1, tarih_tr(m.tk.gun(i)), tl(pv_g[i], 2), tl(pv[i], 2), f"%{tl(100 * pv[i] / bac, 1)}",
                    tl(ev_k[i], 2) if ev_k[i] is not None else "[doldurulacak]",
                    tl(ac_k[i], 2) if ac_k[i] is not None else "[doldurulacak]",
                    tl(spi, 2) if spi is not None else "", tl(cpi, 2) if cpi is not None else ""])
    notlar = [f"BAC (toplam planlanan bütçe) = {tl(bac, 2)} TL; PV dengelenmiş plana göre gün sonu değeridir.",
              "EV: İlerleme sayfasındaki tamamlanma yüzdeleri × alt faaliyet bütçesi; AC: Kayıt saatleri × varsayımsal ücret + Giderler.",
              "SPI = EV/PV, CPI = EV/AC; 1'in altı gecikme / bütçe aşımı demektir."]
    if durum is None:
        notlar.append(f"Üretim anında ({tarih_tr(dt.date.today())}) zaman kaydında saat/ilerleme girilmemişti; gerçekleşen sütunlar boştur.")
    else:
        notlar.append(f"Durum tarihi: {tarih_tr(m.tk.gun(durum))}.")
    notlar += uyari
    C.tablo_yaz("tablo13-kazanilmis-deger", "Tablo 13 Planlanan ve Gerçekleşen İlerleme (Kazanılmış Değer)",
                ["Gün", "Tarih", "PV günlük, TL", "PV kümülatif, TL", "Planlanan ilerleme", "EV kümülatif, TL",
                 "AC kümülatif, TL", "SPI", "CPI"], sat, notlar)

    # şekil
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    x = [i + 1 for i in range(m.sure)]  # gün sonu
    ax.plot([0] + x, [0] + [v / 1000 for v in pv], color=C.LACIVERT, lw=2, label="Planlanan (PV)", zorder=3)
    ax.plot([m.sure], [pv[-1] / 1000], "o", color=C.LACIVERT, ms=6, zorder=4)
    ax.annotate(f"BAC {tl(bac)} TL\nPlanlanan bitiş {tarih_tr(m.tk.bit(m.sure))}", xy=(m.sure, pv[-1] / 1000),
                xytext=(m.sure - 0.3, pv[-1] / 1000 * 0.72), ha="right", fontsize=7.5, color=C.METIN,
                arrowprops=dict(arrowstyle="-", color=C.GRI, lw=0.8))
    if durum is not None:
        xs = [0] + x[:durum + 1]
        if ilerleme:
            ax.plot(xs, [0] + [v / 1000 for v in ev_k[:durum + 1]], color="#2E8B57", lw=2, ls="--",
                    marker="o", ms=4, label="Kazanılmış (EV)", zorder=4)
        if ac_var:
            ax.plot(xs, [0] + [v / 1000 for v in ac_k[:durum + 1]], color=C.IKINCIL, lw=2, ls=":",
                    marker="s", ms=4, label="Gerçekleşen maliyet (AC)", zorder=4)
        ax.axvline(durum + 1, color=C.GRI, lw=1, ls="--")
        ax.text(durum + 1.1, pv[-1] / 1000 * 0.62, f"Durum tarihi\n{tarih_tr(m.tk.gun(durum))}", fontsize=7,
                color=C.METIN, va="top")
    # tampon bölgesi
    t_bas = min(m.temel[a["kod"]]["bs"] for a in m.alt if m.tampon_mu(a))
    ax.axvspan(t_bas, m.sure, color="#F3EBD6", zorder=0, lw=0)
    ax.text((t_bas + m.sure) / 2, pv[-1] / 1000 * 0.08, "Tampon", ha="center", fontsize=7, color=C.TAMPON)
    ax.set_xlim(0, m.sure + 0.2)
    ax.set_ylim(0, pv[-1] / 1000 * 1.12)
    ax.set_xticks(x)
    ax.set_xticklabels([m.tk.gun(i).strftime("%d.%m") for i in range(m.sure)], rotation=90, fontsize=7)
    ax.set_xlabel("Gün sonu (iş günü)")
    ax.set_ylabel("Kümülatif maliyet (bin TL)")
    ax.grid(axis="y", color=C.IZGARA, lw=0.6, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    durum_m = "yalnız planlanan (gerçekleşen veri henüz yok)" if durum is None else "planlanan ve gerçekleşen"
    baslik = f"Proje S-eğrisi: {durum_m}"
    ax.set_title(baslik, loc="left", color=C.METIN)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    C.sekil_kaydet(fig, "s-egrisi", baslik)
    print(f"BAC {tl(bac, 2)} TL; durum tarihi: {tarih_tr(m.tk.gun(durum)) if durum is not None else 'yok (yalnız PV)'}")
    for u in uyari:
        print(" -", u)


if __name__ == "__main__":
    main()

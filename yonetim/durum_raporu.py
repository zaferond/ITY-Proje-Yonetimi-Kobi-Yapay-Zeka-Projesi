#!/usr/bin/env python3
"""Haftalık durum raporu şablonu üretir: yonetim/durum-raporlari/hafta-N.md

Planlanan kısımlar plan.json'dan (dengelenmiş plan) gelir; gerçekleşen kısımlar
"[doldurulacak]" olarak bırakılır ve ekip tarafından elle doldurulur.
Var olan raporun üzerine YAZMAZ (--zorla ile yazar).

Kullanım:  .venv/bin/python yonetim/durum_raporu.py 2      (2. hafta şablonu)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from planlama import KOK, Model, sayi, tarih_tr, tl  # noqa: E402

KLASOR = KOK / "durum-raporlari"


def hafta_gunleri(m, n):
    return [g for g in range(m.sure) if m.tk.hafta_no(g) == n]


def faaliyet_satirlari(m, gunler):
    sat = []
    for a in m.alt:
        t = m.temel[a["kod"]]
        if any(t["bs"] <= g < t["bf"] for g in gunler):
            sat.append(a)
    return sat


def atama_kisa(m, a):
    if not a.get("atama"):
        return "—"
    return ", ".join(f"{m.ekip[p]['ad']} %{v}" for p, v in a["atama"].items())


def uret(n):
    m = Model()
    gunler = hafta_gunleri(m, n)
    if not gunler:
        raise SystemExit(f"{n}. hafta proje takviminde yok.")
    isc, dig = m.gunluk_maliyet()
    pv_hafta = sum(isc[g] + dig[g] for g in gunler)
    pv_kum = sum(isc[g] + dig[g] for g in range(gunler[-1] + 1))
    bac = sum(isc) + sum(dig)
    bas, bit = tarih_tr(m.tk.gun(gunler[0])), tarih_tr(m.tk.gun(gunler[-1]))
    L = [f"# Haftalık Durum Raporu — {n}. hafta ({bas}–{bit})", "",
         f"**Proje:** {m.plan['proje']['kisa_ad']} · **Hazırlayan:** proje ekibi ({', '.join(k['ad'] for k in m.plan['ekip'])}) · "
         f"**Rapor tarihi:** [doldurulacak]", "",
         "> Bu şablon `yonetim/durum_raporu.py` ile plan.json'dan üretildi. Planlanan değerler betikten gelir; "
         "gerçekleşen bilgiler yalnız zaman kaydı ve ekip bilgisine dayanarak elle yazılır, tahmin edilmez.", "",
         "## 1. Bu haftanın planı", "",
         "| Kod | Alt faaliyet | Plan başlangıç | Plan bitiş | İş gücü | Plan adam-saat |", "|---|---|---|---|---|---|"]
    sat = faaliyet_satirlari(m, gunler)
    for a in sat:
        t = m.temel[a["kod"]]
        L.append(f"| {a['kod']} | {a['ad']} | {tarih_tr(m.tk.bas(t['bs']))} | {tarih_tr(m.tk.bit(t['bf']))} | "
                 f"{atama_kisa(m, a)} | {sayi(sum(m.adam_saat(a).values()))} |")
    L += ["", f"Bu hafta planlanan maliyet: **{tl(pv_hafta)} TL** · Hafta sonu kümülatif planlanan (PV): **{tl(pv_kum)} TL** "
          f"(toplam bütçenin %{tl(100 * pv_kum / bac, 1)}'i).", "",
          "## 2. Gerçekleşen", "",
          "| Kod | Gerçekleşen başlangıç | Gerçekleşen bitiş | Tamamlanma (%) | Gerçekleşen adam-saat | Not |", "|---|---|---|---|---|---|"]
    for a in sat:
        L.append(f"| {a['kod']} | [doldurulacak] | [doldurulacak] | [doldurulacak] | [doldurulacak] | |")
    L += ["", "Kaynak: `yonetim/zaman-kaydi.xlsx` (Kayıt ve İlerleme sayfaları).", "",
          "## 3. Göstergeler (hafta sonu)", "",
          "| Gösterge | Değer |", "|---|---|",
          f"| PV (planlanan değer) | {tl(pv_kum)} TL |",
          "| EV (kazanılmış değer) | [doldurulacak: s_egrisi.py] |",
          "| AC (gerçekleşen maliyet) | [doldurulacak: s_egrisi.py] |",
          "| SPI = EV / PV | [doldurulacak] |",
          "| CPI = EV / AC | [doldurulacak] |",
          "| Kullanılan tampon (gün) | [doldurulacak] / 2 |", "",
          "## 4. Sorunlar ve sapmalar", "", "- [doldurulacak]", "",
          "## 5. Alınan kararlar", "", "- [doldurulacak] (PROJE_OZETI.md karar kaydıyla aynı)", "",
          "## 6. Riskler", "", "En yüksek puanlı açık riskler (plan tarihindeki puanlar; güncel durum `risk-kaydi.xlsx`):", ""]
    riskler = sorted(m.plan["riskler"], key=lambda r: -r["olasilik"] * r["etki"])[:5]
    for r in riskler:
        L.append(f"- {r['kod']} {r['risk']} (puan {r['olasilik'] * r['etki']}) — durum: [doldurulacak]")
    sonraki = hafta_gunleri(m, n + 1)
    L += ["", "## 7. Gelecek hafta planı", ""]
    if sonraki:
        L.append(f"{tarih_tr(m.tk.gun(sonraki[0]))}–{tarih_tr(m.tk.gun(sonraki[-1]))}:")
        L.append("")
        for a in faaliyet_satirlari(m, sonraki):
            t = m.temel[a["kod"]]
            b1, b2 = tarih_tr(m.tk.bas(t["bs"])), tarih_tr(m.tk.bit(t["bf"]))
            L.append(f"- {a['kod']} {a['ad']} ({b1 if b1 == b2 else b1 + '–' + b2})")
    else:
        L.append("- Proje kapanışı.")
    return "\n".join(L) + "\n"


def main():
    n = int(next((a for a in sys.argv[1:] if a.isdigit()), "1"))
    KLASOR.mkdir(exist_ok=True)
    hedef = KLASOR / f"hafta-{n}.md"
    if hedef.exists() and "--zorla" not in sys.argv:
        print(f"{hedef.name} zaten var; üzerine yazılmadı.")
        return
    hedef.write_text(uret(n), encoding="utf-8")
    print(f"{hedef} oluşturuldu.")


if __name__ == "__main__":
    main()

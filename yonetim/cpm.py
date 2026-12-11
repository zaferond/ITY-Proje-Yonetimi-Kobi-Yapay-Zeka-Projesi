#!/usr/bin/env python3
"""Esnaf Asistanı — zaman planı, iş gücü, kaynak, bütçe, KPI ve risk çıktıları.

Tek veri kaynağı: yonetim/plan.json (elle sayı yazılmaz).
Çalıştırma (proje kökünden):  .venv/bin/python yonetim/cpm.py

Üretir:
  yonetim/tablolar/*.csv + *.md   (rapor/sunum ajanlarının okuduğu tablolar)
  yonetim/tablolar/ozet.json      (ham anahtar sayılar)
  yonetim/tablolar/tutarlilik-kontrolu.md (PROJE_OZETI §8 ile karşılaştırma)
  yonetim/sekiller/*.png          (300 dpi)
  yonetim/risk-kaydi.xlsx + risk-kaydi.md
"""
import csv
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from planlama import KOK, Model, cpm, kritik_yollar, sayi, tarih_tr, tl  # noqa: E402

TABLO = KOK / "tablolar"
SEKIL = KOK / "sekiller"

# Renkler (dataviz doğrulayıcısından geçti: kişi ve Gantt paletleri)
LACIVERT = "#1F3864"
KRITIK = "#C0392B"
NORMAL = "#2E6DB4"
TAMPON = "#B08A2E"
GRI = "#8A929C"
IZGARA = "#E3E7EC"
KISI_RENK = {"MZÖ": "#2B5797", "MSE": "#3F8FD2", "ED": "#B8650C"}  # ekip sırasıyla (plan.json → ekip)
IKINCIL = "#B8650C"
METIN = "#1E2530"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.edgecolor": "#9AA3AE",
    "axes.labelcolor": METIN,
    "xtick.color": METIN,
    "ytick.color": METIN,
    "axes.titleweight": "bold",
    "axes.titlesize": 10,
    "figure.dpi": 100,
    "savefig.dpi": 300,
})


# ================================================================ yazım yardımcıları
URETILEN = []


def tablo_yaz(ad, baslik, sutunlar, satirlar, notlar=None, kalin=None):
    """csv (UTF-8, virgül ayraçlı, hücreler raporda görünecek biçimde) + md yazar.
    kalin: md'de kalın yazılacak satır indeksleri (grup/toplam satırları)."""
    TABLO.mkdir(exist_ok=True)
    kalin = set(kalin or [])
    with open(TABLO / f"{ad}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(sutunlar)
        for s in satirlar:
            w.writerow(["" if c is None else c for c in s])
    md = [f"# {baslik}", ""]
    md.append("| " + " | ".join(sutunlar) + " |")
    md.append("|" + "|".join("---" for _ in sutunlar) + "|")
    for i, s in enumerate(satirlar):
        hucre = [("" if c is None else str(c)).replace("|", "\\|") for c in s]
        if i in kalin:
            hucre = [f"**{h}**" if h else "" for h in hucre]
        md.append("| " + " | ".join(hucre) + " |")
    if notlar:
        md.append("")
        for n in notlar:
            md.append(f"- {n}")
    (TABLO / f"{ad}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    URETILEN.append((f"tablolar/{ad}.csv/.md", baslik))


def sekil_kaydet(fig, ad, aciklama):
    SEKIL.mkdir(exist_ok=True)
    fig.savefig(SEKIL / f"{ad}.png", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    URETILEN.append((f"sekiller/{ad}.png", aciklama))


def atama_metni(m, atama):
    """Örnek rapordaki 'Şef 1 (%50)' biçimi: 'Mehmet Zafer Önder (%50), Esra Dağ (%50)'."""
    if not atama:
        return "—"
    return ", ".join(f"{m.ekip[p]['ad']} (%{pct})" for p, pct in atama.items())


def yer(m, metin):
    """plan.json metinlerindeki betik değerlerini doldurur: {yedek_api_tl}, {yedek_api_usd}."""
    if "{" not in metin:
        return metin
    return metin.format(yedek_api_tl=tl(m.yedek_api_tl(), 2),
                        yedek_api_usd=tl(m.yedek_api_tl() / m.plan["api"]["usd_tl"], 2))


def gun_tarih(m, g):
    return m.tk.gun(g).strftime("%d.%m")


# ================================================================ tablolar
def tablo_faaliyet_listesi(m):
    sat, kalin = [], []
    for faz in m.plan["faz_sirasi"]:
        kalin.append(len(sat))
        sat.append(["", "", faz])
        for fa in m.plan["faaliyetler"]:
            if fa["faz"] != faz:
                continue
            kalin.append(len(sat))
            sat.append([fa["wbs"], fa["kod"], fa["ad"]])
            for a in fa["alt"]:
                sat.append(["", a["kod"], a["ad"]])
    tablo_yaz("tablo01-faaliyet-listesi", "Tablo 1 Faaliyet Listesi", ["WBS", "Kod", "Faaliyet"], sat,
              ["Gruplar PROJE_OZETI §7 iş kırılım yapısının aşamalarıdır; kalın satırlar aşama ve ana faaliyetlerdir.",
               f"Toplam {len(m.ana)} ana faaliyet (tampon dahil), {len(m.alt)} alt faaliyet."], kalin)


def tablo_onculler(m):
    sat, kalin = [], []
    for fa in m.plan["faaliyetler"]:
        kalin.append(len(sat))
        sat.append(["", fa["kod"], fa["ad"], ", ".join(fa["onculler"]) or "—"])
        for a in fa["alt"]:
            sat.append([a_no(m, a["kod"]), a["kod"], a["ad"], ", ".join(a["onculler"]) or "—"])
    tablo_yaz("tablo02-onculler", "Tablo 2 Faaliyetler ve Öncülleri", ["#", "Kod", "Faaliyetler", "Öncüller"], sat,
              ["Kalın satırlar ana faaliyet düzeyindeki öncüllerdir (PROJE_OZETI §8); diğerleri alt faaliyet öncülleridir.",
               "R'nin öncüllerine I eklendi: raporun planlama bölümleri (I) bitmeden izleme bölümleri (R) yazılamaz. Bu bağ, PROJE_OZETI'deki I bolluğunu (5 gün) üretir."],
              kalin)


def a_no(m, kod):
    return m.alt_s[kod]["no"]


def tablo_sureler(m):
    sat, kalin = [], []
    for fa in m.plan["faaliyetler"]:
        kalin.append(len(sat))
        sat.append([fa["kod"], fa["ad"], fa["sure"]])
        for a in fa["alt"]:
            sat.append([a["kod"], a["ad"], a["sure"]])
    tablo_yaz("tablo03-sureler", "Tablo 3 Faaliyet Süreleri", ["Kod", "Faaliyetler", "Süresi, iş günü"], sat,
              ["Ana faaliyet süresi, alt faaliyetlerin ağ üzerindeki toplam açıklığıdır (paralel alt faaliyetler toplanmaz).",
               "Süreler yapay zeka destekli geliştirmeye göre planlanmıştır; klasik tahmin karşılaştırması: tablo09."],
              kalin)


def tablo_zaman(m):
    sat = []
    for a in m.alt:
        r = m.alt_cpm[a["kod"]]
        sat.append([a["no"], a["kod"], r["es"], r["ef"], r["ls"], r["lf"], r["tb"],
                    tarih_tr(m.tk.bas(r["es"])), tarih_tr(m.tk.bit(r["ef"])),
                    "Evet" if r["tb"] == 0 else "—"])
    kritik_alt = [a["kod"] for a in m.alt if m.kritik_mi(a["kod"])]
    tablo_yaz("tablo04-zaman-hesabi", "Tablo 4 Proje Zamanının Hesaplanması",
              ["#", "Kod", "Erken Başlama", "Erken Bitiş", "Geç Başlama", "Geç Bitiş", "Toplam Bolluk",
               "Başlangıç Tarihi", "Bitiş Tarihi", "Kritik"], sat,
              [f"Başlangıç {tarih_tr(m.tk.gun(0))} (Salı); haftada 5 iş günü; Aralık 2026'da resmi tatil yok.",
               "Sayılar iş günü dizinidir (0 = ilk gün başı). Tarihler erken başlama programına göredir.",
               f"Proje süresi {m.sure} iş günü (2 gün tampon dahil); planlanan bitiş {tarih_tr(m.tk.bit(m.sure))}.",
               "Kritik alt faaliyetler: " + ", ".join(kritik_alt) + ".",
               f"Dengeleme sonucu {m.kaydirma_ozeti()} bolluk içinde kaydırılmıştır; uygulanacak program gantt-dengelenmis.png ve tablo08b'dedir."])
    # ana düzey
    sat2 = []
    for k, fa in m.ana.items():
        r = m.ana_cpm[k]
        sat2.append([k, fa["ad"], fa["sure"], ", ".join(fa["onculler"]) or "—", r["es"], r["ef"], r["ls"], r["lf"],
                     r["tb"], tarih_tr(m.tk.bas(r["es"])), tarih_tr(m.tk.bit(r["ef"])),
                     "Evet" if r["tb"] == 0 else "—", fa["sorumlu"]])
    yollar = [" → ".join(y) for y in m.ana_kritik]
    tablo_yaz("tablo04b-zaman-hesabi-ana", "Tablo 4b Ana Faaliyet Düzeyinde Zaman Hesabı",
              ["Kod", "Faaliyet", "Süre", "Öncüller", "Erken Başlama", "Erken Bitiş", "Geç Başlama", "Geç Bitiş",
               "Toplam Bolluk", "Başlangıç Tarihi", "Bitiş Tarihi", "Kritik", "Sorumlu"], sat2,
              ["Kritik yollar: " + " ; ".join(yollar) + f" (tampon hariç {m.sure - m.ana['T']['sure']} iş günü + {m.ana['T']['sure']} gün tampon).",
               "T: proje tamponu (kritik zincir yaklaşımı; faaliyetlere dağıtılmaz)."])


def tablo_is_gucu(m):
    sat, kalin = [], []
    for fa in m.plan["faaliyetler"]:
        kalin.append(len(sat))
        top = sum(sum(m.adam_saat(a).values()) for a in fa["alt"])
        sat.append(["", fa["kod"], fa["ad"], fa["sorumlu"], sayi(top)])
        for a in fa["alt"]:
            sat.append([a_no(m, a["kod"]), a["kod"], a["ad"], atama_metni(m, a.get("atama", {})), sayi(sum(m.adam_saat(a).values()))])
    toplam = sum(sum(m.adam_saat(a).values()) for a in m.alt)
    kalin.append(len(sat))
    sat.append(["", "", "Toplam", "", sayi(toplam)])
    tablo_yaz("tablo05-is-gucu", "Tablo 5 Proje İş Gücünün Planlanması", ["#", "Kod", "Faaliyetler", "İş Gücü", "Adam-saat"],
              sat, [f"Yüzde, kişinin {m.saat} saatlik iş gününün o faaliyete ayrılan payıdır (dengelenmiş plan).",
                    "Ekipte rol ayrımı yoktur; üç kişi eşit proje ekibi üyesidir. Yazılım geliştirme işleri Mehmet Zafer Önder'dedir.",
                    "Kritik iş gücü kaynağı: Mehmet Zafer Önder (kritik yoldaki C, D, E faaliyetlerinin ve G'nin yazılım kısmının tamamında görevli)."],
              kalin)
    # RACI
    sat = []
    for fa in m.plan["faaliyetler"]:
        sat.append([fa["kod"], fa["ad"]] + [fa["raci"].get(p, "") for p in m.ekip_kodlari])
    tablo_yaz("tablo05b-raci", "Tablo 5b RACI Matrisi", ["Kod", "Faaliyet"] + [m.ekip[p]["ad"] for p in m.ekip_kodlari],
              sat, ["R: Yapan (Responsible), A: Hesap veren/onaylayan (Accountable), C: Danışılan (Consulted), I: Bilgilendirilen (Informed).",
                    "Her faaliyette tek bir A vardır."])
    # kişi bazında
    yuk = m.gunluk_yuk()
    sat = []
    top_s = top_tl = 0
    for p in m.ekip_kodlari:
        k = m.ekip[p]
        s = sum(yuk[p])
        sat.append([k["ad"], sayi(s), tl(k["ucret_tl_saat"]), tl(s * k["ucret_tl_saat"])])
        top_s += s
        top_tl += s * k["ucret_tl_saat"]
    sat.append(["Toplam", sayi(top_s), "", tl(top_tl)])
    tablo_yaz("tablo05c-ekip-adam-saat", "Tablo 5c Kişi Bazında Planlanan Adam-saat ve İşçilik Maliyeti",
              ["Kişi", "Adam-saat", "Saatlik ücret (TL, varsayım)", "İşçilik maliyeti (TL)"],
              sat, ["Saatlik ücretler varsayımdır (plan.json → ekip, varsayimlar); ödeme yapılmaz."], [len(sat) - 1])


def tablo_kaynak(m):
    ks = {k["kod"]: k for k in m.plan["kaynaklar"]}
    sat = []
    for a in m.alt:
        if not a.get("kaynaklar"):
            continue
        sat.append([a["no"], a["kod"], a["ad"], ", ".join(ks[k]["kisa"] for k in a["kaynaklar"])])
    yedekler = [k for k in m.plan["kaynaklar"] if k.get("yedek_kaynak")]
    tablo_yaz("tablo06-kaynak-plani", "Tablo 6 Proje Kaynak Planlaması", ["#", "Kod", "Faaliyetler", "Kaynak"], sat,
              ["Kaynak kodları ve ayrıntısı: tablo06b. Fiziksel makine yerine yazılım ve veri kaynakları kullanılır."]
              + [f"{k['kod']} {k['kisa']} tabloda gösterilmez: yalnız {k['yedek_kaynak']} {ks[k['yedek_kaynak']]['kisa']} kullanılamazsa aynı faaliyetlerde onun yerine kullanılır." for k in yedekler])
    sat = []
    for k in m.plan["kaynaklar"]:
        kul = [a["kod"] for a in m.alt if k["kod"] in a.get("kaynaklar", [])]
        kul_metin = ", ".join(kul)
        if k.get("yedek_kaynak"):
            kul = [a["kod"] for a in m.alt if k["yedek_kaynak"] in a.get("kaynaklar", [])]
            kul_metin = f"Yalnız {k['yedek_kaynak']} kullanılamazsa: " + ", ".join(kul)
        sat.append([k["kod"], k["ad"], k["tur"], k["saglama"], yer(m, k["maliyet"]), kul_metin])
    tablo_yaz("tablo06b-kaynak-listesi", "Tablo 6b Kaynak Listesi", ["Kod", "Kaynak", "Tür", "Sağlanma", "Maliyet", "Kullanıldığı faaliyetler"],
              sat, ["K3 ve K4 ekibin önceki iki çalışmasıdır; yeniden kullanım geliştirme süresini kısaltan ana varsayımdır."])


def haftalar(m):
    """[(hafta_no, [gün dizinleri])]"""
    h = {}
    for g in range(m.sure):
        h.setdefault(m.tk.hafta_no(g), []).append(g)
    return sorted(h.items())


def yedek_notu(m):
    y = m.plan["api"]["yedek"]
    return (f"Yedek bütçe (toplama dahil değil): {m.plan['api']['varsayilan']['saglayici']} kullanılamaz ve planlanan "
            f"{tl(m.api_cagri_toplam())} çağrının tümü {y['saglayici']} ({y['model']}) ile yapılırsa tahmini "
            f"{tl(m.yedek_api_tl() / m.plan['api']['usd_tl'], 2)} USD = {tl(m.yedek_api_tl(), 2)} TL; risk karşılığıdır (R11, R17, R18), ayrıntı tablo07c.")


def tablo_butce(m):
    isc, dig = m.gunluk_maliyet()
    sat, kum = [], 0
    for hn, gunler in haftalar(m):
        i = sum(isc[g] for g in gunler)
        d = sum(dig[g] for g in gunler)
        kum += i + d
        g1, g2 = tarih_tr(m.tk.gun(gunler[0])), tarih_tr(m.tk.gun(gunler[-1]))
        sat.append([f"{hn}. hafta", g1 if g1 == g2 else f"{g1}–{g2}", len(gunler),
                    tl(i, 2), tl(d, 2), tl(i + d, 2), tl(kum, 2)])
    sat.append(["Toplam", "", m.sure, tl(sum(isc), 2), tl(sum(dig), 2), tl(sum(isc) + sum(dig), 2), ""])
    ap = m.plan["api"]
    tablo_yaz("tablo07-butce-haftalik", "Tablo 7 Proje Bütçe Planlaması (haftalık nakit akışı)",
              ["Hafta", "Tarih aralığı", "İş günü", "Haftalık işçilik, TL", "Haftalık diğer maliyet, TL", "Haftalık toplam, TL", "Kümülatif, TL"],
              sat, [f"Dengelenmiş plana göre hesaplanmıştır (kaydırılan işler: {m.kaydirma_ozeti()}).",
                    "İşçilik = adam-saat × varsayımsal saatlik ücret (" + ", ".join(sorted({tl(k['ucret_tl_saat']) for k in m.plan['ekip']})) + " TL/saat; ekipte herkes için aynı).",
                    f"Diğer = yapay zeka API kullanımı ({ap['varsayilan']['saglayici']}, {ap['varsayilan']['katman'].lower()}: {tl(sum(m.api_tl(a) for a in m.alt), 2)} TL) + kodlama asistanı aboneliği (aylık 20 USD paket). Kur varsayımı: 1 USD = {tl(ap['usd_tl'], 2)} TL.",
                    yedek_notu(m),
                    "4. haftadaki tek gün proje tamponudur; tamponda planlanmış maliyet yoktur."], [len(sat) - 1])
    # faaliyet bazında
    sat, kalin = [], []
    for fa in m.plan["faaliyetler"]:
        h = sum(sum(m.adam_saat(a).values()) for a in fa["alt"])
        i = sum(m.iscilik_tl(a) for a in fa["alt"])
        c = sum(a.get("api_cagri", 0) for a in fa["alt"])
        p = sum(m.api_tl(a) for a in fa["alt"])
        sat.append([fa["kod"], fa["ad"], sayi(h), tl(i, 2), c, tl(p, 2), tl(i + p, 2)])
    for g in m.plan.get("diger_giderler", []):
        sat.append([g["kod"], g["kalem"] + (" (varsayım)" if g.get("varsayim") else ""), "", "", "", tl(m.diger_gider_tl(g), 2), tl(m.diger_gider_tl(g), 2)])
    th = sum(sum(m.adam_saat(a).values()) for a in m.alt)
    ti = sum(m.iscilik_tl(a) for a in m.alt)
    tc = sum(a.get("api_cagri", 0) for a in m.alt)
    td = sum(dig)
    kalin.append(len(sat))
    sat.append(["", "Toplam", sayi(th), tl(ti, 2), tc, tl(td, 2), tl(ti + td, 2)])
    tablo_yaz("tablo07b-butce-faaliyet", "Tablo 7b Faaliyet Bazında Bütçe",
              ["Kod", "Faaliyet / kalem", "Adam-saat", "İşçilik, TL", "API çağrısı (adet)", "Diğer maliyet, TL", "Toplam, TL"],
              sat, ["API çağrı sayıları plan varsayımıdır (geliştirme denemeleri, ölçüm turları, demo ve prova).",
                    f"API çağrıları varsayılan sağlayıcıyla ({ap['varsayilan']['saglayici']}, {ap['varsayilan']['katman'].lower()}) 0 TL'dir.",
                    yedek_notu(m)], kalin)
    # API hesabı: varsayılan (bütçeye giren) ve yedek (yalnız yedek bütçe) yan yana
    v, y = ap["varsayilan"], ap["yedek"]
    uv, uy = m.api_usd_cagri("varsayilan"), m.api_usd_cagri("yedek")
    bv, by = m._api_birim_tl("varsayilan"), m._api_birim_tl("yedek")
    sat = [
        ["Sağlayıcı", f"{v['saglayici']} ({v['kod']})", f"{y['saglayici']} ({y['kod']})", "Proje kararı 03.12.2026"],
        ["Katman", v["katman"], y["katman"], "Proje kararı"],
        ["Model", v["model"], y["model"], "Proje kararı"],
        ["Girdi birim fiyatı", f"{tl(v['girdi_usd_milyon_token'])} USD / 1M token", f"{tl(y['girdi_usd_milyon_token'])} USD / 1M token",
         f"{v['fiyat_kaynagi']} / {y['fiyat_kaynagi'].lower()}"],
        ["Çıktı birim fiyatı", f"{tl(v['cikti_usd_milyon_token'])} USD / 1M token", f"{tl(y['cikti_usd_milyon_token'])} USD / 1M token",
         f"{v['fiyat_kaynagi']} / {y['fiyat_kaynagi'].lower()}"],
        ["Çağrı başına girdi", f"{tl(ap['girdi_token_cagri'])} token", f"{tl(ap['girdi_token_cagri'])} token", "Varsayım (profil + sohbet geçmişi)"],
        ["Çağrı başına çıktı", f"{tl(ap['cikti_token_cagri'])} token", f"{tl(ap['cikti_token_cagri'])} token", "Varsayım (JSON + cevap önerisi)"],
        ["Çağrı başına maliyet", f"{tl(uv, 4)} USD = {tl(bv, 3)} TL", f"{tl(uy, 4)} USD = {tl(by, 3)} TL", "Hesap"],
        ["Planlanan çağrı sayısı", tl(tc), tl(tc), "Varsayım (tablo07b)"],
        ["Toplam API maliyeti", f"{tl(tc * uv, 2)} USD = {tl(tc * bv, 2)} TL", f"{tl(tc * uy, 2)} USD = {tl(tc * by, 2)} TL", "Hesap"],
        ["Toplam bütçeye dahil mi?", "Evet (planlanan)", "Hayır: yedek bütçe / risk karşılığı", "Karar 03.12.2026; risk R11, R17, R18"],
        ["Dolar kuru", f"1 USD = {tl(ap['usd_tl'], 2)} TL", f"1 USD = {tl(ap['usd_tl'], 2)} TL", "Varsayım"],
    ]
    tablo_yaz("tablo07c-api-maliyeti", "Tablo 7c Yapay Zeka API Maliyeti Hesabı (varsayılan ve yedek sağlayıcı)",
              ["Kalem", "Varsayılan sağlayıcı (bütçede)", "Yedek sağlayıcı (bütçe dışı)", "Kaynak"], sat,
              ["Çağrı başına maliyet = (girdi token × girdi fiyatı + çıktı token × çıktı fiyatı) / 1.000.000.",
               "Ücretsiz katmanda dakikalık ve günlük istek sınırı vardır; ölçüm istekleri hız sınırıyla gönderilir (risk R17).",
               "Yedek tutar, 03.12.2026 öncesi planın (yalnız Claude) API tutarıyla aynı varsayımlardan hesaplanır.",
               "Claude'a geçilirse sağlayıcı hesabında aylık harcama limiti tanımlanması önerilir (risk R11)."])
    return isc, dig


def tablo_dengeleme(m):
    once, sonra = m.gunluk_yuk(True), m.gunluk_yuk(False)
    sat = []
    for g in range(m.sure):
        r = [g + 1, tarih_tr(m.tk.gun(g))]
        for p in m.ekip_kodlari:
            r += [sayi(once[p][g]), sayi(sonra[p][g])]
        sat.append(r)
    sut = ["Gün", "Tarih"]
    for p in m.ekip_kodlari:
        sut += [f"{m.ekip[p]['ad']} öncesi (saat)", f"{m.ekip[p]['ad']} sonrası (saat)"]
    kapasite = m.saat
    asim = {p: [g + 1 for g in range(m.sure) if once[p][g] > kapasite + 1e-9] for p in m.ekip_kodlari}
    asim_s = {p: [g + 1 for g in range(m.sure) if sonra[p][g] > kapasite + 1e-9] for p in m.ekip_kodlari}
    tablo_yaz("tablo08-dengeleme-yuk", "Tablo 8 Dengeleme Öncesi ve Sonrası Günlük İş Yükü", sut, sat,
              [f"Kapasite kişi başı {kapasite} saat/gün.",
               "Aşım olan günler (öncesi): " + "; ".join(f"{m.ekip[p]['ad']}: {', '.join(map(str, v)) or 'yok'}" for p, v in asim.items()) + ".",
               "Aşım olan günler (sonrası): " + "; ".join(f"{m.ekip[p]['ad']}: {', '.join(map(str, v)) or 'yok'}" for p, v in asim_s.items()) + ".",
               f"Öncesi: erken başlama programı ve ilk atama (Mehmet Zafer Önder teknik katkı için B, F, I işlerinde de görevli; E4 erken başlamada E2 ve E3 ile aynı gün). Sonrası: dengelenmiş plan (kaydırılan işler: {m.kaydirma_ozeti()})."])
    sat = []
    for a in m.alt:
        kay = m.temel[a["kod"]]["kaydirma"]
        if "dengeleme_oncesi" not in a and not kay:
            continue
        r = m.alt_cpm[a["kod"]]
        t = m.temel[a["kod"]]
        neden = []
        if "dengeleme_oncesi" in a:
            neden.append("Mehmet Zafer Önder'in payı diğer ekip üyelerine devredildi (kritik yoldaki yazılım işlerinde %100 yüklü)")
        if kay:
            neden.append(m.kaydirma_gerekce(a))
        sat.append([a["kod"], a["ad"], atama_metni(m, m.atama(a, True)), atama_metni(m, a.get("atama", {})),
                    kay, f"{tarih_tr(m.tk.bas(r['es']))} → {tarih_tr(m.tk.bas(t['bs']))}" if kay else tarih_tr(m.tk.bas(r["es"])),
                    r["tb"] - kay, " ; ".join(neden)])
    tablo_yaz("tablo08b-dengeleme-degisiklikleri", "Tablo 8b Dengeleme ve Düzgünleştirme Değişiklikleri",
              ["Kod", "Faaliyet", "Öncesi iş gücü", "Sonrası iş gücü", "Kaydırma (gün)", "Başlangıç", "Kalan bolluk (gün)", "Gerekçe"],
              sat, ["Toplam iş içeriği (adam-saat) korunmuştur; yalnız kişi ve gün dağılımı değişmiştir.",
                    "Proje tamponu (2 gün) kritik zincir yaklaşımıyla sonda tek blok olarak tutulur; dengeleme tamponu tüketmez."])


def tablo_klasik(m):
    kt = m.plan["klasik_tahmin"]
    sat, kalin = [], []
    top = {"a": 0, "m": 0, "b": 0, "te": 0, "var": 0, "ks": 0, "ps": 0, "pt": 0}
    yeni_sure = {}
    for k, v in kt["faaliyetler"].items():
        fa = m.ana[k]
        te = (v["a"] + 4 * v["m"] + v["b"]) / 6
        sd = (v["b"] - v["a"]) / 6
        plan_isc = sum(m.iscilik_tl(a) for a in fa["alt"])
        klasik_isc = plan_isc * te / fa["sure"]
        yeni_sure[k] = te
        sat.append([k, fa["ad"], v["a"], v["m"], v["b"], sayi(te, 2), sayi(sd, 2), tl(klasik_isc, 0),
                    fa["sure"], tl(plan_isc, 0), f"%{tl(100 * (1 - fa['sure'] / te), 0)}", "[doldurulacak]", "[doldurulacak]"])
        for kk, val in (("a", v["a"]), ("m", v["m"]), ("b", v["b"]), ("te", te), ("var", sd ** 2), ("ks", klasik_isc), ("ps", fa["sure"]), ("pt", plan_isc)):
            top[kk] += val
    kalin.append(len(sat))
    sat.append(["", "Geliştirme toplamı (C+D+E+G)", top["a"], top["m"], top["b"], sayi(top["te"], 2), sayi(math.sqrt(top["var"]), 2),
                tl(top["ks"], 0), top["ps"], tl(top["pt"], 0), f"%{tl(100 * (1 - top['ps'] / top['te']), 0)}", "[doldurulacak]", "[doldurulacak]"])
    # proje düzeyi: klasik sürelerle CPM
    dug = {k: {"sure": yeni_sure.get(k, f["sure"]), "onculler": f["onculler"]} for k, f in m.ana.items()}
    r, sure_k = cpm(dug)
    yol_k = " → ".join(kritik_yollar(dug, r)[0])
    isc, dig = m.gunluk_maliyet()
    plan_top = sum(isc) + sum(dig)
    cikar = sum(m.diger_gider_tl(g) for g in m.plan.get("diger_giderler", []) if g["kod"] in kt.get("cikarilan_giderler", []))
    klasik_top = plan_top - top["pt"] + top["ks"] - cikar
    kalin.append(len(sat))
    sat.append(["", "Proje toplamı (tampon dahil)", "", "", "", sayi(sure_k, 2), "", tl(klasik_top, 0), m.sure, tl(plan_top, 0),
                f"%{tl(100 * (1 - m.sure / sure_k), 0)}", "[doldurulacak]", "[doldurulacak]"])
    tablo_yaz("tablo09-klasik-karsilastirma", "Tablo 9 Klasik Tahmin (Yapay Zekasız, PERT) ile Yapay Zeka Destekli Planın Karşılaştırılması",
              ["Kod", "Faaliyet", "a (iyimser)", "m (en olası)", "b (kötümser)", "Klasik te (PERT), gün", "σ, gün",
               "Klasik işçilik, TL", "YZ destekli plan, gün", "YZ destekli işçilik, TL", "Planlanan süre kazancı",
               "Gerçekleşen süre, gün", "Gerçekleşen maliyet, TL"], sat,
              [f"te = (a + 4m + b) / 6, σ = (b − a) / 6. Klasik tahminler {kt['kaynak'].lower()}.",
               "Klasik işçilik = YZ destekli plandaki iş gücü karışımı × (te / plan süresi). Toplam satırında σ = √(Σσ²).",
               f"Proje satırı: klasik sürelerle yeniden hesaplanan kritik yol {yol_k}; toplam bütçe API dahil. {kt['cikarilan_gider_notu']}",
               f"API maliyeti iki senaryoda da varsayılan sağlayıcıyla ({m.plan['api']['varsayilan']['saglayici']}, {m.plan['api']['varsayilan']['katman'].lower()}) {tl(sum(m.api_tl(a) for a in m.alt), 2)} TL'dir; yedek sağlayıcı tutarı ({tl(m.yedek_api_tl(), 2)} TL) iki senaryoda da bütçe dışıdır, bu yüzden karşılaştırma etkilenmez.",
               "Gerçekleşen sütunları proje sonunda zaman-kaydi.xlsx'ten doldurulacaktır."], kalin)
    return {"klasik_sure": sure_k, "klasik_butce": klasik_top, "klasik_gelistirme_te": top["te"]}


def tablo_kpi(m, butce):
    sat = []
    for k in m.plan["kpi"]:
        hedef = k["hedef"]
        olcum = k["olcum"]
        if k["kod"] == "KPI-6":
            olcum = f"Gerçekleşen süre / {m.sure} iş günü (tampon dahil, bitiş {tarih_tr(m.tk.bit(m.sure))})"
        if k["kod"] == "KPI-7":
            olcum = f"Gerçekleşen maliyet / {tl(butce, 0)} TL"
        sat.append([k["kod"], k["ad"], olcum, hedef, "[doldurulacak]", "[doldurulacak]"])
    tablo_yaz("tablo10-kpi", "Tablo 10 Proje Performans Göstergeleri (KPI)", ["Kod", "Gösterge", "Nasıl ölçülür", "Hedef", "Gerçekleşen", "Durum"],
              sat, ["KPI-1…5 PROJE_OZETI §10'dan; KPI-6 ve KPI-7 dersin örnek raporundaki süre ve bütçe kullanım göstergeleridir; KPI-8, 03.12.2026 kapsam eklemesiyle (birimler ve görev takibi, Plan değişikliği 2) eklenen prototip göstergesidir.",
                    "Gerçekleşen değerler ölçüm (G1–G3) ve zaman kaydından gelecektir; uydurulmaz."])
    sat = []
    for b in m.plan["basari_kriterleri"]:
        for i, md in enumerate(b["maddeler"]):
            sat.append([b["baslik"] if i == 0 else "", md])
    tablo_yaz("tablo10b-basari-kriterleri", "Tablo 10b Başarı Kriterleri", ["Başlık", "Kriter"], sat)


def tablo_varsayimlar(m):
    sat = [[v["konu"], v["deger"], v["kaynak"]] for v in m.plan["varsayimlar"]]
    tablo_yaz("tablo11-varsayimlar", "Tablo 11 Planlama Varsayımları", ["Konu", "Değer", "Kaynak"], sat,
              ["Bu varsayımlar değişirse plan.json güncellenir ve betikler yeniden çalıştırılır."])


# ================================================================ şekiller
def _gantt(m, ad, baslik, dengelenmis):
    satirlar = list(m.alt)
    n = len(satirlar)
    fig, ax = plt.subplots(figsize=(7.4, 8.6))
    # ana faaliyet bantları
    onceki, bant = None, 0
    for i, a in enumerate(satirlar):
        if a["ana"] != onceki:
            bant ^= 1
            onceki = a["ana"]
        if bant:
            ax.axhspan(i - 0.5, i + 0.5, color="#F3F5F8", zorder=0, lw=0)
    for i, a in enumerate(satirlar):
        r = m.alt_cpm[a["kod"]]
        bs = m.temel[a["kod"]]["bs"] if dengelenmis else r["es"]
        tampon = m.tampon_mu(a)
        renk = TAMPON if tampon else (KRITIK if r["tb"] == 0 else NORMAL)
        ax.barh(i, a["sure"] - 0.08, left=bs + 0.04, height=0.62, color=renk if not tampon else "white",
                edgecolor=renk, hatch="////" if tampon else None, lw=1.0 if tampon else 0, zorder=3)
        bolluk = r["lf"] - (bs + a["sure"])
        if bolluk > 0 and not tampon:
            ax.plot([bs + a["sure"], r["lf"]], [i, i], color=GRI, lw=1.0, zorder=2)
            ax.plot([r["lf"], r["lf"]], [i - 0.18, i + 0.18], color=GRI, lw=1.0, zorder=2)
        if dengelenmis and m.temel[a["kod"]]["kaydirma"]:
            ax.barh(i, a["sure"] - 0.08, left=r["es"] + 0.04, height=0.62, facecolor="none",
                    edgecolor=NORMAL, ls=(0, (2, 2)), lw=0.8, zorder=2)
    ax.set_yticks(range(n))
    ax.set_yticklabels([f"{a['kod']}  {a['kisa']}" for a in satirlar], fontsize=7.2)
    ax.invert_yaxis()
    ax.set_ylim(n - 0.5, -0.5)
    _takvim_ekseni(ax, m)
    ax.set_title(baslik, loc="left", color=METIN, pad=22)
    ogeler = [Patch(color=KRITIK, label="Kritik faaliyet"), Patch(color=NORMAL, label="Kritik olmayan faaliyet"),
              Patch(facecolor="white", edgecolor=TAMPON, hatch="////", label="Proje tamponu"),
              Line2D([0], [0], color=GRI, lw=1, label="Toplam bolluk")]
    if dengelenmis:
        ogeler.append(Patch(facecolor="none", edgecolor=NORMAL, ls="--", label="Kaydırma öncesi konum"))
    ax.legend(handles=ogeler, loc="upper center", bbox_to_anchor=(0.42, -0.075), ncol=3 if not dengelenmis else 3,
              frameon=False, fontsize=7.2, handlelength=1.8)
    sekil_kaydet(fig, ad, baslik)


def _takvim_ekseni(ax, m, ust_etiket=True):
    ax.set_xlim(0, m.sure)
    ax.set_xticks([g + 0.5 for g in range(m.sure)])
    ax.set_xticklabels([gun_tarih(m, g) for g in range(m.sure)], fontsize=7, rotation=90)
    ax.tick_params(axis="x", length=0)
    ax.tick_params(axis="y", length=0)
    for g in range(m.sure + 1):
        ax.axvline(g, color=IZGARA, lw=0.5, zorder=1)
    for hn, gunler in haftalar(m):
        ax.axvline(gunler[0], color="#9AA3AE", lw=1.0, zorder=1)
        if ust_etiket:
            ax.text((gunler[0] + gunler[-1] + 1) / 2, 1.005, f"{hn}. hafta", transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=7.5, color=METIN)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)


def sekil_gantt_ozet(m):
    kodlar = list(m.ana)
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    for i, k in enumerate(kodlar):
        r = m.ana_cpm[k]
        fa = m.ana[k]
        tampon = fa.get("tampon")
        renk = TAMPON if tampon else (KRITIK if r["tb"] == 0 else NORMAL)
        ax.barh(i, fa["sure"] - 0.08, left=r["es"] + 0.04, height=0.6, color=renk if not tampon else "white",
                edgecolor=renk, hatch="////" if tampon else None, lw=1.0 if tampon else 0, zorder=3)
        if r["tb"] > 0:
            ax.plot([r["ef"], r["lf"]], [i, i], color=GRI, lw=1.0, zorder=2)
            ax.plot([r["lf"], r["lf"]], [i - 0.18, i + 0.18], color=GRI, lw=1.0, zorder=2)
        ax.text(r["es"] + 0.15, i, f"{fa['sure']} g", va="center", ha="left", fontsize=7,
                color="white" if not tampon else METIN, zorder=4,
                bbox=dict(fc="white", ec="none", pad=1) if tampon else None)
    ax.set_yticks(range(len(kodlar)))
    ax.set_yticklabels([f"{k}  {m.ana[k]['ad']}" for k in kodlar], fontsize=7.2)
    ax.set_ylim(len(kodlar) - 0.5, -0.5)
    _takvim_ekseni(ax, m)
    baslik = "Ana faaliyet düzeyinde Gantt şeması (erken başlama programı)"
    ax.set_title(baslik, loc="left", color=METIN, pad=22)
    ax.legend(handles=[Patch(color=KRITIK, label="Kritik"), Patch(color=NORMAL, label="Kritik olmayan"),
                       Patch(facecolor="white", edgecolor=TAMPON, hatch="////", label="Proje tamponu"),
                       Line2D([0], [0], color=GRI, lw=1, label="Toplam bolluk")],
              loc="upper center", bbox_to_anchor=(0.4, -0.2), ncol=4, frameon=False, fontsize=7.2)
    sekil_kaydet(fig, "gantt-ozet", baslik)


AG_Y = {"A": 0, "C": 0, "D": 0, "E": 0, "G": 0, "H": 0, "B": 1.25, "F": 1.25, "I": -1.25, "R": -1.25, "T": 0}


def sekil_ag(m):
    # katman = en uzun öncül zinciri
    katman = {}
    for k in m.ana:  # plan sırası topolojik değil; özyinelemeli hesapla
        pass

    def kat(k):
        if k not in katman:
            katman[k] = 1 + max((kat(o) for o in m.ana[k]["onculler"]), default=-1)
        return katman[k]

    for k in m.ana:
        kat(k)
    dx, w, h = 2.05, 1.62, 1.02
    poz = {k: (katman[k] * dx, AG_Y.get(k, 0)) for k in m.ana}
    fig, ax = plt.subplots(figsize=(10.2, 4.6))
    # oklar
    for k, fa in m.ana.items():
        for o in fa["onculler"]:
            kritik = m.ana_cpm[k]["tb"] == 0 and m.ana_cpm[o]["tb"] == 0 and m.ana_cpm[o]["ef"] == m.ana_cpm[k]["es"]
            x0, y0 = poz[o]
            x1, y1 = poz[k]
            renk = KRITIK if kritik else "#6B7684"
            if y0 != y1 and katman[k] - katman[o] > 1:
                # dirsekli ok: önce yatay, sonra hedef kutunun üst/alt kenarına dikey (aradaki kutuları kesmez)
                hedef_y = y1 + (h / 2 if y0 > y1 else -h / 2)
                ax.annotate("", xy=(x1, hedef_y), xytext=(x0 + w / 2, y0),
                            arrowprops=dict(arrowstyle="-|>", color=renk, lw=1.6 if kritik else 1.0, shrinkA=0,
                                            shrinkB=1, mutation_scale=10, connectionstyle="angle,angleA=0,angleB=90,rad=0"))
                continue
            ax.annotate("", xy=(x1 - w / 2, y1), xytext=(x0 + w / 2, y0),
                        arrowprops=dict(arrowstyle="-|>", color=renk,
                                        lw=1.6 if kritik else 1.0, shrinkA=0, shrinkB=1, mutation_scale=10))
    for k, fa in m.ana.items():
        r = m.ana_cpm[k]
        x, y = poz[k]
        tampon = fa.get("tampon")
        kritik = r["tb"] == 0 and not tampon
        kenar = TAMPON if tampon else (KRITIK if kritik else NORMAL)
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc="white", ec=kenar, lw=1.8 if kritik else 1.2, zorder=3))
        for yy in (y + h / 2 - 0.26, y - h / 2 + 0.26):
            ax.plot([x - w / 2, x + w / 2], [yy, yy], color=kenar, lw=0.6, zorder=4)
        for xx in (x - w / 6, x + w / 6):
            ax.plot([xx, xx], [y + h / 2 - 0.26, y + h / 2], color=kenar, lw=0.6, zorder=4)
            ax.plot([xx, xx], [y - h / 2, y - h / 2 + 0.26], color=kenar, lw=0.6, zorder=4)
        ust, alt = y + h / 2 - 0.13, y - h / 2 + 0.13
        for xx, t in ((x - w / 3, r["es"]), (x, fa["sure"]), (x + w / 3, r["ef"])):
            ax.text(xx, ust, str(t), ha="center", va="center", fontsize=7.5, zorder=5, color=METIN)
        for xx, t in ((x - w / 3, r["ls"]), (x, r["tb"]), (x + w / 3, r["lf"])):
            ax.text(xx, alt, str(t), ha="center", va="center", fontsize=7.5, zorder=5,
                    color=KRITIK if (xx == x and r["tb"] == 0 and not tampon) else METIN)
        ad = _sar(fa.get("kisa", fa["ad"]), 20)
        ax.text(x, y + 0.04, f"{k}", ha="center", va="bottom", fontsize=9, weight="bold", color=kenar, zorder=5)
        ax.text(x, y + 0.0, ad, ha="center", va="top", fontsize=6.2, color=METIN, zorder=5, linespacing=1.0)
    # gösterim kutusu
    lx, ly = poz["A"][0], -1.25
    ax.add_patch(Rectangle((lx - w / 2, ly - h / 2), w, h, fc="white", ec=GRI, lw=1, zorder=3))
    for yy in (ly + h / 2 - 0.26, ly - h / 2 + 0.26):
        ax.plot([lx - w / 2, lx + w / 2], [yy, yy], color=GRI, lw=0.6)
    for xx in (lx - w / 6, lx + w / 6):
        ax.plot([xx, xx], [ly + h / 2 - 0.26, ly + h / 2], color=GRI, lw=0.6)
        ax.plot([xx, xx], [ly - h / 2, ly - h / 2 + 0.26], color=GRI, lw=0.6)
    for xx, t in ((lx - w / 3, "ES"), (lx, "Süre"), (lx + w / 3, "EF")):
        ax.text(xx, ly + h / 2 - 0.13, t, ha="center", va="center", fontsize=6.5, color=METIN)
    for xx, t in ((lx - w / 3, "LS"), (lx, "Bolluk"), (lx + w / 3, "LF")):
        ax.text(xx, ly - h / 2 + 0.13, t, ha="center", va="center", fontsize=6.5, color=METIN)
    ax.text(lx, ly, "Kod / faaliyet", ha="center", va="center", fontsize=6.5, color=METIN)
    ax.text(lx, ly - h / 2 - 0.12, "Gösterim", ha="center", va="top", fontsize=7, color=GRI)
    xs = [p[0] for p in poz.values()]
    ax.set_xlim(min(xs) - w / 2 - 0.1, max(xs) + w / 2 + 0.1)
    ax.set_ylim(-1.25 - h / 2 - 0.35, 1.25 + h / 2 + 0.1)
    ax.set_aspect("equal")
    ax.axis("off")
    yol = " → ".join(m.ana_kritik[0][:-2]) + " / " + m.ana_kritik[1][-2]
    baslik = "Faaliyet ağ diyagramı (AON) ve kritik yol"
    ax.set_title(baslik, loc="left", color=METIN)
    ax.legend(handles=[Line2D([0], [0], color=KRITIK, lw=1.6, label="Kritik yol: " + " → ".join(m.ana_kritik[0])
                              + " ve " + " → ".join(m.ana_kritik[1][-3:])),
                       Line2D([0], [0], color="#6B7684", lw=1.0, label="Kritik olmayan bağ")],
              loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2, frameon=False, fontsize=7.5)
    sekil_kaydet(fig, "ag-diyagrami", baslik)


def _sar(metin, n):
    kel, sat, cur = metin.split(), [], ""
    for k in kel:
        if len(cur) + len(k) + 1 > n and cur:
            sat.append(cur)
            cur = k
        else:
            cur = (cur + " " + k).strip()
    sat.append(cur)
    return "\n".join(sat[:3])


def sekil_kaynak_yuku(m):
    once, sonra = m.gunluk_yuk(True), m.gunluk_yuk(False)
    gun = m.sure - m.ana["T"]["sure"]  # tampon günleri boş; çizimde gösterilmez
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 6.2), sharex=True, sharey=True)
    bw = 0.26
    for ax, veri, alt_b in ((axs[0], once, "Dengeleme öncesi (erken başlama, ilk atama)"),
                            (axs[1], sonra, f"Dengeleme sonrası ({m.kaydirma_ozeti()} kaydırıldı, Mehmet Zafer Önder'in B/F/I payları devredildi)")):
        for j, p in enumerate(m.ekip_kodlari):
            xs = [g + (j - 1) * (bw + 0.02) for g in range(gun)]
            ys = veri[p][:gun]
            ax.bar(xs, ys, width=bw, color=KISI_RENK[p], label=m.ekip[p]["ad"], zorder=3)
            for x, y in zip(xs, ys):
                if y > m.saat + 1e-9:
                    ax.text(x, y + 0.2, f"%{int(round(100 * y / m.saat))}", ha="center", va="bottom", fontsize=6.5,
                            color=KRITIK, weight="bold")
        ax.axhline(m.saat, color=KRITIK, ls="--", lw=1.0, zorder=4)
        ax.text(gun - 0.55, m.saat + 0.25, f"Kapasite {m.saat} saat", ha="right", va="bottom", fontsize=7, color=KRITIK)
        ax.set_title(alt_b, loc="left", fontsize=8.5, color=METIN, weight="normal")
        ax.set_ylabel("Saat / gün")
        ax.set_ylim(0, 14)
        ax.set_yticks([0, 4, 8, 12])
        ax.grid(axis="y", color=IZGARA, lw=0.6, zorder=0)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axs[1].set_xticks(range(gun))
    axs[1].set_xticklabels([gun_tarih(m, g) for g in range(gun)], fontsize=7, rotation=90)
    axs[0].legend(loc="upper right", frameon=False, fontsize=7, ncol=1)
    baslik = "Kişi başı günlük iş yükü: dengeleme öncesi ve sonrası"
    fig.suptitle(baslik, x=0.01, ha="left", fontsize=10, weight="bold", color=METIN)
    fig.tight_layout()
    sekil_kaydet(fig, "kaynak-yuku", baslik)


def sekil_butce(m, isc, dig):
    hs = haftalar(m)
    def aralik(g):
        a, b = m.tk.gun(g[0]).strftime("%d.%m"), m.tk.gun(g[-1]).strftime("%d.%m")
        return a if a == b else f"{a}–{b}"

    tampon_gun = {g for a in m.alt if m.tampon_mu(a) for g in range(m.temel[a["kod"]]["bs"], m.temel[a["kod"]]["bf"])}
    etiket = [f"{hn}. hafta\n{aralik(g)}" + ("\n(tampon)" if set(g) <= tampon_gun else "") for hn, g in hs]
    hi = [sum(isc[g] for g in gl) for _, gl in hs]
    hd = [sum(dig[g] for g in gl) for _, gl in hs]
    kum, t = [], 0
    for a, b in zip(hi, hd):
        t += a + b
        kum.append(t)
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 6.0), sharex=True, gridspec_kw={"height_ratios": [1.15, 1]})
    x = list(range(len(hs)))
    ax = axs[0]
    ax.bar(x, [v / 1000 for v in hi], width=0.55, color="#2B5797", label="İşçilik", zorder=3)
    ax.bar(x, [v / 1000 for v in hd], width=0.55, bottom=[v / 1000 for v in hi], color="#B8650C",
           label="Diğer (API, abonelik)", zorder=3, edgecolor="white", lw=1)
    for xi, a, b in zip(x, hi, hd):
        ax.text(xi, (a + b) / 1000 + 1.2, f"{tl(a + b)} TL", ha="center", va="bottom", fontsize=7.5, color=METIN)
    ax.set_ylabel("Haftalık harcama (bin TL)")
    ax.set_ylim(0, max(a + b for a, b in zip(hi, hd)) / 1000 * 1.25)
    ax.set_title("Haftalık planlanan harcama", loc="left", fontsize=8.5, weight="normal", color=METIN)
    ax.legend(frameon=False, fontsize=7.5, loc="upper right")
    ax2 = axs[1]
    ax2.plot(x, [v / 1000 for v in kum], color=LACIVERT, lw=2, marker="o", ms=6, zorder=3)
    for xi, v in zip(x, kum):
        ax2.text(xi, v / 1000 + 12, f"{tl(v)} TL", ha="center", va="bottom", fontsize=7.5, color=METIN,
                 bbox=dict(fc="white", ec="none", pad=1.5))
    ax2.set_ylabel("Kümülatif (bin TL)")
    ax2.set_ylim(0, kum[-1] / 1000 * 1.25)
    ax2.set_title("Kümülatif planlanan harcama", loc="left", fontsize=8.5, weight="normal", color=METIN)
    ax2.set_xticks(x)
    ax2.set_xticklabels(etiket, fontsize=7.5)
    for a in axs:
        a.grid(axis="y", color=IZGARA, lw=0.6, zorder=0)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    baslik = f"Proje bütçe planlaması: haftalık nakit akışı (toplam {tl(kum[-1])} TL)"
    fig.suptitle(baslik, x=0.01, ha="left", fontsize=10, weight="bold", color=METIN)
    fig.tight_layout()
    sekil_kaydet(fig, "butce", baslik)


def risk_duzey(m, puan):
    for lo, hi, ad in m.plan["risk_olcek"]["duzey"]:
        if lo <= puan <= hi:
            return ad
    return "?"


DUZEY_RENK = {"Düşük": "#DCEFD9", "Orta": "#FBE7B5", "Yüksek": "#F4C2BC"}


def sekil_risk(m):
    fig, ax = plt.subplots(figsize=(7.0, 5.6))
    for o in range(1, 6):
        for e in range(1, 6):
            ax.add_patch(Rectangle((e - 0.5, o - 0.5), 1, 1, fc=DUZEY_RENK[risk_duzey(m, o * e)], ec="white", lw=2))
            ax.text(e + 0.42, o - 0.42, str(o * e), ha="right", va="bottom", fontsize=6.5, color="#6B7684")
    hucre = {}
    for r in m.plan["riskler"]:
        hucre.setdefault((r["olasilik"], r["etki"]), []).append(r["kod"])
    for (o, e), kodlar in hucre.items():
        sat = [", ".join(kodlar[i:i + 2]) for i in range(0, len(kodlar), 2)]
        ax.text(e, o + 0.02, "\n".join(sat), ha="center", va="center", fontsize=8, weight="bold", color=METIN, linespacing=1.3)
    ol = m.plan["risk_olcek"]
    ax.set_xticks(range(1, 6))
    ax.set_xticklabels([f"{i}\n{ol['etki'][str(i)]}" for i in range(1, 6)], fontsize=7.5)
    ax.set_yticks(range(1, 6))
    ax.set_yticklabels([f"{ol['olasilik'][str(i)]} {i}" for i in range(1, 6)], fontsize=7.5)
    ax.set_xlim(0.5, 5.5)
    ax.set_ylim(0.5, 5.5)
    ax.set_xlabel("Etki")
    ax.set_ylabel("Olasılık")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_aspect("equal")
    baslik = f"Risk matrisi (olasılık × etki), {len(m.plan['riskler'])} risk"
    ax.set_title(baslik, loc="left", color=METIN)
    ax.legend(handles=[Patch(color=DUZEY_RENK[d], label=f"{d} ({lo}–{hi})") for lo, hi, d in ol["duzey"]],
              loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=7.5, title="Düzey (puan)", title_fontsize=7.5)
    sekil_kaydet(fig, "risk-matrisi", baslik)


# ================================================================ risk kaydı
def risk_kaydi(m):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    sut = ["Kod", "Risk", "Kategori", "Olasılık (1–5)", "Etki (1–5)", "Puan", "Düzey", "Önlem", "Sahip", "Durum",
           "Son güncelleme", "Kaynak", "Not"]
    tarih = tarih_tr(__import__("datetime").date.fromisoformat(m.plan["proje"]["plan_tarihi"]))
    satir = []
    for r in sorted(m.plan["riskler"], key=lambda r: (-r["olasilik"] * r["etki"], r["kod"])):
        p = r["olasilik"] * r["etki"]
        satir.append([r["kod"], yer(m, r["risk"]), r["kategori"], r["olasilik"], r["etki"], p, risk_duzey(m, p), yer(m, r["onlem"]),
                      m.ekip[r["sahip"]]["ad"], r.get("durum", "Açık"), tarih_tr(__import__("datetime").date.fromisoformat(r["guncelleme"])) if r.get("guncelleme") else tarih,
                      r["kaynak"], yer(m, r.get("not", ""))])
    wb = Workbook()
    ws = wb.active
    ws.title = "Risk kaydı"
    ws.append(sut)
    for s in satir:
        ws.append(s)
    n = len(satir) + 1
    for i in range(2, n + 1):  # puan ve düzey formülle (ekip güncellediğinde kendini hesaplar)
        ws[f"F{i}"] = f"=D{i}*E{i}"
        ws[f"G{i}"] = f'=IF(F{i}>=10,"Yüksek",IF(F{i}>=5,"Orta","Düşük"))'
    baslik_dolgu = PatternFill("solid", fgColor="1F3864")
    ince = Side(style="thin", color="C8CDD3")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = baslik_dolgu
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    for row in ws.iter_rows(min_row=2, max_row=n):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = Border(top=ince, bottom=ince, left=ince, right=ince)
    for i, s in enumerate(satir, start=2):
        ws[f"G{i}"].fill = PatternFill("solid", fgColor=DUZEY_RENK[s[6]].lstrip("#"))
    for harf, gen in zip("ABCDEFGHIJKLM", [6, 38, 13, 10, 9, 7, 9, 55, 16, 10, 13, 13, 30]):
        ws.column_dimensions[harf].width = gen
    ws.freeze_panes = "C2"
    dv = DataValidation(type="list", formula1='"Açık,İzleniyor,Gerçekleşti,Kapandı"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"J2:J{n + 30}")
    dv2 = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True)
    ws.add_data_validation(dv2)
    dv2.add(f"D2:E{n + 30}")
    ol = wb.create_sheet("Ölçek")
    ol.append(["Değer", "Olasılık", "Etki"])
    for k in range(1, 6):
        ol.append([k, m.plan["risk_olcek"]["olasilik"][str(k)], m.plan["risk_olcek"]["etki"][str(k)]])
    ol.append([])
    ol.append(["Düzey", "Puan aralığı"])
    for lo, hi, d in m.plan["risk_olcek"]["duzey"]:
        ol.append([d, f"{lo}–{hi}"])
    ol.append([])
    ol.append([m.plan["risk_olcek"]["not"]])
    ol.column_dimensions["A"].width = 14
    ol.column_dimensions["B"].width = 16
    wb.save(KOK / "risk-kaydi.xlsx")
    URETILEN.append(("risk-kaydi.xlsx", "Risk kaydı (ekip güncelleyecek; Puan/Düzey formüllü)"))
    # md (+ csv tablolar altında)
    notlu = [f"{s[0]}: {s[12]}" for s in satir if s[12]]
    tablo_yaz("tablo12-risk-kaydi", "Tablo 12 Risk Kaydı", sut[:12], [s[:12] for s in satir],
              [m.plan["risk_olcek"]["not"], "Durumlar 'Son güncelleme' sütunundaki tarihin durumudur; güncel kayıt risk-kaydi.xlsx'tedir.",
               "Kaynak 'Eklendi': PROJE_OZETI §11'de olmayan, planlama sırasında eklenen riskler; R17–R19 03.12.2026 sağlayıcı kararıyla (Plan değişikliği 1), R20 aynı gün kapsam eklemesiyle (Plan değişikliği 2) eklendi.",
               yedek_notu(m)] + notlu)
    md = (TABLO / "tablo12-risk-kaydi.md").read_text(encoding="utf-8")
    (KOK / "risk-kaydi.md").write_text(md.replace("# Tablo 12 Risk Kaydı", "# Risk Kaydı (Esnaf Asistanı)\n\n"
                                                  "Bu dosya `cpm.py` ile plan.json'dan üretilir. Güncel takip `risk-kaydi.xlsx`'te yapılır.", 1),
                                       encoding="utf-8")
    URETILEN.append(("risk-kaydi.md", "Risk kaydı (md)"))


# ================================================================ değişiklik kaydı
def degisiklik_kaydi(m, butce):
    """plan.json → degisiklik_kaydi. Bütçe ve süre etkisi betikle hesaplanır (rapor bölüm 16).

    Her değişikliğin bütçe farkı türüne göre hesaplanır ve bugünkü bütçeden geriye doğru zincirlenir:
      api_saglayici : planlanan API tutarı yedek sağlayıcı fiyatından varsayılana iner
      is_eklenmesi  : eklenen_alt_faaliyetler'in planlanan maliyeti (işçilik + API) eklenir
    """
    import datetime
    b = m.plan["proje_ozeti_beklenen"]
    api_simdi = sum(m.api_tl(a) for a in m.alt)
    yedek = m.yedek_api_tl()
    yollar = [[k for k in y if not m.ana[k].get("tampon")] for y in m.ana_kritik]
    yol = " ve ".join(" → ".join(y) for y in yollar)
    cp_suresi = m.ana_cpm["T"]["es"]
    bitis = m.tk.bit(m.sure)
    ayni = (b["kritik_yol"] in yollar and cp_suresi == b["kritik_yol_suresi"] and m.sure == b["toplam_sure"]
            and bitis.isoformat() == b["bitis_tarihi"])
    tampon = m.ana["T"]["sure"]
    kayitlar = m.plan.get("degisiklik_kaydi", [])

    def fark(d):
        tur = d.get("butce_turu", "api_saglayici")
        if tur == "api_saglayici":
            return api_simdi - yedek
        if tur == "is_eklenmesi":
            return sum(m.butce_alt(m.alt_s[k]) for k in d.get("eklenen_alt_faaliyetler", []))
        return 0.0

    # bugünkü bütçeden geriye: her değişikliğin önceki/yeni toplamı
    tutar, yeni_t = {}, butce
    for d in reversed(kayitlar):
        f = fark(d)
        tutar[d["no"]] = (yeni_t - f, yeni_t, f)
        yeni_t -= f
    sat, notlar, sonuc = [], [], {}
    for d in kayitlar:
        etk = d["etkilenen_alt_faaliyetler"]
        onceki, yeni, f = tutar[d["no"]]
        # duyarlılık: etkilenen alt faaliyetlerden biri 1 gün uzarsa tamponsuz kritik yol kaç gün olur?
        duy, kritik_etk = [], []
        for k in etk:
            dug = {kk: dict(v) for kk, v in m.alt_dug.items()}
            dug[k]["sure"] += 1
            r, _ = cpm(dug)
            yeni_s = max(r[x]["ef"] for x in dug if not m.tampon_mu(m.alt_s[x]))
            tb = m.alt_cpm[k]["tb"] - m.temel[k]["kaydirma"]
            duy.append(f"{k} (bolluk {tb}): +1 gün → tamponsuz süre {yeni_s} gün")
            if yeni_s > cp_suresi:
                kritik_etk.append(k)
        tur = d.get("butce_turu", "api_saglayici")
        if tur == "api_saglayici":
            butce_etki = (f"Planlanan API maliyeti {tl(yedek, 2)} TL → {tl(api_simdi, 2)} TL; toplam bütçe {tl(onceki, 2)} TL → "
                          f"{tl(yeni, 2)} TL (fark −{tl(-f, 2)} TL). Claude'a geçiş için yedek bütçe {tl(yedek, 2)} TL "
                          "toplama eklenmedi (risk karşılığı: R11, R17, R18).")
        elif abs(f) < 0.005:
            butce_etki = f"Değişmez: toplam bütçe {tl(yeni, 2)} TL. {d.get('butce_notu', '')}".strip()
        else:
            eklenen = d.get("eklenen_alt_faaliyetler", [])
            ah = sum(sum(m.adam_saat(m.alt_s[k]).values()) for k in eklenen)
            api_ek = sum(m.api_tl(m.alt_s[k]) for k in eklenen)
            butce_etki = (f"Eklenen {', '.join(eklenen)}: {sayi(ah)} adam-saat × varsayımsal ücret"
                          + (f" + API {tl(api_ek, 2)} TL" if api_ek else " (API çağrısı yok: yapay zeka şeması değişmedi, 0 TL)")
                          + f"; toplam bütçe {tl(onceki, 2)} TL → {tl(yeni, 2)} TL (fark +{tl(f, 2)} TL, %{tl(100 * f / onceki, 2)}). "
                          + d.get("butce_notu", "")).strip()
        sure_etki = (f"{d['ek_is_notu']} Betik doğrulaması: kritik yol {yol} ({cp_suresi} gün + {tampon} gün tampon), "
                     f"proje süresi {m.sure} iş günü, bitiş {tarih_tr(bitis)}: "
                     + ("PROJE_OZETI §8 ile aynı, değişmedi." if ayni else "PROJE_OZETI §8'den FARKLI, kontrol edin."))
        sat.append([d["no"], tarih_tr(datetime.date.fromisoformat(d["tarih"])), d["degisiklik"], d["neden"],
                    ", ".join(etk) + " · kaynak: " + ", ".join(d["etkilenen_kaynaklar"]) + " · risk: " + ", ".join(d["etkilenen_riskler"]),
                    butce_etki, sure_etki, d["karar_veren"]])
        if kritik_etk:
            sonra = (f"{', '.join(kritik_etk)} kritik yolda (bolluk 0) olduğundan ek iş bunlardan birini 1 gün uzatırsa {tampon} günlük "
                     f"proje tamponundan 1 gün tüketilir; bitiş tarihi ({tarih_tr(bitis)}) tampon sayesinde değişmez.")
            bolluklu = [k for k in etk if k not in kritik_etk]
            if bolluklu:
                sonra += f" {', '.join(bolluklu)} 1 gün uzasa da bolluğu içinde kalır."
        else:
            sonra = "Etkilenen işlerin hiçbiri 1 gün uzadığında kritik yolu uzatmaz."
        notlar.append(f"Değişiklik {d['no']} duyarlılık (betik): " + "; ".join(duy) + ". " + sonra)
        sonuc[str(d["no"])] = {"onceki_toplam_tl": round(onceki, 2), "yeni_toplam_tl": round(yeni, 2),
                               "fark_tl": round(f, 2), "kritik_yol_degismedi": ayni}
    # geriye uyum: rapor/sunum betikleri üst düzey anahtarları 1. değişiklik (sağlayıcı) için okur;
    # tüm değişiklikler "degisiklikler" altında
    tum = sonuc
    sonuc = dict(tum.get("1", {}))
    sonuc["yedek_api_tl"] = round(yedek, 2)
    sonuc["degisiklikler"] = tum
    sonuc["guncel_toplam_tl"] = round(butce, 2)
    notlar.append("Kaynak: plan.json → degisiklik_kaydi; tutarlar ve süre doğrulaması cpm.py ile hesaplanır. Karar metni: PROJE_OZETI.md karar kaydı.")
    notlar.append("Değişiklik kontrolü: her değişiklik önce karar kaydına yazılır, sonra plan.json'a işlenir ve cpm.py ile süre, maliyet ve "
                  "kritik yol etkisi yeniden hesaplanır; tamponu tüketen bir değişiklik ekip onayı gerektirir (risk R06).")
    tablo_yaz("tablo14-degisiklik-kaydi", "Tablo 14 Plan Değişiklik Kaydı",
              ["No", "Tarih", "Değişiklik", "Neden", "Etkilenen (faaliyet · kaynak · risk)", "Bütçe etkisi", "Süre etkisi", "Karar veren"],
              sat, notlar)
    return sonuc


# ================================================================ tutarlılık
def tutarlilik(m):
    b = m.plan["proje_ozeti_beklenen"]
    satir, farklar = [], []
    for k in m.ana:
        r = m.ana_cpm[k]
        bb = b["baslangic_bitis"].get(k)
        bol = b["bolluk"].get(k)
        on_p = sorted(m.ana[k]["onculler"])
        on_b = sorted(b["onculler"].get(k, []))
        d = []
        if m.ana[k]["sure"] != b["sureler"].get(k):
            d.append("süre")
        if bb and [r["es"], r["ef"]] != bb:
            d.append("başlangıç–bitiş")
        if bol is not None and r["tb"] != bol:
            d.append("bolluk")
        if on_p != on_b:
            d.append("öncül")
        satir.append([k, m.ana[k]["sure"], ", ".join(on_p) or "—", ", ".join(on_b) or "—", f"{r['es']}–{r['ef']}",
                      f"{bb[0]}–{bb[1]}" if bb else "", r["tb"], "" if bol is None else bol, "Tutarlı" if not d else "FARK: " + ", ".join(d)])
        if d:
            farklar.append(k)
    # PROJE_OZETI öncülleriyle bolluklar
    dug_b = {k: {"sure": b["sureler"][k], "onculler": b["onculler"][k]} for k in b["sureler"] if k != "T"}
    rb, sb = cpm(dug_b)
    yol_p = m.ana_kritik
    cp_suresi = m.ana_cpm["T"]["es"]
    notlar = [
        f"Hesaplanan proje süresi {m.sure} iş günü (PROJE_OZETI: {b['toplam_sure']}); tamponsuz kritik yol {cp_suresi} gün (PROJE_OZETI: {b['kritik_yol_suresi']}).",
        f"Hesaplanan bitiş {tarih_tr(m.tk.bit(m.sure))} (PROJE_OZETI: 21.12.2026).",
        "Hesaplanan kritik yollar: " + " ; ".join(" → ".join(y) for y in yol_p) + ". PROJE_OZETI de iki kritik yolu (… → G → H ve … → G → R) gösterir.",
        "R ← G, I bağı (raporun 1–12. bölümleri bitmeden izleme bölümleri yazılmaz) PROJE_OZETI §8'e 02.12.2026'da işlendi; I'nın 5 günlük bolluğu bu bağla tutar.",
        "Alt faaliyet düzeyindeki CPM, ana faaliyetlerin başlangıç–bitişlerini aynen üretir: " + ("evet" if alt_ana_uyumu(m) else "HAYIR — kontrol edin") + ".",
        "Dengelenmiş programın öncül/geç bitiş ihlali: " + (", ".join(m.dogrula_temel()) or "yok") + ".",
    ]
    tablo_yaz("tutarlilik-kontrolu", "PROJE_OZETI §8 ile Tutarlılık Kontrolü",
              ["Kod", "Süre", "Öncül (plan)", "Öncül (PROJE_OZETI)", "Başl.–Bitiş (hesap)", "Başl.–Bitiş (PROJE_OZETI)",
               "Bolluk (hesap)", "Bolluk (PROJE_OZETI)", "Sonuç"], satir, notlar)
    return farklar, notlar


def alt_ana_uyumu(m):
    for k, fa in m.ana.items():
        es = min(m.alt_cpm[a["kod"]]["es"] for a in fa["alt"])
        ef = max(m.alt_cpm[a["kod"]]["ef"] for a in fa["alt"])
        if (es, ef) != (m.ana_cpm[k]["es"], m.ana_cpm[k]["ef"]):
            return False
    return True


# ================================================================ ana akış
def main():
    m = Model()
    hatalar = m.dogrula_temel()
    if hatalar:
        print("UYARI dengelenmiş program:", hatalar)
    tablo_faaliyet_listesi(m)
    tablo_onculler(m)
    tablo_sureler(m)
    tablo_zaman(m)
    tablo_is_gucu(m)
    tablo_kaynak(m)
    isc, dig = tablo_butce(m)
    tablo_dengeleme(m)
    klasik = tablo_klasik(m)
    butce = sum(isc) + sum(dig)
    tablo_kpi(m, butce)
    tablo_varsayimlar(m)
    risk_kaydi(m)
    degisiklik = degisiklik_kaydi(m, butce)
    farklar, notlar = tutarlilik(m)

    _gantt(m, "gantt", "Proje Gantt şeması (erken başlama programı, 01.12.2026 başlangıç, haftada 5 iş günü)", False)
    _gantt(m, "gantt-dengelenmis", "Dengelenmiş plan Gantt şeması (uygulanacak temel program)", True)
    sekil_gantt_ozet(m)
    sekil_ag(m)
    sekil_kaynak_yuku(m)
    sekil_butce(m, isc, dig)
    sekil_risk(m)

    ozet = {
        "uretim": "yonetim/cpm.py (plan.json'dan)",
        "baslangic": tarih_tr(m.tk.gun(0)),
        "bitis": tarih_tr(m.tk.bit(m.sure)),
        "toplam_sure_is_gunu": m.sure,
        "tampon_is_gunu": m.ana["T"]["sure"],
        "kritik_yol_suresi_is_gunu": m.ana_cpm["T"]["es"],
        "kritik_yollar": m.ana_kritik,
        "kritik_alt_faaliyetler": [a["kod"] for a in m.alt if m.kritik_mi(a["kod"])],
        "ana_faaliyetler": {k: {kk: m.ana_cpm[k][kk] for kk in ("es", "ef", "ls", "lf", "tb")} for k in m.ana},
        "alt_faaliyet_sayisi": len(m.alt),
        "adam_saat": {m.ekip[p]["ad"]: sum(v) for p, v in m.gunluk_yuk().items()},
        "iscilik_tl": round(sum(isc), 2),
        "diger_tl": round(sum(dig), 2),
        "toplam_butce_tl": round(butce, 2),
        "api_cagri": sum(a.get("api_cagri", 0) for a in m.alt),
        "api_tl": round(sum(m.api_tl(a) for a in m.alt), 2),
        "api_saglayici_varsayilan": f"{m.plan['api']['varsayilan']['saglayici']} ({m.plan['api']['varsayilan']['katman'].lower()})",
        "api_saglayici_yedek": f"{m.plan['api']['yedek']['saglayici']} ({m.plan['api']['yedek']['model']})",
        "yedek_api_tl_butce_disi": round(m.yedek_api_tl(), 2),
        "degisiklik_kaydi": degisiklik,
        "usd_tl_varsayim": m.plan["api"]["usd_tl"],
        "klasik_proje_suresi_is_gunu": round(klasik["klasik_sure"], 2),
        "klasik_butce_tl": round(klasik["klasik_butce"], 2),
        "proje_ozeti_farklari": farklar,
    }
    (TABLO / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")
    URETILEN.append(("tablolar/ozet.json", "Ham anahtar sayılar"))
    print(f"Süre: {m.sure} iş günü, bitiş {ozet['bitis']}; kritik yollar: {[' → '.join(y) for y in m.ana_kritik]}")
    print(f"Bütçe: {tl(butce, 2)} TL (işçilik {tl(sum(isc), 2)}, diğer {tl(sum(dig), 2)}); yedek API bütçesi (dahil değil): {tl(m.yedek_api_tl(), 2)} TL")
    print("Değişiklik kaydı:", degisiklik)
    print(f"Klasik: {sayi(klasik['klasik_sure'], 2)} iş günü, {tl(klasik['klasik_butce'])} TL")
    print("PROJE_OZETI farkları:", farklar or "yok")
    for n in notlar:
        print(" -", n)
    print(f"{len(URETILEN)} çıktı yazıldı.")


if __name__ == "__main__":
    main()

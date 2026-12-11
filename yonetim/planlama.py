"""Esnaf Asistanı — plan hesap çekirdeği (cpm.py ve s_egrisi.py ortak kullanır).

Tek veri kaynağı: yonetim/plan.json. Bu modül sayı üretir, dosya yazmaz.
Gün dizini: 0 = proje başlangıç iş günü (01.12.2026). Faaliyet [ES, EF) aralığında
çalışır; EF = ES + süre. Takvim tarihi: başlangıç = iş günü(ES), bitiş = iş günü(EF-1).
"""
import datetime as dt
import json
from pathlib import Path

KOK = Path(__file__).resolve().parent
PLAN_YOLU = KOK / "plan.json"


# ---------------------------------------------------------------- yükleme
def plan_yukle(yol=PLAN_YOLU):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def alt_faaliyetler(plan):
    """Alt faaliyetleri plan sırasıyla (# numarası verilerek) döndürür."""
    sonuc = []
    for fa in plan["faaliyetler"]:
        for alt in fa["alt"]:
            a = dict(alt)
            a["ana"] = fa["kod"]
            a["faz"] = fa["faz"]
            a["no"] = len(sonuc) + 1
            sonuc.append(a)
    return sonuc


def ekip_sozluk(plan):
    return {k["kod"]: k for k in plan["ekip"]}


# ---------------------------------------------------------------- takvim
class Takvim:
    def __init__(self, plan):
        self.baslangic = dt.date.fromisoformat(plan["proje"]["baslangic"])
        self.tatiller = {dt.date.fromisoformat(t) for t in plan["proje"].get("tatiller", [])}
        self._gunler = []

    def gun(self, i):
        """i. iş gününün takvim tarihi (0 tabanlı)."""
        d = self.baslangic if not self._gunler else self._gunler[-1] + dt.timedelta(days=1)
        while len(self._gunler) <= i:
            if d.weekday() < 5 and d not in self.tatiller:
                self._gunler.append(d)
            d += dt.timedelta(days=1)
        return self._gunler[i]

    def bas(self, es):
        return self.gun(es)

    def bit(self, ef):
        return self.gun(ef - 1)

    def hafta_no(self, i):
        """Proje haftası (1 tabanlı, takvim haftasına göre)."""
        ilk = self.gun(0)
        pazartesi0 = ilk - dt.timedelta(days=ilk.weekday())
        d = self.gun(i)
        return (d - pazartesi0).days // 7 + 1


def tarih_tr(d):
    return d.strftime("%d.%m.%Y")


# ---------------------------------------------------------------- CPM
def cpm(dugumler):
    """dugumler: {kod: {"sure": int, "onculler": [kod,...]}} (sıra korunur).
    Dönüş: {kod: {es, ef, ls, lf, tb, ardillar}}, proje süresi."""
    kodlar = list(dugumler)
    for k in kodlar:
        for o in dugumler[k]["onculler"]:
            if o not in dugumler:
                raise ValueError(f"{k}: tanımsız öncül {o}")
    # topolojik sıra
    sira, ziyaret, gecici = [], set(), set()

    def gez(k):
        if k in ziyaret:
            return
        if k in gecici:
            raise ValueError(f"Döngü: {k}")
        gecici.add(k)
        for o in dugumler[k]["onculler"]:
            gez(o)
        gecici.discard(k)
        ziyaret.add(k)
        sira.append(k)

    for k in kodlar:
        gez(k)
    ardil = {k: [] for k in kodlar}
    for k in kodlar:
        for o in dugumler[k]["onculler"]:
            ardil[o].append(k)
    r = {k: {"ardillar": ardil[k]} for k in kodlar}
    for k in sira:  # ileri geçiş
        es = max((r[o]["ef"] for o in dugumler[k]["onculler"]), default=0)
        r[k]["es"] = es
        r[k]["ef"] = es + dugumler[k]["sure"]
    sure = max(r[k]["ef"] for k in kodlar)
    for k in reversed(sira):  # geri geçiş
        lf = min((r[a]["ls"] for a in ardil[k]), default=sure)
        r[k]["lf"] = lf
        r[k]["ls"] = lf - dugumler[k]["sure"]
        r[k]["tb"] = r[k]["ls"] - r[k]["es"]
    return r, sure


def kritik_yollar(dugumler, r):
    """Bolluğu 0 olan ve ardışık (EF = ES) bağlı düğümlerden geçen tüm baş-son yollar."""
    def sifir(x):
        return abs(x) < 1e-9

    bas = [k for k in dugumler if not dugumler[k]["onculler"] and sifir(r[k]["tb"])]
    yollar = []

    def ilerle(k, yol):
        ard = [a for a in r[k]["ardillar"] if sifir(r[a]["tb"]) and sifir(r[a]["es"] - r[k]["ef"])]
        if not ard:
            if not r[k]["ardillar"]:
                yollar.append(yol)
            return
        for a in ard:
            ilerle(a, yol + [a])

    for b in bas:
        ilerle(b, [b])
    return yollar


# ---------------------------------------------------------------- plan modeli
class Model:
    """Plan + CPM + dengelenmiş (temel) program + yük + maliyet."""

    def __init__(self, plan=None):
        self.plan = plan or plan_yukle()
        self.tk = Takvim(self.plan)
        self.ekip = ekip_sozluk(self.plan)
        self.ekip_kodlari = [k["kod"] for k in self.plan["ekip"]]
        self.saat = self.plan["proje"]["gunluk_saat"]
        self.ana = {f["kod"]: f for f in self.plan["faaliyetler"]}
        self.alt = alt_faaliyetler(self.plan)
        self.alt_s = {a["kod"]: a for a in self.alt}
        # ana düzey CPM
        self.ana_dug = {k: {"sure": f["sure"], "onculler": f["onculler"]} for k, f in self.ana.items()}
        self.ana_cpm, self.sure = cpm(self.ana_dug)
        self.ana_kritik = kritik_yollar(self.ana_dug, self.ana_cpm)
        # alt düzey CPM
        self.alt_dug = {a["kod"]: {"sure": a["sure"], "onculler": a["onculler"]} for a in self.alt}
        self.alt_cpm, self.alt_sure = cpm(self.alt_dug)
        self.alt_kritik = kritik_yollar(self.alt_dug, self.alt_cpm)
        # temel (dengelenmiş) program: ES + kaydırma (alt faaliyetin kendi kaydırması, yoksa ana faaliyetinki)
        self.temel = {}
        for a in self.alt:
            kay = a.get("kaydirma_gun", self.ana[a["ana"]].get("kaydirma_gun", 0))
            bs = self.alt_cpm[a["kod"]]["es"] + kay
            self.temel[a["kod"]] = {"bs": bs, "bf": bs + a["sure"], "kaydirma": kay}
        self.api_birim_tl = self._api_birim_tl()

    # ---- yardımcılar
    def kritik_mi(self, kod):
        return self.alt_cpm[kod]["tb"] == 0

    def tampon_mu(self, a):
        return bool(a.get("tampon")) or bool(self.ana[a["ana"]].get("tampon"))

    def atama(self, a, dengeleme_oncesi=False):
        if dengeleme_oncesi and "dengeleme_oncesi" in a:
            return a["dengeleme_oncesi"]
        return a.get("atama", {})

    def adam_saat(self, a, dengeleme_oncesi=False):
        """{kişi: saat} — alt faaliyetin toplam planlanan adam-saati."""
        return {p: pct / 100 * self.saat * a["sure"] for p, pct in self.atama(a, dengeleme_oncesi).items()}

    def iscilik_tl(self, a):
        return sum(h * self.ekip[p]["ucret_tl_saat"] for p, h in self.adam_saat(a).items())

    def _api_birim_tl(self, saglayici="varsayilan"):
        """Çağrı başına TL. saglayici: 'varsayilan' (bütçeye giren) ya da 'yedek' (yalnız yedek bütçe)."""
        ap = self.plan["api"]
        fiyat = ap[saglayici]
        usd = (ap["girdi_token_cagri"] * fiyat["girdi_usd_milyon_token"]
               + ap["cikti_token_cagri"] * fiyat["cikti_usd_milyon_token"]) / 1e6
        return usd * ap["usd_tl"]

    def api_usd_cagri(self, saglayici="varsayilan"):
        return self._api_birim_tl(saglayici) / self.plan["api"]["usd_tl"]

    def api_cagri_toplam(self):
        return sum(a.get("api_cagri", 0) for a in self.alt)

    def yedek_api_tl(self):
        """Planlanan tüm çağrılar yedek sağlayıcıyla yapılırsa tahmini tutar (toplam bütçeye eklenmez)."""
        return self.api_cagri_toplam() * self._api_birim_tl("yedek")

    def api_tl(self, a):
        return a.get("api_cagri", 0) * self.api_birim_tl

    def butce_alt(self, a):
        """Alt faaliyetin planlanan toplam maliyeti (BAC payı): işçilik + API."""
        return self.iscilik_tl(a) + self.api_tl(a)

    def diger_gider_tl(self, g):
        return g["tutar_usd"] * self.plan["api"]["usd_tl"]

    def kaydirma_gerekce(self, a):
        return a.get("kaydirma_gerekce") or self.ana[a["ana"]].get("kaydirma_gerekce", "Bolluk içinde kaydırma")

    def kaydirma_ozeti(self):
        """Dengelemede kaydırılan işlerin kısa metni: 'I1–I4 2 gün, E4 1 gün'."""
        gruplar = []  # [(ana, gün, [kodlar])]
        for a in self.alt:
            kay = self.temel[a["kod"]]["kaydirma"]
            if not kay:
                continue
            if gruplar and gruplar[-1][0] == a["ana"] and gruplar[-1][1] == kay:
                gruplar[-1][2].append(a["kod"])
            else:
                gruplar.append((a["ana"], kay, [a["kod"]]))
        return ", ".join((k[0] if len(k) == 1 else f"{k[0]}–{k[-1]}") + f" {g} gün" for _, g, k in gruplar)

    def dogrula_temel(self):
        """Dengelenmiş program öncül ilişkilerini ve geç bitişleri bozuyor mu?"""
        hatalar = []
        for a in self.alt:
            t = self.temel[a["kod"]]
            for o in a["onculler"]:
                if t["bs"] < self.temel[o]["bf"]:
                    hatalar.append(f"{a['kod']}: öncül {o} bitmeden başlıyor")
            if t["bf"] > self.alt_cpm[a["kod"]]["lf"]:
                hatalar.append(f"{a['kod']}: geç bitişi ({self.alt_cpm[a['kod']]['lf']}) aşıyor")
        return hatalar

    # ---- günlük seriler
    def gunluk_yuk(self, dengeleme_oncesi=False):
        """{kişi: [saat/gün]} — öncesi: ES programı + ilk atama; sonrası: temel program + atama."""
        yuk = {p: [0.0] * self.sure for p in self.ekip_kodlari}
        for a in self.alt:
            bs = self.alt_cpm[a["kod"]]["es"] if dengeleme_oncesi else self.temel[a["kod"]]["bs"]
            for p, pct in self.atama(a, dengeleme_oncesi).items():
                for g in range(bs, bs + a["sure"]):
                    yuk[p][g] += pct / 100 * self.saat
        return yuk

    def gunluk_maliyet(self):
        """Temel programa göre günlük (işçilik, diğer) TL dizileri. Diğer = API + diğer giderler."""
        isc = [0.0] * self.sure
        dig = [0.0] * self.sure
        for a in self.alt:
            t = self.temel[a["kod"]]
            for g in range(t["bs"], t["bf"]):
                isc[g] += self.iscilik_tl(a) / a["sure"]
                dig[g] += self.api_tl(a) / a["sure"]
        for gd in self.plan.get("diger_giderler", []):
            dig[gd["gun"]] += self.diger_gider_tl(gd)
        return isc, dig

    def bac(self):
        isc, dig = self.gunluk_maliyet()
        return sum(isc) + sum(dig)


# ---------------------------------------------------------------- biçim
def tl(x, ondalik=0):
    """Türkçe sayı biçimi: 1.234.567,89"""
    s = f"{x:,.{ondalik}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def sayi(x, ondalik=1):
    if abs(x - round(x)) < 1e-9:
        return tl(x, 0)
    return tl(x, ondalik)

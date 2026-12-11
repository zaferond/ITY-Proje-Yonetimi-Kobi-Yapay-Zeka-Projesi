#!/usr/bin/env python3
"""veri/ klasörü denetimi (VERI_SOZLESMESI.md'ye uyum).

Kullanım:  .venv/bin/python veri/denetle.py
Denetler:
  - profiller: şema, çekirdek talep türleri, alan adları, sayı aralıkları
  - test setleri: şema, tür ve zorluk dağılımı, eksik_bilgiler tutarlılığı,
    göreli tarih çözümü (metindeki ifadeden yeniden hesaplanır), katalog adı eşleşmesi
  - profillerde birimler: kod biçimi ve tekilliği, talepTurleri[].birim başvurusu
  - ornek-konusmalar.json: şema, kimlik/başvuru tutarlılığı, durum kuralları,
    test setiyle metin benzerliği (ölçüm sızıntısı), görevler (başvurular,
    aktarım zinciri, talep durumu ile tutarlılık, Bugün/Gecikti örnekleri)
Hata varsa çıkış kodu 1 olur. Yalnız standart kütüphane kullanır.
"""
import datetime as dt
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parent
CEKIRDEK = ["siparis", "soru", "sikayet", "iade", "diger"]
STANDART = ["urun", "adet", "tarih", "saat"]
OLCULEN = {"urun", "adet", "tarih"}  # test setinde etiketlenen standart alanlar
ZORLUK = ["kolay", "orta", "zor"]
ARALIK = (dt.date(2026, 12, 3), dt.date(2026, 12, 18))
TALEP_DURUM = ("yeni", "yanitlandi", "islemde", "tamamlandi")
GOREV_DURUM = ("bekliyor", "yapiliyor", "tamamlandi", "iptal")
ACIK = ("bekliyor", "yapiliyor")
GECMIS_ISLEM = ("olusturuldu", "basladi", "tamamlandi", "aktarildi", "not", "iptal", "geri_alindi")
ONCELIK = ("dusuk", "orta", "yuksek")
GUNLER = ["pazartesi", "sali", "carsamba", "persembe", "cuma", "cumartesi", "pazar"]
AYLAR = {"kasim": 11, "aralik": 12, "ocak": 1}
# Bilinçli olarak katalog dışı bırakılan ürün etiketleri (sözleşme §2: katalogda yoksa müşterinin yazdığı ürün)
KATALOG_DISI = {"pastane-34": "Makaron"}

hatalar, uyarilar = [], []


def hata(m):
    hatalar.append(m)


def uyari(m):
    uyarilar.append(m)


def yukle(yol):
    try:
        return json.loads(yol.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        hata(f"{yol.name}: JSON okunamadı: {e}")
        return None


def katla(s):
    """Küçük harf + Türkçe karakterleri ASCII'ye indirger (eşleştirme için)."""
    s = s.replace("I", "ı").replace("İ", "i").lower()
    return s.translate(str.maketrans("çğıöşüâî", "cgiosuai"))


def zaman_coz(s):
    try:
        z = dt.datetime.fromisoformat(s)
    except Exception:  # noqa: BLE001
        return None
    return z if z.utcoffset() == dt.timedelta(hours=3) else None


# ---------------------------------------------------------------- profiller
def profil_denetle(p, ad):
    for k in ["id", "ad", "sektor", "tanitim", "ton", "imza", "calismaSaatleri",
              "katalog", "talepTurleri", "sss", "kurallar", "toplanacakBilgiler"]:
        if k not in p:
            hata(f"{ad}: '{k}' alanı yok")
    kodlar = [t["kod"] for t in p.get("talepTurleri", [])]
    for c in CEKIRDEK:
        if c not in kodlar:
            hata(f"{ad}: çekirdek tür '{c}' yok")
    for k in kodlar:
        if not re.fullmatch(r"[a-z_]+", k):
            hata(f"{ad}: tür kodu ASCII değil: {k}")
    # birimler (sözleşme §2, 03.12.2026)
    birimler = [b.get("kod") for b in p.get("birimler", [])]
    if "birimler" not in p:
        hata(f"{ad}: 'birimler' alanı yok")
    elif len(birimler) < 2:
        hata(f"{ad}: en az 2 birim olmalı ({len(birimler)})")
    if len(set(birimler)) != len(birimler):
        hata(f"{ad}: yinelenen birim kodu {[k for k, n in Counter(birimler).items() if n > 1]}")
    for b in p.get("birimler", []):
        if not re.fullmatch(r"[a-z_]+", b.get("kod") or ""):
            hata(f"{ad}: birim kodu ASCII küçük harf/alt çizgi değil: {b.get('kod')}")
        if not b.get("ad"):
            hata(f"{ad}: birim '{b.get('kod')}' adı boş")
    if len({katla(b.get("ad", "")) for b in p.get("birimler", [])}) != len(birimler):
        uyari(f"{ad}: aynı adlı birimler var")
    tur_birim = {}
    for t in p.get("talepTurleri", []):
        if "birim" not in t:
            uyari(f"{ad}: tür '{t['kod']}' için 'birim' alanı yok (null kabul edilir)")
        b = t.get("birim")
        if b is not None and b not in birimler:
            hata(f"{ad}: tür '{t['kod']}' olmayan birime işaret ediyor: {b}")
        tur_birim[t["kod"]] = b
    if not any(tur_birim.values()):
        uyari(f"{ad}: hiçbir türün varsayılan birimi yok")
    alanlar = [a["alan"] for a in p.get("toplanacakBilgiler", [])]
    for a in p.get("toplanacakBilgiler", []):
        if not re.fullmatch(r"[a-z_]+", a["alan"]):
            hata(f"{ad}: alan adı ASCII değil: {a['alan']}")
        for t in a.get("turler", []):
            if t not in kodlar:
                hata(f"{ad}: {a['alan']} bilinmeyen türe bağlı: {t}")
        if not isinstance(a.get("zorunlu"), bool):
            hata(f"{ad}: {a['alan']}.zorunlu boolean değil")
    for s in STANDART:
        if s not in alanlar:
            uyari(f"{ad}: standart alan '{s}' toplanacakBilgiler'de yok")
    adlar = [u["ad"] for u in p.get("katalog", [])]
    if len(set(map(katla, adlar))) != len(adlar):
        hata(f"{ad}: katalogda yinelenen ad")
    for x in adlar:
        for y in adlar:
            if x != y and katla(x) in katla(y):
                uyari(f"{ad}: '{x}' adı '{y}' içinde geçiyor (içerme eşleşmesinde karışabilir)")
    return {"kodlar": kodlar, "alanlar": alanlar, "katalog": adlar,
            "birimler": {b["kod"]: b["ad"] for b in p.get("birimler", [])}, "turBirim": tur_birim,
            "zorunlu": {t: [a["alan"] for a in p["toplanacakBilgiler"]
                            if a["zorunlu"] and (not a["turler"] or t in a["turler"])]
                        for t in kodlar}}


# ---------------------------------------------------------------- göreli tarih
def sonraki(gun_idx, baz, haftaya=False):
    if haftaya:  # bir sonraki takvim haftasının (Pzt başlangıçlı) o günü
        pzt = baz - dt.timedelta(days=baz.weekday()) + dt.timedelta(days=7)
        return pzt + dt.timedelta(days=gun_idx)
    fark = (gun_idx - baz.weekday()) % 7 or 7  # mesaj gününden SONRAKİ ilk gün
    return baz + dt.timedelta(days=fark)


GUN_DESEN = [  # (desen, gün indeksi) — uzun adlar önce
    (r"cumartesi|cmrtesi|cmt", 5), (r"pazartesi|pzt", 0), (r"pazar(?!tesi)", 6),
    (r"cuma(?!rtesi)", 4), (r"persembe", 3), (r"carsamba", 2), (r"sali", 1),
]


def tarih_adaylari(metin, baz):
    """Metindeki tarih ifadelerinden aday tarihleri ve ifadeyi döndürür."""
    m = katla(metin)
    adaylar = []
    for g, ay in re.findall(r"\b(\d{1,2})\s*'?\s*(?:inci|nci|si|i|u|a|e|da|de)?\s*(kasim|aralik|ocak)", m):
        yil = 2027 if AYLAR[ay] == 1 else 2026
        adaylar.append((dt.date(yil, AYLAR[ay], int(g)), f"{g} {ay}"))
    for g in re.findall(r"\b(\d{1,2})'(?:si|i|u|sı)\b", metin.lower()):
        adaylar.append((dt.date(2026, 12, int(g)), f"{g}'i (aralık)"))
    acik = [d for d, _ in adaylar]  # açık tarihler (gün ay)
    if re.search(r"\byarindan sonra|\bobur gun", m):
        adaylar.append((baz + dt.timedelta(days=2), "yarından sonra"))
    elif re.search(r"\byarin", m):
        adaylar.append((baz + dt.timedelta(days=1), "yarın"))
    if re.search(r"\bbugun", m):
        adaylar.append((baz, "bugün"))
    for desen, idx in GUN_DESEN:
        for eslesme in re.finditer(r"\b(haftaya\s+)?(?:" + desen + r")", m):
            if acik:  # "12 Aralık cumartesi": gün adı açık tarihin günü olmalı
                if not any(d.weekday() == idx for d in acik):
                    hata(f"gün adı '{eslesme.group(0)}' açık tarihle çelişiyor: {metin[:50]}")
                continue
            haftaya = bool(eslesme.group(1))
            adaylar.append((sonraki(idx, baz, haftaya), eslesme.group(0)))
    return adaylar


# ---------------------------------------------------------------- test seti
def test_denetle(ts, ad, pr):
    ornekler = ts.get("ornekler", [])
    if ts.get("profilId") != ad:
        hata(f"test-seti/{ad}: profilId uyuşmuyor")
    if len(ornekler) < 30:
        hata(f"test-seti/{ad}: {len(ornekler)} örnek (<30)")
    idler = [o["id"] for o in ornekler]
    if len(set(idler)) != len(idler):
        hata(f"test-seti/{ad}: yinelenen id")
    metinler = [katla(o["metin"]) for o in ornekler]
    if len(set(metinler)) != len(metinler):
        hata(f"test-seti/{ad}: yinelenen metin")
    tarih_satirlari = []
    for o in ornekler:
        oid = o["id"]
        if not re.fullmatch(rf"{ad}-\d{{2}}", oid):
            hata(f"{oid}: id biçimi")
        z = zaman_coz(o.get("zaman", ""))
        if not z:
            hata(f"{oid}: zaman ISO 8601 +03:00 değil")
            continue
        if not (ARALIK[0] <= z.date() <= ARALIK[1]):
            hata(f"{oid}: zaman {z.date()} aralık dışında")
        b = o.get("beklenen", {})
        if b.get("tur") not in pr["kodlar"]:
            hata(f"{oid}: tür geçersiz: {b.get('tur')}")
        if o.get("zorluk") not in ZORLUK:
            hata(f"{oid}: zorluk geçersiz")
        bil = b.get("bilgiler", {})
        for k in bil:
            if k not in OLCULEN:
                hata(f"{oid}: beklenen.bilgiler'de ölçülmeyen alan: {k}")
        if "adet" in bil and not (isinstance(bil["adet"], int) and bil["adet"] > 0):
            hata(f"{oid}: adet pozitif tam sayı değil")
        if "urun" in bil:
            if bil["urun"] not in pr["katalog"]:
                if KATALOG_DISI.get(oid) == bil["urun"]:
                    uyari(f"{oid}: '{bil['urun']}' bilinçli katalog dışı ürün")
                else:
                    hata(f"{oid}: ürün katalogda yok: {bil['urun']}")
        # eksik_bilgiler tutarlılığı
        eksik = b.get("eksik_bilgiler", [])
        zor = pr["zorunlu"].get(b.get("tur"), [])
        for e in eksik:
            if e not in zor:
                hata(f"{oid}: '{e}' bu tür için zorunlu değil ama eksik denmiş")
        if eksik != [a for a in pr["alanlar"] if a in eksik]:
            uyari(f"{oid}: eksik_bilgiler sırası profil sırasından farklı")
        for a in ("urun", "tarih"):
            if a in zor:
                if a in bil and a in eksik:
                    hata(f"{oid}: '{a}' hem bilgilerde hem eksikte")
                if a not in bil and a not in eksik:
                    hata(f"{oid}: '{a}' zorunlu, bilgilerde yok ama eksikte de yok")
        # tarih çözümü
        adaylar = tarih_adaylari(o["metin"], z.date())
        if "tarih" in bil:
            try:
                t = dt.date.fromisoformat(bil["tarih"])
            except ValueError:
                hata(f"{oid}: tarih biçimi YYYY-MM-DD değil")
                continue
            if t < z.date():
                hata(f"{oid}: tarih mesajdan önce")
            uyan = [i for d, i in adaylar if d == t]
            if not uyan:
                hata(f"{oid}: tarih {t} metindeki ifadelerle tutmuyor {[(str(d), i) for d, i in adaylar]}")
            celisen = [(str(d), i) for d, i in adaylar if d != t and d >= z.date()]
            if celisen:
                uyari(f"{oid}: başka ileri tarih ifadesi de var {celisen} (etiket {t})")
            tarih_satirlari.append((oid, z.strftime("%d.%m %a"), " + ".join(uyan), str(t)))
        elif adaylar:
            uyari(f"{oid}: metinde tarih ifadesi var ama etiket yok "
                  f"{[(str(d), i) for d, i in adaylar]} (geçmiş/varsayımsal olmalı, elle bakıldı)")
    return ornekler, tarih_satirlari


def dagilim_tablosu(ad, ornekler, kodlar):
    tur = Counter(o["beklenen"]["tur"] for o in ornekler)
    zr = Counter(o["zorluk"] for o in ornekler)
    n = len(ornekler)
    print(f"\n### {ad} ({n} örnek)\n")
    print("| Tür | Adet | Oran |\n|---|---|---|")
    for k in kodlar:
        print(f"| {k} | {tur[k]} | %{100 * tur[k] / n:.0f} |")
        if tur[k] < 3:
            hata(f"test-seti/{ad}: '{k}' türünden {tur[k]} örnek (<3)")
    print("\n| Zorluk | Adet | Oran |\n|---|---|---|")
    for k in ZORLUK:
        print(f"| {k} | {zr[k]} | %{100 * zr[k] / n:.0f} |")
    oran = zr["zor"] / n
    if not 0.20 <= oran <= 0.30:
        hata(f"test-seti/{ad}: zor oranı %{oran * 100:.0f} (%20–30 dışında)")
    alan = Counter(k for o in ornekler for k in o["beklenen"]["bilgiler"])
    print(f"\nEtiketli alan sayısı (bilgi çıkarma paydası): urun {alan['urun']}, "
          f"adet {alan['adet']}, tarih {alan['tarih']}, toplam {sum(alan.values())}")


# ---------------------------------------------------------------- örnek konuşmalar
def ornek_denetle(ok, profiller, test_metinleri):
    for k in ("musteriler", "mesajlar", "talepler"):
        if k not in ok:
            hata(f"ornek-konusmalar: '{k}' yok")
            return
    mus = {m["id"]: m for m in ok["musteriler"]}
    mes = {m["id"]: m for m in ok["mesajlar"]}
    tal = {t["id"]: t for t in ok["talepler"]}
    for koleksiyon, ad in ((ok["musteriler"], "müşteri"), (ok["mesajlar"], "mesaj"), (ok["talepler"], "talep")):
        if len({x["id"] for x in koleksiyon}) != len(koleksiyon):
            hata(f"ornek-konusmalar: yinelenen {ad} id")
    for m in ok["musteriler"]:
        if not re.fullmatch(r"c-\d{3}", m["id"]) or m["profilId"] not in profiller:
            hata(f"{m['id']}: müşteri id/profil")
        if not re.fullmatch(r"#[0-9a-f]{6}", m.get("renk", "")):
            hata(f"{m['id']}: renk #rrggbb değil")
        if not re.fullmatch(r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]+ [A-ZÇĞİÖŞÜ]\.", m["ad"]):
            hata(f"{m['id']}: ad 'Ad S.' biçiminde değil")
    for m in ok["mesajlar"]:
        if not re.fullmatch(r"m-\d{6}", m["id"]):
            hata(f"{m['id']}: mesaj id biçimi")
        if m["musteriId"] not in mus or mus[m["musteriId"]]["profilId"] != m["profilId"]:
            hata(f"{m['id']}: müşteri/profil başvurusu")
        if m["yon"] not in ("gelen", "giden"):
            hata(f"{m['id']}: yon")
        if not zaman_coz(m["zaman"]):
            hata(f"{m['id']}: zaman")
        if m["talepId"] is not None and m["talepId"] not in tal:
            hata(f"{m['id']}: talepId yok: {m['talepId']}")
        if m["yon"] == "giden" and m["talepId"] is None:
            hata(f"{m['id']}: giden mesaj talepsiz (esnaf onayı yalnız talep üzerinden)")
        if m["yon"] == "gelen":
            km = katla(m["metin"])
            for tid, tm in test_metinleri:
                r = difflib.SequenceMatcher(None, km, tm).ratio()
                if r >= 0.75:
                    hata(f"{m['id']}: test örneği {tid} ile çok benzer (oran {r:.2f}) — sızıntı")
                elif r >= 0.6:
                    uyari(f"{m['id']}: {tid} ile benzerlik {r:.2f}")
    for t in ok["talepler"]:
        p = profiller.get(t["profilId"])
        if not p:
            hata(f"{t['id']}: profil yok")
            continue
        if not re.fullmatch(r"t-\d{6}", t["id"]):
            hata(f"{t['id']}: talep id biçimi")
        if t["tur"] not in p["kodlar"]:
            hata(f"{t['id']}: tür geçersiz")
        for mid in t["mesajIdleri"]:
            if mid not in mes or mes[mid]["talepId"] != t["id"] or mes[mid]["yon"] != "gelen":
                hata(f"{t['id']}: mesajIdleri tutarsız ({mid})")
        if t["musteriId"] not in mus:
            hata(f"{t['id']}: müşteri yok")
        beklenen_anahtar = set(p["alanlar"]) | set(STANDART)
        if set(t["bilgiler"]) != beklenen_anahtar:
            hata(f"{t['id']}: bilgiler anahtarları profil alanlarıyla aynı değil: "
                 f"{sorted(set(t['bilgiler']) ^ beklenen_anahtar)}")
        zor = p["zorunlu"][t["tur"]]
        for e in t["eksikBilgiler"]:
            if e not in zor:
                hata(f"{t['id']}: eksik '{e}' bu tür için zorunlu değil")
        for a in zor:
            if (t["bilgiler"].get(a) is None) != (a in t["eksikBilgiler"]):
                hata(f"{t['id']}: zorunlu '{a}' ile eksikBilgiler tutarsız")
        if len(t["ozet"].split()) > 12:
            hata(f"{t['id']}: özet 12 kelimeden uzun")
        if t["aciliyet"] not in ("dusuk", "orta", "yuksek"):
            hata(f"{t['id']}: aciliyet")
        if t["durum"] not in TALEP_DURUM:
            hata(f"{t['id']}: durum geçersiz: {t['durum']}")
        if not isinstance(t.get("gorevIdleri"), list):
            hata(f"{t['id']}: gorevIdleri dizi değil")
        if t["ai"] != {"model": "ornek-veri"}:
            hata(f"{t['id']}: ai alanı {{'model': 'ornek-veri'}} olmalı")
        if not t.get("cevapOnerisi"):
            hata(f"{t['id']}: cevapOnerisi boş")
        giden = [m for m in ok["mesajlar"] if m["talepId"] == t["id"] and m["yon"] == "giden"]
        if t["durum"] == "yeni":
            if t["gonderilenCevap"] is not None or giden:
                hata(f"{t['id']}: yeni talepte gönderilmiş cevap olmamalı")
        else:
            if not t["gonderilenCevap"] or not giden:
                (hata if t["durum"] == "yanitlandi" else uyari)(
                    f"{t['id']}: {t['durum']} talepte gonderilenCevap ve giden mesaj yok")
            elif max(giden, key=lambda m: m["zaman"])["metin"] != t["gonderilenCevap"]:
                hata(f"{t['id']}: gonderilenCevap son giden mesajla aynı değil")
        if not (zaman_coz(t["olusturma"]) and zaman_coz(t["guncelleme"])) or t["guncelleme"] < t["olusturma"]:
            hata(f"{t['id']}: olusturma/guncelleme")
    gorev_denetle(ok, profiller, mus, mes, tal)
    print("\n### ornek-konusmalar.json\n")
    print("| Profil | Müşteri | Gelen | Giden | İşlenmemiş gelen | Talep (yeni / yanıtlandı / işlemde / tamamlandı) | Görev |")
    print("|---|---|---|---|---|---|---|")
    for pid in profiller:
        mm = [m for m in ok["mesajlar"] if m["profilId"] == pid]
        gelen = [m for m in mm if m["yon"] == "gelen"]
        d = Counter(t["durum"] for t in ok["talepler"] if t["profilId"] == pid)
        nm = sum(1 for m in ok["musteriler"] if m["profilId"] == pid)
        print(f"| {pid} | {nm} | {len(gelen)} | {len(mm) - len(gelen)} | "
              f"{sum(1 for m in gelen if m['talepId'] is None)} | "
              f"{d['yeni']} / {d['yanitlandi']} / {d['islemde']} / {d['tamamlandi']} | "
              f"{sum(1 for g in ok.get('gorevler', []) if g['profilId'] == pid)} |")
        if not 5 <= nm <= 6:
            hata(f"ornek-konusmalar/{pid}: müşteri sayısı {nm} (5–6 olmalı)")
        if not 12 <= len(gelen) <= 15:
            hata(f"ornek-konusmalar/{pid}: gelen mesaj {len(gelen)} (12–15 olmalı)")


def gorev_denetle(ok, profiller, mus, mes, tal):
    """Görevler (sözleşme §3 ve §6): başvurular, zincir, talep durumu tutarlılığı."""
    if "gorevler" not in ok:
        hata("ornek-konusmalar: 'gorevler' yok")
        return
    gorevler = ok["gorevler"]
    gor = {g["id"]: g for g in gorevler}
    if len(gor) != len(gorevler):
        hata("ornek-konusmalar: yinelenen görev id")
    son_mesaj = max(zaman_coz(m["zaman"]) for m in ok["mesajlar"])
    # kaydırmadan sonra "bugün" = en son örnek mesajın ertesi günü
    bugun = son_mesaj.date() + dt.timedelta(days=1)
    for g in gorevler:
        gid = g["id"]
        if not re.fullmatch(r"g-\d{6}", gid):
            hata(f"{gid}: görev id biçimi")
        p = profiller.get(g["profilId"])
        if not p:
            hata(f"{gid}: profil yok: {g['profilId']}")
            continue
        t = tal.get(g["talepId"])
        if not t:
            hata(f"{gid}: talep yok: {g['talepId']}")
            continue
        if t["profilId"] != g["profilId"]:
            hata(f"{gid}: talebin profili farklı")
        if g["musteriId"] not in mus:
            hata(f"{gid}: müşteri yok: {g['musteriId']}")
        elif g["musteriId"] != t["musteriId"]:
            hata(f"{gid}: müşteri talebin müşterisiyle aynı değil")
        if g["birim"] not in p["birimler"]:
            hata(f"{gid}: birim profilde yok: {g['birim']}")
        if gid not in t.get("gorevIdleri", []):
            hata(f"{gid}: talebin ({t['id']}) gorevIdleri listesinde yok")
        if g["durum"] not in GOREV_DURUM:
            hata(f"{gid}: durum geçersiz: {g['durum']}")
        if g["oncelik"] not in ONCELIK:
            hata(f"{gid}: oncelik geçersiz")
        elif g["oncelik"] != t["aciliyet"]:
            uyari(f"{gid}: öncelik talep aciliyetinden farklı ({g['oncelik']} / {t['aciliyet']})")
        if not g.get("baslik"):
            hata(f"{gid}: başlık boş")
        if g["sonTarih"] is not None:
            try:
                st = dt.date.fromisoformat(g["sonTarih"])
            except ValueError:
                hata(f"{gid}: sonTarih YYYY-MM-DD değil")
                st = None
            tt = t["bilgiler"].get("tarih")
            if st and tt and st > dt.date.fromisoformat(tt):
                hata(f"{gid}: sonTarih ({st}) talebin tarihinden ({tt}) sonra")
        elif g["sonSaat"] is not None:
            hata(f"{gid}: sonTarih yokken sonSaat var")
        if g["sonSaat"] is not None and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", g["sonSaat"]):
            hata(f"{gid}: sonSaat HH:MM değil")
        zamanlar = [g["olusturma"], g["guncelleme"]] + ([g["tamamlanma"]] if g["tamamlanma"] else [])
        if not all(zaman_coz(x) for x in zamanlar):
            hata(f"{gid}: olusturma/guncelleme/tamamlanma ISO 8601 +03:00 değil")
            continue
        if not g["olusturma"] <= g["guncelleme"]:
            hata(f"{gid}: guncelleme olusturmadan önce")
        if g["olusturma"] < t["olusturma"]:
            hata(f"{gid}: görev talepten önce oluşturulmuş")
        if (g["durum"] == "tamamlandi") != bool(g["tamamlanma"]):
            hata(f"{gid}: tamamlanma yalnız tamamlanan görevde dolu olmalı")
        if g["tamamlanma"] and not g["olusturma"] <= g["tamamlanma"] <= g["guncelleme"]:
            hata(f"{gid}: tamamlanma zamanı aralık dışında")
        # gecmis
        gec = g.get("gecmis", [])
        if not gec or gec[0]["islem"] != "olusturuldu":
            hata(f"{gid}: gecmis 'olusturuldu' ile başlamalı")
        for x in gec:
            if x["islem"] not in GECMIS_ISLEM:
                hata(f"{gid}: gecmis işlemi geçersiz: {x['islem']}")
            if not zaman_coz(x["zaman"]):
                hata(f"{gid}: gecmis zamanı")
        if [x["zaman"] for x in gec] != sorted(x["zaman"] for x in gec):
            hata(f"{gid}: gecmis zaman sırasında değil")
        if gec and (gec[0]["zaman"] != g["olusturma"] or gec[-1]["zaman"] != g["guncelleme"]):
            hata(f"{gid}: gecmis ilk/son zamanı olusturma/guncelleme ile uyuşmuyor")
        # örnek veri kaydırılınca geçmiş olay geleceğe düşmemeli
        for x in zamanlar + [y["zaman"] for y in gec]:
            if zaman_coz(x).date() > son_mesaj.date():
                hata(f"{gid}: olay zamanı {x} en son örnek mesaj gününden sonra (kaydırınca geleceğe düşer)")
        # aktarım zinciri
        oid = g["oncekiGorevId"]
        if oid is not None:
            o = gor.get(oid)
            if not o:
                hata(f"{gid}: oncekiGorevId yok: {oid}")
            else:
                if o["talepId"] != g["talepId"]:
                    hata(f"{gid}: önceki görev başka talebe ait")
                if o["durum"] not in ("tamamlandi", "iptal"):
                    hata(f"{gid}: önceki görev ({oid}) kapanmamış ama aktarılmış")
                if o["birim"] == g["birim"]:
                    uyari(f"{gid}: aynı birime aktarım")
                if o["guncelleme"] > g["olusturma"]:
                    hata(f"{gid}: önceki görev aktarımdan sonra güncellenmiş")
                if not any(x["islem"] == "aktarildi" for x in o.get("gecmis", [])):
                    hata(f"{oid}: aktarılan görevin geçmişinde 'aktarildi' yok")
        if any(x["islem"] == "aktarildi" for x in gec) and not any(y["oncekiGorevId"] == gid for y in gorevler):
            hata(f"{gid}: 'aktarildi' kaydı var ama hedef görev yok")
    # talep durumu ↔ görevler
    aktarim_bekleyen = []
    for t in ok["talepler"]:
        p = profiller.get(t["profilId"])
        if not p:
            continue
        idler = t.get("gorevIdleri", [])
        if len(set(idler)) != len(idler):
            hata(f"{t['id']}: gorevIdleri yinelenen kimlik içeriyor")
        for i in idler:
            if i not in gor:
                hata(f"{t['id']}: gorevIdleri'nde olmayan görev: {i}")
            elif gor[i]["talepId"] != t["id"]:
                hata(f"{t['id']}: {i} başka talebe ait")
        gg = [gor[i] for i in idler if i in gor]
        acik = [g for g in gg if g["durum"] in ACIK]
        biten = [g for g in gg if g["durum"] == "tamamlandi"]
        d = t["durum"]
        if acik and d not in ("islemde", "yeni"):
            hata(f"{t['id']}: açık görevi var, durum 'islemde' olmalı ({d})")
        if acik and d == "yeni":
            uyari(f"{t['id']}: açık görevli talep 'yeni' (yalnız müşteri yeni mesaj yazdıysa doğru)")
        if d == "islemde" and not acik:
            hata(f"{t['id']}: 'islemde' ama açık görevi yok")
        if d == "tamamlandi" and (acik or not biten):
            hata(f"{t['id']}: 'tamamlandi' için açık görev olmamalı ve en az bir görev tamamlanmış olmalı")
        if gg and not acik and biten and d not in ("tamamlandi", "yeni"):
            hata(f"{t['id']}: tüm görevleri kapanmış, durum 'tamamlandi' olmalı ({d})")
        if d == "yanitlandi" and not gg and p["turBirim"].get(t["tur"]):
            aktarim_bekleyen.append(t["id"])
    # örnek veri beklentileri (sözleşme §6, kullanıcı kararı 03.12.2026)
    print("\n### Görevler (kaydırma sonrası görünüm: bugün = en son örnek mesajın ertesi günü)\n")
    print("| Görev | Profil | Talep | Birim | Durum | Son tarih | Önceki | Görünüm |")
    print("|---|---|---|---|---|---|---|---|")
    gorunum = Counter()
    for g in gorevler:
        gor_ = "–"
        if g["durum"] in ACIK and g["sonTarih"]:
            st = dt.date.fromisoformat(g["sonTarih"])
            gor_ = "Gecikti" if st < bugun else "Bugün" if st == bugun else "ileride"
            gorunum[gor_] += 1
        birim_ad = profiller[g["profilId"]]["birimler"].get(g["birim"], g["birim"])
        print(f"| {g['id']} | {g['profilId']} | {g['talepId']} | {birim_ad} | {g['durum']} | "
              f"{g['sonTarih'] or '–'} {g['sonSaat'] or ''} | {g['oncekiGorevId'] or '–'} | {gor_} |")
    print(f"\nAktarım bekleyen talepler (yanıtlandı, varsayılan birimi var, görevsiz): {', '.join(aktarim_bekleyen) or 'yok'}")
    dur = Counter(g["durum"] for g in gorevler)
    if not 6 <= len(gorevler) <= 9:
        hata(f"ornek-konusmalar: görev sayısı {len(gorevler)} (6–9 olmalı)")
    for k in ("bekliyor", "yapiliyor", "tamamlandi"):
        if not dur[k]:
            hata(f"ornek-konusmalar: '{k}' durumunda görev yok")
    if not any(g["oncekiGorevId"] for g in gorevler):
        hata("ornek-konusmalar: aktarım zinciri (oncekiGorevId dolu görev) yok")
    if not any(g["oncekiGorevId"] and g["birim"] == "paket_teslimat"
               and gor.get(g["oncekiGorevId"], {}).get("birim") == "mutfak" for g in gorevler):
        hata("ornek-konusmalar: mutfak → paket_teslimat zinciri yok")
    if not gorunum["Gecikti"]:
        hata("ornek-konusmalar: kaydırmadan sonra 'Gecikti' görünecek açık görev yok")
    if not gorunum["Bugün"]:
        hata("ornek-konusmalar: kaydırmadan sonra 'Bugün' görünecek açık görev yok")
    if not any(tal[i]["tur"] == "siparis" for i in aktarim_bekleyen):
        hata("ornek-konusmalar: görevsiz 'yanitlandi' sipariş (Aktarım bekliyor örneği) yok")


def main():
    print("# veri/ denetimi\n")
    profiller = {}
    for yol in sorted((KOK / "profiller").glob("*.json")):
        p = yukle(yol)
        if p is None:
            continue
        taslak = yol.stem.endswith("-taslak")
        bilgi = profil_denetle(p, yol.name)
        if not taslak:
            if p["id"] != yol.stem:
                hata(f"{yol.name}: id dosya adıyla aynı değil")
            if not (8 <= len(p["katalog"]) <= 12 and 6 <= len(p["sss"]) <= 10 and 5 <= len(p["kurallar"]) <= 8):
                hata(f"{yol.name}: katalog/sss/kural sayısı aralık dışında")
            profiller[p["id"]] = bilgi
        print(f"- {yol.name}{' (taslak, derlemeye girmez)' if taslak else ''}: katalog {len(p['katalog'])}, "
              f"SSS {len(p['sss'])}, kural {len(p['kurallar'])}, türler {', '.join(bilgi['kodlar'])}")
        print(f"  - birimler: {', '.join(f'{k} ({a})' for k, a in bilgi['birimler'].items())}; "
              f"eşleme: {', '.join(f'{t}→{b or chr(8211)}' for t, b in bilgi['turBirim'].items())}")

    test_metinleri = []
    for pid, pr in profiller.items():
        yol = KOK / "test-seti" / f"{pid}.json"
        ts = yukle(yol) if yol.exists() else hata(f"test-seti/{pid}.json yok")
        if not ts:
            continue
        ornekler, tarihler = test_denetle(ts, pid, pr)
        dagilim_tablosu(pid, ornekler, pr["kodlar"])
        print("\n| Örnek | Mesaj günü | İfade | Etiket |\n|---|---|---|---|")
        for s in tarihler:
            print("| " + " | ".join(s) + " |")
        test_metinleri += [(o["id"], katla(o["metin"])) for o in ornekler]

    yol = KOK / "ornek-konusmalar.json"
    if yol.exists():
        ok = yukle(yol)
        if ok:
            ornek_denetle(ok, profiller, test_metinleri)
    else:
        uyari("ornek-konusmalar.json henüz yok")

    print(f"\n## Uyarılar ({len(uyarilar)})\n")
    for u in uyarilar:
        print(f"- {u}")
    print(f"\n## Hatalar ({len(hatalar)})\n")
    for h in hatalar:
        print(f"- {h}")
    print("\nSONUÇ:", "GEÇTİ" if not hatalar else "KALDI")
    return 1 if hatalar else 0


if __name__ == "__main__":
    sys.exit(main())

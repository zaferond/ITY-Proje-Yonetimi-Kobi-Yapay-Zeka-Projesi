#!/usr/bin/env python3
"""Esnaf Asistanı — tek dosya derleyici.

kaynak/ altındaki CSS, yazı tipi, Anthropic SDK tarayıcı paketi (lib/), uygulama betikleri (js/*.js, ad sırasıyla)
ve veri/ klasöründeki profil, örnek konuşma ve test seti dosyalarını tek bir HTML dosyasına gömer.
Kullanım:  python3 kaynak/build.py
Çıktı: proje kökünde esnafasistani.html; kopyaları masaüstündeki KobiYapayZekaProjesi klasörüne (Mac ve Windows,
OneDrive'a yönlendirilmiş masaüstü dahil) ve Windows teslim paketine (kurulum/Windows/).
Python 3.8+; macOS, Windows ve Linux'ta çalışır.
"""
import base64
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PROJ = ROOT.parent
OUT_NAME = "esnafasistani.html"
OUT = PROJ / OUT_NAME
KLASOR_ADI = "KobiYapayZekaProjesi"
# Windows teslim paketi: esnafasistani.html + "Esnaf Asistani Kurulum.bat" + OKUBENI-Windows.txt (zip'lenip gönderilir)
WINDOWS_PAKETI = PROJ / "kurulum" / "Windows"
# Her dağıtımda artırılır: hata düzeltmesi son hane, yeni özellik orta hane.
VERSION = "0.4.5"
# Yapay zeka çağrıları yalnız bu adreslere gidebilir (içerik güvenlik ilkesi connect-src). Başka adres eklenmez.
API_ADRESLERI = ["https://api.anthropic.com", "https://generativelanguage.googleapis.com"]


def masaustu():
    """Kullanıcının masaüstü klasörü. Windows'ta masaüstü OneDrive'a yönlendirilmiş olabilir: önce kabuk klasörü
    kaydı (User Shell Folders), sonra OneDrive ortam değişkenleri, en son ~/Desktop denenir."""
    adaylar = []
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                adaylar.append(pathlib.Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])))
        except (OSError, ImportError):
            pass
        for d in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            if os.environ.get(d):
                adaylar.append(pathlib.Path(os.environ[d]) / "Desktop")
    adaylar.append(pathlib.Path.home() / "Desktop")
    return next((a for a in adaylar if a.is_dir()), adaylar[-1])


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


def data_uri(p, mime):
    return f"data:{mime};base64," + base64.b64encode((ROOT / p).read_bytes()).decode("ascii")


def script_safe(js):
    # Satır içi <script> içinde "</script" dizisi betiği erken kapatır.
    return re.sub(r"</(script)", r"<\\/\1", js, flags=re.I)


def json_oku(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # bozuk veri dosyası derlemeyi durdurmaz, uyarı verir
        print(f"UYARI: {p} okunamadı, atlandı ({e})")
        return None


def gomulu_veri():
    """veri/ altındaki dosyalar; yoksa kaynak/yer-tutucu/ altındaki küçük örnekler. Hiçbiri yoksa boş geçer."""
    veri = PROJ / "veri"
    yt = ROOT / "yer-tutucu"
    kaynaklar = {}

    def klasor(ad):
        for kok in (veri, yt):
            # "*-taslak.json" (ör. kuafor-taslak.json) demoda canlı girilecek profilin başvuru metnidir: hazır profil
            # olarak gömülmez, yoksa "sıfırdan kuaför profili" gösterimi anlamını yitirir.
            dosyalar = sorted(f for f in (kok / ad).glob("*.json") if not f.stem.endswith("-taslak")) if (kok / ad).is_dir() else []
            if dosyalar:
                kaynaklar[ad] = str(kok.relative_to(PROJ))
                return [x for x in (json_oku(f) for f in dosyalar) if x]
        kaynaklar[ad] = "yok"
        return []

    profiller = klasor("profiller")
    test_listesi = klasor("test-seti")
    test_seti = {t.get("profilId"): t for t in test_listesi if isinstance(t, dict) and t.get("profilId")}
    ornek = None
    for kok in (veri, yt):
        f = kok / "ornek-konusmalar.json"
        if f.is_file():
            ornek = json_oku(f)
            kaynaklar["ornek-konusmalar"] = str(kok.relative_to(PROJ))
            break
    if ornek is None:
        kaynaklar["ornek-konusmalar"] = "yok"
        ornek = {"musteriler": [], "mesajlar": [], "talepler": [], "gorevler": []}
    return {"profiller": profiller, "testSeti": test_seti, "ornekKonusmalar": ornek, "kaynak": kaynaklar}


def main():
    css = read("styles.css")
    # Tema data-theme özniteliğiyle seçilir (tercih yoksa açık); koyu tema tokenları tek blokta.
    assert css.count(':root[data-theme="dark"] {') == 1, "styles.css: tek koyu tema bloğu bekleniyor"
    css = css.replace("__FONT_LATIN_EXT__", data_uri("assets/ibm-plex-sans-latin-ext.woff2", "font/woff2"))
    css = css.replace("__FONT_LATIN__", data_uri("assets/ibm-plex-sans-latin.woff2", "font/woff2"))

    gomulu = gomulu_veri()
    # Sıkı mod yalnız betiğin ilk ifadesiyse geçerlidir; bu yüzden direktif GOMULU'dan önce gelir.
    app = ['"use strict";', f"const GOMULU = {json.dumps(gomulu, ensure_ascii=False)};"]
    for f in sorted((ROOT / "js").glob("*.js")):
        app.append(f"/* ===== {f.name} ===== */\n" + f.read_text(encoding="utf-8"))
    app_js = "\n".join(app)
    assert f'htmlDosya: "{OUT_NAME}"' in app_js, "CONFIG.htmlDosya, OUT_NAME ile aynı olmalı"

    sdk = ROOT / "lib" / "anthropic-sdk.js"
    assert sdk.is_file(), "kaynak/lib/anthropic-sdk.js yok: cd kaynak/paketle && npm ci && npm run paketle"
    sdk_surum = json.loads((ROOT / "paketle" / "node_modules" / "@anthropic-ai" / "sdk" / "package.json").read_text())["version"] \
        if (ROOT / "paketle" / "node_modules" / "@anthropic-ai" / "sdk" / "package.json").is_file() else "?"

    html = read("index.html")
    build = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    parts = {
        "/*__CSS__*/": css,
        "/*__LIB_SDK__*/": script_safe(sdk.read_text(encoding="utf-8")),
        "/*__APP__*/": script_safe(app_js),
        "__VERSION__": VERSION,
        "__BUILD__": build,
        "__SDK_SURUM__": sdk_surum,
    }
    for k, v in parts.items():
        assert k in html, k
        html = html.replace(k, v)
    # İçerik güvenlik ilkesi: yalnız bu derlemedeki satır içi betikler (özetleriyle) çalışır; ağ erişimi yalnız
    # yapay zeka API adresine açıktır; eval, form gönderimi ve dış kaynak yoktur.
    scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    assert len(scripts) == 2, "index.html: iki satır içi betik bekleniyor"
    assert "\r" not in html, "derleme çıktısında CR var: betik özetleri tarayıcıda tutmaz"
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii") + "'" for s in scripts)
    csp = (f"default-src 'none'; script-src {hashes}; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; "
           f"connect-src {' '.join(API_ADRESLERI)}; form-action 'none'; base-uri 'none'")
    assert html.count("__CSP__") == 1
    html = html.replace("__CSP__", csp)
    OUT.write_text(html, encoding="utf-8")
    print(f"{OUT.name} oluşturuldu: {OUT.stat().st_size / 1024:,.0f} KB (sürüm {VERSION}, SDK {sdk_surum}, {build})")
    print("Gömülü veri kaynağı: " + ", ".join(f"{k}={v}" for k, v in gomulu["kaynak"].items())
          + f" · {len(gomulu['profiller'])} profil, {sum(len(t.get('ornekler', [])) for t in gomulu['testSeti'].values())} test örneği")
    hedefler = [WINDOWS_PAKETI]
    if "--yerel" not in sys.argv:
        hedefler.append(masaustu() / KLASOR_ADI)
    for hedef in hedefler:
        try:
            hedef.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(OUT, hedef / OUT_NAME)
            print(f"Kopyalandı: {hedef / OUT_NAME}")
        except OSError as e:
            print(f"UYARI: {hedef} klasörüne kopyalanamadı ({e})")


if __name__ == "__main__":
    # Windows konsolu (cp1252/cp857) Türkçe karakterde hata vermesin
    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    main()

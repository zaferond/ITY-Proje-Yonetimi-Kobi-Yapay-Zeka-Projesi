#!/usr/bin/env python3
"""Windows teslim paketinin (kurulum/Windows/) statik denetimi. Bu makinede Windows ve PowerShell yok: .bat ve gömülü
PowerShell bölümü çalıştırılamaz; yalnız biçim ve sözdizimi kuralları denetlenir. Ayrıca build.py'nin masaüstü bulma
mantığı Windows ortamı taklit edilerek (os.name, OneDrive ortam değişkeni) denenir.
Kullanım: python3 kaynak/test/windows-denetim.py   (hepsini-calistir.mjs de çağırır)"""
import importlib.util
import os
import pathlib
import re
import sys
import tempfile
import types

PROJ = pathlib.Path(__file__).resolve().parents[2]
PAKET = PROJ / "kurulum" / "Windows"
TAMAM = True


def check(kosul, mesaj):
    global TAMAM
    print(("  ✓ " if kosul else "  ✗ ") + mesaj)
    TAMAM = TAMAM and bool(kosul)


def satir_sonlari(ad, ham):
    lf = ham.count(b"\n")
    crlf = ham.count(b"\r\n")
    check(lf == crlf and ham.count(b"\r") == crlf, f"{ad}: tüm satır sonları CRLF ({crlf} satır)")


dosyalar = {p.name: p for p in PAKET.iterdir()} if PAKET.is_dir() else {}
check({"esnafasistani.html", "Esnaf Asistani Kurulum.bat", "Esnaf Asistani.bat", "OKUBENI-Windows.txt"} <= set(dosyalar), "Paket tek klasörde: " + ", ".join(sorted(dosyalar)))
check(all(re.fullmatch(r"[A-Za-z0-9 ._-]+", ad) for ad in dosyalar), "Paket dosya adları ASCII (zip ve eski Windows araçlarında bozulmaz)")
kok_html = (PROJ / "esnafasistani.html").read_bytes()
check(dosyalar.get("esnafasistani.html") and dosyalar["esnafasistani.html"].read_bytes() == kok_html, "Paketteki esnafasistani.html son derlemeyle aynı (build.py kopyalar)")

# ---------- Esnaf Asistani Kurulum.bat ----------
ham = dosyalar["Esnaf Asistani Kurulum.bat"].read_bytes()
satir_sonlari("Kurulum.bat", ham)
check(not ham.startswith(b"\xef\xbb\xbf"), "Kurulum.bat: BOM yok (BOM ilk satırı '@echo off' olmaktan çıkarır)")
metin = ham.decode("utf-8")  # geçersiz UTF-8 ise hata verir
check(True, "Kurulum.bat: geçerli UTF-8")
satirlar = metin.split("\r\n")
ps_bas = next(i for i, s in enumerate(satirlar) if s.startswith("##PS"))
cmd = satirlar[:ps_bas]
ps = "\r\n".join(satirlar[ps_bas:])
check(metin.count("##PS") == 1, "PowerShell bölümü işareti (##PS) yalnız bir kez geçiyor (komut satırında parçalı yazılır)")
check(satirlar[0] == "@echo off", "İlk satır @echo off")
chcp = next(i for i, s in enumerate(cmd) if s.startswith("chcp 65001"))
check(all(s.isascii() for s in cmd[: chcp + 1]), "chcp 65001 satırına kadar yalnız ASCII (kod sayfası değişmeden okunan satırlar)")
turkce = [s for s in cmd if not s.isascii()]
check(all(re.match(r"\s*(echo|title) ", s) for s in turkce), f"Toplu iş bölümünde Türkçe karakter yalnız echo/title satırlarında ({len(turkce)} satır), komut ve yollarda yok")
kod_satirlari = [s for s in cmd if s.strip() and not s.lstrip().lower().startswith("rem ")]
check(all(s.count('"') % 2 == 0 for s in kod_satirlari), "Her komut satırında çift tırnaklar dengeli")
derinlik = 0
for s in kod_satirlari:
    yalin = re.sub(r'"[^"]*"', "", s)
    derinlik += yalin.count("(") - yalin.count(")")
    if derinlik < 0:
        break
check(derinlik == 0, "Toplu iş bölümünde parantez blokları dengeli")
blok_ici = []
derinlik = 0
for s in kod_satirlari:
    yalin = re.sub(r'"[^"]*"', "", s)
    if derinlik > 0 and s.lstrip().startswith("echo"):
        blok_ici.append(s)
    derinlik += yalin.count("(") - yalin.count(")")
check(all(")" not in s and "(" not in s for s in blok_ici), "Blok içindeki echo satırlarında parantez yok (bloğu erken kapatmaz)")
yuzde = [s for s in kod_satirlari if len(re.findall(r"(?<!%)%(?![%~0-9])", re.sub(r"%%[a-z]|%~[a-z]*[0-9]", "", s))) % 2]
check(not yuzde, "% değişken başvuruları çiftli (%AD%)" + (": " + " | ".join(yuzde) if yuzde else ""))
check(any(re.search(r'^"%SystemRoot%\\System32\\WindowsPowerShell\\v1\.0\\powershell\.exe" -NoProfile -ExecutionPolicy Bypass ', s) for s in cmd), "PowerShell tam yolla, profilsiz, yalnız bu çağrı için Bypass (yönetici izni ve sistem ayarı değişikliği yok)")
check('set "EA_BAT=%~f0"' in cmd and "$env:EA_BAT" in metin, "Betik yolu ortam değişkeniyle aktarılıyor (boşluklu, tırnaklı, Türkçe yollar komut satırından geçmez)")
check(any(s.startswith("endlocal & exit /b") for s in cmd), "Toplu iş bölümü PowerShell bölümünden önce exit /b ile bitiyor")
check("runas" not in metin.lower() and "-verb" not in metin.lower() and "'HKLM:'" in metin and "App Paths" in metin and not re.search(r"(Set|New|Remove)-Item(Property)?\b[^\n]*HK", metin), "Yönetici yükseltmesi yok; kayıt defteri (HKCU/HKLM App Paths) yalnız okunuyor")

# ---------- Gömülü PowerShell bölümü ----------
def ps_yalin(kaynak):
    """Dize ve yorumları atarak yalnız kod iskeletini döndürür (basit tarayıcı; here-string kullanılmıyor)."""
    out, i, n = [], 0, len(kaynak)
    while i < n:
        c = kaynak[i]
        if c == "#":
            while i < n and kaynak[i] not in "\r\n":
                i += 1
        elif c == "'":
            i += 1
            while i < n:
                if kaynak[i] == "'" and kaynak[i + 1 : i + 2] == "'":
                    i += 2
                elif kaynak[i] == "'":
                    break
                else:
                    i += 1
            i += 1
            out.append("''")
        elif c == '"':
            i += 1
            while i < n and kaynak[i] != '"':
                i += 2 if kaynak[i] == "`" else 1
            i += 1
            out.append('""')
        else:
            out.append(c)
            i += 1
    return "".join(out)


check("@'" not in ps and '@"' not in ps, "PowerShell: here-string yok (basit denetleyici kapsamı)")
iskelet = ps_yalin(ps)
dengeli = all(iskelet.count(a) == iskelet.count(b) for a, b in ("{}", "()", "[]"))
check(dengeli, "PowerShell: { } ( ) [ ] dengeli: " + ", ".join(f"{a}{iskelet.count(a)}/{b}{iskelet.count(b)}" for a, b in ("{}", "()", "[]")))
check(not re.search(r"\?\?|\?\.|&&|\|\|", iskelet), "PowerShell 7'ye özgü işleç yok (??, ?., &&, ||): Windows PowerShell 5.1 ile uyumlu")
check(not re.search(r"\$\w+\s*=\s*[^=\n]*\s\?\s[^:\n]*\s:\s", iskelet), "PowerShell 7'ye özgü üçlü işleç (a ? b : c) yok")
islevler = re.findall(r"^function ([\w-]+)", ps, flags=re.M)
cagrilmayan = [f for f in islevler if len(re.findall(r"(?<![\w-])" + re.escape(f) + r"(?![\w-])", ps)) < 2]
check(not cagrilmayan, f"PowerShell işlevleri tanımlı ve kullanılıyor: {', '.join(islevler)}")
check("[Environment]::GetFolderPath('Desktop')" in ps, "Masaüstü kabuk klasöründen (OneDrive yönlendirmesi dahil), sabit %USERPROFILE%\\Desktop değil")
for yol in ("'Google\\Chrome\\Application\\chrome.exe'", "'Microsoft\\Edge\\Application\\msedge.exe'", "$env:ProgramFiles", "ProgramFiles(x86)", "$env:LOCALAPPDATA", "App Paths"):
    check(yol in ps, "Tarayıcı araması: " + yol)
check(ps.index("chrome.exe") < ps.index("msedge.exe"), "Önce Chrome, yoksa Edge")
check("--app=" in ps and "AbsoluteUri" in ps, "Kısayol --app=file:///… ile (Uri ile yüzde kodlanmış adres)")
kopyalar = re.findall(r"Copy-Item[^\r\n]*", iskelet)
check(kopyalar and all("-Destination $hedefHtml" in k for k in kopyalar) and not re.search(r"Remove-Item|Move-Item|Rename-Item|Set-Content|Add-Content|Out-File|Clear-Content|-ItemType\s+File", iskelet), f"Yalnız esnafasistani.html kopyalanıyor ({len(kopyalar)} Copy-Item, hedef $hedefHtml); silme/taşıma/yazma komutu yok (veritabani.json, yedek\\, anahtar.json korunur)")
check("Read-Host" in ps and "Get-FileHash" in ps, "Dosya varsa ve farklıysa güncelleme soruluyor (aynıysa sorulmuyor)")
check(all(k in ps for k in ("-LiteralPath $hedefHtml", "-LiteralPath $kaynakHtml", "Join-Path $masaustu")), "Yollar -LiteralPath / Join-Path ile (boşluk ve [ ] gibi karakterler güvenli)")

# ---------- Esnaf Asistani.bat (yalnız açar) ----------
ham2 = dosyalar["Esnaf Asistani.bat"].read_bytes()
satir_sonlari("Esnaf Asistani.bat", ham2)
m2 = ham2.decode("ascii")
check('call "%~dp0Esnaf Asistani Kurulum.bat" /ac' in m2, "Esnaf Asistani.bat: kurulum dosyasını tırnaklı tam yolla /ac kipinde çağırıyor (yalnız ASCII)")
ham3 = dosyalar["OKUBENI-Windows.txt"].read_bytes()
satir_sonlari("OKUBENI-Windows.txt", ham3)
check(ham3.startswith(b"\xef\xbb\xbf"), "OKUBENI-Windows.txt: UTF-8 BOM'lu (eski Not Defteri Türkçeyi doğru gösterir)")

# ---------- build.py: Windows'ta masaüstü bulma (taklit) ----------
spec = importlib.util.spec_from_file_location("build", PROJ / "kaynak" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
with tempfile.TemporaryDirectory() as tmp:
    od = pathlib.Path(tmp) / "OneDrive - Okul"
    (od / "Desktop").mkdir(parents=True)
    # Yalnız build.py'nin gördüğü os taklit edilir (pathlib gerçek os'u kullanmaya devam eder)
    gercek_os = build.os
    try:
        build.os = types.SimpleNamespace(name="nt", environ={"OneDrive": str(od)}, path=os.path)
        check(build.masaustu() == od / "Desktop", "build.py: Windows'ta OneDrive'a yönlendirilmiş masaüstü bulundu (winreg yoksa ortam değişkeninden)")
        build.os = types.SimpleNamespace(name="nt", environ={}, path=os.path)
        check(build.masaustu() == pathlib.Path.home() / "Desktop", "build.py: OneDrive yoksa ~/Desktop")
    finally:
        build.os = gercek_os
check(build.masaustu() == pathlib.Path.home() / "Desktop", "build.py: macOS'ta ~/Desktop")
check("encoding=\"utf-8\"" in (PROJ / "kaynak" / "build.py").read_text(encoding="utf-8") and "reconfigure" in (PROJ / "kaynak" / "build.py").read_text(encoding="utf-8"), "build.py: dosyalar UTF-8 okunup yazılıyor, Windows konsolunda çıktı UTF-8")
sys.exit(0 if TAMAM else 1)

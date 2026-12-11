@echo off
setlocal
rem Esnaf Asistani - Windows kurulum ve baslatma. Yonetici izni gerekmez.
rem Cift tiklayin. Masaustundeki KobiYapayZekaProjesi klasorunu olusturur, esnafasistani.html dosyasini kopyalar,
rem masaustune kisayol koyar ve uygulamayi Chrome'da (yoksa Edge'de) uygulama penceresi olarak acar.
rem veritabani.json, yedek\ ve anahtar.json dosyalarina dokunulmaz.
rem Dosya UTF-8 (BOM'suz) ve CRLF satir sonludur. Asil is asagidaki PowerShell bolumundedir; PowerShell bu dosyayi
rem UTF-8 olarak okudugu icin Turkce karakterler konsol kod sayfasindan etkilenmez.
for /f "tokens=2 delims=:." %%a in ('chcp') do set "EA_ESKI_CP=%%a"
chcp 65001 >nul
set "EA_BAT=%~f0"
set "EA_MOD=%~1"
title Esnaf Asistanı
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "$global:EA_KOD=2; $s=[IO.File]::ReadAllText($env:EA_BAT,[Text.Encoding]::UTF8); $i=$s.IndexOf('#'+'#PS'); if ($i -lt 0) { exit 9 }; iex $s.Substring($i); exit $global:EA_KOD"
set "EA_KOD=%errorlevel%"
if not "%EA_KOD%"=="0" (
  echo.
  echo  İşlem tamamlanamadı. Yukarıdaki iletiyi okuyun.
  pause
) else (
  if /i not "%EA_MOD%"=="/ac" timeout /t 8 >nul
)
if defined EA_ESKI_CP chcp %EA_ESKI_CP: =% >nul
endlocal & exit /b %EA_KOD%

##PS Esnaf Asistanı - kurulum/başlatma (Windows PowerShell 5.1+). Yukarıdaki satır bu bölümü UTF-8 okuyup çalıştırır.
$ErrorActionPreference = 'Stop'
$klasorAdi = 'KobiYapayZekaProjesi'
$htmlAdi = 'esnafasistani.html'
$kisayolAdi = 'Esnaf Asistanı'
$yalnizAc = ($env:EA_MOD -eq '/ac')
$paketKlasoru = Split-Path -Parent $env:EA_BAT
$kod = 0

function Yaz([string]$m, [string]$renk = 'Gray') { Write-Host (' ' + $m) -ForegroundColor $renk }

function Yol($kok, [string]$alt) {
  # Ortam değişkeni yoksa (ör. 32 bit Windows'ta ProgramFiles(x86)) $null döner; Join-Path hata vermez
  if ($kok) { return (Join-Path $kok $alt) }
  return $null
}

function Uygulama-Yolu([string]$exe) {
  # Kayıt defterindeki App Paths (önce kullanıcı, sonra makine)
  foreach ($kok in @('HKCU:', 'HKLM:')) {
    try {
      $v = (Get-ItemProperty -LiteralPath "$kok\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\$exe" -ErrorAction Stop).'(default)'
      if ($v) { return $v.Trim('"') }
    } catch { }
  }
  return $null
}

function Tarayici-Bul {
  # Chrome önce; yoksa Edge (Windows 10/11'de hep kurulu)
  $adaylar = @(
    (Uygulama-Yolu 'chrome.exe'),
    (Yol $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
    (Yol ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Google\Chrome\Application\chrome.exe'),
    (Yol $env:LOCALAPPDATA 'Google\Chrome\Application\chrome.exe'),
    (Uygulama-Yolu 'msedge.exe'),
    (Yol ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft\Edge\Application\msedge.exe'),
    (Yol $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe'),
    (Yol $env:LOCALAPPDATA 'Microsoft\Edge\Application\msedge.exe')
  )
  foreach ($a in $adaylar) {
    if ($a -and (Test-Path -LiteralPath $a -PathType Leaf)) { return $a }
  }
  return $null
}

try {
  # Masaüstü OneDrive'a yönlendirilmiş olabilir: sabit %USERPROFILE%\Desktop yerine kabuk klasörü sorulur
  $masaustu = [Environment]::GetFolderPath('Desktop')
  if (-not $masaustu -or -not (Test-Path -LiteralPath $masaustu)) { $masaustu = Join-Path $env:USERPROFILE 'Desktop' }
  $hedef = Join-Path $masaustu $klasorAdi
  $hedefHtml = Join-Path $hedef $htmlAdi

  if (-not $yalnizAc) {
    Write-Host ''
    Yaz 'Esnaf Asistanı kurulumu' 'Cyan'
    Yaz '-----------------------' 'Cyan'
    $kaynakHtml = Join-Path $paketKlasoru $htmlAdi
    if (-not (Test-Path -LiteralPath $kaynakHtml)) {
      throw "esnafasistani.html bu dosyanın yanında bulunamadı ($paketKlasoru). Zip dosyasını önce bir klasöre çıkarın (sağ tık > Tümünü ayıkla) ve kurulumu oradan çalıştırın."
    }
    if (-not (Test-Path -LiteralPath $hedef)) {
      New-Item -ItemType Directory -Path $hedef | Out-Null
      Yaz "Klasör oluşturuldu: $hedef"
    } else {
      Yaz "Klasör zaten var: $hedef"
    }
    # Yalnız esnafasistani.html kopyalanır; veritabani.json, yedek\ ve anahtar.json'a dokunulmaz
    if (-not (Test-Path -LiteralPath $hedefHtml)) {
      Copy-Item -LiteralPath $kaynakHtml -Destination $hedefHtml
      Yaz 'Uygulama dosyası kopyalandı.' 'Green'
    } elseif ((Get-FileHash -LiteralPath $kaynakHtml).Hash -eq (Get-FileHash -LiteralPath $hedefHtml).Hash) {
      Yaz 'Uygulama dosyası zaten güncel.'
    } else {
      $cevap = Read-Host ' Masaüstündeki uygulama dosyası farklı bir sürüm. Güncellensin mi? Verileriniz korunur. (E/H)'
      if ($cevap -match '^\s*(e|evet|y|yes)\s*$') {
        Copy-Item -LiteralPath $kaynakHtml -Destination $hedefHtml -Force
        Yaz 'Uygulama dosyası güncellendi.' 'Green'
      } else {
        Yaz 'Uygulama dosyası güncellenmedi.'
      }
    }
    Unblock-File -LiteralPath $hedefHtml -ErrorAction SilentlyContinue
  }

  if (-not (Test-Path -LiteralPath $hedefHtml)) {
    throw "Uygulama bulunamadı: $hedefHtml. Önce 'Esnaf Asistani Kurulum.bat' dosyasını çalıştırın."
  }
  $tarayici = Tarayici-Bul
  if (-not $tarayici) { throw 'Google Chrome veya Microsoft Edge bulunamadı. Esnaf Asistanı bu iki tarayıcıdan biriyle çalışır.' }
  # file:/// adresi (boşluk ve Türkçe karakterler yüzde kodlanır)
  $url = ([System.Uri]$hedefHtml).AbsoluteUri
  $argumanlar = '--app="' + $url + '"'

  if (-not $yalnizAc) {
    $lnk = Join-Path $masaustu ($kisayolAdi + '.lnk')
    $kabuk = New-Object -ComObject WScript.Shell
    $k = $kabuk.CreateShortcut($lnk)
    $k.TargetPath = $tarayici
    $k.Arguments = $argumanlar
    $k.WorkingDirectory = $hedef
    $k.IconLocation = $tarayici + ',0'
    $k.Description = 'Esnaf Asistanı - müşteri talep yönetimi'
    $k.Save()
    Yaz "Masaüstüne kısayol kondu: $kisayolAdi" 'Green'
    Yaz ("Tarayıcı: " + $tarayici)
  }

  Start-Process -FilePath $tarayici -ArgumentList $argumanlar
  Yaz 'Esnaf Asistanı açılıyor. İlk açılışta "Klasörü Seç" ile masaüstündeki KobiYapayZekaProjesi klasörünü seçin.' 'Green'
} catch {
  Write-Host ''
  Yaz ('HATA: ' + $_.Exception.Message) 'Red'
  $kod = 1
}
# Çıkış kodu .bat'a (komut satırındaki "exit $global:EA_KOD" ile) iletilir
$global:EA_KOD = $kod

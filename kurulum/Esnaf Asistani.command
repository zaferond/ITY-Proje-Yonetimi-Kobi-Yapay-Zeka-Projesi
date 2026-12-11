#!/bin/bash
# Esnaf Asistanı'nı uygulama penceresi olarak açar (Chrome; yoksa Edge).
# Çift tıklayın. İlk açılışta macOS "tanınmayan geliştirici" uyarısı verirse: sağ tık > Aç.
KLASOR="$HOME/Desktop/KobiYapayZekaProjesi"
DOSYA="$KLASOR/esnafasistani.html"

if [ ! -f "$DOSYA" ]; then
  osascript -e 'display alert "Esnaf Asistanı bulunamadı" message "Masaüstünde KobiYapayZekaProjesi klasörü ve içinde esnafasistani.html olmalı."' >/dev/null 2>&1
  echo "Bulunamadı: $DOSYA"
  exit 1
fi

URL="file://$DOSYA"
for TARAYICI in "Google Chrome" "Microsoft Edge"; do
  # Uygulama kurulu değilse open hata döner, sıradakine geçilir
  if open -na "$TARAYICI" --args --app="$URL" --window-size=1440,900 2>/dev/null; then
    exit 0
  fi
done

osascript -e 'display alert "Chrome veya Edge gerekli" message "Esnaf Asistanı, klasöre kayıt için Google Chrome ya da Microsoft Edge ister."' >/dev/null 2>&1
echo "Google Chrome veya Microsoft Edge bulunamadı."
exit 1

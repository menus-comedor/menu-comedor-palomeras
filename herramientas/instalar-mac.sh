#!/bin/bash
# Instala en este Mac una tarea que descarga a diario los PDF del colegio y los sube
# al repositorio (ver herramientas/subir_pdfs.py). Hace falta porque la web del colegio
# frena las descargas que llegan desde los servidores de GitHub.
#
#   bash herramientas/instalar-mac.sh          instalar (o actualizar)
#   bash herramientas/instalar-mac.sh --quitar desinstalar
#
# Ejecútalo desde tu copia del repositorio: copia de ella la dirección del repositorio
# y la configuración de git (autor de los commits y cuenta con la que se sube).
#
# La tarea usa su propia copia del repositorio en ~/Library/Application Support/menu-comedor,
# fuera de Documentos, porque macOS no deja que las tareas automáticas entren en Documentos.
set -euo pipefail

ETIQUETA="es.menus-comedor.subir-pdfs"
DESTINO="$HOME/Library/Application Support/menu-comedor"
PLIST="$HOME/Library/LaunchAgents/$ETIQUETA.plist"
DOMINIO="gui/$(id -u)"

if [ "${1:-}" = "--quitar" ]; then
  launchctl bootout "$DOMINIO/$ETIQUETA" 2>/dev/null || true
  rm -f "$PLIST"
  rm -rf "$DESTINO"
  echo "Tarea quitada y copia del repositorio borrada."
  exit 0
fi

ORIGEN="$(cd "$(dirname "$0")/.." && pwd)"
URL="$(git -C "$ORIGEN" remote get-url origin)"

if [ ! -d "$DESTINO/.git" ]; then
  git clone --quiet "$URL" "$DESTINO"
fi
# Misma configuración de git que tu copia: autor y cuenta con la que se sube.
git -C "$ORIGEN" config --local --get-regexp '^(user|credential)\.' | while read -r clave valor; do
  git -C "$DESTINO" config --local --unset-all "$clave" 2>/dev/null || true
done
git -C "$ORIGEN" config --local --get-regexp '^(user|credential)\.' | while read -r clave valor; do
  git -C "$DESTINO" config --local --add "$clave" "$valor"
done
git -C "$DESTINO" pull --quiet --rebase

mkdir -p "$(dirname "$PLIST")"
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$ETIQUETA</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>$DESTINO/herramientas/subir_pdfs.py</string>
  </array>
  <key>WorkingDirectory</key><string>$DESTINO</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <!-- A las 10:23 y a las 18:23. Si el Mac estaba dormido, se ejecuta al despertar. -->
  <key>StartCalendarInterval</key>
  <array>
    <dict><key>Hour</key><integer>10</integer><key>Minute</key><integer>23</integer></dict>
    <dict><key>Hour</key><integer>18</integer><key>Minute</key><integer>23</integer></dict>
  </array>
  <key>StandardOutPath</key><string>$DESTINO/registro.log</string>
  <key>StandardErrorPath</key><string>$DESTINO/registro.log</string>
</dict>
</plist>
PLIST

launchctl bootout "$DOMINIO/$ETIQUETA" 2>/dev/null || true
launchctl bootstrap "$DOMINIO" "$PLIST"
echo "Instalado. Copia del repositorio: $DESTINO"
echo "Registro:  $DESTINO/registro.log"
echo "Probar ya: launchctl kickstart $DOMINIO/$ETIQUETA"

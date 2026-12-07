#!/bin/bash
# Crea «Respaldo iPhone.app» en ~/Applications: abre la ventana de ibackup con doble clic.
set -e
# Instalación recomendada (entorno aislado, Python nativo de Apple Silicon):
#   uv tool install --python 3.13 --editable '.[ventana]'
VENTANA="$HOME/.local/bin/ibackup-ventana"
[ -x "$VENTANA" ] || { echo "Falta instalar: uv tool install --python 3.13 --editable '.[ventana]'"; exit 1; }
PY="$(head -1 "$VENTANA" | cut -c3-)"
APP="$HOME/Applications/Respaldo iPhone.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cat > "$APP/Contents/MacOS/respaldo" <<SH
#!/bin/bash
exec "$VENTANA" >> "\$HOME/Library/Logs/ibackup/ventana.log" 2>&1
SH
chmod +x "$APP/Contents/MacOS/respaldo"
cp "$(dirname "$0")/icono/AppIcon.icns" "$APP/Contents/Resources/AppIcon.icns"
mkdir -p "$HOME/Library/Logs/ibackup"
cat > "$APP/Contents/Info.plist" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Respaldo iPhone</string>
  <key>CFBundleDisplayName</key><string>Respaldo iPhone</string>
  <key>CFBundleIdentifier</key><string>com.isdelnorte.respaldo-iphone</string>
  <key>CFBundleExecutable</key><string>respaldo</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundleShortVersionString</key><string>$("$PY" -c 'import iphone_photo_backup as p; print(p.__version__)')</string>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PL
touch "$APP"   # Finder vuelve a leer el ícono
echo "Listo: $APP"

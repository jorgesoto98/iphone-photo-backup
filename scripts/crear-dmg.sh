#!/bin/bash
# Arma la app descargable, firmada y revisada por Apple, para los dos tipos de Mac:
#   build/Respaldo-iPhone-<versión>-Apple-Silicon.dmg
#   build/Respaldo-iPhone-<versión>-Intel.dmg
#
# Uso: scripts/crear-dmg.sh [--sin-apple]     (--sin-apple: se salta la revisión, para probar aquí)
#
# Necesita uv, Rosetta, un certificado «Developer ID Application» en el llavero y el perfil de
# notarytool (NOTARY_PROFILE; isdelnorte-notary por omisión).
set -euo pipefail
cd "$(dirname "$0")/.."
RAIZ="$PWD"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' iphone_photo_backup/__init__.py)"
NOTARY_PROFILE="${NOTARY_PROFILE:-isdelnorte-notary}"
export SIGN_IDENTITY="${SIGN_IDENTITY:-$(security find-identity -v -p codesigning | awk -F'"' '/Developer ID Application/{print $2; exit}')}"
[[ -n "$SIGN_IDENTITY" ]] || { echo "Falta el certificado Developer ID Application"; exit 1; }
RCLONE_VERSION=v1.76.0
T="$RAIZ/build/app"
mkdir -p "$T/rclone"

if [[ ! -f "$T/rclone/listo-$RCLONE_VERSION" ]]; then
  ( cd "$T/rclone"
    for a in arm64 amd64; do curl -fsSO "https://downloads.rclone.org/$RCLONE_VERSION/rclone-$RCLONE_VERSION-osx-$a.zip"; done
    curl -fsSO "https://downloads.rclone.org/$RCLONE_VERSION/SHA256SUMS"
    grep -E "osx-(arm64|amd64).zip" SHA256SUMS | shasum -a 256 -c -
    for a in arm64 amd64; do unzip -qjo "rclone-$RCLONE_VERSION-osx-$a.zip" '*/rclone' -d "$a"; done
    touch "listo-$RCLONE_VERSION" )
fi

uv run --quiet --no-project --with pillow python scripts/app/fondo.py "$T"
tiffutil -cathidpicheck "$T/fondo.png" "$T/fondo@2x.png" -out "$T/fondo.tiff" >/dev/null 2>&1

armar() {   # <nombre> <python> <rclone> [entitlements]
  local nombre="$1" env="$T/env-$1"
  [[ -x "$env/bin/python" ]] || uv venv -q --python "$2" "$env"
  # the app reads the project from the repo; here go only its dependencies
  # cryptography: ready-made only; the last one for Intel is 48.0.1 and building it here comes out broken
  uv pip install -q --python "$env/bin/python" --only-binary cryptography 'pyinstaller>=6.22,<7' -r <("$env/bin/python" -c '
import tomllib
p = tomllib.load(open("pyproject.toml", "rb"))["project"]
print("\n".join(p["dependencies"] + p["optional-dependencies"]["ventana"]))')
  "$env/bin/python" scripts/app/licencias.py "$T/$nombre/Licencias.txt"
  ENTITLEMENTS="${4:+$RAIZ/scripts/app/$4}" RCLONE="$T/rclone/$3/rclone" LICENCIAS="$T/$nombre/Licencias.txt" PYINSTALLER_CONFIG_DIR="$T/$nombre/cache" \
    "$env/bin/python" -m PyInstaller --noconfirm --log-level ERROR --distpath "$T/$nombre/dist" --workpath "$T/$nombre/work" scripts/app/respaldo.spec
  local app="$T/$nombre/dist/Respaldo iPhone.app" dmg="$RAIZ/build/Respaldo-iPhone-$VERSION-$nombre.dmg"
  codesign --verify --deep --strict "$app"
  perl -e 'alarm 90; exec @ARGV' "$app/Contents/MacOS/Respaldo iPhone" --revisar      # a build that hangs also fails
  rm -f "$dmg"
  uvx -q dmgbuild@1.6.7 -s scripts/app/dmg.py -D app="$app" -D icono="$RAIZ/icono/AppIcon.icns" -D fondo="$T/fondo.tiff" "Respaldo iPhone" "$dmg"
  codesign --force --timestamp --sign "$SIGN_IDENTITY" "$dmg"
  if [[ "${APPLE:-1}" == 1 ]]; then
    xcrun notarytool submit "$dmg" --keychain-profile "$NOTARY_PROFILE" --wait
    xcrun stapler staple -q "$dmg"
    spctl --assess --type open --context context:primary-signature -v "$dmg"
  fi
  echo "Listo: ${dmg#$RAIZ/} ($(du -h "$dmg" | cut -f1 | tr -d ' '))"
}

[[ "${1:-}" == "--sin-apple" ]] && APPLE=0
mkdir -p "$T/Apple-Silicon" "$T/Intel"
armar Apple-Silicon cpython-3.13-macos-aarch64-none arm64 > "$T/Apple-Silicon.log" 2>&1 & A=$!
# libffi needs this permission on Intel; with it missing, the app hangs as soon as it opens
armar Intel cpython-3.13-macos-x86_64-none amd64 intel.entitlements > "$T/Intel.log" 2>&1 & B=$!
MAL=0
wait $A || MAL=1
wait $B || MAL=1
for n in Apple-Silicon Intel; do echo "== $n"; grep -vE "WARNING|^$" "$T/$n.log" | tail -14; done
exit $MAL

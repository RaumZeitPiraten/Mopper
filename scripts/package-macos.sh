#!/bin/bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [[ "$(uname -s)" != Darwin || ! -x ./pimapper-modular ]]; then
    echo 'Bitte zuerst das macOS-Hauptprogramm mit build.sh bauen.' >&2
    exit 1
fi
arch="$(uname -m)"
case "$arch" in
    x86_64) default_min=14.0 ;;
    arm64) default_min=13.0 ;;
    *) echo "Nicht unterstützte Architektur: $arch" >&2; exit 1 ;;
esac
# Use the binary's embedded deployment target, including developer overrides.
min_version="$(xcrun vtool -show-build ./pimapper-modular 2>/dev/null | awk '/^[[:space:]]*minos / && !found { print $2; found=1 }' || true)"
if [[ ! "${min_version:-}" =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?$ ]]; then
    min_version="$default_min"
fi
version="$(cat VERSION)"
if [[ ! "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo 'Ungültige Versionsnummer in VERSION.' >&2
    exit 1
fi
lipo ./pimapper-modular -verify_arch "$arch"
app="$PWD/MOPPER.app"
if [[ -e "$app" || -L "$app" ]]; then
  echo 'MOPPER.app existiert bereits. Bitte die vorhandene App verschieben und den Aufbau wiederholen.' >&2
  exit 1
fi
stage="$(mktemp -d "$PWD/.mac-app.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
bundle="$stage/MOPPER.app"
mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources"
cp pimapper-modular ./*.py VERSION mapper-icon.png trusted_pubkey.pem "$bundle/Contents/Resources/"
cp -R fonts remote "$bundle/Contents/Resources/"
mkdir -p "$bundle/Contents/Resources/modules"
cp -R modules/MapperDemo "$bundle/Contents/Resources/modules/"
if [[ "$arch" == x86_64 && "${MOPPER_MAC_DEPS_PREFIX:-/opt/local}" == /opt/local ]]; then
  mkdir -p "$bundle/Contents/Resources/bin"
  cat > "$bundle/Contents/Resources/bin/python3" <<'PYTHON'
#!/bin/bash
exec /opt/local/bin/python3.12 "$@"
PYTHON
  chmod +x "$bundle/Contents/Resources/bin/python3"
fi
cat > "$bundle/Contents/MacOS/MOPPER" <<'LAUNCHER'
#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../Resources"
if [[ "$(uname -m)" == x86_64 ]]; then
    export PATH="$PWD/bin:/usr/local/bin:/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
else
    export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
fi
if [[ -d "$PWD/runtime" ]]; then
    export GST_PLUGIN_SYSTEM_PATH_1_0="$PWD/runtime/gstreamer-1.0"
    export GST_PLUGIN_PATH_1_0=""
    export GST_PLUGIN_SCANNER="$PWD/runtime/bin/gst-plugin-scanner"
    export GST_REGISTRY="$HOME/Library/Caches/eu.ellerich.mopper/gstreamer-bundled-registry.bin"
    mkdir -p "$(dirname "$GST_REGISTRY")"
fi
exec ./pimapper-modular "$@"
LAUNCHER
chmod +x "$bundle/Contents/MacOS/MOPPER"
sips -s format icns mapper-icon.png --out "$bundle/Contents/Resources/MOPPER.icns" >/dev/null 2>&1 || true
cat > "$bundle/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>MOPPER</string>
<key>CFBundleIdentifier</key><string>eu.ellerich.mopper</string>
<key>CFBundleName</key><string>MOPPER</string>
<key>CFBundleIconFile</key><string>MOPPER.icns</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>$min_version</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSCameraUsageDescription</key><string>MOPPER verwendet die Kamera als Live-Quelle für Projektionen.</string>
<key>NSMicrophoneUsageDescription</key><string>MOPPER verwendet das Mikrofon für Audio-Trigger und Effekte.</string>
<key>NSAppleEventsUsageDescription</key><string>MOPPER kann den Mac über den konfigurierten Abschalt-Timer herunterfahren.</string>
<key>NSLocalNetworkUsageDescription</key><string>MOPPER verwendet das lokale Netzwerk für IP-Kameras und die Fernsteuerung.</string>
</dict></plist>
PLIST

if [[ "${MOPPER_BUNDLE_MEDIA:-0}" == 1 ]]; then
    python3 scripts/bundle-macos-media.py "$bundle" "${MOPPER_MAC_DEPS_PREFIX:?Homebrew prefix required}"
fi
plutil -lint "$bundle/Contents/Info.plist"
codesign --force --sign - "$bundle/Contents/Resources/pimapper-modular"
codesign --force --sign - "$bundle"
codesign --verify --deep --strict "$bundle"
# Bound the smoke test: a graphical executable must never hang the CI job.
echo 'Running bounded app smoke test'
python3 - "$bundle/Contents/MacOS/MOPPER" <<'SMOKE'
import subprocess, sys
try:
    result = subprocess.run([sys.argv[1], '--help'], timeout=30)
except subprocess.TimeoutExpired:
    raise SystemExit('MOPPER --help did not terminate within 30 seconds')
raise SystemExit(result.returncode)
SMOKE
mv "$bundle" "$app"
printf 'MOPPER.app wurde erstellt. Öffne sie im Finder.\n'

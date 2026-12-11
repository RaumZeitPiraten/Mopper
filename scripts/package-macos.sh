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
cp pimapper-modular ./*.py update-ui.sh VERSION mapper-icon.png trusted_pubkey.pem "$bundle/Contents/Resources/"
cp -R fonts remote "$bundle/Contents/Resources/"
mkdir -p "$bundle/Contents/Resources/modules"
cp -R modules/MapperDemo "$bundle/Contents/Resources/modules/"
if [[ "$arch" == x86_64 && "${MOPPER_MAC_DEPS_PREFIX:-/opt/local}" == /opt/local ]]; then
  mkdir -p "$bundle/Contents/Resources/bin"
  cat > "$bundle/Contents/Resources/bin/python3" <<'PYTHON'
#!/bin/bash
if [[ -x /opt/local/bin/python3.12 ]]; then
    exec /opt/local/bin/python3.12 "$@"
fi
exec /usr/bin/python3 "$@"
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
    export GST_REGISTRY="${GST_REGISTRY:-$HOME/Library/Caches/eu.ellerich.mopper/gstreamer-bundled-registry.bin}"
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
# Run the media checks before launching MOPPER so failures can be isolated.
if [[ "${MOPPER_BUNDLE_MEDIA:-0}" == 1 ]]; then
    R="$bundle/Contents/Resources/runtime"
    export GST_PLUGIN_SYSTEM_PATH_1_0="$R/gstreamer-1.0"
    export GST_PLUGIN_PATH_1_0=""
    export GST_PLUGIN_SCANNER="$R/bin/gst-plugin-scanner"
    export GST_REGISTRY="$stage/gstreamer-test-registry.bin"
    for element in appsrc appsink avfvideosrc intervideosrc intervideosink; do
        echo "Checking bundled GStreamer element: $element"
        python3 -c 'import subprocess,sys; subprocess.run(sys.argv[1:], check=True, timeout=60)' "$R/bin/gst-inspect-1.0" "$element" >/dev/null
    done
fi
echo 'Running bounded app smoke test'
python3 - "$bundle/Contents/MacOS/MOPPER" <<'SMOKE'
import os, subprocess, sys, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    log = Path(d)/'dyld.log'
    sample = Path(d)/'sample.txt'
    env = dict(os.environ, DYLD_PRINT_LIBRARIES='1')
    with log.open('w') as f:
        p = subprocess.Popen([sys.argv[1], '--help'], env=env, stdout=f, stderr=f)
        try:
            rc = p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            print('MOPPER --help timed out; collecting process sample', flush=True)
            try:
                subprocess.run(['/usr/bin/sample', str(p.pid), '3', '1', '-file', str(sample)], timeout=15, check=False)
            except (OSError, subprocess.TimeoutExpired) as exc:
                print(exc)
            finally:
                p.kill()
                p.wait()
            if sample.exists():
                print(sample.read_text(errors='replace')[:24000], flush=True)
            rc = 124
    print(log.read_text(errors='replace')[-24000:], flush=True)
    raise SystemExit(rc)
SMOKE
mv "$bundle" "$app"
printf 'MOPPER.app wurde erstellt. Öffne sie im Finder.\n'

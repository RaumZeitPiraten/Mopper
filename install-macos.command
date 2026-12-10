#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ "$(uname -s)" != Darwin ]]; then
    echo 'Auf Linux bitte ./install.sh verwenden.' >&2
    exit 1
fi
arch="$(uname -m)"
if [[ "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == 1 ]]; then
    echo 'Bitte aus einem nativen Apple-Silicon-Terminal starten.' >&2
    exit 1
fi
if [[ -e MOPPER.app || -L MOPPER.app ]]; then
    echo 'MOPPER.app existiert bereits. Bitte die App zuerst verschieben.' >&2
    exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
    echo 'Bitte zuerst die Xcode Command Line Tools installieren: xcode-select --install' >&2
    exit 1
fi

case "$arch" in
    x86_64)
        export PATH="/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        export MACOSX_DEPLOYMENT_TARGET=14.0
        if [[ ! -x /opt/local/bin/port ]]; then
            echo 'MacPorts fehlt: https://www.macports.org/install.php' >&2
            exit 1
        fi
        sudo /opt/local/bin/port install gstreamer1-gst-plugins-base +quartz -x11
        sudo /opt/local/bin/port install gstreamer1-gst-plugins-bad +quartz -x11
        sudo /opt/local/bin/port install gstreamer1-gst-plugins-good -x11 -gtk3
        sudo /opt/local/bin/port install pkgconfig libsdl2 libsdl2_image glib2 python312 ffmpeg zenity gstreamer1-gst-libav
        ;;
    arm64)
        export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        export MACOSX_DEPLOYMENT_TARGET=13.0
        if [[ ! -x /opt/homebrew/bin/brew ]]; then
            echo 'Natives Homebrew fehlt: https://brew.sh' >&2
            exit 1
        fi
        /opt/homebrew/bin/brew install pkgconf sdl2 sdl2_image gstreamer glib zenity ffmpeg python
        ;;
    *) echo "Nicht unterstützte macOS-Architektur: $arch" >&2; exit 1 ;;
esac
for element in avfvideosrc intervideosrc intervideosink appsrc appsink; do
    if ! gst-inspect-1.0 "$element" >/dev/null; then
        echo "Das benötigte GStreamer-Element fehlt: $element" >&2
        exit 1
    fi
done
bash build.sh --universal
bash scripts/package-macos.sh

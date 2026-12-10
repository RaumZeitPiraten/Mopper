#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
mode="${1:---auto}"
case "$mode" in
  --auto) mode=--universal ;;
  --universal|--lite|--full) mode=--universal ;;
  *) echo 'Benutzung: bash build.sh [--universal|--auto]' >&2; exit 2;;
esac
if ! command -v pkg-config >/dev/null || ! pkg-config --exists sdl2 gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0 gl SDL2_image gio-2.0 gio-unix-2.0; then
  echo 'Fehlende Entwicklungsbibliotheken. Ubuntu: sudo apt install build-essential pkg-config libsdl2-dev libsdl2-image-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libglib2.0-dev libgl-dev' >&2
  exit 1
fi
# On a 1-GB Raspberry Pi (e.g. Pi 3), GCC -O2 can exhaust RAM.
# -O1 keeps runtime performance usable while reducing compiler peak memory.
OPT_LEVEL='-O2'
if [[ -r /proc/meminfo ]]; then
  mem_kib="$(awk '/^MemTotal:/ {print $2; exit}' /proc/meminfo)"
  if [[ "${mem_kib:-0}" =~ ^[0-9]+$ ]] && ((mem_kib > 0 && mem_kib < 1500000)); then
    OPT_LEVEL='-O1'
    echo '[Build] Wenig RAM erkannt: ressourcenschonende Kompilierung mit -O1.'
  fi
fi

# PUBLIC RELEASE: only MapperDemo. No proprietary Physarum sources, binaries or shader configurations.
g++ -std=c++17 "$OPT_LEVEL" -g0 -pthread pimapper-modular.cpp -o pimapper-modular \
  $(pkg-config --cflags --libs sdl2 SDL2_image gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0 gl gio-2.0 gio-unix-2.0) -ldl
printf 'MOPPER %s (%s): Hauptprogramm erfolgreich gebaut.\n' "$(cat VERSION 2>/dev/null || echo '?')" "$mode"

# Blobtracker is a separately installed FX plugin since 1.3.74.
# MOPPER itself no longer builds or ships an outdated fallback .so.
# Install locally from a versioned Blobtracker ZIP under SYSTEM > PLUGINS.

#!/usr/bin/env bash
set -euo pipefail
if [[ "$(uname -s)" == Darwin ]]; then
  cd "$(dirname "${BASH_SOURCE[0]}")"
else
  cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
fi
mode="${1:---auto}"
case "$mode" in
  --auto) mode=--universal ;;
  --universal|--lite|--full) mode=--universal ;;
  *) echo 'Benutzung: bash build.sh [--universal|--auto]' >&2; exit 2;;
esac
if [[ "$(uname -s)" == Darwin ]]; then
  default_min=13.0
  if [[ "$(uname -m)" == x86_64 ]]; then
    default_min=14.0
  fi
  if [[ -n "${MOPPER_MAC_DEPS_PREFIX:-}" ]]; then
    export PATH="$MOPPER_MAC_DEPS_PREFIX/bin:$PATH"
    export PKG_CONFIG_LIBDIR="$MOPPER_MAC_DEPS_PREFIX/lib/pkgconfig:$MOPPER_MAC_DEPS_PREFIX/share/pkgconfig"
    export PKG_CONFIG_PATH="${PKG_CONFIG_PATH:-}"
  elif [[ "$(uname -m)" == x86_64 ]]; then
    export PATH="/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    export PKG_CONFIG_LIBDIR="/opt/local/lib/pkgconfig:/opt/local/share/pkgconfig"
    unset PKG_CONFIG_PATH
  else
    export PATH="/opt/homebrew/bin:$PATH"
    export PKG_CONFIG_LIBDIR="/opt/homebrew/lib/pkgconfig:/opt/homebrew/share/pkgconfig"
    unset PKG_CONFIG_PATH
  fi
  packages=(sdl2 SDL2_image gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0 gio-2.0)
  if ! command -v pkg-config >/dev/null || ! pkg-config --exists "${packages[@]}"; then
    pkg-config --print-errors --exists "${packages[@]}" || true
    echo "Fehlende macOS-Entwicklungsbibliotheken. Bitte install-macos.command oder README-macOS.md verwenden." >&2
    exit 1
  fi
  read -r -a flags <<< "$(pkg-config --cflags "${packages[@]}")"
  read -r -a libs <<< "$(pkg-config --libs "${packages[@]}")"
  # SDL is included as <SDL2/SDL.h> in the shared source.
  sdl_include="$(pkg-config --variable=includedir sdl2)"
  out="$(mktemp -d "$PWD/.mac-build.XXXXXX")"
  trap 'rm -rf "$out"' EXIT
  compiler="${CXX:-clang++}"
  common=(-arch "$(uname -m)" -std=c++17 -O2 -mmacosx-version-min="${MACOSX_DEPLOYMENT_TARGET:-$default_min}" -DGL_SILENCE_DEPRECATION -I"$sdl_include")
  "$compiler" "${common[@]}" "${flags[@]}" -c pimapper-modular.cpp -o "$out/main.o"
  "$compiler" "${common[@]}" "${flags[@]}" -fobjc-arc -c pm_macos_capture.mm -o "$out/capture.o"
  "$compiler" "${common[@]}" "$out/main.o" "$out/capture.o" "${libs[@]}" \
    -framework OpenGL -framework Foundation -framework AppKit -framework UniformTypeIdentifiers -framework AVFoundation \
    -framework ScreenCaptureKit -framework CoreMedia -framework CoreVideo -o "$out/pimapper-modular"
  mv -f "$out/pimapper-modular" ./pimapper-modular
  printf 'MOPPER %s macOS (%s): Hauptprogramm erfolgreich gebaut.\n' "$(cat VERSION)" "$(uname -m)"
  exit 0
fi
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

#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
TARGET="$(readlink -f "$ROOT/current")"
[[ -x "$TARGET/pimapper-modular" ]] || { echo 'MOPPER nicht installiert.' >&2; exit 1; }
# Signed update metadata check is asynchronous, never blocks the projection.
(bash "$TARGET/update-ui.sh" --check >/dev/null 2>&1 &)
cd "$TARGET"
export SDL_VIDEO_X11_WMCLASS=mapper
export SDL_VIDEO_WAYLAND_WMCLASS=mapper
exec ./pimapper-modular "$@"

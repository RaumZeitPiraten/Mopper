#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [[ ! -x ./pimapper-modular ]]; then
  msg='MOPPER ist hier noch nicht kompiliert. Bitte einmal install.sh starten.'
  if command -v zenity >/dev/null; then zenity --error --title=MOPPER --text="$msg"; fi
  echo "$msg" >&2; exit 1
fi
# Starts in real SDL fullscreen by default. Use --windowed only when explicitly requested.
exec ./pimapper-modular "$@"

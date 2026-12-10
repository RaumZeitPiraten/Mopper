#!/usr/bin/env bash
set -euo pipefail
if [[ "$(uname -s)" == Darwin ]]; then
  if [[ "$(uname -m)" == x86_64 ]]; then
    export PATH="/opt/local/bin:$PATH"
  else
    export PATH="/opt/homebrew/bin:$PATH"
  fi
  cd "$(dirname "$0")"
else
  cd "$(dirname "$(readlink -f "$0")")"
fi
if [[ ! -x ./pimapper-modular ]]; then
  msg='MOPPER ist hier noch nicht kompiliert. Bitte einmal install.sh starten.'
  if command -v zenity >/dev/null; then zenity --error --title=MOPPER --text="$msg"; fi
  echo "$msg" >&2; exit 1
fi
# Starts in real SDL fullscreen by default. Use --windowed only when explicitly requested.
exec ./pimapper-modular "$@"

#!/usr/bin/env bash
# PiMapper on exhibition Pi after graphical login; fullscreen by default.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
sleep "${PIMAPPER_AUTOSTART_DELAY:-5}"
if [[ ! -x ./pimapper-modular ]]; then exit 1; fi
exec ./pimapper-modular

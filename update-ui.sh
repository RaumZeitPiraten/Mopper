#!/usr/bin/env bash
set -Eeuo pipefail
HERE="$(dirname "$(readlink -f "$0")")"
# In later versions the updater is intentionally run from the current release.
case "${1:-}" in
 --check) exec python3 "$HERE/updater.py" check --channel beta;;
 --rollback) exec python3 "$HERE/updater.py" rollback;;
 *) exec python3 "$HERE/updater.py" gui --channel beta;;
esac

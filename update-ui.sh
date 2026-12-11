#!/usr/bin/env bash
set -Eeuo pipefail
HERE="$(cd "$(dirname "$0")" && pwd -P)"
if [[ "$(uname -s)" == Darwin ]]; then
    exec python3 "$HERE/mac_update.py" "$@"
fi
# In later versions the updater is intentionally run from the current release.
case "${1:-}" in
 --check) exec python3 "$HERE/updater.py" check --channel beta;;
 --rollback) exec python3 "$HERE/updater.py" rollback;;
 *) exec python3 "$HERE/updater.py" gui --channel beta;;
esac

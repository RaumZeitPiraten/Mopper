#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != x86_64 ||
      "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == 1 ]]; then
    echo 'Dieses Installationsskript benötigt einen Intel-Mac.' >&2
    exit 1
fi
exec /bin/bash ./install-macos.command

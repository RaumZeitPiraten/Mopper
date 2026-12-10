#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
sleep "${MAPPER_AUTOSTART_DELAY:-5}"
exec "$ROOT/run.sh"

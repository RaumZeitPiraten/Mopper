#!/usr/bin/env bash
# Usage: bash tools/sign_beta.sh /absolute/private-key.pem /absolute/server-output
set -euo pipefail
cd "$(dirname "$0")/.."
key="$(realpath "$1")"; out="$(realpath -m "$2")"
case "$key" in "$(pwd)/"*) echo "Key must be outside sources";exit 1;;esac
version="$(cat VERSION)"; test "$(cat RELEASE_VARIANT)" = universal
mkdir -p "$out/updates/beta"
b="$out/updates/beta"
archive="mapper-${version}-universal-sources.tar.gz"
# Archive only public source tree; output outside tree required.
case "$out/" in "$(pwd)/"*) echo "Output must be outside sources";exit 1;;esac
# trusted_pubkey.pem is required for update verification; include only the pinned public key.
# Package the committed tree only; never include ignored or untracked local files.
# Require a clean tracked working tree so manifests describe exactly the archived revision.
git diff --quiet HEAD -- || { echo 'Commit tracked changes before signing' >&2; exit 1; }
git archive --format=tar.gz --output="$b/$archive" HEAD
python3 - "$version" "$b" "$archive" <<'PY'
import json,hashlib,sys
from pathlib import Path
v,b,a=sys.argv[1:];b=Path(b);p=b/a
for platform in ('linux-x86_64','linux-aarch64'):
    m={'version':v,'channel':'beta','platform':platform,'variant':'universal','archive':a,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'notes':Path('RELEASE_NOTES.txt').read_text().strip()}
    (b/f'{platform}-universal.json').write_text(json.dumps(m,indent=2)+'\n')
PY
for manifest in "$b"/linux-*-universal.json; do
 openssl pkeyutl -sign -rawin -inkey "$key" -in "$manifest" -out "$manifest.sig"
 openssl pkeyutl -verify -rawin -pubin -inkey trusted_pubkey.pem -in "$manifest" -sigfile "$manifest.sig"
done
printf 'MOPPER %s UNIVERSAL BETA\nDen Ordner updates/ in das bestehende Webserver-Verzeichnis hochladen. Stable bleibt unveraendert.\n' "$version" > "$out/UPLOAD.txt"

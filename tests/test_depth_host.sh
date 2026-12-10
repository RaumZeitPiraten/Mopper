#!/usr/bin/env bash
set -euo pipefail
# Usage: bash tests/test_depth_host.sh /path/to/unpacked-MOPPER_Depth_FX
root="$(cd "$(dirname "$0")/.." && pwd)"
plug="$(realpath "$1")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
dir="$tmp/mapper/plugins/depth"
mkdir -p "$dir" "$tmp/mapper/depth-ai/venv/bin"
g++ -std=c++17 -O2 -fPIC -shared -pthread "$plug/depth.cpp" -o "$dir/libpmdepth.so"
cp "$plug/manifest.json" "$dir/"
touch "$tmp/mapper/depth-ai/model-small.onnx"
ln -s "$(command -v python3)" "$tmp/mapper/depth-ai/venv/bin/python"
# Synthetic prediction fixture: tests IPC only, NOT the actual MiDaS model.
cat > "$dir/depth_ai.py" <<'PY'
import sys, struct
sys.stdout.buffer.write(b"READY");sys.stdout.buffer.flush()
while len(sys.stdin.buffer.read(256*256*3))==256*256*3:
    p=[(x+.5)/256 for y in range(256) for x in range(256)]
    p=[0.0 if v<.25 else 1.0 if v>.75 else v for v in p]
    sys.stdout.buffer.write(struct.pack('<65536f',*p));sys.stdout.buffer.flush()
PY
g++ -std=c++17 -O2 -I "$root" "$root/tests/test_depth_host.cpp" -o "$tmp/test" -ldl -pthread
XDG_DATA_HOME="$tmp" "$tmp/test"
g++ -std=c++17 -O2 -I "$plug" "$root/tests/test_depth_render.cpp" -o "$tmp/render"
"$tmp/render"
g++ -std=c++17 -O2 -I "$plug" "$root/tests/test_depth_quality.cpp" -o "$tmp/quality"
"$tmp/quality"
# Test subprocess dispatch and log capture without downloading any model.
cat > "$dir/KI_Aktivieren.sh" <<'SH'
#!/bin/bash
set -e
sleep .1
mkdir -p "$XDG_DATA_HOME/mapper/depth-ai/venv/bin"
printf 'fixture' > "$XDG_DATA_HOME/mapper/depth-ai/model-small.onnx"
echo "mock successful setup"
SH
g++ -std=c++17 -O2 -I "$root" "$root/tests/test_depth_setup.cpp" -o "$tmp/setup" -ldl -pthread
XDG_DATA_HOME="$tmp" "$tmp/setup"

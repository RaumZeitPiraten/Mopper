#!/usr/bin/env python3
"""Build a DEB that seeds the existing per-user, update-capable runtime."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

def main():
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    version = Path("VERSION").read_text().strip()
    arch = {"x86_64": "amd64", "aarch64": "arm64"}[os.uname().machine]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        debian = root/"DEBIAN"
        debian.mkdir()
        (debian/"control").write_text(f"""Package: mopper
Version: {version}
Architecture: {arch}
Maintainer: RaumZeitPiraten
Section: video
Priority: optional
Depends: python3, openssl, ca-certificates, libsdl2-2.0-0, libsdl2-image-2.0-0, libgstreamer1.0-0, libgstreamer-plugins-base1.0-0, libglib2.0-0t64 | libglib2.0-0, libgl1, zenity, ffmpeg, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good, gstreamer1.0-plugins-bad, gstreamer1.0-libav
Recommends: gstreamer1.0-pipewire, build-essential, pkg-config, libsdl2-dev, libsdl2-image-dev, libgstreamer1.0-dev, libgstreamer-plugins-base1.0-dev, libglib2.0-dev, libgl-dev
Description: MOPPER interactive media mapping
 Seeds the per-user runtime on first launch, retaining in-app updates.
""")
        runtime = root/"usr/share/mopper"
        runtime.mkdir(parents=True)
        with tarfile.open(a.archive, "r:gz") as t:
            t.extractall(runtime, filter="data")
        exe = root/"usr/bin/mopper"
        exe.parent.mkdir(parents=True)
        exe.write_text("""#!/bin/bash
set -euo pipefail
ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/mapper"
SEED=/usr/share/mopper
mkdir -p "$ROOT/releases"
exec 9>"$ROOT/.bootstrap.lock"
flock 9
if [[ ! -e "$ROOT/current" && ! -L "$ROOT/current" ]]; then
    version="$(cat "$SEED/VERSION")"
    target="$ROOT/releases/$version-universal"
    if [[ -e "$target" ]]; then
        echo 'Existing release requires manual recovery' >&2
        exit 1
    fi
    stage="$(mktemp -d "$ROOT/releases/.seed.XXXXXX")"
    trap 'rm -rf "$stage"' EXIT
    cp -a "$SEED/." "$stage/"
    mv "$stage" "$target"
    trap - EXIT
    cp "$target/launcher.sh" "$ROOT/run.sh"
    cp "$target/autostart-launcher.sh" "$ROOT/run-autostart.sh"
    chmod +x "$ROOT/run.sh" "$ROOT/run-autostart.sh"
    ln -s "releases/$version-universal" "$ROOT/current"
fi
flock -u 9
exec 9>&-
exec "$ROOT/run.sh" "$@"
""")
        exe.chmod(0o755)
        desktop = root/"usr/share/applications/mopper.desktop"
        desktop.parent.mkdir(parents=True, exist_ok=True)
        desktop.write_text("[Desktop Entry]\nType=Application\nName=MOPPER\nExec=/usr/bin/mopper\nIcon=/usr/share/mopper/mapper-icon.svg\nTerminal=false\nCategories=AudioVideo;Video;Graphics;\nStartupWMClass=mapper\n")
        a.output.mkdir(parents=True, exist_ok=True)
        target = a.output/f"MOPPER-{version}-Linux-{arch}.deb"
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(root), str(target)], check=True)
        subprocess.run(["dpkg-deb", "--info", str(target)], check=True)

if __name__ == "__main__":
    main()

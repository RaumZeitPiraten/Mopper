#!/usr/bin/env python3
"""Signed macOS update download, with manual Finder installation for first preview."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import sys
import urllib.request
from urllib.parse import urlsplit

import updater

ROOT = Path(__file__).resolve().parent
LIMIT = 512 * 1024 * 1024

def dialog(message, question=False):
    script = ('on run argv\n'
              'display dialog (item 1 of argv) with title "MOPPER Update" ' +
              ('buttons {"Abbrechen", "Download"} default button "Download" cancel button "Abbrechen"' if question else 'buttons {"OK"} default button "OK"') +
              '\nend run')
    return subprocess.run(["/usr/bin/osascript", "-e", script, message], capture_output=True).returncode == 0

def check():
    arch = {"x86_64": "intel", "arm64": "arm64"}.get(platform.machine())
    if not arch:
        raise ValueError("Nicht unterstützte Architektur")
    base = updater.GITHUB_BASE + "beta/"
    name = "macos-" + arch
    raw = updater.trusted_download(base + name + ".json", updater.MAX_MANIFEST)
    sig = updater.trusted_download(base + name + ".json.sig", 4096)
    with tempfile.TemporaryDirectory() as tmp:
        m, s = Path(tmp)/"manifest", Path(tmp)/"signature"
        m.write_bytes(raw)
        s.write_bytes(sig)
        subprocess.run(["openssl", "pkeyutl", "-verify", "-rawin", "-pubin",
                        "-inkey", str(ROOT/"trusted_pubkey.pem"), "-in", str(m), "-sigfile", str(s)], check=True, capture_output=True)
    data = json.loads(raw)
    v = data["version"]
    updater.version_tuple(v)
    expected = f"MOPPER-{v}-macos-{arch}-media-experimental.zip"
    if data.get("platform") != name or data.get("channel") != "beta" or data.get("archive") != expected:
        raise ValueError("Update passt nicht zum Mac")
    if type(data.get("bytes")) is not int or not 0 < data["bytes"] <= LIMIT:
        raise ValueError("Ungültige Paketgröße")
    if not re.fullmatch(r"[0-9a-f]{64}", data.get("sha256", "")):
        raise ValueError("Ungültige Prüfsumme")
    return data, base

def main():
    if platform.system() != "Darwin":
        raise RuntimeError("Nur macOS")
    data, base = check()
    installed = (ROOT/"VERSION").read_text().strip()
    if updater.version_tuple(data["version"]) <= updater.version_tuple(installed):
        if "--check" not in sys.argv:
            dialog("MOPPER " + installed + " ist bereits aktuell.")
        return
    if "--check" in sys.argv:
        print("Verfügbar:", data["version"])
        return
    if not dialog("MOPPER " + data["version"] + " verfügbar. Signiertes App-Paket herunterladen? Die laufende App bleibt unverändert.", True):
        return
    payload = updater.trusted_download(base + data["archive"], data["bytes"])
    if len(payload) != data["bytes"] or hashlib.sha256(payload).hexdigest() != data["sha256"]:
        raise ValueError("Paketprüfung fehlgeschlagen")
    downloads = Path.home()/"Downloads"
    downloads.mkdir(exist_ok=True)
    target = downloads/data["archive"]
    with target.open("xb") as f:
        f.write(payload)
    subprocess.run(["/usr/bin/open", "-R", str(target)], check=True)
    dialog("Download geprüft. Bitte MOPPER beenden, ZIP entpacken und die bisherige App sichern, bevor du sie ersetzt.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        dialog("Update fehlgeschlagen: " + str(exc))
        sys.exit(1)

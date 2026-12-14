#!/usr/bin/env python3
"""Signed macOS app update with user-controlled shutdown and rollback."""
import signal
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
import plistlib
import shutil
import time
import zipfile
import fcntl

ROOT = Path(__file__).resolve().parent
LIMIT = 512 * 1024 * 1024

def dialog(message, question=False, label="Download"):
    script = ('on run argv\n'
              'display dialog (item 1 of argv) with title "MOPPER Update" ' +
              (('buttons {"Abbrechen", "' + label + '"} default button "' + label + '" cancel button "Abbrechen"') if question else 'buttons {"OK"} default button "OK"') +
              '\nend run')
    return subprocess.run(["/usr/bin/osascript", "-e", script, message], capture_output=True).returncode == 0

def openssl_path():
    for path in ("/opt/homebrew/opt/openssl@3/bin/openssl", "/opt/local/bin/openssl3", "/opt/local/bin/openssl", "/usr/local/opt/openssl@3/bin/openssl", "/usr/bin/openssl"):
        if Path(path).is_file():
            result = subprocess.run([path, "version"], capture_output=True, text=True)
            if result.stdout.startswith("OpenSSL 3."):
                return path
    raise RuntimeError("OpenSSL 3 fehlt. Bitte OpenSSL 3 installieren oder das DMG manuell verwenden.")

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
        subprocess.run([openssl_path(), "pkeyutl", "-verify", "-rawin", "-pubin",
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

def app_path():
    app = ROOT.parent.parent
    if app.name != "MOPPER.app" or ROOT.name != "Resources" or ROOT.parent.name != "Contents":
        raise RuntimeError("Bitte MOPPER als MOPPER.app starten")
    if not os.access(app.parent, os.W_OK):
        raise RuntimeError("App-Ordner nicht beschreibbar. Bitte manuell installieren.")
    return app

def validate_app(app, version=None):
    contents = app/"Contents"
    resources = contents/"Resources"
    meta = plistlib.loads((contents/"Info.plist").read_bytes())
    if meta.get("CFBundleIdentifier") != "eu.ellerich.mopper":
        raise ValueError("Falsche App")
    if version is not None and (meta.get("CFBundleShortVersionString") != version or (resources/"VERSION").read_text().strip() != version):
        raise ValueError("Falsche Version")
    if (resources/"trusted_pubkey.pem").read_bytes() != (ROOT/"trusted_pubkey.pem").read_bytes():
        raise ValueError("Schluesselwechsel nicht erlaubt")
    minimum = meta.get("LSMinimumSystemVersion", "0")
    def os_version(v):
        return tuple(int(x) for x in v.split(".")) + (0,)*(3-len(v.split(".")))
    if os_version(platform.mac_ver()[0]) < os_version(minimum):
        raise RuntimeError("Diese App benoetigt macOS " + minimum)
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)], check=True, capture_output=True)
    subprocess.run(["/usr/bin/lipo", "-verify_arch", platform.machine(), str(resources/"pimapper-modular")], check=True, capture_output=True)

def wait_for_exit(remote=False):
    pid = int(os.environ.get("MAPPER_UPDATE_PARENT_PID", "0"))
    if pid < 2:
        raise RuntimeError("MOPPER Prozess nicht gefunden. Bitte manuell installieren.")
    if remote:
        print("READY", flush=True)
        if sys.stdin.readline().strip() != "INSTALL":
            return False
        os.kill(pid, signal.SIGTERM)
    elif not dialog("Bitte laufende Projekte speichern. Nach OK MOPPER normal beenden. Das Update wartet bis zu zwei Minuten und beendet MOPPER nicht zwangsweise.", True, "OK"):
        return False
    for _ in range(120):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(1)
    raise RuntimeError("MOPPER wurde nicht beendet. Keine Aenderung vorgenommen.")

def replace_app(app, candidate, backup):
    # Both renames are on the same filesystem. Restore the original on failure.
    if backup.exists() or backup.is_symlink():
        raise RuntimeError("Sicherungsziel existiert bereits: " + str(backup))
    app.rename(backup)
    try:
        candidate.rename(app)
    except BaseException:
        backup.rename(app)
        raise
    try:
        subprocess.run(["/usr/bin/open", str(app)], check=True)
    except Exception:
        app.rename(candidate)
        backup.rename(app)
        raise

def install_app(payload, data, remote=False):
    app = app_path()
    with tempfile.TemporaryDirectory(prefix=".mopper-update-", dir=app.parent) as tmp:
        stage = Path(tmp)
        archive = stage/"update.zip"
        archive.write_bytes(payload)
        # Reject absolute and traversing ZIP paths before using native ditto.
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                p = Path(item.filename)
                if p.is_absolute() or ".." in p.parts:
                    raise ValueError("Unsicherer Archivpfad")
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(stage)], check=True)
        candidate = stage/"MOPPER.app"
        validate_app(candidate, data["version"])
        old = (ROOT/"VERSION").read_text().strip()
        backup = app.parent/("MOPPER-backup-" + old + ".app")
        if backup.exists():
            raise RuntimeError("Bitte vorhandene Sicherung zuerst verschieben: " + str(backup))
        if wait_for_exit(remote):
            replace_app(app, candidate, backup)

def main():
    if platform.system() != "Darwin":
        raise RuntimeError("Nur macOS")
    if "--rollback" in sys.argv:
        app = app_path()
        backups = sorted(app.parent.glob("MOPPER-backup-*.app"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not backups:
            raise RuntimeError("Keine vorherige App vorhanden")
        previous = backups[0]
        validate_app(previous)
        if not dialog("Vorherige MOPPER-App wiederherstellen?", True, "Wiederherstellen"):
            return
        version = (ROOT/"VERSION").read_text().strip()
        backup = app.parent/("MOPPER-backup-" + version + ".app")
        if wait_for_exit():
            replace_app(app, previous, backup)
        return
    data, base = check()
    installed = (ROOT/"VERSION").read_text().strip()
    remote = "--remote-install" in sys.argv
    if remote and (sys.argv[1:] != ["--remote-install", data["version"], data["sha256"]]
                   or updater.version_tuple(data["version"]) <= updater.version_tuple(installed)):
        raise ValueError("Mac-Version hat sich geändert. Bitte erneut prüfen.")
    if updater.version_tuple(data["version"]) <= updater.version_tuple(installed):
        if "--check" not in sys.argv:
            dialog("MOPPER " + installed + " ist bereits aktuell.")
        return
    if "--check" in sys.argv:
        print("Verfügbar:", data["version"])
        return
    if not remote and not dialog("MOPPER " + data["version"] + " verfügbar. Signiertes App-Paket herunterladen? Die laufende App bleibt unverändert.", True):
        return
    payload = updater.trusted_download(base + data["archive"], data["bytes"])
    if len(payload) != data["bytes"] or hashlib.sha256(payload).hexdigest() != data["sha256"]:
        raise ValueError("Paketprüfung fehlgeschlagen")
    if remote or dialog("Paket erfolgreich geprueft. Jetzt installieren? Die bisherige App bleibt als Sicherung erhalten.", True, "Installieren"):
        install_app(payload, data, remote=remote)
        return
    downloads = Path.home()/"Downloads"
    downloads.mkdir(exist_ok=True)
    target = downloads/data["archive"]
    with target.open("xb") as f:
        f.write(payload)
    subprocess.run(["/usr/bin/open", "-R", str(target)], check=True)
    dialog("Download geprüft. Bitte MOPPER beenden, ZIP entpacken und die bisherige App sichern, bevor du sie ersetzt.")

if __name__ == "__main__":
    try:
        lockdir = Path.home()/"Library/Caches/eu.ellerich.mopper"
        lockdir.mkdir(parents=True, exist_ok=True)
        with (lockdir/"update.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            main()
    except Exception as exc:
        if "--remote-install" in sys.argv:
            print("Update fehlgeschlagen: " + str(exc), file=sys.stderr, flush=True)
            if not sys.stdout.closed:
                try:
                    print(str(exc), flush=True)
                except BrokenPipeError:
                    pass
        else:
            dialog("Update fehlgeschlagen: " + str(exc))
        sys.exit(1)

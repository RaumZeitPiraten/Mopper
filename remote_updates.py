"""Non-blocking signed updates for the paired MOPPER remote."""
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import threading
import time

import updater


class RemoteUpdates:
    def __init__(self, parent, status_path, request_save):
        self.request_save = request_save
        self.parent = parent
        self.status_path = status_path
        self.lock = threading.Lock()
        self.status = {"phase": "idle"}
        self.offer = None

    def snapshot(self):
        with self.lock:
            return self.status.copy()

    def ready(self):
        if self.parent < 2 or os.getppid() != self.parent:
            raise RuntimeError("Verbindung zu MOPPER verloren")
        state = json.loads(self.status_path.read_bytes())
        if time.time() - self.status_path.stat().st_mtime > 10:
            raise RuntimeError("MOPPER antwortet gerade nicht")
        if state.get("conversion", {}).get("busy"):
            raise RuntimeError("Konvertierung läuft")

    def save_session(self):
        self.ready()
        request = secrets.randbelow(2**31 - 1) + 1
        self.request_save(request)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            state = json.loads(self.status_path.read_bytes())
            if state.get("saveRequest") == request:
                if not state.get("saveOk"):
                    raise RuntimeError("Speichern fehlgeschlagen. Neustart abgebrochen.")
                self.ready()
                return
            time.sleep(0.1)
        raise RuntimeError("MOPPER hat das Speichern nicht bestätigt. Neustart abgebrochen.")

    def request(self, data):
        action = data.get("action")
        if action not in ("check", "install", "restart"):
            raise ValueError("update action")
        with self.lock:
            phase = self.status["phase"]
            if phase in ("checking", "installing", "restarting"):
                return 409, {"error": "Update läuft bereits"}
            if action == "check":
                self.offer = None
                self.status = {"phase": "checking"}
                work = self.check
            else:
                required = "available" if action == "install" else "installed"
                if (phase != required or data.get("confirmed") is not True
                        or data.get("version") != self.status["version"]):
                    return 409, {"error": "Version erneut prüfen und bestätigen"}
                self.status = dict(phase="installing" if action == "install" else "restarting",
                                   version=data["version"])
                work = self.install if action == "install" else self.restart
            threading.Thread(target=self.run, args=(work,), daemon=True).start()
            return 200, {"ok": True}

    def run(self, work):
        try:
            status = work()
        except Exception as exc:
            status = {"phase": "error", "message": str(exc)[:300]}
        with self.lock:
            self.status = status

    def check(self):
        if sys.platform == "darwin":
            import mac_update
            manifest, url = mac_update.check()
            current = (mac_update.ROOT / "VERSION").read_text().strip()
            if updater.version_tuple(manifest["version"]) <= updater.version_tuple(current):
                manifest = None
        else:
            active, version, _ = updater.current()
            if active != Path(__file__).resolve().parent:
                return {"phase": "installed", "version": version}
            manifest, current, url = updater.check("beta")
        if not manifest:
            return {"phase": "current", "version": current}
        self.offer = manifest, url
        return {"phase": "available", "version": manifest["version"],
                "notes": str(manifest.get("notes", ""))[:2000],
                "mac": sys.platform == "darwin"}

    def install(self):
        self.ready()
        manifest, url = self.offer
        version = manifest["version"]
        if sys.platform == "darwin":
            # The helper outlives this server while the app bundle is exchanged.
            process = subprocess.Popen(
                [sys.executable, str(Path(__file__).with_name("mac_update.py")),
                 "--remote-install", version, manifest["sha256"]],
                start_new_session=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                text=True, env=dict(os.environ, MAPPER_UPDATE_PARENT_PID=str(self.parent)))
            with process.stdout, process.stdin:
                result = process.stdout.readline().strip()
                if result != "READY":
                    process.wait(timeout=10)
                    raise RuntimeError(result or "Mac-Update konnte nicht vorbereitet werden")
                self.save_session()
                process.stdin.write("INSTALL\n")
                process.stdin.flush()
            return {"phase": "restarting", "version": version}
        if updater.current()[0] != Path(__file__).resolve().parent:
            raise RuntimeError("Installation hat sich geändert. Bitte erneut prüfen.")
        updater.install(manifest, url)
        return {"phase": "installed", "version": version}

    def restart(self):
        self.ready()
        if sys.platform == "darwin":
            raise RuntimeError("Mac-Update erneut prüfen")
        executable = Path("/proc", str(self.parent), "exe").resolve(strict=True)
        if (executable != Path(__file__).resolve().with_name("pimapper-modular")
                or executable.parent.parent != (updater.ROOT / "releases").resolve()
                or not (updater.ROOT / "run.sh").is_file()):
            raise RuntimeError("MOPPER-Installation prüfen")
        version = updater.current()[1]
        if version != self.status["version"]:
            raise RuntimeError("Version erneut prüfen")
        self.save_session()
        os.kill(self.parent, signal.SIGUSR2)
        return {"phase": "restarting", "version": version}

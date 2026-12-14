"""Remote confirmation, session guard and signed installer hand-off."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from remote_updates import RemoteUpdates
import updater
import mac_update


class RemoteUpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.status = Path(tmp.name) / "status"
        self.status.write_text("{}")
        self.save_ok = True
        self.remote = RemoteUpdates(os.getppid(), self.status, self.save)

    def save(self, request):
        self.status.write_text(json.dumps({"saveRequest": request, "saveOk": self.save_ok}))

    def submit(self, action, expected, **kwargs):
        self.assertEqual(self.remote.request(dict(action=action, **kwargs))[0], 200)
        for _ in range(100):
            current = self.remote.snapshot()
            if current["phase"] == expected:
                return
            time.sleep(.01)
        self.fail(str(current))

    @patch("sys.platform", "linux")
    def test_confirm_version(self):
        manifest = {"version": "1.5.0", "notes": "Test"}
        with patch.object(updater, "current", return_value=(ROOT, "1.4.83", "universal")), \
             patch.object(updater, "check", return_value=(manifest,"1.4.83","test")), \
             patch.object(updater, "install") as install:
            self.submit("check", "available")
            for version, confirmed in (("1.5.0",False), ("1.4.99",True)):
                self.assertEqual(self.remote.request(dict(action="install",version=version,confirmed=confirmed))[0],409)
            install.assert_not_called()
            self.submit("install","installed",version="1.5.0",confirmed=True)
            install.assert_called_once_with(manifest,"test")
            self.assertEqual(self.remote.request(dict(action="restart",version="1.5.0"))[0],409)

    def test_save(self):
        self.remote.save_session()
        self.save_ok = False
        with self.assertRaises(RuntimeError):
            self.remote.save_session()
        self.status.write_text('{"conversion":{"busy":true}}')
        with self.assertRaises(RuntimeError):
            self.remote.save_session()

    def test_mac_confirmation(self):
        with patch.dict(os.environ, MAPPER_UPDATE_PARENT_PID="456"), \
             patch("sys.stdin.readline", return_value=""), patch("os.kill") as kill, \
             patch.object(mac_update, "dialog") as dialog:
            self.assertFalse(mac_update.wait_for_exit(remote=True))
            dialog.assert_not_called()
            kill.assert_not_called()


if __name__ == "__main__":
    unittest.main()

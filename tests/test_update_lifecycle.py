#!/usr/bin/env python3
"""Exercise signed-package activation and rollback without touching user data."""
import hashlib
import io
import sys
import tarfile
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import updater

class Lifecycle(unittest.TestCase):
    def test_binary_install_rollback_reinstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"mapper"
            cache=Path(tmp)/"cache"
            old=root/"releases/1.4.80-universal"
            old.mkdir(parents=True)
            (old/"VERSION").write_text("1.4.80")
            (old/"RELEASE_VARIANT").write_text("universal")
            (old/"trusted_pubkey.pem").write_bytes(b"test key")
            (root/"current").symlink_to("releases/1.4.80-universal")
            (root/"session-test").write_text("preserve")
            buf=io.BytesIO()
            with tarfile.open(fileobj=buf,mode="w:gz") as t:
                for name,data in {"VERSION":b"1.4.81","RELEASE_VARIANT":b"universal","trusted_pubkey.pem":b"test key","pimapper-modular":b"fake binary"}.items():
                    info=tarfile.TarInfo(name)
                    info.size=len(data)
                    t.addfile(info,io.BytesIO(data))
            payload=buf.getvalue()
            m=dict(version="1.4.81",format="binary",archive="test.tar.gz",bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
            with patch.object(updater,"ROOT",root),patch.object(updater,"CACHE",cache),patch.object(updater,"trusted_download",return_value=payload),patch.object(updater,"validate_linux_binary"):
                first=updater.install(m,"https://example.invalid/manifest.json")
                self.assertEqual(updater.current()[1],"1.4.81")
                updater.rollback()
                self.assertEqual(updater.current()[1],"1.4.80")
                second=updater.install(m,"https://example.invalid/manifest.json")
                self.assertNotEqual(first,second)
                self.assertEqual(updater.current()[1],"1.4.81")
                self.assertEqual((root/"session-test").read_text(),"preserve")
                self.assertIn("Verified binary", (cache/"update.log").read_text())

if __name__=="__main__":
    unittest.main()

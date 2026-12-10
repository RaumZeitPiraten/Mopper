#!/usr/bin/env python3
import importlib.util, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
spec=importlib.util.spec_from_file_location('updater',Path(__file__).resolve().parents[1]/'updater.py')
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
class BinaryTests(unittest.TestCase):
    def test_arch_and_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'binary'
            h=bytearray(64);h[:6]=b'\x7fELF\x02\x01';h[18:20]=(62).to_bytes(2,'little')
            p.write_bytes(h)
            with patch.object(u.os,'uname',return_value=SimpleNamespace(machine='x86_64')), patch.object(u.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='',stderr='')):
                u.validate_linux_binary(p)
            with patch.object(u.os,'uname',return_value=SimpleNamespace(machine='aarch64')):
                with self.assertRaises(RuntimeError):u.validate_linux_binary(p)
            with patch.object(u.os,'uname',return_value=SimpleNamespace(machine='x86_64')), patch.object(u.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='libfoo => not found',stderr='')):
                with self.assertRaises(RuntimeError):u.validate_linux_binary(p)
if __name__=='__main__':unittest.main()

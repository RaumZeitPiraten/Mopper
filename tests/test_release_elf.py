#!/usr/bin/env python3
"""Exercise the actual release publisher ELF validation."""
import importlib.util
from pathlib import Path
import unittest
spec = importlib.util.spec_from_file_location("release_beta", Path(__file__).resolve().parents[1]/"tools/release_beta.py")
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)

class ElfHeaderTest(unittest.TestCase):
    def header(self, machine):
        h = bytearray(64)
        h[:6] = bytes([127, 69, 76, 70, 2, 1])
        h[18:20] = machine.to_bytes(2, "little")
        return bytes(h)

    def test_native_headers(self):
        for machine in (62, 183):
            publisher.validate_elf_header(self.header(machine), machine)

    def test_wrong_architecture(self):
        with self.assertRaises(RuntimeError):
            publisher.validate_elf_header(self.header(62), 183)

    def test_wrong_magic(self):
        with self.assertRaises(RuntimeError):
            publisher.validate_elf_header(b"not ELF" + bytes(57), 62)

    def test_actual_runner_binary(self):
        import platform
        import sys
        if platform.system() == "Linux":
            with open(sys.executable, "rb") as f:
                publisher.validate_elf_header(f.read(64), {"x86_64": 62, "aarch64": 183}[platform.machine()])

if __name__ == "__main__":
    unittest.main()

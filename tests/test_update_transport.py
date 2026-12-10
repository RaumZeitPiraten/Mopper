#!/usr/bin/env python3
"""Offline update transport regression tests (no production keys or network)."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

spec = importlib.util.spec_from_file_location('updater', Path(__file__).resolve().parents[1] / 'updater.py')
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        p = patch.object(u, 'ROOT', Path(self.temp.name))
        p.start()
        self.addCleanup(p.stop)
        p = patch.dict(os.environ, {}, clear=True)
        p.start()
        self.addCleanup(p.stop)

    def test_default_and_persistent_choice(self):
        self.assertEqual(u.update_base('beta'), u.GITHUB_BASE + 'beta/')
        self.assertEqual(u.update_base('stable'), u.GITHUB_BASE + 'stable/')
        (u.ROOT / 'update_source').write_text('legacy\n')
        self.assertEqual(u.update_base('beta'), u.BASE + 'beta/')
        (u.ROOT / 'update_source').write_text('github\n')
        self.assertEqual(u.update_base('beta'), u.GITHUB_BASE + 'beta/')
        self.assertEqual(u.update_base('stable'), u.GITHUB_BASE + 'stable/')
        os.environ['MOPPER_UPDATE_SOURCE'] = 'legacy'
        self.assertEqual(u.update_base('stable'), u.BASE + 'stable/')

    def test_invalid_configuration(self):
        os.environ['MOPPER_UPDATE_SOURCE'] = 'bad'
        with self.assertRaises(ValueError):
            u.update_base('beta')
        with self.assertRaises(ValueError):
            u.update_base('../beta')

    def test_download_rejects_untrusted_origins(self):
        for url in ('http://mapper.ellerich.eu/a', 'https://evil.example/a',
                    'https://github.com/other/repo/releases/download/beta/a',
                    'https://mapper.ellerich.eu:444/a'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                u.trusted_download(url, 20)

    def test_redirect_policy(self):
        import urllib.request
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, n): return b'ok'
        for base, allowed, denied in (
            (u.BASE, 'https://mapper.ellerich.eu/updates/beta/a',
             'https://release-assets.githubusercontent.com/a'),
            (u.GITHUB_BASE, 'https://release-assets.githubusercontent.com/a',
             'https://evil.example/a')):
            def opener(handler, *args):
                req = urllib.request.Request(base + 'beta/a')
                self.assertIsNotNone(handler.redirect_request(req, None, 302, 'Found', {}, allowed))
                for bad in (denied, 'http://github.com/a', 'https://github.com/other/repo/a'):
                    with self.assertRaises(ValueError):
                        handler.redirect_request(req, None, 302, 'Found', {}, bad)
                result = MagicMock()
                result.open.return_value = Response()
                return result
            with patch.object(u.urllib.request, 'build_opener', side_effect=opener):
                self.assertEqual(u.trusted_download(base + 'beta/a', 10), b'ok')

if __name__ == '__main__':
    unittest.main()

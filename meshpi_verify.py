"""Verify one setPi ALL OFF request. Never open the serial port or perform power actions."""
import hashlib
import hmac
from pathlib import Path
import sqlite3
import sys


def accept(nonces, tag, key_file=Path('/etc/meshpi/meshPi.key'),
           database=Path('/var/lib/meshpi/seen.sqlite3')):
    key = bytes.fromhex(key_file.read_text(encoding='ascii').strip())
    if len(key) != 32 or len(tag) != 6 or not 1 <= len(nonces) <= 32:
        return False
    for nonce in nonces:
        if len(nonce) != 6:
            continue
        expected = hmac.digest(key, b'PIOFF1' + nonce, hashlib.sha256)[:6]
        if not hmac.compare_digest(expected, tag):
            continue
        # Same persistent store as meshLINK 16. Commit before notifying MOPPER.
        with sqlite3.connect(database, timeout=0.25) as db:
            db.execute('CREATE TABLE IF NOT EXISTS seen (nonce BLOB PRIMARY KEY)')
            fresh = db.execute('INSERT OR IGNORE INTO seen VALUES (?)', (nonce,)).rowcount == 1
        return fresh
    return False


if __name__ == '__main__':
    try:
        valid = accept([bytes.fromhex(n) for n in sys.argv[2:]], bytes.fromhex(sys.argv[1]))
    except (OSError, ValueError, IndexError, sqlite3.Error):
        print('[setPi] Schlüssel oder Replay-Speicher nicht verfügbar', file=sys.stderr)
        valid = False
    sys.exit(42 if valid else 1)

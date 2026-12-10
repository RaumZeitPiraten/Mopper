#!/usr/bin/env python3
"""Compatibility shim: local plugin manager replaces old catalog."""
import subprocess,sys
from pathlib import Path
if __name__=='__main__':
    sys.exit(subprocess.call([sys.executable,str(Path(__file__).with_name('plugin_manager.py')),'gui']))

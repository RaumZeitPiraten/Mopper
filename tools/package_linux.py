#!/usr/bin/env python3
"""Build a runtime-only Linux archive from the checked-out, compiled tree."""
import argparse, os, re, tarfile
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
FILES=('pimapper-modular','VERSION','RELEASE_VARIANT','trusted_pubkey.pem',
       'RELEASE_NOTES.txt','launcher.sh','autostart-launcher.sh','run.sh',
       'run-autostart.sh','pimapper-autostart.sh','update-ui.sh',
       'mapper-icon.png','mapper-icon.svg','README.md')
DIRS=('fonts','modules','remote','demo')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    a=p.parse_args()
    version=(ROOT/'VERSION').read_text().strip()
    arch=os.uname().machine
    if os.uname().sysname!='Linux' or arch not in ('x86_64','aarch64') or not re.fullmatch(r'\d+\.\d+\.\d+',version):
        raise SystemExit('Unsupported platform or version')
    if (ROOT/'RELEASE_VARIANT').read_text().strip()!='universal':
        raise SystemExit('Expected universal variant')
    # Only tracked runtime files; no local credentials, build tree or private plugins.
    tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    allowed=set(FILES)|{n for n in tracked if '/' not in n and n.endswith('.py')}
    allowed|={n for n in tracked if n.startswith(('fonts/','modules/MapperDemo/','remote/','demo/'))}
    for name in allowed:
        f=ROOT/name
        if not f.is_file() or f.is_symlink(): raise SystemExit('Invalid runtime file: '+name)
    a.output.mkdir(parents=True,exist_ok=True)
    target=a.output/f'mapper-{version}-universal-linux-{arch}-binary.tar.gz'
    with tarfile.open(target,'w:gz') as t:
        for name in sorted(allowed):
            t.add(ROOT/name,arcname=name,recursive=False)
    print(target)
if __name__=='__main__': main()

#!/usr/bin/env python3
"""Prepare an empty project folder or copy a managed collection safely.
Existing files in either project are never overwritten or removed."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

MARKER = '.mopper-project'
SUBDIRS = ('sessions', 'remote-uploads', 'media-proxies')
LAYER = re.compile(r'^(L\s+")([^"]+)(".*)$')

def validate_dir(path):
    if not path.is_dir() or path.is_symlink():
        raise ValueError(f'Kein regulaerer Ordner: {path}')
    for entry in path.rglob('*'):
        if entry.is_symlink() or not (entry.is_dir() or entry.is_file()):
            raise ValueError(f'Symlink/Spezialdatei nicht kopiert: {entry}')

def rebase(value, pairs):
    if not isinstance(value, str) or not value.startswith('/'):
        return value
    p = Path(value)
    for old, new in pairs:
        try:
            rel = p.relative_to(old)
        except ValueError:
            continue
        return str(new / rel)
    return value

def rewrite_sessions(session_dir, pairs):
    for p in session_dir.rglob('*'):
        if not p.is_file():
            continue
        if p.name.endswith('.mapper') or p.name.endswith('.mapper.pre-medien-backup'):
            lines = p.read_text(encoding='utf-8').splitlines(keepends=True)
            result = []
            for line in lines:
                match = LAYER.fullmatch(line.rstrip('\r\n'))
                if match:
                    prefix, value, rest = match.groups()
                    line = prefix + rebase(value,pairs) + rest + line[len(line.rstrip('\r\n')):]
                result.append(line)
            p.write_text(''.join(result), encoding='utf-8')
        elif p.name.endswith('.mapper.proxy.json'):
            data = json.loads(p.read_text(encoding='utf-8'))
            if isinstance(data.get('sources'),dict):
                data['sources'] = {rebase(k,pairs):rebase(v,pairs) for k,v in data['sources'].items()}
                p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def prepare(source, dest, active, copy=False, legacy=False):
    source_alias=source.absolute()
    source = source.resolve(strict=True)
    dest = dest.resolve(strict=True)
    if source == dest or source in dest.parents or dest in source.parents:
        raise ValueError('Projektordner duerfen nicht ineinander liegen.')
    if '\n' in str(dest) or '\r' in str(dest) or '"' in str(dest):
        raise ValueError('Ungueltige Pfadzeichen.')
    if any(dest.iterdir()):
        raise ValueError('Ein neuer Projektordner muss leer sein.')
    pairs=[]
    with tempfile.TemporaryDirectory(prefix='.mopper-copy-',dir=dest) as tmp:
        stage=Path(tmp)
        for name in SUBDIRS:
            src=source/name;dst=stage/name
            if copy and src.exists():
                validate_dir(src);shutil.copytree(src,dst)
                pairs.append((src,dest/name))
                if source_alias!=source:pairs.append((source_alias/name,dest/name))
            else: dst.mkdir()
        if copy and legacy:
            cache=Path(os.getenv('XDG_CACHE_HOME') or Path.home()/'.cache')/'mapper'
            extras=[(Path.home()/'.local/share/MAPPER/remote-uploads','remote-uploads/legacy-uploads'),
                    (cache/'media-proxies','media-proxies/legacy-cache'),
                    (cache/'performance-proxies','media-proxies/performance-proxies')]
            for old, rel in extras:
                if not old.exists():continue
                validate_dir(old)
                target=stage/rel
                # Never merge into a folder that happens to have the same name.
                if target.exists():
                    raise ValueError(f'Kollision im Projekt: {rel}')
                shutil.copytree(old,target)
                pairs.append((old,dest/rel))
        if copy:
            rewrite_sessions(stage/'sessions',pairs)
            if (stage/'sessions'/(active+'.mapper')).is_file():
                (stage/'.active-session').write_text(active+'\n',encoding='utf-8')
        # Publish marker LAST, so aborted copies cannot be opened as projects.
        (stage/MARKER).write_text('MOPPER PROJECT 1\n',encoding='utf-8')
        created=[]
        try:
            for name in [*SUBDIRS,'.active-session',MARKER]:
                p=stage/name
                if p.exists():
                    if (dest/name).exists():raise FileExistsError(str(dest/name))
                    p.rename(dest/name);created.append(name)
        except Exception:
            for name in reversed(created):
                (dest/name).rename(stage/name)
            raise

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--dest',type=Path,required=True)
    p.add_argument('--active',default='Standard');p.add_argument('--copy',action='store_true');p.add_argument('--legacy',action='store_true')
    args=p.parse_args()
    try:prepare(args.source,args.dest,args.active,args.copy,args.legacy)
    except (ValueError,OSError) as e:
        print(f'Projektordner: {e}',flush=True);return 1
    print('Projektordner bereit.',flush=True);return 0
if __name__=='__main__':raise SystemExit(main())

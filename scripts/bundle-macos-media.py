#!/usr/bin/env python3
"""Experimental Homebrew media runtime relocation for private CI artifacts."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

def run(*args):
    return subprocess.check_output([str(a) for a in args], text=True)

def system(path):
    return path.startswith(('/usr/lib/', '/System/Library/'))

def dependencies(path):
    return [line.strip().split(' (compatibility version', 1)[0].split(' (current version', 1)[0]
            for line in run('otool','-L',path).splitlines()[1:] if line.strip()]

def rpaths(path):
    lines=run('otool','-l',path).splitlines()
    return [lines[i+2].strip().split(' (offset',1)[0].removeprefix('path ')
            for i,line in enumerate(lines) if line.strip()=='cmd LC_RPATH']

def identity(path):
    lines=run('otool','-D',path).splitlines()
    return lines[1].strip() if len(lines)>1 else None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('app',type=Path)
    parser.add_argument('prefix',type=Path)
    args=parser.parse_args()
    app=args.app.resolve()
    prefix=args.prefix.resolve()
    resources=app/'Contents/Resources'
    lib=resources/'runtime/lib'
    plugins=resources/'runtime/gstreamer-1.0'
    bin_dir=resources/'runtime/bin'
    for d in (lib,plugins,bin_dir): d.mkdir(parents=True,exist_ok=True)
    macports = prefix == Path('/opt/local')
    gst = prefix if macports else Path(run('brew','--prefix','gstreamer').strip())
    queue=[(resources/'pimapper-modular',resources/'pimapper-modular')]
    originals={}
    # Include the installed GStreamer plugin set and the helper processes.
    for source in sorted((gst/'lib/gstreamer-1.0').glob('*.dylib')):
        if not source.is_file():
            if source.is_symlink():
                print(f'Skipping dangling plugin link: {source}', flush=True)
                continue
            raise RuntimeError(f'Invalid plugin file: {source}')
        dest=plugins/source.name
        shutil.copy2(source,dest);queue.append((source.resolve(),dest))
    if not any(plugins.iterdir()): raise RuntimeError('No GStreamer plugins found')
    scanners=list(gst.glob('libexec/**/gst-plugin-scanner'))
    if macports:
        scanners += list(gst.glob('lib/**/gst-plugin-scanner'))
        scanners = list(dict.fromkeys(p.resolve() for p in scanners if p.is_file()))
    if len(scanners)!=1: raise RuntimeError('Expected exactly one GStreamer scanner')
    for source in [scanners[0],gst/'bin/gst-inspect-1.0']:
        dest=bin_dir/source.name
        shutil.copy2(source,dest);queue.append((source.resolve(),dest))
    def resolve(dep,source):
        if dep.startswith('@loader_path/'):
            candidates=[source.parent/dep.removeprefix('@loader_path/')]
        elif dep.startswith('@rpath/'):
            tail=dep.removeprefix('@rpath/')
            candidates=[Path(p.replace('@loader_path',str(source.parent))) / tail
                        for p in rpaths(source) if not p.startswith('@executable_path')]
            candidates += [prefix/'lib'/tail, source.parent/tail]
        elif dep.startswith('/'): candidates=[Path(dep)]
        else: raise RuntimeError('Unsupported dependency: '+dep)
        for candidate in candidates:
            if candidate.is_file():
                resolved=candidate.resolve()
                if not resolved.is_relative_to(prefix): raise RuntimeError('Unexpected external dependency: '+str(resolved))
                return resolved
        raise RuntimeError('Unresolved dependency: '+dep+' in '+str(source))
    # sdl2-compat uses dlopen, so SDL3 is invisible to otool -L.
    if not macports:
        sdl3=Path(run('brew','--prefix','sdl3').strip())/'lib/libSDL3.dylib'
        if not sdl3.is_file():
            raise RuntimeError('SDL3 runtime required by Homebrew sdl2-compat is missing')
        target=lib/'libSDL3.dylib'
        originals[target.name]=sdl3.resolve()
        shutil.copy2(sdl3,target)
        queue.append((sdl3.resolve(),target))
    processed=[]
    while queue:
        source,dest=queue.pop(0)
        dest.chmod(dest.stat().st_mode | 0o700)
        ident=identity(source)
        deps=dependencies(source)
        if ident:
            run('install_name_tool','-id','@rpath/'+dest.name,dest)
        for dep in deps:
            if dep==ident or system(dep): continue
            resolved=resolve(dep,source)
            name=Path(dep).name
            target=lib/name
            if name in originals and originals[name]!=resolved:
                raise RuntimeError('Library name collision: '+name)
            if name not in originals:
                originals[name]=resolved
                shutil.copy2(resolved,target)
                queue.append((resolved,target))
            relative='@loader_path/'+os.path.relpath(target,dest.parent)
            run('install_name_tool','-change',dep,relative,dest)
        processed.append(dest)
    for dest in processed:
        run('codesign','--force','--sign','-',dest)
        for dep in dependencies(dest):
            if dep==identity(dest) or system(dep): continue
            if not dep.startswith('@loader_path/'): raise RuntimeError('External load path remains: '+dep)
            if not (dest.parent/dep.removeprefix('@loader_path/')).resolve().is_relative_to(app):
                raise RuntimeError('Load path escapes app: '+dep)
    print(f'Relocated {len(processed)} Mach-O objects ({len(originals)} libraries)')
    # Keep notices for the formulae from which libraries originated.
    notices=resources/'runtime/notices'
    for source in set(originals.values()) | {gst.resolve()}:
        parts=source.relative_to(prefix).parts if source.is_relative_to(prefix) else ()
        if len(parts)<3 or parts[0]!='Cellar': continue
        root=prefix.joinpath(*parts[:3])
        out=notices/parts[1]/parts[2]
        for f in root.iterdir():
            if f.is_file() and f.name.upper().startswith(('LICENSE','COPYING','NOTICE','COPYRIGHT')):
                out.mkdir(parents=True,exist_ok=True);shutil.copy2(f,out/f.name)

if __name__=='__main__': main()

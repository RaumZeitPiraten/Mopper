#!/usr/bin/env python3
"""Optional Shadertoy -> GLSL 1.20 single-pass importer for MOPPER.

The helper is NOT loaded by the renderer. It runs only when the user chooses
QUELLE > SHADERTOY and exits immediately after import. No network requests.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MAX_SOURCE = 256_000
MAX_NAME = 45

class ConversionError(ValueError):
    pass


# Namen, die in Shadertoy oft im Reiter Common definiert werden.
# Eine Erkennung ist keine automatische Rekonstruktion: unbekannte
# Signaturen duerfen nicht mit geratenen GLSL-Helfern ersetzt werden.
COMMON_HELPER_NAMES = ('repeat', 'hash13', 'rot', 'smoothing', 'smin')


def missing_common_helpers(raw: str, common: str = '') -> list[str]:
    code = raw + '\n' + common
    # Kommentare ignorieren, damit z.B. "float rot" in einem Kommentar
    # eine fehlende Implementierung nicht verdeckt.
    code = re.sub(r'/\*.*?\*/|//[^\n]*', '', code, flags=re.DOTALL)
    result = []
    for name in COMMON_HELPER_NAMES:
        if not re.search(r'\b' + name + r'\s*\(', code):
            continue
        function = r'\b(?:float|int|bool|vec[234]|mat[234]|void)\s+' + name + r'\s*\('
        macro = r'^\s*#\s*define\s+' + name + r'\b'
        if not re.search(function, code) and not re.search(macro, code, re.MULTILINE):
            result.append(name)
    return result


def convert_shader(raw: str, common: str = '') -> str:
    if len((raw + common).encode('utf-8')) > MAX_SOURCE:
        raise ConversionError('Shader ist zu gross (maximal 256 KB).')
    src = raw.replace('\r\n','\n').replace('\r','\n').lstrip('\ufeff').strip()
    common = common.replace('\r\n','\n').replace('\r','\n').lstrip('\ufeff').strip()
    if re.search(r'\bvoid\s+(?:main|mainImage)\s*\(', common):
        raise ConversionError('Der Common-Reiter darf keine main() oder mainImage() Funktion enthalten.')
    absent = missing_common_helpers(src, common)
    if absent:
        raise ConversionError('Hilfsfunktionen fehlen (vermutlich aus Common): ' + ', '.join(absent) + '.\nBitte den Shadertoy-Reiter COMMON zusaetzlich einfuegen.')
    # Note: copied shader snippets are not executed as code, only written
    # as GLSL. Compilation happens in MOPPER's shader loader on add_layer().
    if not re.search(r'\bvoid\s+mainImage\s*\(',src):
        raise ConversionError('Keine mainImage()-Funktion. Bitte nur den Shadertoy-Reiter Image oder Buffer A kopieren.')
    if re.search(r'\b(?:iChannel[123]|iChannelResolution|iChannelTime|iKeyboard|iSampleRate)\b',src + '\n' + common):
        raise ConversionError('Zusaetzliche Texturen/Kanaele werden noch nicht unterstuetzt (iChannel1-3 etc.).')
    if re.search(r'\b(?:texelFetch|textureLod|textureGrad|imageLoad|imageStore|imageAtomicAdd|atomicAdd|uint|uvec[234]|sampler3D|samplerCube)\b|\blayout\s*\(',src + '\n' + common):
        raise ConversionError('Dieser Shader benoetigt GLSL-Funktionen, die MAPPERs 1.20-Renderer nicht unterstuetzt.')
    # Preexisting main() should not be silently discarded unless it is the
    # standard Shadertoy wrapper. Avoid generating duplicate main definitions.
    src = re.sub(r'\bvoid\s+main\s*\(\s*(?:void)?\s*\)\s*\{\s*mainImage\s*\(\s*gl_FragColor\s*,\s*gl_FragCoord\.xy\s*\)\s*;\s*\}', '', src)
    if re.search(r'\bvoid\s+main\s*\(',src):
        raise ConversionError('Der Code enthaelt bereits main(). Bitte nur mainImage() ohne Wrapper einfuegen.')
    src = re.sub(r'^\s*#version[^\n]*$', '', src, flags=re.MULTILINE)
    common = re.sub(r'^\s*#version[^\n]*$', '', common, flags=re.MULTILINE)
    src = re.sub(r'^\s*precision\s+\w+\s+\w+\s*;\s*$', '', src, flags=re.MULTILINE)
    common = re.sub(r'^\s*precision\s+\w+\s+\w+\s*;\s*$', '', common, flags=re.MULTILINE)
    # Strip Shadertoy-provided built-in declarations to avoid #define collisions.
    builtins = r'(?:iResolution|iTime|iGlobalTime|iTimeDelta|iFrame|iMouse|iDate|iChannel0)'
    # Shadertoy snippets sometimes contain the host's uniform declarations.
    # Remove those declarations even if an inline // comment follows the ';'.
    # Otherwise #define iResolution expands the declared *variable name* and
    # causes a GLSL compilation failure after conversion.
    src = re.sub(r'^\s*uniform\s+(?:float|int|vec[234]|sampler2D)\s+'+builtins+r'\s*;[^\n]*$', '', src, flags=re.MULTILINE)
    common = re.sub(r'^\s*uniform\s+(?:float|int|vec[234]|sampler2D)\s+'+builtins+r'\s*;[^\n]*$', '', common, flags=re.MULTILINE)
    src = re.sub(r'\btexture\s*\(', 'texture2D(', src)
    common = re.sub(r'\btexture\s*\(', 'texture2D(', common)
    header = '''// Shadertoy importiert mit MOPPER 1.3.8, GLSL 1.20
// Autoren-/Lizenzangaben des Shadertoy-Originals beachten.
uniform float uCamX;
uniform float uCamY;
uniform float uSpeed;
#define iTime (uTime * uSpeed)
#define iGlobalTime iTime
#define iTimeDelta (uDeltaTime * uSpeed)
#define iResolution vec3(uResolution, 1.0)
#define iFrame uFrame
#define iMouse vec4(uCamX * uResolution.x, uCamY * uResolution.y, 0.0, 0.0)
#define iDate vec4(0.0)
#define iChannel0 uPrevFrame // nur Feedback, keine externen Texturen
'''
    footer = '''
void main() {
    vec4 color = vec4(0.0, 0.0, 0.0, 1.0);
    mainImage(color, vUV * uResolution);
    gl_FragColor = color;
}
'''
    return header+'\n'+common+'\n'+src+'\n'+footer


def config(name: str, shader_name: str) -> str:
    return f'''# Shadertoy -> MOPPER (GLSL 1.20)
# Lizenz und Originalautor vor oeffentlicher Verwendung pruefen.
name {name}
resolution 960 540
fps 30
pause_hidden 0
param uCamX 0.5
param uCamY 0.5
param uSpeed 1.0
control uCamX Kamera_X 0.0 1.0 0.01
control uCamY Kamera_Y 0.0 1.0 0.01
control uSpeed Tempo 0.05 2.0 0.05
pass {shader_name}
'''


def install_module(raw: str, requested_name: str, target: Path | None = None, *, common: str = '') -> Path:
    shader = convert_shader(raw, common)
    name = re.sub(r'[^A-Za-z0-9_-]+','_',requested_name.strip())[:MAX_NAME].strip('_-') or 'Shadertoy'
    root = target or Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'mapper'/'shadertoy'
    root.mkdir(parents=True,exist_ok=True)
    # Never overwrite an existing project or previously imported shader.
    folder = root/name
    for i in range(2,10000):
        if not folder.exists(): break
        folder=root/f'{name}_{i}'
    else: raise ConversionError('Zu viele gleichnamige Importe.')
    folder.mkdir(mode=0o700)
    frag=folder/'shadertoy.glsl'; cfg=folder/'shader.cfg'
    try:
        frag.write_text(shader,encoding='utf-8')
        cfg.write_text(config(name,frag.name),encoding='utf-8')
    except Exception:
        shutil.rmtree(folder,ignore_errors=True)
        raise
    return cfg


def zenity(*args: str, input: str | None = None) -> str | None:
    p=subprocess.run(['zenity',*args],input=input,text=True,capture_output=True)
    if p.returncode != 0:return None
    return p.stdout


def error(message: str) -> None:
    subprocess.run(['zenity','--error','--title=MOPPER · Shadertoy','--width=540','--text='+message],check=False)


def interactive() -> int:
    if not shutil.which('zenity'):
        print('Zenity fehlt, installiere das Paket zenity.',file=sys.stderr)
        return 2
    mode=zenity('--list','--radiolist','--title=MOPPER · Shadertoy importieren',
                '--text=Nur einfache Shadertoy-Image/Buffer-A-Shader. Keine Multi-Pass- oder externen Texturkanäle.',
                '--column=','--column=Quelle','TRUE','Code einfügen','FALSE','GLSL-Datei wählen',
                '--width=580','--height=255')
    if mode is None:return 1
    mode=mode.strip()
    if mode=='Code einfügen':
        raw=zenity('--text-info','--editable','--title=Shadertoy-Code hier einfügen (Strg+V)',
                   '--width=900','--height=650','--ok-label=Importieren')
    else:
        path=zenity('--file-selection','--title=Shadertoy-Code auswählen',
                    '--file-filter=Shadertext | *.glsl *.frag *.txt *.fs',
                    '--file-filter=Alle Dateien | *')
        if path is None:return 1
        try:
            f=Path(path.strip())
            if f.stat().st_size>MAX_SOURCE:raise ConversionError('Shader-Datei zu gross.')
            raw=f.read_text(encoding='utf-8')
        except (OSError,UnicodeError,ConversionError) as exc:
            error(str(exc));return 2
    if raw is None:return 1
    common = ''
    missing = missing_common_helpers(raw)
    if missing:
        common=zenity('--text-info','--editable',
            '--title=MOPPER · Shadertoy COMMON (Strg+V)',
            '--text=In BUFFER A fehlen: ' + ', '.join(missing) +
                '\nBitte auf Shadertoy den Reiter COMMON öffnen, den dortigen Code kopieren und hier einfügen.',
            '--width=900','--height=600','--ok-label=Common übernehmen')
        if common is None:return 1
    name=zenity('--entry','--title=Shadertoy-Import','--text=Name für den neuen Mapping-Layer:',
                '--entry-text=Shadertoy','--width=420')
    if name is None:return 1
    try:
        result=install_module(raw,name,common=common)
    except (ConversionError,ValueError,OSError) as exc:
        error('Import nicht möglich:\n'+str(exc)+'\n\nTipp: Einfachen Image-Pass ohne iChannel1–3 verwenden.')
        return 2
    print(result,flush=True)
    return 0


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument('--interactive',action='store_true')
    parser.add_argument('--convert-file',type=Path)
    parser.add_argument('--name',default='Shadertoy')
    parser.add_argument('--common-file',type=Path,help='Optionaler GLSL-Code aus Shadertoy Common')
    parser.add_argument('--target',type=Path)
    options=parser.parse_args()
    if options.interactive:return interactive()
    if options.convert_file:
        try:
            source=options.convert_file.read_text(encoding='utf-8')
            common=options.common_file.read_text(encoding='utf-8') if options.common_file else ''
            result=install_module(source,options.name,options.target,common=common)
        except (OSError,ConversionError) as exc:
            print(str(exc),file=sys.stderr);return 2
        print(result)
        return 0
    parser.error('Specify --interactive or --convert-file')
    return 2

if __name__=='__main__':
    sys.exit(main())

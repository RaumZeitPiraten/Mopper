#!/usr/bin/env python3
"""Opt-in per-user labwc cursor hiding. Run as the graphical session user, not root."""
import argparse, os, re, shutil, tempfile, time
from pathlib import Path
import xml.etree.ElementTree as ET
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--disable',action='store_true');args=p.parse_args()
if os.geteuid()==0: raise SystemExit('Bitte ohne sudo als Desktop-Benutzer ausführen.')
root=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))
marker=root/'mapper/labwc-hide-cursor'
if args.disable:
    marker.unlink(missing_ok=True);raise SystemExit('MOPPER blendet den labwc-Cursor beim Start nicht mehr zusätzlich aus. Die Tastenbindung bleibt erhalten.')
if not shutil.which('wtype') or not shutil.which('labwc'):raise SystemExit('Benötigt labwc und wtype (sudo apt install wtype).')
config=root/'labwc/rc.xml'
base=config if config.exists() else Path('/etc/xdg/labwc/rc.xml')
if not base.is_file():raise SystemExit('Keine vorhandene labwc-Konfiguration gefunden. Abbruch ohne Änderungen.')
raw=base.read_text();tree=ET.fromstring(raw)
local=lambda tag: tag.rsplit('}',1)[-1]
if local(tree.tag) not in ('labwc_config','openbox_config'):raise SystemExit('Unbekannter XML-Aufbau; keine Änderungen.')
existing=[e for e in tree.iter() if local(e.tag)=='keybind' and e.get('key')=='A-W-h']
if existing:
    if len(existing)!=1 or not any(local(c.tag)=='action' and c.get('name')=='HideCursor' for c in existing[0]):raise SystemExit('Alt+Super+H ist bereits belegt. Keine Änderungen.')
else:
    key='\n    <keybind key="A-W-h"><action name="HideCursor" /></keybind>\n'
    # Keep the rest of the original file byte-for-byte; never replace the whole desktop configuration.
    if re.search(r'<keyboard\s*>',raw): new=re.sub(r'(<keyboard\s*>)',lambda m:m.group(1)+key,raw,count=1)
    elif re.search(r'<keyboard\s*/>',raw):new=re.sub(r'<keyboard\s*/>',lambda m:'<keyboard>'+key+'</keyboard>',raw,count=1)
    else:
        end=re.search(r'</(?:labwc_config|openbox_config)\s*>\s*$',raw)
        if not end:raise SystemExit('XML-Ende nicht erkannt; keine Änderungen.')
        new=raw[:end.start()]+'<keyboard>'+key+'</keyboard>\n'+raw[end.start():]
    parsed=ET.fromstring(new)
    if not any(local(e.tag)=='keybind' and e.get('key')=='A-W-h' for e in parsed.iter()):raise SystemExit('Tastenbindung nicht im XML gefunden; Abbruch.')
    config.parent.mkdir(parents=True,exist_ok=True)
    if config.exists():
        backup=config.with_name('rc.xml.mopper-backup-'+str(time.time_ns()));shutil.copy2(config,backup);print('Sicherung:',backup)
    with tempfile.NamedTemporaryFile(mode='w',dir=config.parent,delete=False) as f:f.write(new);tmp=Path(f.name)
    tmp.replace(config)
marker.parent.mkdir(parents=True,exist_ok=True);marker.touch()
print('Aktiviert. Bitte grafische Sitzung neu starten (oder Pi neu starten). MOPPER löst HideCursor bei Vollbildstart aus.')

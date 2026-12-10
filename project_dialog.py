#!/usr/bin/env python3
"""Asynchronous project chooser. The parent SDL process never waits on GTK."""
import argparse
import html
import os
from pathlib import Path
import subprocess
import sys
from project_storage import MARKER, prepare

TITLE = 'MOPPER · Projektordner'

def dialog(*args):
    return subprocess.run(['zenity', '--title='+TITLE, *args],
                          stdout=subprocess.PIPE, text=True, check=False)

def inform(message):
    dialog('--error', '--width=480', '--text='+html.escape(message))

def choose(source, active, legacy, result):
    chosen = dialog('--file-selection', '--directory',
                    '--filename='+str(source).rstrip('/')+'/')
    if chosen.returncode:
        return 1
    dest = Path(chosen.stdout.rstrip('\n')).resolve(strict=True)
    if dest == source.resolve():
        return 1
    if not dest.is_dir() or any(c in str(dest) for c in ('\r','\n','"',"'")):
        raise ValueError('Ungültiger Projektordner.')
    default = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'mapper'
    if dest == default.resolve() or (dest/MARKER).is_file():
        confirm = dialog('--question', '--width=460',
                         '--text='+html.escape('Vorhandenen Projektordner öffnen?\n'+str(dest)),
                         '--ok-label=ÖFFNEN', '--cancel-label=ABBRECHEN')
        if confirm.returncode:
            return 1
    else:
        if any(dest.iterdir()):
            raise ValueError('Bitte einen leeren oder bereits eingerichteten MOPPER-Projektordner wählen.')
        choice = dialog('--list', '--radiolist', '--width=560', '--height=300',
                        '--text='+html.escape('Neuer Projektordner: '+str(dest)+
                            '\nBestand kopieren übernimmt Sessions, Handy-Uploads und Proxys. Originale bleiben erhalten.'),
                        '--column=Auswahl', '--column=Aktion', '--print-column=2',
                        'TRUE', 'BESTAND KOPIEREN', 'FALSE', 'LEERES PROJEKT',
                        '--ok-label=WEITER', '--cancel-label=ABBRECHEN')
        if choice.returncode:
            return 1
        mode = choice.stdout.strip()
        if mode not in ('BESTAND KOPIEREN','LEERES PROJEKT'):
            return 1
        # The migration runs outside SDL. Keep progress open until copying ends.
        progress = subprocess.Popen(['zenity','--progress','--title='+TITLE,
                                     '--pulsate','--auto-close','--no-cancel',
                                     '--text=Projektordner wird vorbereitet …'],
                                    stdin=subprocess.PIPE, text=True)
        try:
            prepare(source, dest, active, copy=mode=='BESTAND KOPIEREN',
                    legacy=legacy and mode=='BESTAND KOPIEREN')
        finally:
            try:
                progress.communicate('100\n', timeout=5)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                progress.terminate()
                progress.wait()
    # Only publish a result after confirmation and successful migration.
    result.write_text(str(dest)+'\n', encoding='utf-8')
    return 0

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--active',required=True)
    p.add_argument('--result',type=Path,required=True)
    p.add_argument('--legacy',action='store_true')
    a=p.parse_args()
    try:
        return choose(a.source,a.active,a.legacy,a.result)
    except Exception as e:
        message=f'Projektordner konnte nicht vorbereitet werden.\nDer bisherige Bestand bleibt unverändert.\n\n{e}'
        print('[Projektordner]',e,file=sys.stderr,flush=True)
        try:
            inform(message)
        except OSError:
            pass
        return 2

if __name__=='__main__':
    raise SystemExit(main())

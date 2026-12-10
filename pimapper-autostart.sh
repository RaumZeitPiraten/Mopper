#!/usr/bin/env bash
# XDG Desktop Autostart – standardmaessig deaktiviert.
set -euo pipefail
ROOT="$(dirname "$(readlink -f "$0")")"
TARGET="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/pimapper.desktop"
launcher="${XDG_DATA_HOME:-$HOME/.local/share}/mapper/run-autostart.sh"
usage(){ echo 'Nutzung: pimapper-autostart.sh [on|off|status]'; }
status(){ [[ -f "$TARGET" ]] && echo 'AN' || echo 'AUS'; }
apply(){
  case "$1" in
    on)
       mkdir -p "$(dirname "$TARGET")"
       python3 - "$TARGET" "$launcher" "$ROOT" <<'PY'
import sys,pathlib
out,run,root=sys.argv[1:]
def q(s):return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'
pathlib.Path(out).write_text('[Desktop Entry]\nType=Application\nName=MOPPER Autostart\n'
    'Exec='+q(run)+'\nX-GNOME-Autostart-enabled=true\nTerminal=false\n')
PY
       echo 'Autostart AN (beim Desktop-Login)';;
    off) rm -f "$TARGET";echo 'Autostart AUS';;
    status)status;;
    *)usage;return 2;;
  esac
}
if [[ $# -gt 0 ]];then apply "$1";exit $?;fi
if ! command -v zenity >/dev/null;then usage;exit 2;fi
current="$(status)"
choice="$(zenity --list --title='MOPPER Autostart' --text="MOPPER startet bei der Desktop-Anmeldung. Aktuell: $current" \
 --radiolist --column='Auswahl' --column='Option' TRUE "$( [[ $current == AN ]] && echo 'AN' || echo 'AUS' )" \
 FALSE "$( [[ $current == AN ]] && echo 'AUS' || echo 'AN' )" --width=440 --height=230)" || exit 0
if [[ "$choice" == AN ]];then apply on;else apply off;fi
zenity --info --title='MOPPER Autostart' --text="Autostart ist jetzt $(status)." || true

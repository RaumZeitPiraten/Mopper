#!/usr/bin/env bash
# MOPPER 1.3.0: one-time bootstrap of the update-capable installation.
set -Eeuo pipefail
cd "$(dirname "$(readlink -f "$0")")"
variant="$(cat RELEASE_VARIANT)"
version="$(cat VERSION)"
[[ "$variant" == universal ]] || exit 2
ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/mapper"
APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
LOGDIR="${XDG_CACHE_HOME:-$HOME/.cache}/mapper"
mkdir -p "$LOGDIR"; LOG="$LOGDIR/install.log"
exec > >(tee "$LOG") 2>&1
err(){ local status=$?; echo "[MOPPER] Installation fehlgeschlagen ($status). Log: $LOG" >&2; if command -v zenity >/dev/null; then zenity --error --title=MOPPER --text="Installation fehlgeschlagen.\n$LOG" || true; fi; exit "$status"; }
trap err ERR
PKGS=(libopencv-dev build-essential pkg-config python3 ffmpeg openssl ca-certificates libsdl2-dev libsdl2-image-dev libgstreamer1.0-dev
 libgstreamer-plugins-base1.0-dev libglib2.0-dev libgl-dev gstreamer1.0-pipewire x11-utils
 xdg-desktop-portal gstreamer1.0-plugins-base gstreamer1.0-plugins-good
 gstreamer1.0-plugins-bad gstreamer1.0-libav zenity)
# Raspberry Pi CSI/HQ cameras use libcamerasrc. Keep x86 LITE unaffected.
if [[ "$(uname -m)" == aarch64 || "$(uname -m)" == arm* ]]; then PKGS+=(gstreamer1.0-libcamera); fi
missing=()
for p in "${PKGS[@]}"; do
 if command -v dpkg-query >/dev/null && ! dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -qx 'install ok installed'; then missing+=("$p"); fi
done
if [[ ${#missing[@]} -gt 0 ]]; then
 echo "[MOPPER] Fehlende Pakete: ${missing[*]}"
 accepted=0
 if command -v zenity >/dev/null && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]];then
    zenity --question --title='MOPPER installieren' --text="Fehlende Bibliotheken installieren? Administratorpasswort erforderlich." && accepted=1 || true
 elif [[ -t 0 ]];then
    read -r -p 'Fehlende Pakete installieren [j/N]? ' reply
    [[ "$reply" =~ ^[jJyY]$ ]] && accepted=1 || true
 fi
 [[ $accepted == 1 ]] || { echo 'Installation abgebrochen: fehlende Pakete';exit 2; }
 if ! sudo apt-get update; then
   # APT often returns 100 when an Ubuntu release has reached End-of-Life.
   distro=''; version_id=''
   if [[ -r /etc/os-release ]]; then
     distro="$(. /etc/os-release; printf '%s' "${ID:-}")"
     version_id="$(. /etc/os-release; printf '%s' "${VERSION_ID:-}")"
   fi
   if [[ "$distro" == ubuntu && "$version_id" == '24.10' ]]; then
     echo '[MOPPER] Ubuntu 24.10 ist nicht mehr unterstuetzt (End-of-Life).'
     echo '[MOPPER] Deshalb sind die normalen Paketquellen nicht mehr erreichbar (404).'
     echo '[MOPPER] Empfehlung: aktuelle unterstuetzte Ubuntu-Version installieren.'
   else
     echo '[MOPPER] APT-Paketquellen fehlgeschlagen. Moegliche Ursachen:'
     echo '  - Keine Internetverbindung oder DNS-Probleme'
     echo '  - Veraltete Ubuntu-Version / nicht mehr erreichbare Repositories'
     echo '  - Fehlerhafte Drittanbieter-Paketquelle'
     echo 'Bitte zuerst sudo apt update ausfuehren und die Paketquellen pruefen.'
   fi
   exit 100
 fi
 if ! sudo apt-get install -y "${missing[@]}"; then
   echo '[MOPPER] Abhaengigkeiten konnten nicht installiert werden.'
   echo "[MOPPER] Fehlend: ${missing[*]}"
   echo '[MOPPER] Bitte APT-Fehler im Installationsprotokoll pruefen.'
   exit 100
 fi
fi
pkg-config --exists sdl2 SDL2_image gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0 gl gio-2.0 gio-unix-2.0 || { echo 'Build-Bibliotheken fehlen'; exit 1; }
mkdir -p "$ROOT/releases" "$APPDIR"
release="$ROOT/releases/$version-$variant"
if [[ -e "$release" ]];then echo "Version schon installiert: $release"; exit 1; fi
stage="$(mktemp -d "$ROOT/releases/.install.XXXXXXXX")"
cleanup(){ [[ -d "${stage:-}" ]] && rm -rf "$stage" || true; }
trap cleanup EXIT
# Copies only the provided release, never an existing user configuration.
cp -a ./. "$stage/"
chmod +x "$stage"/*.sh "$stage"/modules/*/build_module.sh 2>/dev/null || true
(cd "$stage" && bash build.sh "--$variant")
test -x "$stage/pimapper-modular"
mv "$stage" "$release"
trap - EXIT
# Atomic activation, preserving a previous MOPPER 1.3 installation for rollback.
if [[ -L "$ROOT/current" ]];then
 old="$(readlink "$ROOT/current")";
 ln -sfn "$old" "$ROOT/previous.new"
 mv -Tf "$ROOT/previous.new" "$ROOT/previous"
fi
ln -sfn "releases/$version-$variant" "$ROOT/current.new"
mv -Tf "$ROOT/current.new" "$ROOT/current"
cp -f "$release/launcher.sh" "$ROOT/run.sh"
cp -f "$release/autostart-launcher.sh" "$ROOT/run-autostart.sh"
chmod +x "$ROOT/run.sh" "$ROOT/run-autostart.sh"
python3 - "$APPDIR" "$ROOT" <<'PY'
from pathlib import Path
import sys
app, root=map(Path,sys.argv[1:]);app.mkdir(parents=True,exist_ok=True)
def q(path):return '"'+str(path).replace('\\','\\\\').replace('"','\\"')+'"'
for filename,title,command in [('mapper.desktop','MOPPER',root/'run.sh')]:
    (app/filename).write_text('[Desktop Entry]\nType=Application\nName='+title+'\nExec='+q(command)+'\nIcon='+str(root/'current'/'mapper-icon.svg')+'\nTerminal=false\nCategories=AudioVideo;Video;Graphics;\nStartupNotify=false\nStartupWMClass=mapper\n')
# Keep legacy user data under ~/.config/pimapper and ~/.pimapper-state intact.
for obsolete in ('pimapper.desktop','pimapper-autostart.desktop','mapper-autostart.desktop'):
    (app/obsolete).unlink(missing_ok=True)
PY
# Preserve active autostart across rebranding, redirecting it to the new stable wrapper.
if [[ -f "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/pimapper.desktop" ]];then
  python3 - "$ROOT" <<'PY'
import os,sys
from pathlib import Path
p=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'autostart/pimapper.desktop'
exe=str(Path(sys.argv[1])/'run-autostart.sh').replace('\\','\\\\').replace('"','\\"')
p.write_text('[Desktop Entry]\nType=Application\nName=MOPPER Autostart\nExec="'+exe+'"\nTerminal=false\nX-GNOME-Autostart-enabled=true\n')
PY
fi
command -v update-desktop-database >/dev/null && update-desktop-database "$APPDIR" || true
printf '\nMOPPER %s (%s) installiert.\nStart via Anwendungsmenue: MOPPER\n' "$version" "$variant"
if command -v zenity >/dev/null && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]];then
 zenity --info --title='MOPPER' --text='MOPPER installiert. Kuenftige Updates: Rechtsklick → SYSTEM → UPDATE.' || true
fi

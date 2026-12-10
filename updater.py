#!/usr/bin/env python3
"""MOPPER updater. Runs entirely as the unprivileged desktop user.
Server files are never trusted unless their Ed25519 signature verifies.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request

VERSION_FORMAT = re.compile(r'^\d+\.\d+\.\d+$')
ARCHIVE_NAME = re.compile(r'^mapper-\d+\.\d+\.\d+-(?:full|lite|universal)-sources\.tar\.gz$')
BINARY_NAME = re.compile(r'^mapper-\d+\.\d+\.\d+-universal-linux-(?:x86_64|aarch64)-binary\.tar\.gz
BASE = 'https://' + HOST + '/updates/'
GITHUB_BASE = 'https://github.com/RaumZeitPiraten/Mopper-Releases/releases/download/'
GITHUB_ASSET_HOSTS = frozenset(('github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'))
TIMEOUT = 12
MAX_MANIFEST = 32768
MAX_ARCHIVE = 40 * 1024 * 1024
ROOT = Path(os.environ.get('XDG_DATA_HOME', str(Path.home()/'.local/share')))/'mapper'
CACHE = Path(os.environ.get('XDG_CACHE_HOME', str(Path.home()/'.cache')))/'mapper'


def inform(message, kind='info'):
    cmd = ['zenity', '--'+kind, '--title=MOPPER Update', '--width=480', '--text='+message]
    if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        return subprocess.run(cmd, check=False).returncode == 0
    print(message, file=sys.stderr)
    return kind != 'question'


def update_base(channel):
    # Existing installations stay on the old server until migration is explicitly enabled.
    if channel not in ('beta', 'stable'):
        raise ValueError('Unbekannter Kanal')
    config = ROOT / 'update_source'
    default = config.read_text().strip() if config.is_file() else 'legacy'
    source = os.environ.get('MOPPER_UPDATE_SOURCE', default)
    if source == 'legacy':
        return BASE + channel + '/'
    if source == 'github':
        return GITHUB_BASE + channel + '/'
    raise ValueError('Unbekannte Update-Quelle')


def trusted_download(url, limit):
    # Do not accept redirects to arbitrary domains, insecure URLs or server-controlled URLs.
    from urllib.parse import urlsplit
    urlparts = urlsplit(url)
    github = url.startswith(GITHUB_BASE)
    allowed = GITHUB_ASSET_HOSTS if github else frozenset((HOST,))
    if (urlparts.scheme != 'https' or urlparts.hostname not in allowed
            or urlparts.port not in (None, 443) or urlparts.username or urlparts.password
            or (not github and urlparts.hostname != HOST)):
        raise ValueError('Unerwarteter Update-Server')
    class Redirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            parsed = urlsplit(newurl)
            if (parsed.scheme != 'https' or parsed.hostname not in allowed
                    or parsed.port not in (None,443) or parsed.username or parsed.password
                    or (parsed.hostname == 'github.com' and not newurl.startswith(GITHUB_BASE))):
                raise ValueError('Unzulaessige Umleitung')
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    opener = urllib.request.build_opener(Redirects(), urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(url, timeout=TIMEOUT) as response:
        content = response.read(limit+1)
    if len(content)>limit: raise ValueError('Update-Datei zu gross')
    return content


def version_tuple(s):
    if not VERSION_FORMAT.fullmatch(s): raise ValueError('Ungueltige Versionsnummer')
    return tuple(map(int,s.split('.')))


def current():
    active=ROOT/'current'
    if not active.is_symlink(): raise RuntimeError('MOPPER ist nicht als updatefaehige Version installiert. Bitte zuerst v1.3.0 installieren.')
    target=active.resolve(strict=True)
    if target.parent != (ROOT/'releases').resolve() or not target.is_dir():
        raise RuntimeError('Ungueltige aktuelle Installation')
    version=(target/'VERSION').read_text().strip()
    variant=(target/'RELEASE_VARIANT').read_text().strip()
    if variant not in ('full','lite','universal'): raise ValueError('Ungueltige Installation')
    return target,version,variant


def manifest_info(channel):
    if channel not in ('beta','stable'): raise ValueError('Unbekannter Kanal')
    old, installed,variant=current()
    if os.uname().sysname != 'Linux':
        raise RuntimeError('Automatische App-Updates unter macOS sind noch nicht freigegeben')
    platform = 'linux-'+({'x86_64':'x86_64','aarch64':'aarch64','arm64':'aarch64'}.get(os.uname().machine,''))
    if platform=='linux-': raise RuntimeError('Fuer diese Architektur ist kein Updatepaket vorhanden')
    fileid=platform+'-'+variant
    url=update_base(channel)+fileid+'.json'
    contents=trusted_download(url,MAX_MANIFEST)
    signature=trusted_download(url+'.sig',4096)
    public_key=old/'trusted_pubkey.pem'
    if not public_key.exists(): raise RuntimeError('Signatur-Schluessel fehlt')
    if not shutil.which('openssl'): raise RuntimeError('openssl fehlt (wird zur Signaturpruefung gebraucht)')
    with tempfile.TemporaryDirectory() as tmp:
        data=Path(tmp)/'manifest.json'; sig=Path(tmp)/'manifest.sig'
        data.write_bytes(contents);sig.write_bytes(signature)
        check=subprocess.run(['openssl','pkeyutl','-verify','-pubin','-inkey',str(public_key),
                              '-rawin','-in',str(data),'-sigfile',str(sig)],capture_output=True)
        if check.returncode: raise RuntimeError('SIGNATUR UNGUELTIG – Update abgebrochen')
    m=json.loads(contents)
    if not isinstance(m,dict) or m.get('channel')!=channel or m.get('platform')!=platform or m.get('variant')!=variant:
        raise ValueError('Das signierte Manifest passt nicht zum Rechner')
    version=m.get('version','');version_tuple(version)
    kind=m.get('format','sources')
    if kind=='sources': expected='mapper-'+version+'-'+variant+'-sources.tar.gz'
    elif kind=='binary' and variant=='universal': expected='mapper-'+version+'-universal-'+platform+'-binary.tar.gz'
    else: raise ValueError('Unbekanntes Paketformat')
    if m.get('archive')!=expected: raise ValueError('Paket und Version stimmen nicht ueberein')
    if not isinstance(m.get('sha256'),str) or not re.fullmatch('[0-9a-f]{64}',m['sha256']): raise ValueError('Fehlende Paket-Pruefsumme')
    if not isinstance(m.get('bytes'),int) or not 0<m['bytes']<MAX_ARCHIVE:raise ValueError('Ungueltige Paketgroesse')
    if not isinstance(m.get('notes'),str) or len(m['notes'])>2000:raise ValueError('Ungueltige Beschreibung')
    return m,installed,variant,url


def set_cache(version=''):
    CACHE.mkdir(parents=True,exist_ok=True)
    path=CACHE/'update_available';tmp=path.with_suffix('.tmp')
    tmp.write_text(version+'\n');os.replace(tmp,path)


def check(channel):
    m,installed,variant,url=manifest_info(channel)
    if version_tuple(m['version'])>version_tuple(installed):
        set_cache(m['version'])
        return m,installed,url
    set_cache()
    return None,installed,url


def extract_secure(archive_bytes,target):
    (target).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryFile() as f:
        f.write(archive_bytes);f.seek(0)
        with tarfile.open(fileobj=f,mode='r:gz') as tf:
            members=tf.getmembers()
            if len(members)>3000: raise ValueError('Zu viele Archivdateien')
            for item in members:
                name=PurePosixPath(item.name)
                if not item.name or item.name.startswith('/') or any(p in ('.','..') for p in name.parts):
                    raise ValueError('Unsicherer Archivpfad')
                if not (item.isfile() or item.isdir()): raise ValueError('Verknuepfungen und Geraetedateien im Paket nicht erlaubt')
                if item.size>20*1024*1024: raise ValueError('Unerwartet grosse Datei')
                dest=target.joinpath(*name.parts)
                if not dest.resolve().is_relative_to(target.resolve()): raise ValueError('Pfad verlässt Zielverzeichnis')
            for item in members:
                dest=target.joinpath(*PurePosixPath(item.name).parts)
                if item.isdir(): dest.mkdir(parents=True,exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    stream=tf.extractfile(item)
                    if stream is None: raise ValueError('Archivfehler')
                    with stream,open(dest,'wb') as out: shutil.copyfileobj(stream,out)
                    dest.chmod(0o755 if dest.suffix=='.sh' or dest.name in ('updater.py','publish_release.py','pimapper-modular') else 0o644)


def validate_linux_binary(path):
    with path.open('rb') as f:
        header=f.read(64)
    machine={'x86_64':62,'aarch64':183,'arm64':183}.get(os.uname().machine)
    if (len(header)<64 or header[:6]!=b'\x7fELF\x02\x01' or machine is None
            or int.from_bytes(header[18:20],'little')!=machine):
        raise RuntimeError('Update-Binaerdatei passt nicht zur Architektur')
    # Signed executable only: confirm dynamic dependencies before activation.
    result=subprocess.run(['ldd',str(path)],capture_output=True,text=True,timeout=30)
    if result.returncode or 'not found' in result.stdout+result.stderr:
        raise RuntimeError('Binaerpaket inkompatibel: '+(result.stdout+result.stderr)[-2000:])


def install(m,url):
    installed_dir,old,variant=current()
    if version_tuple(m['version'])<=version_tuple(old): raise RuntimeError('Keine neuere Version vorhanden')
    archive_url=url.rsplit('/',1)[0]+'/'+m['archive']
    bundle=trusted_download(archive_url,MAX_ARCHIVE)
    if len(bundle)!=m['bytes'] or hashlib.sha256(bundle).hexdigest()!=m['sha256']:
        raise RuntimeError('Dateipruefsumme stimmt NICHT – Installation abgebrochen')
    releases=ROOT/'releases';releases.mkdir(parents=True,exist_ok=True)
    newname=m['version']+'-'+variant
    finaldir=releases/newname
    if finaldir.exists():raise RuntimeError('Zielversion ist bereits vorhanden, kein Ueberschreiben')
    with tempfile.TemporaryDirectory(prefix='.stage-',dir=releases) as staging:
        stage=Path(staging)/'src'
        extract_secure(bundle,stage)
        if (stage/'VERSION').read_text().strip()!=m['version'] or (stage/'RELEASE_VARIANT').read_text().strip()!=variant:
            raise RuntimeError('Die Paketinformationen sind widerspruechlich')
        # Even the public key is not allowed to be replaced by remote content.
        if (stage/'trusted_pubkey.pem').read_bytes()!=(installed_dir/'trusted_pubkey.pem').read_bytes():
            raise RuntimeError('Schluesseltausch durch Update nicht erlaubt')
        CACHE.mkdir(parents=True, exist_ok=True)
        if m.get('format','sources')=='binary':
            validate_linux_binary(stage/'pimapper-modular')
        else:
            with (CACHE/'update.log').open('w') as log:
                proc=subprocess.run(['bash','build.sh','--'+variant],cwd=stage,stdout=log,stderr=subprocess.STDOUT)
            if proc.returncode!=0 or not (stage/'pimapper-modular').is_file():
                raise RuntimeError('Build fehlgeschlagen. Protokoll: '+str(CACHE/'update.log'))
        stage.rename(finaldir)
    # Atomic switch: previous version remains installed and usable.
    prev=ROOT/'previous';oldtarget=os.readlink(ROOT/'current')
    prevtemp=ROOT/'previous.tmp'
    prevtemp.unlink(missing_ok=True);prevtemp.symlink_to(oldtarget);os.replace(prevtemp,prev)
    temp=ROOT/'current.tmp'
    temp.unlink(missing_ok=True);temp.symlink_to('releases/'+newname);os.replace(temp,ROOT/'current')
    set_cache()
    return finaldir


def rollback():
    old,version,variant=current()
    prev=ROOT/'previous'
    if not prev.is_symlink():raise RuntimeError('Keine vorherige Version vorhanden')
    target=prev.resolve(strict=True)
    if target.parent!=(ROOT/'releases').resolve() or target==old:raise RuntimeError('Ungueltiger Ruecksprung')
    newtarget=os.readlink(prev)
    temp=ROOT/'current.tmp';temp.unlink(missing_ok=True);temp.symlink_to(newtarget);os.replace(temp,ROOT/'current')
    prevtemp=ROOT/'previous.tmp';prevtemp.unlink(missing_ok=True)
    prevtemp.symlink_to('releases/'+old.name);os.replace(prevtemp,prev)
    set_cache()


def offer_restart(version):
    """Offer an explicit, safe restart after verified install. Never restart automatically."""
    pidtext=os.environ.get('MAPPER_UPDATE_PARENT_PID','')
    if not pidtext.isdecimal():
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    pid=int(pidtext)
    if pid<2:
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    # Signal only our own live MOPPER binary from the installed release tree.
    try:
        exe=Path(os.readlink('/proc/'+str(pid)+'/exe'))
        if exe.name!='pimapper-modular' or exe.parent.parent!=(ROOT/'releases').resolve():
            raise RuntimeError('MOPPER-Prozess nicht erkannt')
    except (OSError,RuntimeError):
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    message=('MOPPER '+version+' wurde erfolgreich installiert.\n\n'
             'Jetzt MOPPER neu starten?\n'
             'Die aktuelle Session wird vorher gespeichert.')
    if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        cmd=['zenity','--question','--title=MOPPER Update',
             '--width=480','--ok-label=Jetzt neu starten',
             '--cancel-label=Spaeter','--text='+message]
        if subprocess.run(cmd,check=False).returncode!=0:return
    else:
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    try: os.kill(pid,signal.SIGUSR2)
    except OSError as exc:
        inform('MOPPER '+version+' wurde installiert.\n\nNeustart konnte nicht angefordert werden: '+str(exc),'error')


def gui(channel):
    try: m, installed, url=check(channel)
    except Exception as exc:
        inform('Update-Pruefung fehlgeschlagen:\n'+str(exc),'error');return 1
    if m is None:
        inform('MOPPER '+installed+' ist bereits aktuell ('+channel+').')
        return 0
    text=('Aktuell: '+installed+'\nNeu: '+m['version']+' ('+channel+')\n\n'+m['notes']+
          '\n\nNeue Version jetzt herunterladen und installieren?\n'
          'Dein laufendes Mapping bleibt bis zum Neustart erhalten.')
    if not inform(text,'question'):return 0
    try:
        CACHE.mkdir(parents=True,exist_ok=True)
        progress=None
        if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
            progress=subprocess.Popen(['zenity','--progress','--pulsate','--auto-close','--no-cancel',
                                        '--title=MOPPER Update','--text=Download, Signaturpruefung und Installation …',
                                        '--width=440'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
            progress.stdin.write('0\n');progress.stdin.flush()
        try: install(m,url)
        finally:
            if progress:
                try:progress.stdin.write('100\n');progress.stdin.close()
                except (BrokenPipeError,OSError):pass
        offer_restart(m['version'])
        return 0
    except Exception as exc:
        inform('Update nicht installiert. Die bisherige Version bleibt erhalten.\n\n'+str(exc),'error');return 1


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command', choices=['gui','check','rollback','status'])
    parser.add_argument('--channel',choices=['beta','stable'],default='beta')
    args=parser.parse_args()
    if args.command=='gui':return gui(args.channel)
    if args.command=='status':
        _,v,variant=current();print(v,variant);return 0
    if args.command=='rollback':
        if inform('Vorherige MOPPER-Version aktivieren? (Wirksam ab Neustart)','question'):
            try:rollback();inform('Vorherige Version aktiviert. Bitte MOPPER neu starten.')
            except Exception as exc:inform(str(exc),'error');return 1
        return 0
    if args.command=='check':
        try:
            m,installed,_=check(args.channel)
            if m:print('Verfuegbar:',m['version'])
            else:print('Aktuell:',installed)
            return 0
        except Exception as exc:
            print('Update-Pruefung:',exc,file=sys.stderr);return 1
    return 2

if __name__=='__main__':sys.exit(main())
)
HOST = 'mapper.ellerich.eu'
BASE = 'https://' + HOST + '/updates/'
GITHUB_BASE = 'https://github.com/RaumZeitPiraten/Mopper-Releases/releases/download/'
GITHUB_ASSET_HOSTS = frozenset(('github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'))
TIMEOUT = 12
MAX_MANIFEST = 32768
MAX_ARCHIVE = 40 * 1024 * 1024
ROOT = Path(os.environ.get('XDG_DATA_HOME', str(Path.home()/'.local/share')))/'mapper'
CACHE = Path(os.environ.get('XDG_CACHE_HOME', str(Path.home()/'.cache')))/'mapper'


def inform(message, kind='info'):
    cmd = ['zenity', '--'+kind, '--title=MOPPER Update', '--width=480', '--text='+message]
    if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        return subprocess.run(cmd, check=False).returncode == 0
    print(message, file=sys.stderr)
    return kind != 'question'


def update_base(channel):
    # Existing installations stay on the old server until migration is explicitly enabled.
    if channel not in ('beta', 'stable'):
        raise ValueError('Unbekannter Kanal')
    config = ROOT / 'update_source'
    default = config.read_text().strip() if config.is_file() else 'legacy'
    source = os.environ.get('MOPPER_UPDATE_SOURCE', default)
    if source == 'legacy':
        return BASE + channel + '/'
    if source == 'github':
        return GITHUB_BASE + channel + '/'
    raise ValueError('Unbekannte Update-Quelle')


def trusted_download(url, limit):
    # Do not accept redirects to arbitrary domains, insecure URLs or server-controlled URLs.
    from urllib.parse import urlsplit
    urlparts = urlsplit(url)
    github = url.startswith(GITHUB_BASE)
    allowed = GITHUB_ASSET_HOSTS if github else frozenset((HOST,))
    if (urlparts.scheme != 'https' or urlparts.hostname not in allowed
            or urlparts.port not in (None, 443) or urlparts.username or urlparts.password
            or (not github and urlparts.hostname != HOST)):
        raise ValueError('Unerwarteter Update-Server')
    class Redirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            parsed = urlsplit(newurl)
            if (parsed.scheme != 'https' or parsed.hostname not in allowed
                    or parsed.port not in (None,443) or parsed.username or parsed.password
                    or (parsed.hostname == 'github.com' and not newurl.startswith(GITHUB_BASE))):
                raise ValueError('Unzulaessige Umleitung')
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    opener = urllib.request.build_opener(Redirects(), urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(url, timeout=TIMEOUT) as response:
        content = response.read(limit+1)
    if len(content)>limit: raise ValueError('Update-Datei zu gross')
    return content


def version_tuple(s):
    if not VERSION_FORMAT.fullmatch(s): raise ValueError('Ungueltige Versionsnummer')
    return tuple(map(int,s.split('.')))


def current():
    active=ROOT/'current'
    if not active.is_symlink(): raise RuntimeError('MOPPER ist nicht als updatefaehige Version installiert. Bitte zuerst v1.3.0 installieren.')
    target=active.resolve(strict=True)
    if target.parent != (ROOT/'releases').resolve() or not target.is_dir():
        raise RuntimeError('Ungueltige aktuelle Installation')
    version=(target/'VERSION').read_text().strip()
    variant=(target/'RELEASE_VARIANT').read_text().strip()
    if variant not in ('full','lite','universal'): raise ValueError('Ungueltige Installation')
    return target,version,variant


def manifest_info(channel):
    if channel not in ('beta','stable'): raise ValueError('Unbekannter Kanal')
    old, installed,variant=current()
    if os.uname().sysname != 'Linux':
        raise RuntimeError('Automatische App-Updates unter macOS sind noch nicht freigegeben')
    platform = 'linux-'+({'x86_64':'x86_64','aarch64':'aarch64','arm64':'aarch64'}.get(os.uname().machine,''))
    if platform=='linux-': raise RuntimeError('Fuer diese Architektur ist kein Updatepaket vorhanden')
    fileid=platform+'-'+variant
    url=update_base(channel)+fileid+'.json'
    contents=trusted_download(url,MAX_MANIFEST)
    signature=trusted_download(url+'.sig',4096)
    public_key=old/'trusted_pubkey.pem'
    if not public_key.exists(): raise RuntimeError('Signatur-Schluessel fehlt')
    if not shutil.which('openssl'): raise RuntimeError('openssl fehlt (wird zur Signaturpruefung gebraucht)')
    with tempfile.TemporaryDirectory() as tmp:
        data=Path(tmp)/'manifest.json'; sig=Path(tmp)/'manifest.sig'
        data.write_bytes(contents);sig.write_bytes(signature)
        check=subprocess.run(['openssl','pkeyutl','-verify','-pubin','-inkey',str(public_key),
                              '-rawin','-in',str(data),'-sigfile',str(sig)],capture_output=True)
        if check.returncode: raise RuntimeError('SIGNATUR UNGUELTIG – Update abgebrochen')
    m=json.loads(contents)
    if not isinstance(m,dict) or m.get('channel')!=channel or m.get('platform')!=platform or m.get('variant')!=variant:
        raise ValueError('Das signierte Manifest passt nicht zum Rechner')
    version=m.get('version','');version_tuple(version)
    if not isinstance(m.get('archive'),str) or not ARCHIVE_NAME.fullmatch(m['archive']): raise ValueError('Ungueltiger Paketname')
    if m['archive']!='mapper-'+version+'-'+variant+'-sources.tar.gz':raise ValueError('Paket und Version stimmen nicht ueberein')
    if not isinstance(m.get('sha256'),str) or not re.fullmatch('[0-9a-f]{64}',m['sha256']): raise ValueError('Fehlende Paket-Pruefsumme')
    if not isinstance(m.get('bytes'),int) or not 0<m['bytes']<MAX_ARCHIVE:raise ValueError('Ungueltige Paketgroesse')
    if not isinstance(m.get('notes'),str) or len(m['notes'])>2000:raise ValueError('Ungueltige Beschreibung')
    return m,installed,variant,url


def set_cache(version=''):
    CACHE.mkdir(parents=True,exist_ok=True)
    path=CACHE/'update_available';tmp=path.with_suffix('.tmp')
    tmp.write_text(version+'\n');os.replace(tmp,path)


def check(channel):
    m,installed,variant,url=manifest_info(channel)
    if version_tuple(m['version'])>version_tuple(installed):
        set_cache(m['version'])
        return m,installed,url
    set_cache()
    return None,installed,url


def extract_secure(archive_bytes,target):
    (target).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryFile() as f:
        f.write(archive_bytes);f.seek(0)
        with tarfile.open(fileobj=f,mode='r:gz') as tf:
            members=tf.getmembers()
            if len(members)>3000: raise ValueError('Zu viele Archivdateien')
            for item in members:
                name=PurePosixPath(item.name)
                if not item.name or item.name.startswith('/') or any(p in ('.','..') for p in name.parts):
                    raise ValueError('Unsicherer Archivpfad')
                if not (item.isfile() or item.isdir()): raise ValueError('Verknuepfungen und Geraetedateien im Paket nicht erlaubt')
                if item.size>20*1024*1024: raise ValueError('Unerwartet grosse Datei')
                dest=target.joinpath(*name.parts)
                if not dest.resolve().is_relative_to(target.resolve()): raise ValueError('Pfad verlässt Zielverzeichnis')
            for item in members:
                dest=target.joinpath(*PurePosixPath(item.name).parts)
                if item.isdir(): dest.mkdir(parents=True,exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    stream=tf.extractfile(item)
                    if stream is None: raise ValueError('Archivfehler')
                    with stream,open(dest,'wb') as out: shutil.copyfileobj(stream,out)
                    dest.chmod(0o755 if dest.suffix=='.sh' or dest.name in ('updater.py','publish_release.py') else 0o644)


def install(m,url):
    installed_dir,old,variant=current()
    if version_tuple(m['version'])<=version_tuple(old): raise RuntimeError('Keine neuere Version vorhanden')
    archive_url=url.rsplit('/',1)[0]+'/'+m['archive']
    bundle=trusted_download(archive_url,MAX_ARCHIVE)
    if len(bundle)!=m['bytes'] or hashlib.sha256(bundle).hexdigest()!=m['sha256']:
        raise RuntimeError('Dateipruefsumme stimmt NICHT – Installation abgebrochen')
    releases=ROOT/'releases';releases.mkdir(parents=True,exist_ok=True)
    newname=m['version']+'-'+variant
    finaldir=releases/newname
    if finaldir.exists():raise RuntimeError('Zielversion ist bereits vorhanden, kein Ueberschreiben')
    with tempfile.TemporaryDirectory(prefix='.stage-',dir=releases) as staging:
        stage=Path(staging)/'src'
        extract_secure(bundle,stage)
        if (stage/'VERSION').read_text().strip()!=m['version'] or (stage/'RELEASE_VARIANT').read_text().strip()!=variant:
            raise RuntimeError('Die Paketinformationen sind widerspruechlich')
        # Even the public key is not allowed to be replaced by remote content.
        if (stage/'trusted_pubkey.pem').read_bytes()!=(installed_dir/'trusted_pubkey.pem').read_bytes():
            raise RuntimeError('Schluesseltausch durch Update nicht erlaubt')
        CACHE.mkdir(parents=True, exist_ok=True)
        with (CACHE/'update.log').open('w') as log:
            proc=subprocess.run(['bash','build.sh','--'+variant],cwd=stage,stdout=log,stderr=subprocess.STDOUT)
        if proc.returncode!=0 or not (stage/'pimapper-modular').is_file():
            raise RuntimeError('Build fehlgeschlagen. Protokoll: '+str(CACHE/'update.log'))
        stage.rename(finaldir)
    # Atomic switch: previous version remains installed and usable.
    prev=ROOT/'previous';oldtarget=os.readlink(ROOT/'current')
    prevtemp=ROOT/'previous.tmp'
    prevtemp.unlink(missing_ok=True);prevtemp.symlink_to(oldtarget);os.replace(prevtemp,prev)
    temp=ROOT/'current.tmp'
    temp.unlink(missing_ok=True);temp.symlink_to('releases/'+newname);os.replace(temp,ROOT/'current')
    set_cache()
    return finaldir


def rollback():
    old,version,variant=current()
    prev=ROOT/'previous'
    if not prev.is_symlink():raise RuntimeError('Keine vorherige Version vorhanden')
    target=prev.resolve(strict=True)
    if target.parent!=(ROOT/'releases').resolve() or target==old:raise RuntimeError('Ungueltiger Ruecksprung')
    newtarget=os.readlink(prev)
    temp=ROOT/'current.tmp';temp.unlink(missing_ok=True);temp.symlink_to(newtarget);os.replace(temp,ROOT/'current')
    prevtemp=ROOT/'previous.tmp';prevtemp.unlink(missing_ok=True)
    prevtemp.symlink_to('releases/'+old.name);os.replace(prevtemp,prev)
    set_cache()


def offer_restart(version):
    """Offer an explicit, safe restart after verified install. Never restart automatically."""
    pidtext=os.environ.get('MAPPER_UPDATE_PARENT_PID','')
    if not pidtext.isdecimal():
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    pid=int(pidtext)
    if pid<2:
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    # Signal only our own live MOPPER binary from the installed release tree.
    try:
        exe=Path(os.readlink('/proc/'+str(pid)+'/exe'))
        if exe.name!='pimapper-modular' or exe.parent.parent!=(ROOT/'releases').resolve():
            raise RuntimeError('MOPPER-Prozess nicht erkannt')
    except (OSError,RuntimeError):
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    message=('MOPPER '+version+' wurde erfolgreich installiert.\n\n'
             'Jetzt MOPPER neu starten?\n'
             'Die aktuelle Session wird vorher gespeichert.')
    if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        cmd=['zenity','--question','--title=MOPPER Update',
             '--width=480','--ok-label=Jetzt neu starten',
             '--cancel-label=Spaeter','--text='+message]
        if subprocess.run(cmd,check=False).returncode!=0:return
    else:
        inform('MOPPER '+version+' wurde installiert.\n\nBitte MOPPER neu starten.')
        return
    try: os.kill(pid,signal.SIGUSR2)
    except OSError as exc:
        inform('MOPPER '+version+' wurde installiert.\n\nNeustart konnte nicht angefordert werden: '+str(exc),'error')


def gui(channel):
    try: m, installed, url=check(channel)
    except Exception as exc:
        inform('Update-Pruefung fehlgeschlagen:\n'+str(exc),'error');return 1
    if m is None:
        inform('MOPPER '+installed+' ist bereits aktuell ('+channel+').')
        return 0
    text=('Aktuell: '+installed+'\nNeu: '+m['version']+' ('+channel+')\n\n'+m['notes']+
          '\n\nNeue Version jetzt herunterladen und installieren?\n'
          'Dein laufendes Mapping bleibt bis zum Neustart erhalten.')
    if not inform(text,'question'):return 0
    try:
        CACHE.mkdir(parents=True,exist_ok=True)
        progress=None
        if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
            progress=subprocess.Popen(['zenity','--progress','--pulsate','--auto-close','--no-cancel',
                                        '--title=MOPPER Update','--text=Download, Signaturpruefung und lokaler Build …',
                                        '--width=440'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
            progress.stdin.write('0\n');progress.stdin.flush()
        try: install(m,url)
        finally:
            if progress:
                try:progress.stdin.write('100\n');progress.stdin.close()
                except (BrokenPipeError,OSError):pass
        offer_restart(m['version'])
        return 0
    except Exception as exc:
        inform('Update nicht installiert. Die bisherige Version bleibt erhalten.\n\n'+str(exc),'error');return 1


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('command', choices=['gui','check','rollback','status'])
    parser.add_argument('--channel',choices=['beta','stable'],default='beta')
    args=parser.parse_args()
    if args.command=='gui':return gui(args.channel)
    if args.command=='status':
        _,v,variant=current();print(v,variant);return 0
    if args.command=='rollback':
        if inform('Vorherige MOPPER-Version aktivieren? (Wirksam ab Neustart)','question'):
            try:rollback();inform('Vorherige Version aktiviert. Bitte MOPPER neu starten.')
            except Exception as exc:inform(str(exc),'error');return 1
        return 0
    if args.command=='check':
        try:
            m,installed,_=check(args.channel)
            if m:print('Verfuegbar:',m['version'])
            else:print('Aktuell:',installed)
            return 0
        except Exception as exc:
            print('Update-Pruefung:',exc,file=sys.stderr);return 1
    return 2

if __name__=='__main__':sys.exit(main())

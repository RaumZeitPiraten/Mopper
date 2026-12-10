#!/usr/bin/env python3
"""MOPPER local ZIP plugin manager, with optional explicit HTTPS download.
Signed Physarum bundles are verified; unsigned local plugins require consent.
No background download, catalog subscription or automatic plugin updates. Plugins live outside
versioned MOPPER releases so MOPPER application updates cannot delete them.
"""
import os,sys,re,zipfile,subprocess,hashlib,json,tempfile,shutil
import plugin_online
from pathlib import Path
ROOT=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'mapper'
BASE=ROOT/'private-plugins'
PUBKEY=Path(__file__).resolve().parent/'trusted_pubkey.pem'
VERSION_RE=re.compile(r'^\d+\.\d+\.\d+$')
VALID_FILES=re.compile(r'^modules/(PhysarumOriginal|PhysarumNative)/[A-Za-z0-9._-]+$')
MAX_SIZE=200*1024*1024

def gui_msg(text,kind='info'):
    print('[MOPPER Plugin] '+text,file=sys.stderr)
    if shutil.which('zenity') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        subprocess.run(['zenity','--'+kind,'--title=MOPPER · Plugins','--width=570','--text='+text],check=False)

def choose():
    if not shutil.which('zenity'):
        raise RuntimeError('Zenity ist erforderlich. Alternativ: python3 plugin_manager.py install /pfad/zum/plugin.zip')
    cp=subprocess.run(['zenity','--file-selection','--title=MOPPER · Lokales Plugin-ZIP wählen','--file-filter=Pluginpakete | *.zip', '--file-filter=Alle Dateien | *'],capture_output=True,text=True)
    return cp.stdout.strip() if cp.returncode==0 else ''

def installed_version():
    status=BASE/'physarum.json'
    if not status.is_file():return None
    try:
        data=json.loads(status.read_text());return data.get('version')
    except (OSError,ValueError):return None

def verify_bundle(file):
    if not PUBKEY.is_file():raise RuntimeError('Vertrauensschlüssel der MOPPER-Installation fehlt.')
    if not shutil.which('openssl'):raise RuntimeError('openssl wird zur Signaturprüfung benötigt.')
    if not file.is_file() or file.stat().st_size>MAX_SIZE:
        raise RuntimeError('Plugin-Datei fehlt oder ist zu groß.')
    with zipfile.ZipFile(file) as z:
        entries=z.namelist()
        if len(entries)!=len(set(entries)) or len(entries)>80:
            raise RuntimeError('Doppelte oder zu viele ZIP-Einträge.')
        if 'manifest.json' not in entries or 'manifest.sig' not in entries:
            raise RuntimeError('Signiertes Plugin-Manifest fehlt.')
        meta=z.read('manifest.json');sig=z.read('manifest.sig')
        if len(meta)>32768 or len(sig)!=64:
            raise RuntimeError('Ungültige Manifestgröße oder Signatur.')
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);(d/'msg').write_bytes(meta);(d/'sig').write_bytes(sig)
            p=subprocess.run(['openssl','pkeyutl','-verify','-pubin','-inkey',str(PUBKEY),'-rawin','-in',str(d/'msg'),'-sigfile',str(d/'sig')],capture_output=True)
            if p.returncode: raise RuntimeError('SIGNATUR UNGÜLTIG – Plugin nicht installiert.')
        m=json.loads(meta)
        if m.get('format')!='mapper-private-plugin-v1' or m.get('id')!='physarum' or not VERSION_RE.fullmatch(m.get('version','')):
            raise RuntimeError('Plugin-Manifest ist nicht für diese MOPPER-Version vorgesehen.')
        files=m.get('files')
        if not isinstance(files,list) or not files or len(files)>72:
            raise RuntimeError('Unbekannte Datei-Liste im Plugin.')
        paths=[]
        for item in files:
            if not isinstance(item,dict):raise RuntimeError('Ungültiger Eintrag.')
            name=item.get('path','')
            if not VALID_FILES.fullmatch(name) or name in paths:
                raise RuntimeError('Unsicherer oder doppelter Plugin-Pfad.')
            if not isinstance(item.get('bytes'),int) or not 0<item['bytes']<MAX_SIZE:
                raise RuntimeError('Ungültige Dateigröße.')
            if not re.fullmatch('[0-9a-f]{64}',item.get('sha256','')):
                raise RuntimeError('Ungültige SHA256-Prüfsumme.')
            paths.append(name)
            data=z.read(name)
            if len(data)!=item['bytes'] or hashlib.sha256(data).hexdigest()!=item['sha256']:
                raise RuntimeError('Plugin-Paket beschädigt: '+name)
        if set(entries)!={'manifest.json','manifest.sig',*paths}:
            raise RuntimeError('Unerwartete Dateien im Pluginpaket.')
        if 'modules/PhysarumOriginal/physarum_gpu.cpp' not in paths or 'modules/PhysarumNative/physarum.cpp' not in paths:
            raise RuntimeError('Unvollständiges Physarum-Plugin.')
        # Safe: files are from signed, path-checked manifest; no ZIP extractall.
        return m,{n:z.read(n) for n in paths}

def install(file):
    manifest,payload=verify_bundle(file)
    ver=manifest['version'];old=installed_version()
    # Installer is manual only; existing versions remain usable when reinstalling.
    BASE.mkdir(parents=True,exist_ok=True);BASE.chmod(0o700)
    releases=BASE/'releases';releases.mkdir(exist_ok=True)
    target=releases/('physarum-'+ver)
    if target.exists():
        # Same-version reinstall uses a fresh staging directory, never overwrite live code.
        target=releases/('physarum-'+ver+'-local-'+str(os.getpid()))
    stage=Path(tempfile.mkdtemp(prefix='.plugin-stage-',dir=str(releases)))
    try:
        for name,data in payload.items():
            rel=Path(*Path(name).parts[1:])
            p=stage/rel;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data);p.chmod(0o600)
        # Compile only modules explicitly signed by the offline publisher.
        for modul,cpp,so in [('PhysarumNative','physarum.cpp','physarum.so'),('PhysarumOriginal','physarum_gpu.cpp','physarum_gpu.so')]:
            if modul=='PhysarumOriginal' and os.uname().machine in ('aarch64','arm64','armv7l','armv6l'):
                continue # OpenGL 4.3 compute module is for desktop GPU.
            folder=stage/modul
            source=folder/cpp
            print('[MOPPER Plugin] Kompiliere '+modul+' ...',flush=True)
            cp=subprocess.run(['g++','-std=c++17','-O2','-fPIC','-shared',str(source),'-o',str(folder/so)],capture_output=True,text=True)
            if cp.returncode:
                raise RuntimeError('Kompilierung von '+modul+' fehlgeschlagen:\n'+cp.stderr[-1600:])
            (folder/so).chmod(0o700)
        stage.rename(target)
        # Stable symlinks ensure saved session paths survive plugin updates.
        for modul in ('PhysarumOriginal','PhysarumNative'):
            link=BASE/modul;temp=BASE/('.'+modul+'.new')
            if link.exists() and not link.is_symlink():
                raise RuntimeError('Privates Plugin-Verzeichnis blockiert: '+str(link))
            temp.unlink(missing_ok=True)
            temp.symlink_to(Path('releases')/target.name/modul)
            os.replace(temp,link)
        record=BASE/'physarum.json';tmp=BASE/'.physarum.json.new'
        tmp.write_text(json.dumps({'id':'physarum','version':ver,'installed':True})+'\n');os.replace(tmp,record)
        print('[MOPPER Plugin] Installiert:',ver, 'in',BASE)
    finally:
        if stage.exists():shutil.rmtree(stage)


# LOCAL PLUGIN WORKFLOW (no network, no catalog, no background updater)
PLUGIN_DIR=ROOT/'plugins'
PLUGIN_ID_RE=re.compile(r'^[a-z][a-z0-9_-]{1,39}$')
SAFE_ASSET_EXT={'.cfg','.glsl','.frag','.fs','.vert','.png','.jpg','.jpeg','.bmp','.webp','.txt'}

def installed_plugins():
    items=[]
    ver=installed_version()
    if ver:
        native=BASE/'PhysarumNative'
        ready=(native/'physarum.cfg').is_file() and (native/'physarum.so').is_file()
        label='Physarum GPU' if ready else 'Physarum GPU (Installation unvollständig)'
        items.append(('physarum',label,ver))
    if PLUGIN_DIR.is_dir():
        for folder in sorted(PLUGIN_DIR.iterdir()):
            if not folder.is_dir() or not PLUGIN_ID_RE.fullmatch(folder.name):continue
            mf=folder/'manifest.json'
            try:
                m=json.loads(mf.read_text())
                if not m.get('installed') and folder.name!='blobtracker':continue
                if folder.name=='physarum':continue
                items.append((folder.name,str(m.get('name') or folder.name),str(m.get('version') or 'lokal')))
            except (OSError,ValueError,TypeError): pass
    return items

def local_zip_contents(file):
    if not file.is_file() or file.stat().st_size>MAX_SIZE:
        raise RuntimeError('Plugin-Archiv fehlt oder ist zu groß (max. 200 MB).')
    with zipfile.ZipFile(file) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or len(names)>120 or 'manifest.json' not in names:
            raise RuntimeError('Archiv benötigt eine gültige manifest.json; keine doppelten Pfade.')
        meta=json.loads(z.read('manifest.json'))
        if meta.get('format')!='mapper-local-plugin-v1':
            raise RuntimeError('Unbekanntes lokales Pluginformat.')
        ident=meta.get('id','')
        if not isinstance(ident,str) or not PLUGIN_ID_RE.fullmatch(ident):
            raise RuntimeError('Ungültige Plugin-ID.')
        kind=meta.get('kind')
        if kind not in ('blobtracker','shader','depth'):
            raise RuntimeError('Plugin-Typ wird noch nicht unterstützt.')
        specs=meta.get('files',[])
        if not isinstance(specs,list) or not specs or len(specs)>100:
            raise RuntimeError('Keine oder zu viele Plugindateien.')
        expected={}
        size=0
        for spec in specs:
            if not isinstance(spec,dict):raise RuntimeError('Ungültige Dateiliste.')
            name=spec.get('path','')
            if not isinstance(name,str) or name.startswith('/') or '\\' in name or '..' in Path(name).parts:
                raise RuntimeError('Unsicherer Dateipfad.')
            if kind=='blobtracker':
                if name!='gstpmblob.cpp' and name!='README.txt':raise RuntimeError('Blobtracker-Datei nicht erlaubt: '+name)
            elif kind=='depth':
                if name not in ('depth.cpp','depth_api.h','depth_settings.h','depth_render.h','depth_ai.py','KI_Aktivieren.sh','README.txt'):
                    raise RuntimeError('Nicht erlaubte Depth-Datei: '+name)
            elif not name.startswith('modules/') or len(Path(name).parts)<3 or Path(name).suffix.lower() not in SAFE_ASSET_EXT:
                raise RuntimeError('Nicht erlaubte Shader-Datei: '+name)
            if name in expected:raise RuntimeError('Datei doppelt.')
            data=z.read(name)
            size+=len(data)
            if size>MAX_SIZE:raise RuntimeError('Entpackte Dateien zu groß.')
            if spec.get('bytes')!=len(data) or spec.get('sha256')!=hashlib.sha256(data).hexdigest():
                raise RuntimeError('Prüfsumme falsch: '+name)
            expected[name]=data
        if set(names)-{'manifest.json'}!=set(expected):
            raise RuntimeError('Unerwartete Dateien im Pluginpaket.')
        if kind=='blobtracker' and ('gstpmblob.cpp' not in expected or ident!='blobtracker'):
            raise RuntimeError('Blobtracker-Quellcode fehlt.')
        if kind=='depth' and (ident!='depth' or not {'depth.cpp','depth_api.h','depth_settings.h','depth_render.h','depth_ai.py','KI_Aktivieren.sh'}.issubset(expected)):
            raise RuntimeError('Depth-Plugin unvollständig.')
        if kind=='shader' and not any(n.endswith('.cfg') for n in expected):
            raise RuntimeError('Shader-Paket enthält keine .cfg-Datei.')
        return meta,expected

def install_local(file):
    meta,payload=local_zip_contents(file)
    ident=meta['id']
    PLUGIN_DIR.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.mapper-plugin-',dir=str(PLUGIN_DIR)))
    try:
        for name,data in payload.items():
            target=stage/name;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        if meta['kind']=='blobtracker':
            # Always compile the source from THIS ZIP, never copy an old .so.
            # This makes Blobtracker upgrades genuinely independent of MOPPER.
            cmd=['pkg-config','--cflags','--libs','opencv4','gstreamer-1.0','gstreamer-video-1.0']
            cp=subprocess.run(cmd,capture_output=True,text=True)
            if cp.returncode:
                raise RuntimeError('Blobtracker braucht OpenCV/GStreamer zum Kompilieren.\n'
                     'Unter Ubuntu: sudo apt install libopencv-dev libgstreamer1.0-dev '
                     'libgstreamer-plugins-base1.0-dev build-essential pkg-config')
            flags=cp.stdout.split()
            cp=subprocess.run(['g++','-std=c++17','-O2','-g0','-fPIC','-shared',
                str(stage/'gstpmblob.cpp'),'-o',str(stage/'libgstpmblob.so'),*flags],
                capture_output=True,text=True)
            if cp.returncode:raise RuntimeError('Blobtracker konnte nicht kompiliert werden:\n'+cp.stderr[-1800:])
        if meta['kind']=='depth':
            cp=subprocess.run(['g++','-std=c++17','-O2','-g0','-fPIC','-shared','-pthread',
                str(stage/'depth.cpp'),'-o',str(stage/'libpmdepth.so')],capture_output=True,text=True)
            if cp.returncode:raise RuntimeError('Depth konnte nicht kompiliert werden:\n'+cp.stderr[-1800:])
        # Compile declarative UI metadata once, never invoke Python during rendering.
        if meta['kind']=='blobtracker':
            from plugin_controls import runtime_schema
            schema=runtime_schema(meta)
            if schema is not None:
                (stage/'controls.v1').write_text(schema,encoding='utf-8')
        meta['installed']=True
        (stage/'manifest.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
        dest=PLUGIN_DIR/ident
        # Never overwrite the active directory in place. Keep the previous installation
        # until the new one has been validated and compiled successfully.
        old=PLUGIN_DIR/('.'+ident+'.backup')
        if old.exists():shutil.rmtree(old)
        if dest.exists():dest.rename(old)
        try:stage.rename(dest)
        except Exception:
            if old.exists():old.rename(dest)
            raise
        if old.exists():shutil.rmtree(old)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return meta.get('name',ident)

def remove_local(ident):
    if ident=='physarum':
        # Do not touch archived releases used by older sessions. Remove active links only.
        for name in ('PhysarumOriginal','PhysarumNative'):
            link=BASE/name
            if link.is_symlink():link.unlink()
        (BASE/'physarum.json').unlink(missing_ok=True)
    else:
        if not PLUGIN_ID_RE.fullmatch(ident):raise RuntimeError('Ungültige Plugin-ID.')
        p=PLUGIN_DIR/ident
        if p.is_symlink():raise RuntimeError('Pluginpfad ist ein Symlink.')
        if p.exists():shutil.rmtree(p)

def install_any(file):
    with zipfile.ZipFile(file) as z:
        if 'manifest.json' not in z.namelist():raise RuntimeError('Plugin hat keine manifest.json.')
        meta=json.loads(z.read('manifest.json'))
    if meta.get('format')=='mapper-private-plugin-v1':
        install(file) # Existing Ed25519 verification remains mandatory for Physarum.
        return 'Physarum'
    if meta.get('format')=='mapper-local-plugin-v1':
        return install_local(file)
    raise RuntimeError('Unbekanntes Pluginformat.')

def zenity_value(args):
    """Return requested text or None when cancelled. No shell, no secret in argv."""
    cp=subprocess.run(['zenity',*args],capture_output=True,text=True)
    return cp.stdout.strip() if cp.returncode==0 else None

def install_gui_zip(file):
    with zipfile.ZipFile(file) as z:
        meta=json.loads(z.read('manifest.json'))
    if meta.get('format')=='mapper-local-plugin-v1' and meta.get('kind') in ('blobtracker','shader','depth'):
        desc=('Blobtracker enthält nativen C++-Code, der auf diesem Rechner kompiliert und ausgeführt wird.'
              if meta.get('kind')=='blobtracker' else
              'Depth enthält nativen C++-Code, der lokal kompiliert wird. KI wird separat installiert.' if meta.get('kind')=='depth' else
              'Shader-Plugins können GPU-Code ausführen.')
        if subprocess.run(['zenity','--question','--title=MOPPER · Plugin-Vertrauen',
               '--width=520','--text='+desc+'\nNur installieren, wenn du dieser Quelle vertraust?'],check=False).returncode:
            return False
    return install_any(Path(file))

def gui_online():
    """Explicit download from a private HTTPS directory; Basic Auth not persisted."""
    server, stored_user = plugin_online.load_settings()
    chosen = zenity_value(['--entry','--title=MOPPER · Online-Plugins',
          '--width=680','--text=HTTPS-Adresse des geschützten Pluginordners:',
          '--entry-text='+server])
    if chosen is None:return
    server = plugin_online.base_url(chosen)
    # Zenity --password --username masks the password and returns user|pass.
    # Credentials are never used as process arguments or written to a config.
    credentials = zenity_value(['--password','--username',
                                '--title=MOPPER · Pluginserver-Zugang'])
    if credentials is None:return
    if '|' not in credentials:
        raise RuntimeError('Die Zugangsdaten wurden nicht korrekt eingegeben.')
    username,password=credentials.split('|',1)
    # When a server requires no password, the dialog can be left empty.
    if not username and not password:
        username=stored_user
    listing=plugin_online.list_plugins(server,username,password)
    plugin_online.save_settings(server,username)
    if not listing:
        gui_msg('Auf dem Server liegen noch keine Plugin-ZIPs.')
        return
    args=['zenity','--list','--title=MOPPER · Online-Plugins',
          '--width=710','--height=390','--text=Plugin auswählen (nur manueller Download)',
          '--column=Datei','--column=Größe (MiB)']
    for item in listing:
        args.extend((item['file'],f"{item['bytes']/1048576:.1f}"))
    picked=zenity_value(args)
    if not picked:return
    picked=picked.split('|')[0]
    entry=next((x for x in listing if x['file']==picked),None)
    if entry is None:raise RuntimeError('Plugin wurde nicht in der Serverliste gefunden.')
    package=plugin_online.download_plugin(server,entry,username,password)
    # Temporary ZIP never stored in the project/session folder.
    with tempfile.TemporaryDirectory(prefix='mapper-online-plugin-') as d:
        p=Path(d)/picked
        p.write_bytes(package)
        installed=install_gui_zip(p) # same signature & archive checks as local path
    if installed:gui_msg(str(installed)+' installiert. MOPPER bitte neu starten.')

def gui():
    if not shutil.which('zenity'):
        raise RuntimeError('Zenity wird für die Pluginverwaltung benötigt.')
    while True:
        rows=['LOKAL INSTALLIEREN','Plugin-ZIP auf diesem Rechner auswählen',
              'ONLINE LADEN','Plugin vom HTTPS-Server laden (mit Passwort)',
              'INSTALLIERT','Installierte Plugins anzeigen',
              'ENTFERNEN','Ein Plugin entfernen',
              'SCHLIESSEN','Zurück zu MOPPER']
        cp=subprocess.run(['zenity','--list','--title=MOPPER · Plugins','--width=680','--height=390',
                           '--text=Plugins · lokal oder direkt vom geschützten Server installieren',
                           '--column=Aktion','--column=Beschreibung',*rows],capture_output=True,text=True)
        if cp.returncode:return
        choice=cp.stdout.strip().split('|')[0]
        if choice in ('LOKAL INSTALLIEREN','INSTALLIEREN'):
            f=choose()
            if not f:continue
            name=install_gui_zip(f)
            if name:gui_msg(str(name)+' installiert. MOPPER bitte neu starten.')
        elif choice=='ONLINE LADEN':gui_online()
        elif choice=='INSTALLIERT':
            lines=installed_plugins()
            msg='\n'.join(f'{n}: {v}' for _,n,v in lines) if lines else 'Keine Plugins installiert.'
            gui_msg(msg)
        elif choice=='ENTFERNEN':
            available=installed_plugins()
            if not available:gui_msg('Keine Plugins installiert.');continue
            pick=subprocess.run(['zenity','--list','--title=Plugin entfernen','--width=570',
                '--text=Gespeicherte Sessions können auf dieses Plugin verweisen.',
                '--column=ID','--column=Plugin',*(value for x in available for value in (x[0],x[1]))],capture_output=True,text=True)
            ident=pick.stdout.strip().split('|')[0]
            if not ident:continue
            if subprocess.run(['zenity','--question','--title=Plugin entfernen',
                   '--text='+f'{ident} wirklich entfernen? MOPPER vorher schließen.'],check=False).returncode:continue
            remove_local(ident);gui_msg(ident+' entfernt. MOPPER bitte neu starten.')
        else:return

def main():
    import argparse
    parser=argparse.ArgumentParser(description='MOPPER lokale/Online-Pluginverwaltung')
    parser.add_argument('command',choices=['gui','online','install','status','list','remove'])
    parser.add_argument('file',nargs='?')
    a=parser.parse_args()
    try:
        if a.command=='gui':gui()
        elif a.command=='online':gui_online()
        elif a.command in ('list','status'):
            for ident,name,version in installed_plugins():print(f'{ident}\t{name}\t{version}')
        elif a.command=='install':
            if not a.file:raise RuntimeError('Plugin-ZIP als Pfad fehlt.')
            print('Installiert:',install_any(Path(a.file)))
        elif a.command=='remove':
            if not a.file:raise RuntimeError('Plugin-ID fehlt.')
            remove_local(a.file)
        return 0
    except Exception as exc:
        gui_msg('Fehler: '+str(exc),'error')
        return 1
if __name__=='__main__':sys.exit(main())

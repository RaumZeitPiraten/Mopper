import os, sys, json, tempfile, subprocess
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
import project_storage as ps
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td);home=tmp/'home';home.mkdir()
    os.environ['HOME']=str(home);os.environ['XDG_DATA_HOME']=str(home/'data');os.environ['XDG_CACHE_HOME']=str(home/'cache');os.environ['XDG_CONFIG_HOME']=str(home/'conf')
    source=home/'data/mapper';dest=tmp/'external project';dest.mkdir()
    sess=source/'sessions';sess.mkdir(parents=True)
    legacy=home/'.local/share/MAPPER/remote-uploads';legacy.mkdir(parents=True)
    cache=home/'cache/mapper/media-proxies/480p';cache.mkdir(parents=True)
    new=source/'remote-uploads';new.mkdir()
    old=legacy/'old.mp4';old.write_bytes(b'original')
    proxy=cache/'p.mp4';proxy.write_bytes(b'proxy')
    recent=new/'new.png';recent.write_bytes(b'image')
    external=tmp/'external.mp4';external.write_bytes(b'external')
    text='pimapper-state v19\n'+''.join(f'L "{p}" 123\n' for p in (old,proxy,recent,external))
    state=sess/'Test.mapper';state.write_text(text)
    sidecar=sess/'Test.mapper.proxy.json';sidecar.write_text(json.dumps({'sources':{str(proxy):str(old)}}))
    mask=sess/'Test.mapper.paint-1.bmp';mask.write_bytes(b'mask')
    (sess/'backups').mkdir();(sess/'backups/Test-backup.mapper').write_text(text)
    ps.prepare(source,dest,'Test',copy=True,legacy=True)
    assert (dest/ps.MARKER).is_file() and (dest/'.active-session').read_text()=='Test\n'
    rewritten=(dest/'sessions/Test.mapper').read_text()
    assert str(dest/'remote-uploads/legacy-uploads/old.mp4') in rewritten
    assert str(dest/'media-proxies/legacy-cache/480p/p.mp4') in rewritten
    assert str(dest/'remote-uploads/new.png') in rewritten and str(external) in rewritten
    assert (dest/'sessions/Test.mapper.paint-1.bmp').read_bytes()==b'mask'
    assert (dest/'sessions/backups/Test-backup.mapper').read_text()==rewritten
    assert state.read_text()==text and old.read_bytes()==b'original' and proxy.read_bytes()==b'proxy'
    j=json.loads((dest/'sessions/Test.mapper.proxy.json').read_text())
    assert j['sources'][str(dest/'media-proxies/legacy-cache/480p/p.mp4')]==str(dest/'remote-uploads/legacy-uploads/old.mp4')
    try:ps.prepare(source,dest,'Test',copy=True,legacy=True);raise AssertionError('must not overwrite')
    except ValueError:pass
    empty=tmp/'empty';empty.mkdir();ps.prepare(source,empty,'Test')
    assert not list((empty/'sessions').iterdir())
    # Actual native manager loads configured folder and the active name.
    cpp=tmp/'test.cpp';cpp.write_text(r'''
#include "pm_sessions.h"
#include <cassert>
#include <iostream>
int main(int argc,char** argv){
    assert(pm_project::effective_fps(-1,true)==30);
    assert(pm_project::effective_fps(-1,false)==60);
    assert(pm_project::effective_fps(0,false)==0);
    assert(pm_project::save_setting("fps-cap","30"));
    assert(pm_project::fps_mode()==30);
    assert(pm_project::set_root(argv[1]));
    {pm_sessions::Manager m;assert(m.initialize("/nonexistent"));assert(m.active_name=="Test");assert(m.project_root==argv[1]);assert(m.current_path().filename()=="Test.mapper");}
    assert(pm_project::set_root(argv[2]));
    {pm_sessions::Manager m;assert(m.initialize("/nonexistent"));assert(m.active_name=="Standard");}
    std::filesystem::remove(std::filesystem::path(argv[2])/pm_project::marker);
    {pm_sessions::Manager m;assert(!m.initialize("/nonexistent"));}
    std::cout<<"Project selection, per-folder sessions, missing mount rejection, FPS settings OK\n";
}
''')
    exe=tmp/'test';subprocess.run(['g++','-std=c++17','-I',str(base),str(cpp),'-o',str(exe)],check=True)
    subprocess.run([str(exe),str(dest),str(empty)],check=True)
print('Migration, proxy sidecars, masks, backups, original preservation and collision rejection OK')

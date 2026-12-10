#!/usr/bin/env python3
"""Run with python3 tests/test_media_auto.py (ffmpeg + ffprobe required)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media_optimizer as opt

def main():
    dims = (1920,1080,25,'h264','yuv420p',True)
    assert opt.auto_target((640,360),dims)==(800,450)
    assert opt.auto_target((1920,1080),dims)=='original'
    assert opt.auto_target((1920,1080),(1920,1080,60,'h264','yuv420p',True),25)==(1920,1080)
    assert opt.auto_target((240,135),dims,25)==(320,180)
    assert opt.auto_target((1920,1080),(1920,1080,25,'hevc','yuv420p',True),25)==(1920,1080)
    assert opt.auto_target(None,dims)=='original'
    assert opt.auto_target((100,100),(*dims[:5],False))=='original'
    assert opt.parse_geometry('1,2;0,0',2)==[(1,2),None]
    assert opt.parse_geometry('1,2',2)==[None,None]
    with tempfile.TemporaryDirectory() as td:
        directory=Path(td); env={**os.environ,'XDG_CACHE_HOME':str(directory/'cache')}
        src=directory/'source.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1920x1080:rate=30','-t','1','-c:v','libx264','-threads','2','-preset','ultrafast','-pix_fmt','yuv420p',str(src)],check=True)
        # Same source used in two mappings. Use maximum, not sum or first.
        old=directory/'Scene.mapper'; text=f'pimapper-state v19\nC 6000 3000\nW 0 0 0 -1 0 0 1\nL "{src}" 0 0 640 0 640 360 0 360\nY 1 0 0 1 0 1 1 0 1\nL "{src}" 0 0 320 0 320 180 0 180\nD 2 1\n';old.write_text(text)
        def run(name,geometry,mode='auto'):
            p=subprocess.run([sys.executable,str(Path(opt.__file__)), '--session',str(directory/(name+'.mapper')), '--name',name,'--mode',mode,'--geometry',geometry],env=env,check=True,capture_output=True,text=True)
            print(p.stdout)
            return p.stdout.rsplit('MAPPER_OUTPUT_SESSION=',1)[1].strip()
        def refs(name):
            return [Path(m.group(2)) for line in (directory/(name+'.mapper')).read_text().splitlines() if (m:=opt.LAYER.fullmatch(line))]
        name=run('Scene','640,360;320,180');assert name=='Scene-auto'
        a,b=refs(name);assert a==b and a!=src and opt.info(a)[:3]==(800,450,30.)
        def frames(path):
            return json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=nb_read_frames,duration','-of','json',str(path)]))['streams'][0]
        assert frames(src)==frames(a)
        name2=run(name,'1920,1080;320,180');assert name2=='Scene-auto-2' and refs(name2)==[src,src]
        assert old.read_text()==text and refs(name)==[a,a]
        name3=run(name2,'640,360;320,180');assert name3==name and refs(name3)==[a,a]
        name4=run(name3,'640,360;0,0');assert refs(name4)==[src,src]
        original=run(name4,'','original');assert refs(original)==[src,src]
        # Every non-source line preserved exactly, incl. geometry/stack state.
        assert (directory/(name3+'.mapper')).read_text().replace(str(a),str(src))==text
        assert old.read_text()==text
    print('AUTO integration: geometry, 30fps/30 frames, cache, upgrade, fallback, originals OK')
if __name__=='__main__':main()

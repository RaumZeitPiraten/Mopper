#!/usr/bin/env python3
import json, os, signal, subprocess, sys, tempfile, time, shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import media_optimizer as opt

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); cache=root/'cache'; env={**os.environ,'XDG_CACHE_HOME':str(cache)}
        a=root/'a.mp4'; b=root/'b.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=960x540:rate=25','-t','2','-c:v','libx264','-threads','2','-preset','ultrafast','-pix_fmt','yuv420p',str(a)],check=True)
        shutil.copyfile(a,b)
        orig=root/'Scene.mapper'; orig.write_text(f'pimapper-state v19\nL "{a}" one\nL "{a}" two\nL "{b}" three\n')
        def args(name,geometry,selected):
            return [sys.executable,str(Path(opt.__file__)),'--session',str(root/(name+'.mapper')),'--name',name,'--mode','auto','--geometry',geometry,'--selected',str(selected)]
        def run(name,geometry,selected):
            p=subprocess.run(args(name,geometry,selected),env=env,capture_output=True,text=True,check=True)
            return p.stdout.rsplit('MAPPER_OUTPUT_SESSION=',1)[1].strip()
        def paths(name):
            return [Path(m.group(2)) for line in (root/(name+'.mapper')).read_text().splitlines() if (m:=opt.LAYER.fullmatch(line))]
        n=run('Scene','240,130;320,180;240,130',a); aa,aa2,bb=paths(n)
        assert aa==aa2 and aa!=a and bb==b and opt.info(aa)[:2]==(480,270)
        n2=run(n,'240,130;320,180;240,130',b); a2,a22,b2=paths(n2)
        assert a2==a22==aa and b2!=b
        meta=json.loads((root/(n2+'.mapper.proxy.json')).read_text()); assert meta['sources'][str(aa)]==str(a) and meta['sources'][str(b2)]==str(b)
        n3=run(n2,'960,540;320,180;240,130',aa); assert paths(n3)==[a,a,b2]
        assert paths('Scene')==[a,a,b]
        # Slow a real encoder so SIGTERM arrives during transcode; verify group cancellation and cleanup.
        slow=root/'slow';slow.mkdir(); ffmpeg=shutil.which('ffmpeg'); wrapper=slow/'ffmpeg'; wrapper.write_text(f'#!/bin/bash\nexec {ffmpeg} -re "$@"\n');wrapper.chmod(0o755)
        c=root/'c.mp4';shutil.copyfile(a,c); (root/'Cancel.mapper').write_text(f'L "{c}" sample\n')
        with subprocess.Popen(args('Cancel','150,100',c),env={**env,'PATH':str(slow)+':'+env['PATH']},start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc:
            deadline=time.monotonic()+8
            while time.monotonic()<deadline and not list(cache.rglob('*.partial.mp4')) and proc.poll() is None:time.sleep(.02)
            assert list(cache.rglob('*.partial.mp4')), 'encoder did not start in time'
            os.killpg(proc.pid,signal.SIGTERM)
            log,_=proc.communicate(timeout=5)
            assert proc.returncode!=0,log
        assert not list(cache.rglob('*.partial.mp4'))
        assert not (root/'Cancel-auto.mapper').exists()
        print('Single source: all instances, other proxies preserved, original recovery OK; cancel: child group and partial cache cleanup OK')
if __name__=='__main__':main()

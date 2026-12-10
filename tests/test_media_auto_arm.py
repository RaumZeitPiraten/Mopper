"""Real ffmpeg integration; simulate ARM selection on any development host."""
import os, sys, tempfile, subprocess, json, shutil, runpy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import media_optimizer as opt
with tempfile.TemporaryDirectory() as td:
    root=Path(td); src=root/'A.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1920x1080:rate=60','-t','0.6','-c:v','libx264','-threads','2','-preset','ultrafast','-pix_fmt','yuv420p',str(src)],check=True)
    paths=[src]+[root/f'{n}.mp4' for n in 'BCD']
    for p in paths[1:]:shutil.copyfile(src,p)
    original=root/'Scene.mapper'; original.write_text(''.join(f'L "{p}" 0\n' for p in paths))
    with patch('platform.machine',return_value='aarch64'), patch.dict(os.environ,{'XDG_CACHE_HOME':str(root/'cache')}), patch.object(sys,'argv',[str(opt.__file__),'--session',str(original),'--name','Scene','--mode','auto','--geometry','340,191;240,135;240,135;340,191']):
        assert opt.main()==0
    proxy_paths=[Path(m.group(2)) for line in (root/'Scene-auto.mapper').read_text().splitlines() if (m:=opt.LAYER.fullmatch(line))]
    assert len(proxy_paths)==4
    for p,dim in zip(proxy_paths,[(448,252),(320,180),(320,180),(448,252)]):
        d=opt.info(p); assert d[:2]==dim and d[2]<=25.01 and d[3:5]==('h264','yuv420p'),d
        assert abs(opt.video_duration(p)-opt.video_duration(src))<=.05
    assert all(p.is_file() for p in paths)
    with patch('platform.machine',return_value='aarch64'), patch.dict(os.environ,{'XDG_CACHE_HOME':str(root/'cache')}), patch.object(sys,'argv',[str(opt.__file__),'--session',str(root/'Scene-auto.mapper'),'--name','Scene-auto','--mode','auto','--geometry','340,191;240,135;240,135;340,191']):
        assert opt.main()==0
    assert not (root/'Scene-auto-2.mapper').exists()
print('Four FHD/60 sources, ARM proxy size, 25fps, duration and no-op cache verified')

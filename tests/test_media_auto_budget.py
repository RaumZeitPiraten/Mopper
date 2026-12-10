"""Regression: unknown/excessive geometry must not leave four FHD videos on ARM."""
import os, sys, tempfile, subprocess, shutil
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import media_optimizer as opt
dims=(1920,1080,25.,'h264','yuv420p',True)
assert opt.auto_target(None,dims,25,(640,480))==(640,360)
assert opt.auto_target((5000,3000),dims,25,(640,480))==(640,360)
assert opt.auto_target(None,(1080,1920,*dims[2:]),25,(640,480))==(360,640)
assert opt.auto_target((220,120),dims,25,(640,480))==(288,162)
assert opt.auto_target(None,dims,25,None)=='original'
assert opt.auto_target(None,(*dims[:5],False),25,(640,480))=='original'
with tempfile.TemporaryDirectory() as td:
    root=Path(td); src=root/'one.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1920x1080:rate=30','-t','0.8','-c:v','libx264','-threads','2','-preset','ultrafast','-pix_fmt','yuv420p',str(src)],check=True)
    paths=[src]+[root/f'{n}.mp4' for n in '234']
    for p in paths[1:]:shutil.copyfile(src,p)
    original=root/'Test.mapper'; old='pimapper-state v19\nW 0 1 1 -1 0 0 1\n'+''.join(f'L "{p}" transform\n' for p in paths)
    original.write_text(old)
    def run(name):
        with patch('platform.machine',return_value='aarch64'),patch.dict(os.environ,{'XDG_CACHE_HOME':str(root/'cache')}),patch.object(sys,'argv',[str(opt.__file__),'--session',str(root/(name+'.mapper')),'--name',name,'--mode','auto','--geometry','0,0;3000,2000;220,120;0,0','--streams','4']):
            assert opt.main()==0
    run('Test')
    derived=root/'Test-auto.mapper'
    result=[Path(m.group(2)) for l in derived.read_text().splitlines() if (m:=opt.LAYER.fullmatch(l))]
    assert len(result)==4 and original.read_text()==old
    for f,expected in zip(result,[(640,360),(640,360),(288,162),(640,360)]):
        d=opt.info(f);assert d[:2]==expected and d[2]<=25.01 and d[3:5]==('h264','yuv420p'),d
    assert all(p.is_file() for p in paths)
    assert all(f!=p for f,p in zip(result,paths))
    run('Test-auto')
    assert not (root/'Test-auto-2.mapper').exists()
print('ARM budget: 4 FHD streams, missing/oversized geometry, portrait dimensions, preserved originals and cache OK')

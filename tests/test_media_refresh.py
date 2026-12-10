"""New upload in an already active 480p/720p/AUTO session, no overwrite."""
import tempfile,subprocess,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
 p=Path(d)
 def video(path):
  subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=1440x810:rate=25','-t','0.4','-c:v','libx264','-threads','2','-preset','ultrafast','-pix_fmt','yuv420p',str(path)],check=True)
 a=p/'a.mp4';b=p/'new.mp4';video(a);video(b)
 def session(name,*paths):
  f=p/(name+'.mapper')
  f.write_text('pimapper-state v19\n'+''.join(f'L "{x}" 0 0 640 0 640 360 0 360\n' for x in paths)+'TL_MARK 1 7 0.1 1 1 4\n')
  return f
 def run(name,mode,refresh=False,geometry=''):
  cmd=[sys.executable,str(root/'media_optimizer.py'),'--session',str(p/(name+'.mapper')),'--name',name,'--project-dir',d,'--mode',mode,'--geometry',geometry]+(['--refresh'] if refresh else [])
  result=subprocess.run(cmd,capture_output=True,text=True,check=True)
  return result.stdout.rsplit('MAPPER_OUTPUT_SESSION=',1)[1].strip()
 for mode in ('480','720','auto'):
  base='scene'+mode
  session(base,a)
  active=run(base,mode,geometry='200,120')
  assert active!=base
  activefile=p/(active+'.mapper')
  with activefile.open('a') as f:f.write(f'L "{b}" 0 0 640 0 640 360 0 360\n')
  before=activefile.read_text()
  # 720 compliant clip may intentionally remain original, use HEVC/RGB instead? test actual 720 profile with larger source.
  derived=run(active,mode,True,'200,120;200,120')
  assert derived!=active and activefile.read_text()==before
  new=(p/(derived+'.mapper')).read_text();assert 'TL_MARK 1 7 0.1 1 1 4' in new
  assert str(b) not in new and '/media-proxies/' in new
  assert run(derived,mode,True,'200,120;200,120')==derived
print('Active-profile refresh: new upload converted, old session untouched, marker retained, cache/no-op OK')

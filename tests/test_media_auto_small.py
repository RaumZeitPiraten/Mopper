import sys,tempfile,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import media_optimizer as m
with tempfile.TemporaryDirectory() as td:
    root=Path(td); src=root/"portrait.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=1080x1920:rate=30:duration=1","-f","lavfi","-i","sine=frequency=440:duration=2","-c:v","libx264","-threads","2","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac",str(src)],check=True)
    dims=m.info(src); assert dims[5]
    target=m.auto_target((100,170),dims,25,(640,480));assert target==(126,224),target
    proxy=m.make_proxy(src,target,0,1,25,root); assert proxy!=src
    actual=m.info(proxy);assert actual[:2]==target and actual[2]<=25.01,actual
    assert abs(m.video_duration(src)-m.video_duration(proxy))<=.05
    assert src.exists()
    assert m.make_proxy(src,target,0,1,25,root)==proxy
print("Small portrait proxy, audio longer than video, actual dimensions, FPS and cache OK")

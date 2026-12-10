#!/usr/bin/env python3
"""Local FFmpeg preview test, no SDK required."""
import pathlib, sys, subprocess, tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from video_preview import find_frame, score, W, H
assert score(bytes(W*H)) == 0
assert score(bytes([100])*(W*H)) > 0
with tempfile.TemporaryDirectory() as tmp:
    video=str(pathlib.Path(tmp)/'video with spaces.mp4')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-f','lavfi','-i','color=black:s=320x240:r=25:d=1','-f','lavfi','-i','testsrc2=s=320x240:r=25:d=2','-f','lavfi','-i','color=black:s=320x240:r=25:d=1','-filter_complex','[0:v][1:v][2:v]concat=n=3:v=1:a=0','-c:v','libx264','-threads','1',video],check=True)
    assert 1 < find_frame(video,0,4) < 3
    assert 1.3 <= find_frame(video,1.3,2.2) < 2.2
    try:find_frame(video,0,.8)
    except ValueError:pass
    else:raise AssertionError('black-only trim should not produce a preview')
print('Preview sampling, trim, black-only and local paths: OK')

#!/usr/bin/env python3
"""Find a useful mapping frame, using small grayscale samples and bounded work."""
import math
import os
import subprocess
import sys
import time

W, H = 96, 64


def score(frame):
    if len(frame) != W * H:
        return -1.0
    n = len(frame)
    # Avoid letting one bright pixel or a full white flash win over content.
    coverage = sum(min(1., max(0., (p - 12) / 60.)) for p in frame) / n
    mean = sum(frame) / n / 255.
    edges = (sum(abs(frame[i] - frame[i-1]) for i in range(n) if i % W) +
             sum(abs(frame[i] - frame[i-W]) for i in range(W, n))) / (2*n*255.)
    # Both large illuminated shapes and detailed darker images can score well.
    return 0.65*coverage + 0.18*mean + 1.15*edges


def find_frame(path, start, end):
    if not os.path.isfile(path) or not all(map(math.isfinite, (start, end))) or end <= start:
        raise ValueError('invalid source or range')
    deadline = time.monotonic() + 35
    best = None
    seen = set()

    def sample(t):
        nonlocal best
        t = round(max(start, min(end - min(.002, (end-start)/10), t)), 4)
        if t in seen or time.monotonic() >= deadline:
            return
        seen.add(t)
        cmd = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-threads', '1',
               '-ss', str(t), '-i', path, '-map', '0:v:0', '-an', '-sn', '-dn',
               '-filter_threads', '1', '-vf', f'scale={W}:{H}:flags=area,format=gray',
               '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1']
        try:
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               timeout=max(.1, min(5, deadline-time.monotonic())))
        except subprocess.TimeoutExpired:
            return
        if p.returncode != 0:
            return
        s = score(p.stdout)
        if s >= 0 and (best is None or s > best[0]):
            best = (s, t)

    step = (end-start)/24
    # Interleave the sample order so a slow file is still covered broadly.
    for i in (11, 5, 17, 2, 8, 14, 20, 0, 3, 6, 9, 12, 15, 18, 21, 23, 1, 4, 7, 10, 13, 16, 19, 22):
        sample(start+(i+.5)*step)
    if best is not None:
        center = best[1]
        for off in (-.4, -.2, .2, .4):
            sample(center + step*off)
    if best is None or best[0] < .012:
        raise ValueError('no useful non-black frame')
    return best[1]


if __name__ == '__main__':
    try:
        print(f'{find_frame(sys.argv[1], float(sys.argv[2]), float(sys.argv[3])):.6f}', flush=True)
    except (OSError, ValueError, IndexError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)

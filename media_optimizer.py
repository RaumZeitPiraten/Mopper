#!/usr/bin/env python3
"""MAPPER LITE 1.3.27: prepare an independent, reversibly managed proxy session.

Called from SYSTEM > MEDIEN in MAPPER. Never replaces originals or the user's
source session. Requires ffmpeg/ffprobe only when a proxy must be generated.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
import platform
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
from fractions import Fraction

VIDEO_EXT = {'.mp4', '.mov', '.mkv', '.m4v', '.avi', '.webm', '.mts', '.m2ts'}
LAYER = re.compile(r'^(L\s+)"([^"]+)"(.*)$')
PROFILE = {'480': (640, 480), '720': (1280, 720), '1080': (1920, 1080)}
OPTIMIZER_REV = 'pi4-proxy-v1'  # legacy session ownership, unchanged
AUTO_REV = 'geometry-auto-v4'


def info(path: Path):
    try:
        streams = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,avg_frame_rate,codec_name,pix_fmt,sample_aspect_ratio,color_transfer:stream_tags=rotate:stream_side_data=rotation',
            '-of', 'json', str(path)], stderr=subprocess.PIPE, timeout=30))['streams']
        stream = streams[0]
        f = float(Fraction(stream.get('avg_frame_rate', '25/1')))
        if not 1 <= f <= 240: f = 25.
        # AUTO only handles ordinary SDR square-pixel, unrotated video.
        # Other formats are left original rather than silently changing their appearance.
        safe = (stream.get('sample_aspect_ratio') in (None, '1:1', 'N/A', '0:1')
                and stream.get('pix_fmt') in ('yuv420p', 'yuv422p', 'yuv444p', 'yuv440p', 'nv12', 'nv21',
                                          'yuvj420p', 'yuvj422p', 'yuvj444p', 'yuvj440p', 'rgb24', 'bgr24', 'gbrp')
                and stream.get('color_transfer') not in ('smpte2084', 'arib-std-b67')
                and not stream.get('tags', {}).get('rotate')
                and not any('rotation' in entry for entry in stream.get('side_data_list', [])))
        return int(stream['width']), int(stream['height']), f, stream.get('codec_name'), stream.get('pix_fmt'), safe
    except (OSError, IndexError, KeyError, ValueError, ZeroDivisionError, subprocess.SubprocessError) as exc:
        print(f'[MEDIEN] WARNUNG: Videodaten unlesbar: {path}: {exc}', flush=True)
        return None


def parse_geometry(raw: str, expected: int):
    """A positional snapshot tied to exact L-record order; fail open on mismatch."""
    if not raw:
        return [None] * expected
    try:
        values = [tuple(map(int, entry.split(','))) for entry in raw.split(';')]
        if len(values) != expected or any(len(v) != 2 or not all(0 <= x <= 32768 for x in v) for v in values):
            raise ValueError('geometry count or bounds')
        return [v if min(v) > 0 else None for v in values]
    except (ValueError, TypeError):
        print('[MEDIEN] WARNUNG: Geometrie unklar; AUTO nutzt ggf. ARM-Leistungsgrenze.', flush=True)
        return [None] * expected


def auto_target(demand, dimensions, fps_cap=None, budget=None):
    """Geometry is a quality target; on ARM multi-video the decode budget
    is a hard ceiling. Unknown geometry uses that ceiling, not a 1080p original.
    Unsupported formats retain the original and are explicitly diagnosed."""
    if not dimensions[5]:
        return 'original'
    w, h = dimensions[:2]
    if min(w, h) < 2 or (demand is None and budget is None):
        return 'original'
    if demand is None:
        scale = 1.
    else:
        scale = max(1.25 * demand[0] / w, 1.25 * demand[1] / h,
                    (160 if budget else 320) / max(w, h), (96 if budget else 128) / min(w, h))
        tier = 32 if budget else 160
        scale = min(1., math.ceil(max(w, h) * scale / tier) * tier / max(w,h))
    # Exactly the tested 480p profile bounding box for 3+ streams.
    # Respect orientation for performance budget (portrait sources too).
    limited = False
    if budget:
        bw, bh = budget if w >= h else budget[::-1]
        ceiling = min(bw / w, bh / h)
        limited = ceiling < scale
        scale = min(scale, ceiling)
    reencode = bool(fps_cap and (dimensions[2] > fps_cap + .01 or dimensions[3:5] != ('h264', 'yuv420p')))
    if scale >= .9 and not budget:
        return (w-w%2,h-h%2) if reencode else 'original'
    # Round down when budget binds so even odd source sizes cannot exceed it.
    rounding = math.floor if limited else math.ceil
    tw, th = min(w-w%2,max(2, rounding(w * scale / 2 + (1e-7 if limited else -1e-7)) * 2)), min(h-h%2,max(2, rounding(h * scale / 2 + (1e-7 if limited else -1e-7)) * 2))
    if tw >= w and th >= h and not reencode:
        return 'original'
    if tw * th >= .85 * w * h and not reencode and not budget:
        return 'original'
    return tw, th


def report_progress(index: int, total: int, ratio: float, phase: str, filename: str = ''):
    """Machine-readable, line-buffered updates for MAPPER's in-app progress bar.

    The overall bar measures completed media files plus the current encode.
    Only files actually requiring transcoding invoke ffmpeg; cached media
    completes immediately.  A fraction is never treated as success until the
    encoded file has been atomically moved into the cache.
    """
    total = max(1, total)
    ratio = min(1., max(0., ratio))
    overall = min(100, max(0, int(100 * (index + ratio) / total)))
    label = str(filename).replace('\t', ' ').replace('\n', ' ').replace('\r', ' ')[:90]
    print(f'MAPPER_PROGRESS\t{overall}\t{index+1}\t{total}\t{phase}\t{label}', flush=True)


def video_duration(path: Path):
    try:
        raw = subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(path)
        ], timeout=30, stderr=subprocess.DEVNULL)
        duration = float(raw.decode('ascii', errors='replace').strip())
        return duration if 0 < duration < 24 * 3600 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def parse_ffmpeg_time(value):
    try:
        hrs, mins, secs = value.split(':')
        return int(hrs) * 3600 + int(mins) * 60 + float(secs)
    except (ValueError, AttributeError):
        return None


def make_proxy(path: Path, profile: str, index: int, total: int, fps_cap=None, project_dir=None):
    report_progress(index,total,0.,'PRUEFEN',path.name)
    if profile == 'original': return path
    details = info(path)
    if details is None: return path  # graceful fallback to unmodified file
    w, h, fps, codec, pixfmt = details[:5]
    auto = isinstance(profile, tuple)
    mw, mh = profile if auto else PROFILE[profile]
    # Do not upscale or re-encode already compliant H.264 files; preserve
    # original quality and avoid duplicate downloads or fragile transcoding.
    if w <= mw and h <= mh and codec == 'h264' and pixfmt == 'yuv420p' and (fps <= (fps_cap or 240) + .01 if auto else fps <= 30):
        print(f'[MEDIEN] Original ist bereits geeignet ({w}x{h}, {fps:.1f} FPS): {path.name}', flush=True)
        return path
    # Reuse valid files from the user's earlier 1.3.26 performance experiment,
    # avoiding a needless second transcoding run on the Raspberry Pi 4.
    if profile == '480' and project_dir is None:
        legacy_name = path.stem + '-' + hashlib.sha256(str(path).encode('utf-8')).hexdigest()[:10] + '.mp4'
        legacy = Path(os.getenv('XDG_CACHE_HOME') or Path.home() / '.cache') / 'mapper' / 'performance-proxies' / '480p' / legacy_name
        if legacy.is_file() and legacy.stat().st_mtime_ns >= path.stat().st_mtime_ns:
            ld = info(legacy)
            if ld and ld[0] <= mw and ld[1] <= mh and ld[2] <= 25.01 and ld[3] == 'h264' and ld[4] == 'yuv420p':
                print(f'[MEDIEN] Vorhandenen 480p-Test-Proxy wiederverwenden: {legacy.name}', flush=True)
                return legacy
    cache = (Path(project_dir) if project_dir is not None else Path(os.getenv('XDG_CACHE_HOME') or Path.home()/'.cache')/'mapper') / 'media-proxies' / (f'auto-{mw}x{mh}-fps{fps_cap or "source"}' if auto else profile + 'p')
    cache.mkdir(parents=True, exist_ok=True)
    stamp = path.stat()
    ident = hashlib.sha256(f'{path.resolve()}|{stamp.st_size}|{stamp.st_mtime_ns}|{AUTO_REV if auto else OPTIMIZER_REV}'.encode()).hexdigest()[:16]
    out = cache / (path.stem[:75] + '-' + ident + '.mp4')
    if out.is_file() and out.stat().st_size > 500:
        cached = info(out) if auto else None
        if not auto or (cached and cached[:2] == (mw, mh) and cached[3:5] == ('h264', 'yuv420p') and (not fps_cap or cached[2] <= fps_cap + .05)):
            print(f'[MEDIEN] Cache OK: {out.name}', flush=True)
            return out
    if not shutil.which('ffmpeg'):
        print('[MEDIEN] WARNUNG: ffmpeg fehlt; Original wird verwendet.', flush=True)
        return path
    vf = (f"scale=w='min(iw,{mw})':h='min(ih,{mh})':"
          "force_original_aspect_ratio=decrease:force_divisible_by=2:flags=bicubic,format=yuv420p")
    if auto and not details[5]: return path
    if auto:
        vf = f"scale={mw}:{mh}:flags=bicubic,setsar=1,format=yuv420p"
    target_fps = min(fps_cap, fps) if auto and fps_cap else fps if auto else min(25., fps)
    preserve_timing = auto and target_fps >= fps - .01
    if auto and not preserve_timing:
        vf += f",fps={target_fps:.6f}"
    partial = cache / (out.stem + f'.{os.getpid()}.partial.mp4')
    print(f'[MEDIEN] Konvertiere {path.name}: {w}x{h} -> max. {mw}x{mh} ({target_fps:.1f} FPS)', flush=True)
    cmd = ['ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'error',
           '-nostats', '-stats_period', '0.5', '-progress', 'pipe:1',
           '-y', '-i', str(path),
           '-map', '0:v:0', '-an', '-vf', vf,
           *(['-fps_mode', 'passthrough', '-enc_time_base', '-1'] if preserve_timing else ['-r', f'{target_fps:.6f}', '-fps_mode', 'cfr']),
           '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-crf', '21',
           '-profile:v', 'baseline', *([] if auto else ['-level:v', '4.0']), '-bf', '0',
           '-g', str(max(10, round(target_fps * 2))), '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', str(partial)]
    duration = video_duration(path)
    last_emit = 0.
    try:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, bufsize=1, errors='replace') as proc:
            for line in proc.stdout:
                line = line.strip()
                if line.startswith('out_time=') and duration:
                    elapsed = parse_ffmpeg_time(line.split('=', 1)[1])
                    now = time.monotonic()
                    if elapsed is not None and (now-last_emit >= .4):
                        report_progress(index, total, min(.99, elapsed/duration),
                                        'KONVERTIEREN', path.name)
                        last_emit = now
                elif line.startswith(('Error', 'error', '[', 'Conversion')):
                    print(f'[MEDIEN] ffmpeg: {line[:240]}', flush=True)
            code = proc.wait()
            if code != 0:
                raise subprocess.CalledProcessError(code, cmd)
        if auto and not preserve_timing and duration:
            actual = video_duration(partial)
            if actual is None or abs(actual-duration) > max(.05, 1.1/target_fps):
                raise OSError("Proxy-Dauer weicht um mehr als ein Bild ab")
        if auto:
            actual_info = info(partial)
            if not actual_info or actual_info[:2] != (mw, mh) or actual_info[3:5] != ('h264', 'yuv420p') or (fps_cap and actual_info[2] > fps_cap + .05):
                raise OSError("Proxy-Aufloesung, Codec oder FPS nicht wie geplant")
        os.replace(partial, out)
    except (OSError, subprocess.CalledProcessError) as exc:
        partial.unlink(missing_ok=True)
        print(f'[MEDIEN] WARNUNG: Konvertierung fehlgeschlagen: {exc}. Verwende Original.', flush=True)
        report_progress(index, total, 1., 'WARNUNG-ORIGINAL', path.name)
        return path
    finally:
        partial.unlink(missing_ok=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--session', type=Path, required=True)
    ap.add_argument('--project-dir', type=Path)
    ap.add_argument('--name', required=True)
    ap.add_argument('--mode', choices=['auto', '480', '720', 'original'], required=True)
    ap.add_argument('--geometry', default='')
    ap.add_argument('--selected', default='', help='AUTO only, current path of the chosen source')
    ap.add_argument('--streams', type=int, default=0, help='number of independent active session video pipelines')
    ap.add_argument('--refresh', action='store_true', help='Reapply active profile into a fresh derivative session')
    args = ap.parse_args()
    if args.selected and args.mode != 'auto':
        ap.error('--selected requires AUTO')
    # All path inputs originate from MAPPER's own validated SessionManager.
    if not args.session.is_file() or not args.name or '/' in args.name or '\\' in args.name:
        print('[MEDIEN] Ungueltige Session', file=sys.stderr); return 2
    current = args.session
    session_dir = current.parent
    metadata_path = Path(str(current) + '.proxy.json')
    prior = {}
    if metadata_path.exists():
        try: prior = json.loads(metadata_path.read_text(encoding='utf-8'))
        except (OSError, ValueError): pass
    original_name = prior.get('origin_name', args.name)
    if not isinstance(original_name, str) or not original_name or '/' in original_name or '\\' in original_name:
        print('[MEDIEN] Ungueltige Original-Session', file=sys.stderr); return 2
    source_map = prior.get('sources', {})
    if not isinstance(source_map, dict): source_map = {}
    # Earlier performance benchmark (1.3.26) generated a standalone -pi4-
    # 480p-test session without metadata. Recover its original sources from
    # the unmodified base session, using the benchmark's deterministic hash.
    for legacy in ('-pi4-480p-test', '-pi4-360p-test'):
        if args.name.endswith(legacy) and not prior:
            original_name = args.name[:-len(legacy)]
            base = session_dir / (original_name + '.mapper')
            if base.is_file():
                for rawline in base.read_text(encoding='utf-8').splitlines():
                    match = LAYER.fullmatch(rawline)
                    if not match: continue
                    original = Path(match.group(2))
                    if not original.is_absolute() or original.suffix.lower() not in VIDEO_EXT:
                        continue
                    digest = hashlib.sha256(str(original).encode('utf-8')).hexdigest()[:10]
                    proxy_name = f'{original.stem}-{digest}.mp4'
                    proxy = Path(os.getenv('XDG_CACHE_HOME') or Path.home() / '.cache') / 'mapper' / 'performance-proxies' / ('480p' if '480p' in legacy else '360p') / proxy_name
                    source_map[str(proxy)] = str(original)
                print(f'[MEDIEN] Alte Benchmark-Session erkannt: {args.name} -> {original_name}', flush=True)
            else:
                print('[MEDIEN] WARNUNG: Original-Session nicht gefunden; Optimierung aus Test-Proxies nicht erlaubt.', file=sys.stderr)
                return 3
            break
    suffix = {'auto': '-auto', '480': '-pi4-480p', '720': '-pi4-720p', 'original': '-pi4-original'}[args.mode]
    # Refresh must not overwrite the current session or another derivative.
    if args.refresh:
        base_suffix=suffix
        for n in range(1,10000):
            suffix=f'-refresh-{n}'+base_suffix
            candidate=original_name[:90-len(suffix)]+suffix
            if candidate!=args.name and not (session_dir/(candidate+'.mapper')).exists():
                break
        else:
            print('[MEDIEN] Kein freier Sessionname',file=sys.stderr);return 3
    elif args.mode == 'auto' and args.name == original_name[:90-len(suffix)] + suffix:
        suffix = '-auto-2'
    result_name = original_name[:90-len(suffix)] + suffix
    if result_name == args.name:
        print(f'[MEDIEN] Profil {args.mode} ist bereits aktiv.', flush=True)
        print(f'MAPPER_OUTPUT_SESSION={result_name}', flush=True)
        return 0
    target = session_dir / (result_name + '.mapper')
    sidecar = Path(str(target) + '.proxy.json')
    # If there is a session at this name but it was not created by us, stop.
    if target.exists():
        try:
            old = json.loads(sidecar.read_text(encoding='utf-8'))
            if old.get('generated_by') != OPTIMIZER_REV or old.get('origin_name') != original_name:
                raise ValueError('not ours')
        except (ValueError, OSError, AttributeError):
            print(f'[MEDIEN] Ziel-Session existiert bereits, ueberschreibe sie nicht: {target}', file=sys.stderr)
            return 3
    lines = current.read_text(encoding='utf-8').splitlines(keepends=True)
    # Positional snapshot is generated with the identical order as save_state.
    geometry = iter(parse_geometry(args.geometry, sum(line.startswith('L ') for line in lines)))
    collected = []
    for index, line in enumerate(lines):
        if not line.startswith('L '): continue
        demand = next(geometry)
        match = LAYER.fullmatch(line.rstrip('\r\n'))
        if not match: continue
        prefix, stored, rest = match.groups()
        original = source_map.get(stored, stored)
        path = Path(original)
        if any(fragment in stored for fragment in ('/performance-proxies/', '/media-proxies/')) and stored not in source_map:
            if args.mode == 'auto':
                print(f'[MEDIEN] Originalvideo nicht zuordbar: {stored}; bitte Original-Session waehlen.', file=sys.stderr)
                return 3
            if '/performance-proxies/' in stored:
                return 3
        if stored in source_map and not path.is_file():
            print(f'[MEDIEN] Original fehlt: {path}; keine Session-Aenderung.', file=sys.stderr)
            return 3
        if path.suffix.lower() not in VIDEO_EXT or not path.is_absolute() or not path.is_file():
            continue
        collected.append((index, prefix, stored, original, rest, demand))
    untouched = []
    if args.selected:
        if not any(row[2] == args.selected for row in collected):
            print('[MEDIEN] Ausgewaehlte Videoquelle nicht gefunden.', file=sys.stderr, flush=True)
            return 3
        selected_origin = source_map.get(args.selected, args.selected)
        untouched = [row for row in collected if row[3] != selected_origin]
        collected = [row for row in collected if row[3] == selected_origin]
    unique = {x[3] for x in collected}
    # Every occurrence matters: if one is uncertain, keep the original for all.
    demands = {}
    for *_, original, rest, demand in collected:
        if original not in demands:
            demands[original] = demand
        elif demands[original] is None or demand is None:
            demands[original] = None
        else:
            demands[original] = tuple(max(a,b) for a,b in zip(demands[original],demand))
    stream_count = max(args.streams, len({row[3] for row in collected + untouched}))
    arm = platform.machine().lower() in ('aarch64','arm64','armv7l','armv8l')
    fps_cap = (25 if stream_count > 1 else 30) if arm else None
    budget = (640,480) if arm and stream_count >= 3 else (1280,720) if arm and stream_count == 2 else None
    if args.mode == 'auto':
        print(f'[MEDIEN] AUTO: {len(unique)} Videoquellen, {stream_count} Streams; Geometrie + 25% Reserve; FPS-Limit={fps_cap or "Original"}; Leistungsgrenze={budget or "keine"}', flush=True)
    resolved = {}
    source_for = {stored: original for _, _, stored, original, _, _ in untouched}
    total = len(unique)
    original_rate = chosen_rate = 0.
    measured_count = proxy_count = fallback_count = 0
    if total:
        report_progress(0, total, 0., 'VORBEREITEN', '')
    for index, path_text in enumerate(sorted(unique)):
        path = Path(path_text)
        # ffprobe is needed to decide when a single fullscreen video should
        # stay original (or be capped to 1080p on extremely large sources).
        dimensions = info(path)
        if dimensions is None:
            fallback_count += 1
            resolved[path_text] = str(path)
            source_for[str(path)] = path_text
            report_progress(index,total,1.,'WARNUNG-ORIGINAL',path.name)
            continue
        profile = auto_target(demands[path_text], dimensions, fps_cap, budget) if args.mode == 'auto' else args.mode
        if args.mode == 'auto' and profile == 'original':
            reason = 'Sonderformat (HDR, Rotation, Alpha, SAR oder Pixelformat)' if not dimensions[5] else 'Geometrie unbekannt' if demands[path_text] is None and not budget else 'Original ausreichend'
            if not dimensions[5] or (demands[path_text] is None and not budget): fallback_count += 1
            print(f'[MEDIEN-AUTO] {path.name}: {reason}', flush=True)
        print(f'[MEDIEN] {path.name}: Quelle {dimensions[0]}x{dimensions[1]}, Bedarf={demands[path_text]} => {profile}', flush=True)
        proxy = make_proxy(path, profile, index, total, fps_cap if args.mode == 'auto' else None, args.project_dir)
        if args.mode == 'auto':
            final = dimensions if proxy == path else info(proxy)
            if final is None:
                proxy, final = path, dimensions
            if profile != 'original' and proxy == path and (dimensions[0]>profile[0] or dimensions[1]>profile[1] or (fps_cap and dimensions[2]>fps_cap+.01) or dimensions[3:5]!=('h264','yuv420p')):
                fallback_count += 1
                # If an existing proxy is smaller than the original, prefer it
                # to a silent return to full resolution after a failed encode.
                candidates=[]
                for _,_,stored,original,_,_ in collected:
                    if original != path_text or stored == path_text: continue
                    previous=Path(stored)
                    if not previous.is_file(): continue
                    previous_info=info(previous)
                    if previous_info and previous_info[0]*previous_info[1]*previous_info[2] < dimensions[0]*dimensions[1]*dimensions[2]:
                        candidates.append((previous_info[0]*previous_info[1]*previous_info[2],str(previous),previous_info))
                if candidates:
                    _,previous,final=min(candidates,key=lambda x:x[0]);proxy=Path(previous)
                    print(f'[MEDIEN-AUTO] WARNUNG: vorhandener Proxy bleibt aktiv: {previous}',flush=True)
            original_rate += dimensions[0]*dimensions[1]*dimensions[2]
            chosen_rate += final[0]*final[1]*final[2]
            measured_count += 1
            proxy_count += int(proxy != path)
            print(f'[MEDIEN-AUTO] {path.name}: {dimensions[0]}x{dimensions[1]} @ {dimensions[2]:.1f} -> {final[0]}x{final[1]} @ {final[2]:.1f} ("{"Proxy" if proxy != path else "Original"}")', flush=True)
        report_progress(index,total,1.,'DATEI-FERTIG',path.name)
        resolved[path_text] = str(proxy)
        source_for[str(proxy)] = path_text
    if args.mode == 'auto' and original_rate:
        print(f'[MEDIEN-AUTO] {proxy_count}/{measured_count} Quellen als Proxy; theoretische Pixelrate der bewerteten Quellen: {original_rate/1e6:.2f} -> {chosen_rate/1e6:.2f} MPix/s ({100*chosen_rate/original_rate:.1f}%)', flush=True)
    if args.mode == 'auto' and unique:
        unchanged = all(resolved[original] == stored for _, _, stored, original, _, _ in collected)
        if unchanged:
            print(f'MAPPER_AUTO_SUMMARY=AUTO: {proxy_count}/{total} PROXYS - {fallback_count} OFFEN (LOG)' if fallback_count else f'MAPPER_AUTO_SUMMARY=AUTO: {proxy_count}/{total} PROXYS - BEREITS AKTUELL', flush=True)
            print(f'MAPPER_OUTPUT_SESSION={args.name}', flush=True)
            return 0
        if original_rate or fallback_count:
            saving = round(100 * (1 - chosen_rate / original_rate)) if original_rate else 0
            print(f'MAPPER_AUTO_SUMMARY=AUTO: {proxy_count}/{total} PROXYS - {fallback_count} OFFEN (LOG)' if fallback_count else f'MAPPER_AUTO_SUMMARY=AUTO: {proxy_count}/{total} PROXYS - {saving}% WENIGER PIXEL/S', flush=True)
    if args.refresh and unique and all(resolved[original] == stored for _, _, stored, original, _, _ in collected):
        print('MAPPER_AUTO_SUMMARY=KONVERTIERUNG: BEREITS AKTUELL / LOG PRUEFEN',flush=True)
        print(f'MAPPER_OUTPUT_SESSION={args.name}',flush=True)
        return 0
    if not unique:
        print('[MEDIEN] Keine lokalen Videodateien in der Session; Original-Session bleibt aktiv.', flush=True)
        print(f'MAPPER_OUTPUT_SESSION={args.name}', flush=True)
        return 0
    for index, prefix, stored, original, rest, area in collected:
        ending = '\r\n' if lines[index].endswith('\r\n') else ('\n' if lines[index].endswith('\n') else '')
        # Keep EVERY transform, effect, project file item, and plugin reference.
        lines[index] = f'{prefix}"{resolved[original]}"{rest}{ending}'
    # Atomic replacement of *only* generated derivative sessions, never an
    # original session. Back up any previous generated target first.
    if target.exists():
        shutil.copy2(target, Path(str(target) + '.pre-medien-backup'))
    temp = session_dir / (result_name + '.mapper.partial')
    temp.write_text(''.join(lines), encoding='utf-8')
    manifest = {'generated_by': OPTIMIZER_REV, 'origin_name': original_name,
                'mode': args.mode, 'sources': source_for, 'auto_revision': AUTO_REV if args.mode == 'auto' else None}
    meta_tmp = Path(str(sidecar) + '.partial')
    meta_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    # Sidecars reference each source session's layer layout. Only copy originals
    # when no derived sidecar exists; never touch source masks.
    prefix = current.name + '.paint-'
    for source_file in session_dir.iterdir():
        if source_file.is_file() and source_file.name.startswith(prefix):
            destination = session_dir / (target.name + source_file.name[len(current.name):])
            shutil.copy2(source_file, destination)
    os.replace(temp, target)
    os.replace(meta_tmp, sidecar)
    print('MAPPER_PROGRESS\t100\t1\t1\tSESSION-BEREIT\t', flush=True)
    print(f'[MEDIEN] Fertig: {target.name} ({len(unique)} Quellen)', flush=True)
    print(f'MAPPER_OUTPUT_SESSION={result_name}', flush=True)
    return 0

if __name__ == '__main__':
    def cancel(signum, frame):
        raise SystemExit(130)
    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGINT, cancel)
    try:
        # Keep transcoding from monopolizing the CPU on a 2 GB Pi4.
        if hasattr(os, 'nice'): os.nice(15)
        raise SystemExit(main())
    except Exception as exc:
        print(f'[MEDIEN] Unerwarteter Fehler: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1)

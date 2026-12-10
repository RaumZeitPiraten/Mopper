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
AUTO_REV = 'geometry-auto-v1'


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
                and stream.get('pix_fmt') == 'yuv420p'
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
        print('[MEDIEN] WARNUNG: Geometrie unklar; AUTO behaelt Originale.', flush=True)
        return [None] * expected


def auto_target(demand, dimensions):
    if demand is None or not dimensions[5]:
        return 'original'
    w, h = dimensions[:2]
    if min(w, h) < 2:
        return 'original'
    # 25% linear quality margin plus tiers rounded upwards, without upscaling.
    scale = max(1.25 * demand[0] / w, 1.25 * demand[1] / h,
                320 / max(w, h), 128 / min(w, h))
    if scale >= .9:
        return 'original'
    long_edge = min(max(w, h), math.ceil(max(w, h) * scale / 160) * 160)
    scale = long_edge / max(w, h)
    tw, th = min(w, math.ceil(w * scale / 2) * 2), min(h, math.ceil(h * scale / 2) * 2)
    tw, th = tw - tw % 2, th - th % 2
    if tw * th >= .85 * w * h or min(tw, th) < 2:
        return 'original'
    return (tw, th)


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
            'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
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


def make_proxy(path: Path, profile: str, index: int, total: int):
    report_progress(index,total,0.,'PRUEFEN',path.name)
    if profile == 'original': return path
    details = info(path)
    if details is None: return path  # graceful fallback to unmodified file
    w, h, fps, codec, pixfmt = details[:5]
    auto = isinstance(profile, tuple)
    mw, mh = profile if auto else PROFILE[profile]
    # Do not upscale or re-encode already compliant H.264 files; preserve
    # original quality and avoid duplicate downloads or fragile transcoding.
    if w <= mw and h <= mh and (auto or (fps <= 30 and codec == 'h264' and pixfmt == 'yuv420p')):
        print(f'[MEDIEN] Original ist bereits geeignet ({w}x{h}, {fps:.1f} FPS): {path.name}', flush=True)
        return path
    # Reuse valid files from the user's earlier 1.3.26 performance experiment,
    # avoiding a needless second transcoding run on the Raspberry Pi 4.
    if profile == '480':
        legacy_name = path.stem + '-' + hashlib.sha256(str(path).encode('utf-8')).hexdigest()[:10] + '.mp4'
        legacy = Path(os.getenv('XDG_CACHE_HOME') or Path.home() / '.cache') / 'mapper' / 'performance-proxies' / '480p' / legacy_name
        if legacy.is_file() and legacy.stat().st_mtime_ns >= path.stat().st_mtime_ns:
            ld = info(legacy)
            if ld and ld[0] <= mw and ld[1] <= mh and ld[2] <= 25.01 and ld[3] == 'h264' and ld[4] == 'yuv420p':
                print(f'[MEDIEN] Vorhandenen 480p-Test-Proxy wiederverwenden: {legacy.name}', flush=True)
                return legacy
    cache = Path(os.getenv('XDG_CACHE_HOME') or Path.home() / '.cache') / 'mapper' / 'media-proxies' / (f'auto-{mw}x{mh}' if auto else profile + 'p')
    cache.mkdir(parents=True, exist_ok=True)
    stamp = path.stat()
    ident = hashlib.sha256(f'{path.resolve()}|{stamp.st_size}|{stamp.st_mtime_ns}|{AUTO_REV if auto else OPTIMIZER_REV}'.encode()).hexdigest()[:16]
    out = cache / (path.stem[:75] + '-' + ident + '.mp4')
    if out.is_file() and out.stat().st_size > 500:
        cached = info(out) if auto else None
        if not auto or (cached and cached[:2] == (mw, mh) and cached[3:5] == ('h264', 'yuv420p')):
            print(f'[MEDIEN] Cache OK: {out.name}', flush=True)
            return out
    if not shutil.which('ffmpeg'):
        print('[MEDIEN] WARNUNG: ffmpeg fehlt; Original wird verwendet.', flush=True)
        return path
    vf = (f"scale=w='min(iw,{mw})':h='min(ih,{mh})':"
          "force_original_aspect_ratio=decrease:force_divisible_by=2:flags=bicubic,format=yuv420p")
    if auto and not details[5]: return path
    if auto:
        vf = f"scale={mw}:{mh}:flags=bicubic,format=yuv420p"
    target_fps = fps if auto else min(25., fps)
    partial = cache / (out.stem + f'.{os.getpid()}.partial.mp4')
    print(f'[MEDIEN] Konvertiere {path.name}: {w}x{h} -> max. {mw}x{mh} ({target_fps:.1f} FPS)', flush=True)
    cmd = ['ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'error',
           '-nostats', '-stats_period', '0.5', '-progress', 'pipe:1',
           '-y', '-i', str(path),
           '-map', '0:v:0', '-an', '-vf', vf,
           *(['-fps_mode', 'passthrough', '-enc_time_base', '-1'] if auto else ['-r', f'{target_fps:.6f}', '-fps_mode', 'cfr']),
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
    ap.add_argument('--name', required=True)
    ap.add_argument('--mode', choices=['auto', '480', '720', 'original'], required=True)
    ap.add_argument('--geometry', default='')
    ap.add_argument('--selected', default='', help='AUTO only, current path of the chosen source')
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
    # Never overwrite the active file: MAPPER autosaves it during transcoding.
    if args.mode == 'auto' and args.name == original_name[:90-len(suffix)] + suffix:
        suffix = '-auto-2'
    # Avoid collisions and keep length within SessionManager's 90-char limit.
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
    if args.mode == 'auto':
        print(f'[MEDIEN] AUTO: {len(unique)} Videoquellen; Projektionsgeometrie + 25% Reserve, plattformunabhaengig', flush=True)
    resolved = {}
    source_for = {stored: original for _, _, stored, original, _, _ in untouched}
    total = len(unique)
    original_rate = chosen_rate = 0.
    measured_count = proxy_count = 0
    if total:
        report_progress(0, total, 0., 'VORBEREITEN', '')
    for index, path_text in enumerate(sorted(unique)):
        path = Path(path_text)
        # ffprobe is needed to decide when a single fullscreen video should
        # stay original (or be capped to 1080p on extremely large sources).
        dimensions = info(path)
        if dimensions is None:
            resolved[path_text] = str(path)
            source_for[str(path)] = path_text
            report_progress(index,total,1.,'WARNUNG-ORIGINAL',path.name)
            continue
        profile = auto_target(demands[path_text], dimensions) if args.mode == 'auto' else args.mode
        print(f'[MEDIEN] {path.name}: Quelle {dimensions[0]}x{dimensions[1]}, Bedarf={demands[path_text]} => {profile}', flush=True)
        proxy = make_proxy(path, profile, index, total)
        if args.mode == 'auto':
            final = dimensions if proxy == path else info(proxy)
            if final is None:
                proxy, final = path, dimensions
            original_rate += dimensions[0]*dimensions[1]*dimensions[2]
            chosen_rate += final[0]*final[1]*final[2]
            measured_count += 1
            proxy_count += int(proxy != path)
            print(f'[MEDIEN-AUTO] {path.name}: {dimensions[0]}x{dimensions[1]} -> {final[0]}x{final[1]} ("{"Proxy" if proxy != path else "Original"}")', flush=True)
        report_progress(index,total,1.,'DATEI-FERTIG',path.name)
        resolved[path_text] = str(proxy)
        source_for[str(proxy)] = path_text
    if args.mode == 'auto' and original_rate:
        print(f'[MEDIEN-AUTO] {proxy_count}/{measured_count} Quellen als Proxy; theoretische Pixelrate der bewerteten Quellen: {original_rate/1e6:.2f} -> {chosen_rate/1e6:.2f} MPix/s ({100*chosen_rate/original_rate:.1f}%)', flush=True)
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

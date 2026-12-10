#!/usr/bin/env python3
"""Local offline MAPPER remote. HTTP UI + authenticated local UDP commands.
No server dependency. The QR is drawn by MAPPER directly (no Tk popup).
"""
import argparse
import hmac
import http.server
import secrets
import shutil
import unicodedata
import ipaddress
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

HOME = Path(__file__).resolve().parent
MAX_BODY = 1000
MAX_UPLOAD = 2 * 1024 * 1024 * 1024  # 2 GiB, streamed to disk, never in RAM
MEDIA_EXTENSIONS = {'.mp4', '.m4v', '.mov', '.mkv', '.avi', '.webm', '.ogv',
                    '.mpg', '.mpeg', '.jpg', '.jpeg', '.png', '.webp', '.bmp'}
UPLOAD_DIR = Path.home() / '.local' / 'share' / 'MAPPER' / 'remote-uploads'


def lan_addresses():
    # Prefer actual Wi-Fi/phone hotspot over Docker, VPN and bridge interfaces.
    found = []
    try:
        proc = subprocess.run(['ip', '-o', '-4', 'addr', 'show', 'scope', 'global'],
                              capture_output=True, text=True, timeout=2)
        for line in proc.stdout.splitlines():
            match = re.search(r'^\d+:\s+(\S+).*?\binet\s+(\d+\.\d+\.\d+\.\d+)/\d+', line)
            if not match: continue
            interface, candidate = match.groups()
            if not ipaddress.ip_address(candidate).is_private: continue
            if interface.startswith(('wlan','wlp','wlx','wifi')): priority=0
            elif interface.startswith(('eth','enp','eno','ens')): priority=1
            elif interface.startswith(('docker','br-','veth','tailscale','tun','tap','virbr')): priority=9
            else: priority=4
            found.append((priority, interface, candidate))
    except (OSError, subprocess.TimeoutExpired):
        pass
    if not found:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(('1.1.1.1', 80))  # Routing lookup, NO packets transmitted.
                candidate = sock.getsockname()[0]
                if candidate != '127.0.0.1': found.append((3,'network',candidate))
        except OSError:
            pass
    return list(dict.fromkeys(item[2] for item in sorted(found)))


def publish_qr_file(url, address, path):
    """Share the QR matrix with MAPPER's own SDL/OpenGL renderer.

    No Tk, XDG viewer, Pillow, GUI session or network connection needed.
    The private URL/token is converted into pixels and never printed in logs.
    """
    sys.path.insert(0, str(HOME / 'remote' / 'vendor'))
    import qrcode
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=1, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    lines = ['MAPPER_QR_V1', address, str(len(matrix))]
    lines.extend(''.join('1' if bit else '0' for bit in row) for row in matrix)
    # Atomic publish prevents the native renderer from seeing incomplete rows.
    temp = str(path) + '.part'
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, 'w', encoding='ascii') as out:
            out.write('\n'.join(lines) + '\n')
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--parent', type=int, required=True)
    p.add_argument('--status', required=True)
    p.add_argument('--qr-file', required=True)
    p.add_argument('--token-file', required=True)
    p.add_argument('--control-port', type=int, required=True)
    p.add_argument('--port', type=int, default=8765)
    args = p.parse_args()
    key = Path(args.token_file)
    token = key.read_text().strip()
    key.unlink(missing_ok=True)
    if not (len(token) == 40 and re.fullmatch(r'[a-f0-9]+', token)):
        raise SystemExit('Ungültiger Kopplungsschlüssel')
    if not 1 <= args.control_port < 65536:
        raise SystemExit('Ungültiger lokaler Kontrollport')
    status_path = Path(args.status)
    destination = ('127.0.0.1', args.control_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    controller = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = 'MapperRemote/0.1'
        sys_version = ''

        def log_message(self, fmt, *values):
            # Never log passwords/URLs/tokens. Local status only.
            pass

        def send_security_headers(self, content_type, length, code=200):
            self.send_response(code)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(length))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy',
                             "default-src 'self'; script-src 'self'; style-src 'self'; "
                             "connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()

        def send_bytes(self, body, ctype='application/json', code=200):
            self.send_security_headers(ctype, len(body), code)
            self.wfile.write(body)

        def authorised(self):
            auth = self.headers.get('Authorization', '')
            return hmac.compare_digest(auth, 'Bearer ' + token)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == '/':
                content = (HOME / 'remote' / 'index.html').read_bytes()
                return self.send_bytes(content, 'text/html; charset=utf-8')
            if path == '/app.js':
                content = (HOME / 'remote' / 'app.js').read_bytes()
                return self.send_bytes(content, 'application/javascript; charset=utf-8')
            if path == '/app.css':
                content = (HOME / 'remote' / 'app.css').read_bytes()
                return self.send_bytes(content, 'text/css; charset=utf-8')
            if path != '/api/state':
                return self.send_bytes(b'{}', code=404)
            if not self.authorised():
                return self.send_bytes(b'{"error":"pairing required"}', code=403)
            try:
                data = status_path.read_bytes()
                if len(data) > 100_000: raise ValueError('too large')
                json.loads(data)
                return self.send_bytes(data)
            except (OSError, ValueError):
                return self.send_bytes(b'{"error":"MOPPER noch nicht bereit"}', code=503)

        def do_upload(self):
            # A paired browser can transfer raw media, not executable content.
            # Filename is generated on this machine; no user path is accepted.
            if not self.authorised():
                return self.send_bytes(b'{"error":"pairing required"}', code=403)
            try:
                from urllib.parse import unquote
                length = int(self.headers.get('Content-Length', '0'))
                if length < 1 or length > MAX_UPLOAD: raise ValueError('size')
                original = unquote(self.headers.get('X-Filename', ''))
                if not original or len(original) > 300: raise ValueError('filename')
                # Reject separators, control chars, paths and unsupported file types.
                if original in ('.','..') or any(c in original for c in ('/', '\\', '\x00', '\r', '\n')):
                    raise ValueError('filename')
                extension = Path(original).suffix.lower()
                if extension not in MEDIA_EXTENSIONS: raise ValueError('type')
                stem = unicodedata.normalize('NFKD', Path(original).stem)
                stem = stem.encode('ascii', 'ignore').decode('ascii')
                stem = re.sub(r'[^a-zA-Z0-9_-]+', '_', stem).strip('_-')[:55] or 'medium'
                filename = f'{stem}-{secrets.token_hex(8)}{extension}'
                UPLOAD_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
                if UPLOAD_DIR.is_symlink() or not UPLOAD_DIR.is_dir(): raise ValueError('directory')
                if shutil.disk_usage(UPLOAD_DIR).free < length + 64*1024*1024:
                    return self.send_bytes(b'{"error":"Nicht genug Speicherplatz"}', code=507)
                path = UPLOAD_DIR / filename
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
                if hasattr(os, 'O_NOFOLLOW'): flags |= os.O_NOFOLLOW
                fd = os.open(path, flags, 0o600)
                try:
                    with os.fdopen(fd, 'wb') as f:
                        remain = length
                        while remain:
                            chunk = self.rfile.read(min(remain, 1024*1024))
                            if not chunk: raise OSError('upload interrupted')
                            f.write(chunk)
                            remain -= len(chunk)
                except Exception:
                    path.unlink(missing_ok=True)
                    raise
                payload = json.dumps({'ok':True,'filename':filename}).encode('utf-8')
                return self.send_bytes(payload)
            except (ValueError, OverflowError):
                return self.send_bytes('{"error":"Dateiname, Dateityp oder Dateigröße nicht erlaubt"}'.encode('utf-8'), code=400)
            except (OSError, ConnectionError) as exc:
                return self.send_bytes(json.dumps({'error':'Übertragung fehlgeschlagen'}).encode(), code=500)

        def do_POST(self):
            if urlsplit(self.path).path == '/api/upload':
                return self.do_upload()
            if urlsplit(self.path).path != '/api/action':
                return self.send_bytes(b'{}', code=404)
            if not self.authorised():
                return self.send_bytes(b'{"error":"pairing required"}', code=403)
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if length <= 0 or length > MAX_BODY: raise ValueError('body size')
                data = json.loads(self.rfile.read(length))
                op = data.get('op', '')
                group = int(data.get('id', 0))
                if op == 'micMonitor':
                    enabled=data.get('enabled')
                    if type(enabled) is not bool: raise ValueError('MIC monitor')
                    message=f'MNT 1 {int(enabled)}'
                elif op == 'autostart':
                    enabled=data.get('enabled')
                    if type(enabled) is not bool: raise ValueError('autostart')
                    message=f'AST 1 {int(enabled)}'
                elif op == 'shutdownTimer':
                    minutes=data.get('minutes')
                    if type(minutes) is not int or not 0<=minutes<=600: raise ValueError('timer')
                    message=f'SDT 1 {minutes}'
                elif op == 'saveSession':
                    message='SSV 1'
                elif op == 'mode':
                    mode=data.get('value')
                    if mode not in ('run', 'edit'): raise ValueError('mode')
                    message=f'MOD 1 {mode}'
                elif op == 'import':
                    filename=data.get('filename', '')
                    if not isinstance(filename, str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}', filename):
                        raise ValueError('import filename')
                    if Path(filename).suffix.lower() not in MEDIA_EXTENSIONS: raise ValueError('import type')
                    message=f'UPL 1 {filename}'
                elif not 0 < group < 2**64:
                    raise ValueError('unknown source')
                elif op == 'select':
                    message = f'SEL {group}'
                elif op == 'visible':
                    if type(data.get('value')) is not bool: raise ValueError('visible flag')
                    message = f'VIS {group} {int(data["value"])}'
                elif op == 'move':
                    delta = data.get('value')
                    if type(delta) is not int or delta not in (-1, 1):
                        raise ValueError('move direction')
                    message = f'ORD {group} {delta}'
                elif op == 'trigger':
                    kind=data.get('kind')
                    if kind == 'esp':
                        number=data.get('number');enabled=data.get('enabled')
                        if type(number) is not int or not 1 <= number <= 30 or type(enabled) is not bool:
                            raise ValueError('ESP trigger')
                        message=f'TRG {group} esp {number} {int(enabled)}'
                    elif kind == 'mic':
                        enabled=data.get('enabled')
                        if type(enabled) is not bool: raise ValueError('MIC trigger')
                        message=f'TRG {group} mic {int(enabled)}'
                    elif kind == 'micMode':
                        mode=data.get('mode')
                        if mode not in ('pulse','switch'): raise ValueError('MIC mode')
                        message=f'TRG {group} micMode {mode}'
                    elif kind == 'micThreshold':
                        import math
                        value=float(data['value'])
                        if not math.isfinite(value) or not .01 <= value <= .4:
                            raise ValueError('MIC threshold')
                        message=f'TRG {group} micThreshold {value:.5f}'
                    else: raise ValueError('trigger type')
                elif op == 'remove':
                    message = f'DEL {group}'
                elif op == 'reorder':
                    target = data.get('target')
                    placement = data.get('position')
                    if type(target) is not int or not 0 < target < 2**64 or target == group:
                        raise ValueError('reorder target')
                    if placement not in ('before', 'after'):
                        raise ValueError('reorder position')
                    message = f'DRG {group} {target} {placement}'
                elif op == 'still':
                    message = f'STILL {group}'
                elif op == 'seek':
                    import math
                    value=float(data['value'])
                    if not math.isfinite(value) or not 0 <= value < 86400:
                        raise ValueError('seek seconds')
                    message=f'SEEK {group} {value:.6f}'
                elif op == 'transport':
                    name = data.get('name')
                    value = data.get('value')
                    if name not in ('pause', 'pingpong') or type(value) is not bool:
                        raise ValueError('transport command')
                    message = f'CTL {group} {name} {int(value)}'
                elif op == 'timeline':
                    name = data.get('name')
                    if name not in ('trimStart', 'trimEnd', 'fadeIn', 'fadeOut', 'blurStart', 'blurEnd'):
                        raise ValueError('timeline parameter')
                    value = float(data['value'])
                    if not 0 <= value < 86400: raise ValueError('timeline seconds')
                    message = f'TIM {group} {name} {value:.7g}'
                elif op == 'transform':
                    mode = data.get('mode')
                    if mode not in ('move', 'shape'): raise ValueError('mode')
                    a = float(data['a']); b = float(data['b'])
                    import math
                    if not (math.isfinite(a) and math.isfinite(b)):
                        raise ValueError('nonfinite')
                    if mode == 'move':
                        if abs(a)>0.030 or abs(b)>0.030:raise ValueError('speed')
                    else:
                        if abs(a)>15.0 or abs(b)>0.030:raise ValueError('speed')
                    message = f'TRF {group} {mode} {a:.8f} {b:.8f}'
                elif op == 'projector':
                    # id is an SDL window identifier, not a sourceGroup. The
                    # native side must resolve the live output before writing.
                    if group >= 2**32: raise ValueError('output id')
                    action = data.get('action')
                    import math
                    if action == 'crop':
                        crop = data.get('crop')
                        if not isinstance(crop,list) or len(crop)!=4: raise ValueError('crop')
                        vals = [float(v) for v in crop]
                        if not all(math.isfinite(v) for v in vals):raise ValueError('finite')
                        u0,v0,u1,v1=vals
                        if not (-1<=u0<=2 and -1<=v0<=2 and -1<=u1<=2 and -1<=v1<=2
                                and .015 <= u1-u0 <= 2 and .015 <= v1-v0 <= 2):
                            raise ValueError('crop bounds')
                        message = 'OCP %d %s' % (group,' '.join('%.7f'%v for v in vals))
                    elif action == 'warp':
                        idx=data.get('corner')
                        if type(idx) is not int or idx not in range(4):raise ValueError('corner')
                        x,y=float(data['x']),float(data['y'])
                        if not (math.isfinite(x) and math.isfinite(y) and -.5<=x<=1.5 and -.5<=y<=1.5):raise ValueError('warp range')
                        message = f'OWP {group} {idx} {x:.7f} {y:.7f}'
                    elif action == 'edgeEnabled':
                        value=data.get('enabled')
                        if type(value) is not bool: raise ValueError('edge enabled')
                        message=f'OEM {group} {int(value)}'
                    elif action == 'edgeAll':
                        value=float(data.get('value'))
                        if not math.isfinite(value) or not 0<=value<=.35:raise ValueError('edge value')
                        message=f'OES {group} {value:.6f}'
                    elif action == 'edge':
                        side=data.get('side');value=data.get('value')
                        if type(side) is not int or side not in range(4):raise ValueError('edge side')
                        softness=float(value)
                        if not math.isfinite(softness) or not 0<=softness<=.35:raise ValueError('edge value')
                        message=f'OEF {group} {side} {softness:.6f}'
                    elif action == 'reset':message = f'ORS {group}'
                    elif action == 'lock':
                        value=data.get('value')
                        if type(value) is not bool:raise ValueError('lock')
                        message = f'OLK {group} {int(value)}'
                    else:raise ValueError('projector action')
                elif op in ('lfo', 'lfoRange'):
                    name = data.get('name', '')
                    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',name):
                        raise ValueError('LFO parameter')
                    if op == 'lfo':
                        mode=data.get('mode')
                        if type(mode) is not int or mode not in (0,1,2):
                            raise ValueError('LFO mode')
                        message=f'LFO {group} {name} {mode}'
                    else:
                        which=data.get('which')
                        if which not in ('low','high'):raise ValueError('LFO limit')
                        value=float(data['value'])
                        import math
                        if not math.isfinite(value) or not -1e9<value<1e9:
                            raise ValueError('LFO value')
                        message=f'LFR {group} {name} {which} {value:.7g}'
                elif op in ('set', 'image'):
                    name = data.get('name', '')
                    if not isinstance(name, str) or not (re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}', name) or (op == 'set' and re.fullmatch(r'blob_[a-z][a-z0-9-]{0,47}', name))):
                        raise ValueError('parameter')
                    value = float(data['value'])
                    if not -1e9 < value < 1e9: raise ValueError('value')
                    message = f'{"IMG" if op == "image" else "SET"} {group} {name} {value:.7g}'
                else:
                    raise ValueError('invalid op')
                if len(message) > 500:raise ValueError('too long')
            except (ValueError, TypeError, KeyError, OverflowError):
                return self.send_bytes('{"error":"ungueltiger Befehl"}'.encode(), code=400)
            with controller:
                sock.sendto(message.encode('ascii'), destination)
            return self.send_bytes(b'{"ok":true}')

    # A restart can race the previous child or another local service may use
    # the default port. Try a small reserved range and encode the actual port
    # in the QR code (never assume that 8765 is free).
    server = None
    last_bind_error = None
    for port in range(args.port, args.port + 12):
        try:
            server = http.server.ThreadingHTTPServer(('0.0.0.0', port), Handler)
            args.port = port
            break
        except OSError as exc:
            last_bind_error = exc
    if server is None:
        print('[REMOTE] Kein freier Webserver-Port:', last_bind_error, flush=True)
        return 1
    server.daemon_threads = True
    addresses = lan_addresses()
    host = addresses[0] if addresses else '127.0.0.1'
    url = f'http://{host}:{args.port}/#{token}'
    print('[REMOTE] Fernbedienung im lokalen Netzwerk:', f'http://{host}:{args.port}/', flush=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        publish_qr_file(url, f'{host}:{args.port}', args.qr_file)
    except Exception as exc:
        print('[REMOTE] QR-Erzeugung fehlgeschlagen:', exc, flush=True)
        # The server remains usable; the native UI shows an actionable error.
        try:
            Path(args.qr_file).write_text('MAPPER_QR_ERROR\n', encoding='ascii')
        except OSError:
            pass
    stop = threading.Event()
    def terminate(*_): stop.set()
    signal.signal(signal.SIGTERM, terminate)
    signal.signal(signal.SIGINT, terminate)
    while not stop.wait(0.8):
        if os.getppid() != args.parent:
            break
    server.shutdown()
    server.server_close()
    sock.close()
    return 0

if __name__ == '__main__':
    sys.exit(main())

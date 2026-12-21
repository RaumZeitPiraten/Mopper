#!/usr/bin/env python3
"""Local offline MAPPER remote. HTTP UI + authenticated local UDP commands.
No server dependency. The QR is drawn by MAPPER directly (no Tk popup).
"""
import sys
import argparse
import base64
import hashlib
import hmac
import http.server
import http.client
import pm_remote_hub as hubmod
if sys.platform.startswith("linux"):
    import remote_clock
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
import threading
import time
import stat
import struct
import zlib
from urllib.parse import urlsplit, parse_qs

HOME = Path(__file__).resolve().parent
# Vendored pure-Python RFC 6455 framing; HTTP still works if unavailable.
sys.path.insert(0, str(HOME / 'remote' / 'vendor'))
try:
    from wsproto.connection import Connection, ConnectionType
    from wsproto.events import TextMessage, BytesMessage, Ping, Pong, CloseConnection
    from wsproto.utilities import LocalProtocolError
    WS_AVAILABLE = True
except ImportError:
    WS_AVAILABLE = False
MAX_WS_MESSAGE = 2048
MAX_BODY = 1000
MAX_UPLOAD = 2 * 1024 * 1024 * 1024  # 2 GiB, streamed to disk, never in RAM
MEDIA_EXTENSIONS = {'.mp4', '.m4v', '.mov', '.mkv', '.avi', '.webm', '.ogv',
                    '.mpg', '.mpeg', '.jpg', '.jpeg', '.png', '.webp', '.bmp'}
UPLOAD_DIR = Path(os.getenv('XDG_DATA_HOME') or Path.home()/'.local/share') / 'mapper' / 'remote-uploads'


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


def remembered_token(initial, slot=1):
    root = Path(os.getenv('XDG_DATA_HOME') or Path.home()/'.local/share') / 'mapper'
    root.mkdir(parents=True, exist_ok=True)
    path = root / ('remote-pairing.key' if slot==1 else f'remote-pairing-{slot}.key')
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'r') as f:
            info = os.fstat(f.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError('Unsichere Remote-Schlüsseldatei')
            value = f.read(41).strip()
        if not re.fullmatch(r'[a-f0-9]{40}', value):
            raise ValueError('Ungültiger gespeicherter Remote-Schlüssel')
        return value
    with os.fdopen(fd, 'w') as f:
        f.write(initial)
    return initial


def discovery_loop(stop, port, name):
    # Request/reply only; no pairing key or commands on this socket.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            udp.bind(('0.0.0.0', 8766))
            udp.settimeout(0.5)
            payload = json.dumps({'service':'MOPPER','version':1,'name':name,'port':port}).encode()
            while not stop.is_set():
                try:
                    data, peer = udp.recvfrom(128)
                    if data == b'MOPPER_DISCOVER_V1':
                        udp.sendto(payload, peer)
                except socket.timeout:
                    continue
    except OSError as exc:
        print('[REMOTE] UDP Discovery nicht verfügbar:', exc, flush=True)


def preview_png(raw):
    if len(raw)<8: raise ValueError('missing dimensions')
    w,h=struct.unpack_from('=II',raw)
    if not (1<=w<=720 and 1<=h<=720 and len(raw)==8+w*h*4): raise ValueError('invalid preview')
    # GL bottom-up RGBA -> PNG top-down RGB (opaque output).
    stride=w*4
    rows=[]
    for y in range(h-1,-1,-1):
        rgba=raw[8+y*stride:8+(y+1)*stride]
        rgb=bytearray(w*3);rgb[0::3]=rgba[0::4];rgb[1::3]=rgba[1::4];rgb[2::3]=rgba[2::4]
        rows.append(b'\0'+rgb)
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows),1))+chunk(b'IEND',b'')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--parent', type=int, required=True)
    p.add_argument('--status', required=True)
    p.add_argument('--qr-file', required=True)
    p.add_argument('--token-file', required=True)
    p.add_argument('--remember', action='store_true')
    p.add_argument('--control-port', type=int, required=True)
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--upload-dir', type=Path, default=UPLOAD_DIR)
    p.add_argument('--require-marker', action='store_true')
    args = p.parse_args()
    key = Path(args.token_file)
    token = key.read_text().strip()
    key.unlink(missing_ok=True)
    if not (len(token) == 40 and re.fullmatch(r'[a-f0-9]+', token)):
        raise SystemExit('Ungültiger Kopplungsschlüssel')
    root = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share") / "mapper"
    slot,slot_fd = hubmod.instance_slot(root) if args.remember else (1,None)
    if args.remember:
        token = remembered_token(token,slot)
    base_port=args.port
    if not 1 <= args.control_port < 65536:
        raise SystemExit('Ungültiger lokaler Kontrollport')
    from remote_updates import RemoteUpdates
    status_path = Path(args.status)
    destination = ('127.0.0.1', args.control_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    controller = threading.Lock()

    def save_before_restart(request):
        with controller:
            sock.sendto(f'SSV 1 {request}'.encode('ascii'), destination)

    updates = RemoteUpdates(args.parent, status_path, save_before_restart)
    upload_lock = threading.Lock()
    upload_dir = args.upload_dir
    mdns_host = None
    stop = threading.Event()
    ws_slots = threading.BoundedSemaphore(8)
    preview_lock = threading.Lock()
    preview_cache = {}
    preview_last_request = [0.0,0,0]
    preview_path = Path(str(status_path)+'.preview')
    hub = None
    pairing = None

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = 'MapperRemote/0.1'
        sys_version = ''
        protocol_version = 'HTTP/1.1'
        timeout = 15

        def setup(self):
            super().setup()
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

        def log_message(self, fmt, *values):
            # Never log passwords/URLs/tokens. Local status only.
            pass

        def send_security_headers(self, content_type, length, code=200):
            self.send_response(code)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(length))
            # Errors may leave an unread POST body: never reuse that connection.
            if code >= 400:
                self.close_connection = True
                self.send_header('Connection', 'close')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            host = self.headers.get('Host', '')
            ws_origin = ' ws://' + host if re.fullmatch(r'[A-Za-z0-9.\-]+(?::[0-9]{1,5})?', host) else ''
            self.send_header('Content-Security-Policy',
                             "default-src 'self'; script-src 'self'; style-src 'self'; "
                             f"connect-src 'self'{ws_origin}; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()

        def send_bytes(self, body, ctype='application/json', code=200):
            self.send_security_headers(ctype, len(body), code)
            self.wfile.write(body)

        def authorised(self):
            auth = self.headers.get('Authorization', '')
            return hmac.compare_digest(auth, 'Bearer ' + token)

        def hub_json(self,data,code=200):
            return self.send_bytes(json.dumps(data).encode(),code=code)

        def hub_authorised(self):
            return hmac.compare_digest(self.headers.get('X-Mopper-Hub-Key',''),token)

        def hub_proxy(self, match, method):
            if not self.hub_authorised():return self.hub_json({'error':'Hub-Kopplung fehlt'},403)
            ident,endpoint=match.groups()
            permitted={'GET':{'state','preview'},'POST':{'action','upload','hub/name'}}
            if endpoint not in permitted[method]:return self.hub_json({'error':'Unbekannte Route'},404)
            auth=self.headers.get('Authorization','')
            peer_token=auth[7:] if auth.startswith('Bearer ') else ''
            if not hubmod.KEY.fullmatch(peer_token) or hubmod.peer_id(peer_token)!=ident:return self.hub_json({'error':'Instanz nicht gekoppelt'},403)
            query=urlsplit(self.path).query
            url='/api/'+endpoint+('?' + query if query and endpoint=='preview' else '')
            headers={'Authorization':auth}
            body=None
            if method=='POST':
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<=(MAX_UPLOAD if endpoint=='upload' else MAX_BODY) or self.headers.get('Transfer-Encoding'):raise ValueError()
                except ValueError:return self.hub_json({'error':'Ungültige Länge'},400)
                headers['Content-Length']=str(length)
                headers['Content-Type']=self.headers.get('Content-Type','application/json')
                if endpoint=='upload':
                    headers['X-Filename']=self.headers.get('X-Filename','')
                    body=self.rfile
                    # http.client reads file objects until EOF: limit to the declared body.
                    class Limited:
                        def __init__(self,f,n):self.f=f;self.n=n
                        def read(self,n):
                            if self.n<=0:return b''
                            data=self.f.read(min(n,self.n))
                            self.n-=len(data)
                            return data
                    body=Limited(self.rfile,length)
                else:body=self.rfile.read(length)
            conn=hub.open_peer(ident,peer_token,timeout=120 if endpoint=='upload' else 5)
            if not conn:return self.hub_json({'error':'Instanz offline oder Verbindung nicht verifiziert'},503)
            try:
                conn.request(method,url,body=body,headers=headers)
                res=conn.getresponse()
                data=res.read(4*1024*1024+1)
                if len(data)>4*1024*1024:return self.hub_json({'error':'Antwort zu groß'},502)
                return self.send_bytes(data,'image/png' if endpoint=='preview' and res.status==200 else 'application/json',res.status)
            except (OSError,http.client.HTTPException):
                return self.hub_json({'error':'MOPPER nicht erreichbar'},502)
            finally:conn.close()

        def do_GET(self):
            path = urlsplit(self.path).path
            if path=='/api/hub/info':
                if hub is None:return self.hub_json({'error':'Start'},503)
                return self.hub_json(hub.info(parse_qs(urlsplit(self.path).query).get('challenge',[None])[0]))
            if path=='/api/hub/devices':
                if not self.authorised():return self.hub_json({'error':'Hub-Kopplung fehlt'},403)
                return self.hub_json(hub.devices())
            match=re.fullmatch(r'/hub/([a-f0-9]{32})/api/(state|preview|action|upload|hub/name)',path)
            if match:return self.hub_proxy(match,'GET')
            if path == '/' or re.fullmatch(r'/hub/[a-f0-9]{32}/',path):
                content = (HOME / 'remote' / 'index.html').read_bytes()
                return self.send_bytes(content, 'text/html; charset=utf-8')
            if path == '/api/ws':
                return self.do_websocket()
            peer_ws=re.fullmatch(r'/hub/([a-f0-9]{32})/api/ws',path)
            if peer_ws:return self.do_websocket(peer_ws.group(1))
            if path == '/hub.js':
                return self.send_bytes((HOME / 'remote' / 'hub.js').read_bytes(), 'application/javascript; charset=utf-8')
            if path == '/realtime.js':
                return self.send_bytes((HOME / 'remote' / 'realtime.js').read_bytes(), 'application/javascript; charset=utf-8')
            if path == '/app.js':
                content = (HOME / 'remote' / 'app.js').read_bytes()
                return self.send_bytes(content, 'application/javascript; charset=utf-8')
            if path == '/app.css':
                content = (HOME / 'remote' / 'app.css').read_bytes()
                return self.send_bytes(content, 'text/css; charset=utf-8')
            if path == '/api/preview':
                if not self.authorised(): return self.send_bytes(b'{}',code=403)
                query = parse_qs(urlsplit(self.path).query)
                mode = query.get('mode',[''])[0]
                output = query.get('output',[''])[0]
                target = query.get('target',['0'])[0]
                if (output and not re.fullmatch(r'[1-9][0-9]{0,9}',output)) or not re.fullmatch(r'0|[1-9][0-9]{0,9}',target) or int(target)>4294967295 or (output and int(output)>4294967295): return self.send_bytes(b'{}',code=400)
                frame_path=Path(str(preview_path)+'.'+output) if output else preview_path
                if mode not in ('1','2','3','4'): return self.send_bytes(b'{}',code=400)
                if not preview_lock.acquire(blocking=False): return self.send_bytes(b'',code=204)
                try:
                    now=time.monotonic()
                    if now-preview_last_request[0]>=.2 or preview_last_request[1:]!=[int(mode),int(target)]:
                        sock.sendto(('PRV 1 '+mode+(' '+target if output else '')).encode(),destination)
                        preview_last_request[:]=[now,int(mode),int(target)]
                    st=frame_path.stat()
                    if time.time()-st.st_mtime>1.0 or st.st_size>8+720*720*4: return self.send_bytes(b'',code=204)
                    stamp=(st.st_ino,st.st_mtime_ns,st.st_size)
                    if preview_cache.get(output,(None,))[0]!=stamp:
                        with frame_path.open('rb') as f: raw=f.read(8+720*720*4+1)
                        if len(preview_cache)>=32: preview_cache.clear()
                        preview_cache[output]=(stamp,preview_png(raw))
                    body=preview_cache[output][1]
                except (OSError,ValueError): return self.send_bytes(b'',code=204)
                finally: preview_lock.release()
                return self.send_bytes(body,'image/png')
            if path != '/api/state':
                return self.send_bytes(b'{}', code=404)
            if not self.authorised():
                return self.send_bytes(b'{"error":"pairing required"}', code=403)
            try:
                data = status_path.read_bytes()
                if len(data) > 100_000: raise ValueError('too large')
                state = json.loads(data)
                state["update"] = updates.snapshot()
                if sys.platform.startswith('linux'):
                    state['clockReady'] = remote_clock.HELPER.is_file()
                    if not state['clockReady']:
                        state['clockSetup'] = remote_clock.SETUP
                state['systemEpochMs'] = time.time_ns()//1000000
                if hub.mdns_host: state['remoteHost'] = f'{hub.mdns_host}:{args.port}'
                return self.send_bytes(json.dumps(state).encode())
            except (OSError, ValueError):
                return self.send_bytes(b'{"error":"MOPPER noch nicht bereit"}', code=503)

        def do_websocket(self,peer=None):
            if not WS_AVAILABLE:
                return self.send_bytes(b'{}', code=503)
            host = self.headers.get('Host', '')
            origin = self.headers.get('Origin', '')
            key = self.headers.get('Sec-WebSocket-Key', '')
            try:
                valid_key = len(base64.b64decode(key, validate=True)) == 16
            except (ValueError, TypeError):
                valid_key = False
            if not host or origin != 'http://' + host:
                return self.send_bytes(b'{}', code=403)
            if (self.headers.get('Upgrade', '').lower() != 'websocket'
                    or 'upgrade' not in [v.strip().lower() for v in self.headers.get('Connection', '').split(',')]
                    or self.headers.get('Sec-WebSocket-Version') != '13' or not valid_key
                    or self.headers.get('Content-Length', '0') != '0' or self.headers.get('Transfer-Encoding')):
                return self.send_bytes(b'{}', code=400)
            if not ws_slots.acquire(blocking=False):
                return self.send_bytes(b'{}', code=429)
            self.close_connection = True
            self.peer_conn=None
            try:
                accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode('ascii')).digest()).decode('ascii')
                self.send_response(101)
                self.send_header('Upgrade', 'websocket')
                self.send_header('Connection', 'Upgrade')
                self.send_header('Sec-WebSocket-Accept', accept)
                self.end_headers()
                self.wfile.flush()
                self.websocket_loop(peer)
            except (OSError, ValueError, LocalProtocolError, RecursionError):
                pass
            finally:
                if self.peer_conn:self.peer_conn.close()
                ws_slots.release()

        def websocket_loop(self,peer=None):
            ws = Connection(ConnectionType.SERVER)
            def send(event):
                self.connection.sendall(ws.send(event))
            def reply(obj):
                send(TextMessage(data=json.dumps(obj, separators=(',', ':'))))
            def close(code, reason):
                send(CloseConnection(code=code, reason=reason))
            authed = False
            deadline = time.monotonic() + 4
            fragments = ''
            fragment_deadline = None
            allowance = 40.0
            last = time.monotonic()
            self.connection.settimeout(2)
            while not stop.is_set():
                now = time.monotonic()
                if now > deadline or (fragment_deadline is not None and now > fragment_deadline):
                    close(1008, 'timeout'); return
                try:
                    chunk = self.rfile.read1(4096)
                except TimeoutError:
                    # BufferedReader is unusable after a timeout; close rather than spin.
                    close(1001, 'idle'); return
                if not chunk: return
                ws.receive_data(chunk)
                for event in ws.events():
                    now = time.monotonic()
                    if now > deadline or (fragment_deadline is not None and now > fragment_deadline):
                        close(1008, 'timeout'); return
                    if isinstance(event, CloseConnection):
                        if event.code != 1006: send(event.response())
                        return
                    if isinstance(event, Ping):
                        send(event.response()); continue
                    if isinstance(event, Pong): continue
                    if isinstance(event, BytesMessage):
                        close(1003, 'text only'); return
                    if not isinstance(event, TextMessage): continue
                    fragments += event.data
                    if len(fragments.encode('utf-8')) > MAX_WS_MESSAGE:
                        close(1009, 'message too large'); return
                    if not event.message_finished:
                        if fragment_deadline is None: fragment_deadline = now + 2
                        continue
                    try:
                        data = json.loads(fragments)
                    except (ValueError, RecursionError):
                        close(1007, 'invalid JSON'); return
                    fragments = ''; fragment_deadline = None
                    if not isinstance(data, dict):
                        close(1007, 'object required'); return
                    if not authed:
                        auth = data.get('token')
                        if data.get('type') != 'auth' or not isinstance(auth, str) or not re.fullmatch(r'[a-f0-9]{40}', auth):
                            close(1008, 'pairing required'); return
                        if peer:
                            gateway=data.get('hubKey')
                            if not isinstance(gateway,str) or not hmac.compare_digest(gateway,token):
                                close(1008,'hub pairing required');return
                            self.peer_conn=hub.open_peer(peer,auth,timeout=3)
                            if not self.peer_conn:
                                close(1008,'peer unavailable');return
                            peer_auth=auth
                        elif not hmac.compare_digest(auth,token):
                            close(1008,'pairing required');return
                        authed = True
                        self.connection.settimeout(45)
                        deadline = now + 50
                        reply({'type':'ready'}); continue
                    deadline = now + 50
                    allowance = min(40.0, allowance + (now-last)*150)
                    last = now
                    if allowance < 1:
                        close(1008, 'rate limit'); return
                    allowance -= 1
                    if data.get('type') == 'ping':
                        reply({'type':'pong'}); continue
                    rid = data.get('rid')
                    action = data.get('action')
                    if (data.get('type') != 'action' or type(rid) is not int or not 1 <= rid <= 2**53-1
                            or not isinstance(action, dict) or len(json.dumps(action).encode()) > MAX_BODY):
                        close(1008, 'invalid request'); return
                    if peer:
                        # Keep a single upstream HTTP connection for the WS
                        # session. Never replay a command after disconnect.
                        try:
                            if self.peer_conn.sock is None:
                                close(1001,'peer disconnected');return
                            payload=json.dumps(action).encode()
                            self.peer_conn.request('POST','/api/action',payload,{'Authorization':'Bearer '+peer_auth,'Content-Type':'application/json'})
                            response=self.peer_conn.getresponse()
                            code=response.status
                            result=json.loads(response.read(8193))
                            if not isinstance(result,dict):raise ValueError()
                        except (OSError,ValueError,http.client.HTTPException):
                            close(1001,'peer disconnected');return
                    else:code, result = self.apply_action(action)
                    reply({'type':'result', 'rid':rid, 'status':code, **result})
                    if peer and self.peer_conn.sock is None:return

        def do_upload(self):
            if not self.authorised():
                return self.send_bytes(b'{"error":"pairing required"}', code=403)
            if not upload_lock.acquire(blocking=False):
                return self.send_bytes(b'{"error":"Ein Upload laeuft bereits"}', code=429)
            try:
                self.connection.settimeout(60)
                return self.do_upload_locked()
            finally:
                upload_lock.release()

        def do_upload_locked(self):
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
                if not upload_dir.parent.is_dir() or (args.require_marker and not (upload_dir.parent/'.mopper-project').is_file()):
                    return self.send_bytes(b'{"error":"Projektordner nicht erreichbar"}', code=503)
                upload_dir.mkdir(exist_ok=True, mode=0o700)
                if upload_dir.is_symlink() or not upload_dir.is_dir(): raise ValueError('directory')
                if shutil.disk_usage(upload_dir).free < length + 64*1024*1024:
                    return self.send_bytes(b'{"error":"Nicht genug Speicherplatz"}', code=507)
                path = upload_dir / filename
                partial = upload_dir / ("."+filename+".part")
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
                if hasattr(os, 'O_NOFOLLOW'): flags |= os.O_NOFOLLOW
                fd = os.open(partial, flags, 0o600)
                try:
                    with os.fdopen(fd, 'wb') as f:
                        remain = length
                        while remain:
                            chunk = self.rfile.read(min(remain, 1024*1024))
                            if not chunk: raise OSError('upload interrupted')
                            f.write(chunk)
                            remain -= len(chunk)
                    # Only fully transferred files become importable.
                    if path.exists(): raise FileExistsError(path)
                    os.rename(partial,path)
                except Exception:
                    partial.unlink(missing_ok=True)
                    raise
                payload = json.dumps({'ok':True,'filename':filename}).encode('utf-8')
                return self.send_bytes(payload)
            except (ValueError, OverflowError):
                return self.send_bytes('{"error":"Dateiname, Dateityp oder Dateigröße nicht erlaubt"}'.encode('utf-8'), code=400)
            except (OSError, ConnectionError) as exc:
                return self.send_bytes(json.dumps({'error':'Übertragung fehlgeschlagen'}).encode(), code=500)

        def do_POST(self):
            hub_path=urlsplit(self.path).path
            match=re.fullmatch(r'/hub/([a-f0-9]{32})/api/(state|preview|action|upload|hub/name)',hub_path)
            if match:return self.hub_proxy(match,'POST')
            if hub_path in ('/api/hub/pair','/api/hub/name','/api/hub/redeem'):
                if hub_path!='/api/hub/redeem' and not self.authorised():return self.hub_json({'error':'Kopplung fehlt'},403)
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<=MAX_BODY or self.headers.get('Transfer-Encoding'):raise ValueError()
                    data=json.loads(self.rfile.read(length))
                    if not isinstance(data,dict):raise ValueError()
                except (ValueError,TypeError):return self.hub_json({'error':'Ungültiger Befehl'},400)
                if hub_path.endswith('/redeem'):
                    origin=self.headers.get('Origin')
                    if origin and origin!='http://'+self.headers.get('Host',''):return self.hub_json({'error':'Ungültiger Ursprung'},403)
                    key=pairing.redeem(data.get('id'),data.get('pin'))
                    if key:return self.hub_json({'token':key})
                    return self.hub_json({'error':'PIN ungültig oder abgelaufen · ggf. 2 Sekunden warten'},403)
                if hub_path.endswith('/name'):
                    return self.hub_json({'ok':True}) if hub.rename(data.get('name')) else self.hub_json({'error':'Ungültiger Name'},400)
                if 'pin' in data:
                    key=hubmod.redeem_peer(hub,data.get('id'),data.get('pin'))
                    if key:return self.hub_json({'ok':True,'token':key})
                    return self.hub_json({'error':'PIN ungültig, abgelaufen oder Instanz offline · ggf. 2 Sekunden warten'},403)
                if hub.target(data.get('id'),data.get('token')):return self.hub_json({'ok':True})
                return self.hub_json({'error':'Kopplung ungültig oder Gerät offline'},403)
            if urlsplit(self.path).path == '/api/upload':
                return self.do_upload()
            if urlsplit(self.path).path != '/api/action':
                return self.send_bytes(b'{}', code=404)
            if not self.authorised():
                return self.send_bytes(b'{"error":"pairing required"}', code=403)
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= MAX_BODY: raise ValueError('body size')
                data = json.loads(self.rfile.read(length))
            except (ValueError, TypeError, RecursionError):
                return self.send_bytes(b'{"error":"ungueltiger Befehl"}', code=400)
            code, result = self.apply_action(data)
            return self.send_bytes(json.dumps(result).encode(), code=code)

        def apply_action(self, data):
            try:
                if not isinstance(data, dict): raise ValueError('object required')
                op = data.get('op', '')
                group = int(data.get('id', 0))
                if op == 'syncClock':
                    if not sys.platform.startswith('linux'):
                        return 409, {'error':'Nur unter Linux verfügbar'}
                    if updates.snapshot()['phase'] in ('installing','restarting'):
                        return 409, {'error':'Update läuft'}
                    return remote_clock.apply(data)
                if op == 'update':
                    return updates.request(data)
                if op in ('convertRefresh', 'systemPower') and updates.snapshot()['phase'] in ('installing','restarting'):
                    return 409, {'error': 'Update läuft'}
                if op == 'allPause':
                    enabled=data.get('enabled')
                    if type(enabled) is not bool: raise ValueError('all pause')
                    message=f'ALP 1 {int(enabled)}'
                elif op == 'history':
                    action=data.get('action')
                    if action not in ('undo','redo'):raise ValueError('history')
                    message=f'HST 1 {action}'
                elif op == 'key':
                    key=data.get('key');shift=data.get('shift');ctrl=data.get('ctrl');output=data.get('output',0)
                    keys={'space','x','e','tab','left','right','up','down','0','1','2','3','4','5','6','7','8','9','v','r','k','g','z','m','t','s','c','b','f','n','h','return','pageup','pagedown','plus','minus','equals','comma','period','lbracket','rbracket','f3','f4','f5','f7','f8','f9','f10','f11'}
                    if not isinstance(key,str) or key not in keys or type(shift) is not bool or type(ctrl) is not bool or type(output) is not int or not 0<=output<2**32:
                        raise ValueError('key fields')
                    if (ctrl and not (key=='z' or (key=='s' and not shift))) or (key=='r' and shift):
                        raise ValueError('key modifiers')
                    message=f'KEY 1 {key} {int(shift)} {int(ctrl)} {output}'
                elif op in ('allOff','allOn'):
                    message='AON 1' if op == 'allOn' else 'AOF 1'
                elif op == 'lightOff':
                    message='LGO 1'
                elif op == 'lightCenter':
                    message='LGC 1'
                elif op == 'lightSize':
                    a=float(data['a'])
                    if not -.12 <= a <= .12: raise ValueError('light size')
                    message=f'LGS 1 {a:.8f}'
                elif op in ('lightAt','previewBegin','previewGesture'):
                    if not 0 < group < 2**32: raise ValueError('output id')
                    if op == 'lightAt':
                        a,b=float(data['a']),float(data['b'])
                        if not (0<=a<=1 and 0<=b<=1): raise ValueError('point')
                        message=f'LGA {group} {a:.8f} {b:.8f}'
                    else:
                        nonce=data['nonce']
                        if type(nonce) is not int or not 0<nonce<2**32: raise ValueError('gesture id')
                        if op == 'previewBegin':
                            a,b=float(data['a']),float(data['b'])
                            if not (0<=a<=1 and 0<=b<=1): raise ValueError('point')
                            message=f'PGB {group} {nonce} {a:.8f} {b:.8f}'
                        else:
                            count=data['count'];points=data['points']
                            if type(count) is not int or count not in (1,2) or not isinstance(points,list) or len(points)!=8: raise ValueError('gesture')
                            values=[float(v) for v in points]
                            if not all(-2<=v<=3 for v in values): raise ValueError('point')
                            message=f'PGM {group} {nonce} {count} '+' '.join(f'{v:.8f}' for v in values)
                elif op == 'lightMove':
                    group = group or 1
                    if not 0 < group < 2**32: raise ValueError('output id')
                    a,b=float(data['a']),float(data['b'])
                    if not (-.04 <= a <= .04 and -.04 <= b <= .04): raise ValueError('light speed')
                    message=f'LGT {group} {a:.8f} {b:.8f}' 
                elif op == 'systemPower':
                    action=data.get('action')
                    if action not in ('reboot', 'shutdown') or data.get('confirmed') is not True:
                        raise ValueError('power confirmation')
                    message=f'PWR 1 {action}'
                elif op == 'testPattern':
                    enabled=data.get('enabled')
                    if type(enabled) is not bool: raise ValueError('test pattern')
                    message=f'TST 1 {int(enabled)}'
                elif op == 'micMonitor':
                    enabled=data.get('enabled')
                    if type(enabled) is not bool: raise ValueError('MIC monitor')
                    message=f'MNT 1 {int(enabled)}'
                elif op == 'autostart':
                    enabled=data.get('enabled')
                    if type(enabled) is not bool: raise ValueError('autostart')
                    message=f'AST 1 {int(enabled)}'
                elif op == 'shutdownAt':
                    clock=data.get('time')
                    if not isinstance(clock,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',clock):
                        raise ValueError('local time')
                    message=f'SDC 1 {int(clock[:2])*60+int(clock[3:])}'
                elif op == 'shutdownTimer':
                    minutes=data.get('minutes')
                    if type(minutes) is not int or not 0<=minutes<=600: raise ValueError('timer')
                    message=f'SDT 1 {minutes}'
                elif op == 'convertRefresh':
                    if data.get('confirmed') is not True: raise ValueError('conversion confirmation')
                    profile = data.get('profile')
                    if profile is not None and profile not in ('AUTO','480P','720P','ORIGINAL'):
                        raise ValueError('conversion profile')
                    message = 'CVR 1' if profile is None else 'CVR 1 ' + profile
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
                elif op == 'replaceVideo':
                    filename=data.get('filename','')
                    if not isinstance(filename,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}',filename):
                        raise ValueError('replace filename')
                    if Path(filename).suffix.lower() not in {'.mp4','.m4v','.mov','.mkv','.avi','.webm','.ogv','.mpg','.mpeg'}:
                        raise ValueError('replace type')
                    message=f'RPL {group} {filename}'
                elif op == 'resetSection':
                    section=data.get('section')
                    if section not in ('timeline','transform','params'): raise ValueError('reset section')
                    message=f'RST {group} {section}'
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
                elif op == 'timelineMarker':
                    revision=data.get('revision');action=data.get('action');index=data.get('index')
                    if not isinstance(revision,str) or not re.fullmatch(r'[0-9]{1,20}',revision): raise ValueError('marker revision')
                    if action not in ('add','set','del') or type(index) is not int or (index!=-1 if action=='add' else not 0<=index<128): raise ValueError('marker index')
                    message=f'TLM {group} {revision} {action} {index}'
                    if action!='del':
                        marker=data.get('marker')
                        if not isinstance(marker,dict): raise ValueError('marker')
                        number=marker.get('id');target=marker.get('target');sec=marker.get('sec')
                        local=marker.get('local');radio=marker.get('radio')
                        if type(number) is not int or not 1<=number<=30 or type(target) is not int or not -1<=target<=1 or type(sec) not in (int,float) or not 0<=sec<=86400 or type(local) is not bool or type(radio) is not bool: raise ValueError('marker fields')
                        message+=f' {number} {sec:.9f} {int(local)} {int(radio)} {target}'
                elif op == 'timelineWait':
                    kind=data.get('kind');lo=data.get('min');hi=data.get('max')
                    if kind not in ('before','after') or type(lo) not in (int,float) or type(hi) not in (int,float) or not 0<=lo<=hi<=(5 if kind=='before' else 120):
                        raise ValueError('timeline wait range')
                    message=f'TWT {group} {kind} {lo:.7g} {hi:.7g}'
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
                    elif action == 'resetCrop':message = f'OCR {group}'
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
                elif op in ('set', 'image', 'resetParam'):
                    name = data.get('name', '')
                    if not isinstance(name, str) or not (re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}', name) or (op in ('set','resetParam') and re.fullmatch(r'blob_[a-z][a-z0-9-]{0,47}', name))):
                        raise ValueError('parameter')
                    if op == 'resetParam':
                        message=f'RSP {group} {name}'
                    else:
                        value = float(data['value'])
                        if not -1e9 < value < 1e9: raise ValueError('value')
                        message = f'{"IMG" if op == "image" else "SET"} {group} {name} {value:.7g}'
                else:
                    raise ValueError('invalid op')
                if message.startswith(('TRF ', 'OCP ', 'OWP ')) and 'gesture' in data:
                    gesture=data['gesture']
                    if type(gesture) is not int or not 1<=gesture<2**32:raise ValueError('gesture')
                    message+=f' {gesture}'
                if len(message) > 500:raise ValueError('too long')
            except (ValueError, TypeError, KeyError, OverflowError):
                return 400, {'error':'ungueltiger Befehl'}
            try:
                with controller:
                    sock.sendto(message.encode('ascii'), destination)
            except OSError:
                return 503, {'error':'MOPPER nicht bereit'}
            return 200, {'ok':True}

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
    hub=hubmod.Hub(token,slot,root,status_path,base_port,args.port,stop)
    pairing=hubmod.PairingWindow(args.qr_file,token,hub.id)
    if args.remember: threading.Thread(target=hub.loop,daemon=True).start()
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
    name = socket.gethostname().split('.')[0]
    publisher = None
    next_publish = 0.0
    next_address_check = time.monotonic()+5.0
    if args.remember:
        threading.Thread(target=discovery_loop, args=(stop,args.port,name), daemon=True).start()
    def terminate(*_): stop.set()
    signal.signal(signal.SIGTERM, terminate)
    signal.signal(signal.SIGINT, terminate)
    while not stop.wait(0.8):
        try:pairing.tick()
        except OSError:pass
        if os.getppid() != args.parent:
            break
        if time.monotonic() >= next_address_check:
            next_address_check = time.monotonic()+5.0
            addresses = lan_addresses()
            new_host = addresses[0] if addresses else '127.0.0.1'
            if new_host != host:
                try:
                    publish_qr_file(f'http://{new_host}:{args.port}/#{token}',
                                    f'{new_host}:{args.port}', args.qr_file)
                    host = new_host
                except Exception as exc:
                    print('[REMOTE] QR-Aktualisierung fehlgeschlagen:', exc, flush=True)
        if publisher is not None:
            if publisher.poll() is None:
                mdns_host = name+'.local'
            else:
                publisher = None
                mdns_host = None
        # The user may install Avahi from the native UI while remote is running.
        # Retry at low frequency, including if the daemon was temporarily down.
        if args.remember and publisher is None and time.monotonic() >= next_publish:
            next_publish = time.monotonic()+5.0
            if shutil.which('avahi-publish-service') and re.fullmatch(r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?', name):
                try:
                    publisher = subprocess.Popen(['avahi-publish-service', 'MOPPER '+name+' '+str(slot), '_mopper._tcp', str(args.port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError:
                    pass
    stop.set()
    try:pairing.close()
    except OSError:pass
    if publisher is not None and publisher.poll() is None:
        publisher.terminate()
        try: publisher.wait(timeout=2)
        except subprocess.TimeoutExpired: publisher.kill(); publisher.wait()
    server.shutdown()
    server.server_close()
    sock.close()
    return 0

if __name__ == '__main__':
    sys.exit(main())

"""Authenticated LAN peer discovery and bounded HTTP forwarding for MOPPER."""
import concurrent.futures
import fcntl
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import threading
import time
from urllib.parse import urlsplit

ID = re.compile(r'[a-f0-9]{32}')
KEY = re.compile(r'[a-f0-9]{40}')
NONCE = re.compile(r'[a-f0-9]{32}')
def valid_id(value):
    return isinstance(value,str) and ID.fullmatch(value) is not None

def instance_slot(root):
    """Keep the original slot-1 key; concurrent instances get their own keys."""
    root.mkdir(parents=True,exist_ok=True)
    explicit=os.getenv("MOPPER_REMOTE_INSTANCE","")
    if explicit and (not explicit.isdecimal() or not 1<=int(explicit)<=32):raise ValueError("MOPPER_REMOTE_INSTANCE muss 1 bis 32 sein")
    for slot in ([int(explicit)] if explicit else range(1,33)):
        fd=os.open(root/f'remote-instance-{slot}.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return slot,fd
        except BlockingIOError:
            os.close(fd)
    raise RuntimeError('MOPPER-Instanznummer bereits in Benutzung' if explicit else 'Zu viele MOPPER-Instanzen')

def peer_id(token):
    return hashlib.sha256(('mopper-instance-v1:'+token).encode()).hexdigest()[:32]

def proof(token,nonce):
    return hmac.new(token.encode(),('mopper-hub-v1:'+nonce).encode(),hashlib.sha256).hexdigest()

def allowed_ip(ip):
    try:
        addr=ipaddress.IPv4Address(ip)
        return (addr.is_private or addr.is_link_local) and not (addr.is_multicast or addr.is_unspecified)
    except ValueError:
        return False

def probe(ip,port,nonce=None):
    if not allowed_ip(ip) or not 1<=port<=65535: return None
    conn=http.client.HTTPConnection(ip,port,timeout=.7)
    try:
        conn.request('GET','/api/hub/info'+('?challenge='+nonce if nonce else ''))
        res=conn.getresponse()
        if res.status!=200: return None
        obj=json.loads(res.read(4097))
        if obj.get('service')!='MOPPER' or not valid_id(obj.get('id')):return None
        name=obj.get('name')
        if not isinstance(name,str) or not 1<=len(name)<=80:return None
        return {'id':obj['id'],'name':name,'ip':ip,'port':port,'fps':obj.get('fps'),
                'proof':obj.get('proof'),'version':obj.get('version','')}
    except (OSError,ValueError,TypeError,AttributeError,http.client.HTTPException):
        return None
    finally: conn.close()

def avahi_records():
    """Only DNS-SD MOPPER advertisements, no LAN port scanning."""
    try:
        run=subprocess.run(['avahi-browse','-rtp','_mopper._tcp'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=4,check=False,text=True)
    except (OSError,subprocess.TimeoutExpired):return []
    result=[]
    for line in run.stdout.splitlines():
        p=line.split(';')
        if len(p)<9 or p[0]!='=' or p[2]!='IPv4' or p[4]!='_mopper._tcp':continue
        try: port=int(p[8])
        except ValueError:continue
        if allowed_ip(p[7]) and 1<=port<=65535:
            name=p[6].rstrip('.').lower()
            if re.fullmatch(r'[a-z0-9-]+\.local',name):result.append((p[7],port,name))
    return list(dict.fromkeys(result))[:64]

def broadcast_endpoints():
    """Fallback on ordinary IPv4 LANs without Avahi. No control data or keys."""
    found=[]
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
            sock.sendto(b'MOPPER_DISCOVER_V1',('255.255.255.255',8766))
            until=time.monotonic()+.4
            while len(found)<64 and time.monotonic()<until:
                sock.settimeout(max(.01,until-time.monotonic()))
                try:raw,addr=sock.recvfrom(1024)
                except socket.timeout:break
                try:
                    data=json.loads(raw)
                    port=data.get('port')
                    if data.get('service')=='MOPPER' and type(port) is int and 1<=port<=65535 and allowed_ip(addr[0]):found.append((addr[0],port))
                except (ValueError,TypeError,AttributeError):continue
    except OSError:pass
    return list(dict.fromkeys(found))

class Hub:
    def __init__(self, token, slot, root, status, base_port, current_port, stop):
        self.token=token; self.id=peer_id(token); self.slot=slot
        self.root=root; self.status=status; self.base_port=base_port; self.port=current_port
        self.stop=stop; self.lock=threading.Lock(); self.peers={}; self.mdns_host=''
        self.name_file=root/f'remote-name-{slot}.txt'
        self.name=socket.gethostname().split('.')[0]+f' / MOPPER {slot}'
        try:
            name=self.name_file.read_text().strip()
            if 1<=len(name)<=80:self.name=name
        except OSError:pass

    def info(self,nonce=None):
        fps=None; version=''
        try:
            if self.status.stat().st_size<=100000:
                state=json.loads(self.status.read_bytes())
                raw=state.get('fps')
                if isinstance(raw,(int,float)) and 0<=raw<=10000:fps=round(raw,1)
                version=str(state.get('version',''))[:24]
        except (OSError,ValueError,TypeError):pass
        result={'service':'MOPPER','id':self.id,'name':self.name,'fps':fps,'version':version}
        if isinstance(nonce,str) and NONCE.fullmatch(nonce): result['proof']=proof(self.token,nonce)
        return result

    def rename(self,name):
        if not isinstance(name,str) or not 1<=len(name.strip())<=80 or any(ord(c)<32 for c in name):return False
        name=name.strip()
        tmp=self.name_file.with_suffix('.tmp')
        try:
            tmp.write_text(name)
            os.replace(tmp,self.name_file)
        except OSError:return False
        self.name=name
        return True

    def discover_once(self):
        endpoints=[('127.0.0.1',p) for p in range(self.base_port,min(self.base_port+12,65536))]
        if ('127.0.0.1',self.port) not in endpoints:endpoints.append(('127.0.0.1',self.port))
        records=avahi_records()
        endpoints += [(ip,port) for ip,port,_ in records]+broadcast_endpoints()
        endpoints=list(dict.fromkeys(endpoints))[:80]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            found=list(pool.map(lambda x:probe(*x),endpoints))
        now=time.monotonic()
        with self.lock:
            advertised={(ip,port):name for ip,port,name in records}
            self.mdns_host=next((advertised[(o['ip'],o['port'])] for o in found if o and o['id']==self.id and (o['ip'],o['port']) in advertised),'')
            for obj in found:
                if not obj or obj['id']==self.id:continue
                obj.pop('proof',None)
                obj['seen']=now
                self.peers[obj['id']]=obj
            self.peers={k:v for k,v in self.peers.items() if now-v['seen']<45}

    def loop(self):
        while not self.stop.is_set():
            self.discover_once()
            self.stop.wait(3)

    def devices(self):
        now=time.monotonic()
        mine=dict(self.info(),online=True,self=True,port=self.port)
        with self.lock:
            others=[{k:v for k,v in x.items() if k not in ('ip','seen')}|{'online':now-x['seen']<12,'self':False} for x in self.peers.values()]
        return {'self':self.id,'devices':[mine]+sorted(others,key=lambda x:x['name'].lower())}

    def open_peer(self,ident,token,timeout=5):
        # Verify the secret on the exact TCP connection used for forwarding.
        # Merely spoofing a DNS-SD advertisement never receives a credential.
        if not valid_id(ident) or not isinstance(token,str) or not KEY.fullmatch(token):return None
        if peer_id(token)!=ident:return None
        with self.lock: item=self.peers.get(ident,{}).copy()
        if not item or time.monotonic()-item['seen']>=12:return None
        ip,port=item['ip'],item['port']
        conn=http.client.HTTPConnection(ip,port,timeout=timeout)
        nonce=secrets.token_hex(16)
        try:
            conn.request('GET','/api/hub/info?challenge='+nonce)
            res=conn.getresponse()
            raw=res.read(4097)
            if res.status!=200 or conn.sock is None or len(raw)>4096:raise ValueError()
            response=json.loads(raw)
            if response.get('id')!=ident or not isinstance(response.get('proof'),str) or not hmac.compare_digest(response['proof'],proof(token,nonce)):raise ValueError()
            return conn
        except (OSError,ValueError,TypeError,AttributeError,http.client.HTTPException):
            conn.close();return None

    def target(self,ident,token):
        conn=self.open_peer(ident,token)
        if conn:
            conn.close();return True
        return False

class PairingWindow:
    """One-use 4-digit PIN, opened solely by the native QR overlay."""
    def __init__(self, qr_path, token, identity):
        self.request_path=Path(str(qr_path)+'.pair')
        self.pin_path=Path(str(qr_path)+'.pin')
        self.token=token;self.identity=identity;self.lock=threading.Lock()
        self.pin='';self.expires=0.;self.next_attempt=0.

    def _clear(self):
        self.pin='';self.expires=0.;self.next_attempt=0.
        self.pin_path.unlink(missing_ok=True)

    def tick(self):
        with self.lock:
            if self.request_path.exists():
                self.request_path.unlink(missing_ok=True)
                self._clear()
                pin=f'{secrets.randbelow(10_000):04d}'
                tmp=Path(str(self.pin_path)+'.part')
                fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,'w') as f:f.write(pin+'\n')
                os.replace(tmp,self.pin_path)
                self.pin=pin;self.expires=time.monotonic()+60;self.next_attempt=0.
            if self.pin and time.monotonic()>=self.expires:self._clear()

    def redeem(self,identity,pin):
        if identity!=self.identity or not isinstance(pin,str) or not re.fullmatch(r'[0-9]{4}',pin):return None
        with self.lock:
            now=time.monotonic()
            if not self.pin or now>=self.expires:
                self._clear();return None
            if now<self.next_attempt:return None
            if hmac.compare_digest(self.pin,pin):
                self._clear();return self.token
            # No lockout after wrong guesses. A short global retry delay
            # prevents automated enumeration of all four-digit codes.
            self.next_attempt=now+2.0
            return None

    def close(self):
        with self.lock:
            self._clear();self.request_path.unlink(missing_ok=True)

def redeem_peer(hub,identity,pin):
    # Accept legacy 8-digit pins only when forwarding to an older target.
    if not valid_id(identity) or not isinstance(pin,str) or not re.fullmatch(r'(?:[0-9]{4}|[0-9]{8})',pin):return None
    with hub.lock:item=hub.peers.get(identity,{}).copy()
    if not item or time.monotonic()-item['seen']>=12:return None
    conn=http.client.HTTPConnection(item['ip'],item['port'],timeout=4)
    try:
        # PIN is short-lived, authorized on the target display, and one-use.
        # The returned high-entropy key must match the selected device ID.
        conn.request('POST','/api/hub/redeem',json.dumps({'id':identity,'pin':pin}).encode(),{'Content-Type':'application/json'})
        res=conn.getresponse();data=json.loads(res.read(4097))
        key=data.get('token','')
        if res.status==200 and KEY.fullmatch(key) and peer_id(key)==identity:return key
    except (OSError,ValueError,TypeError,AttributeError,http.client.HTTPException):pass
    finally:conn.close()
    return None

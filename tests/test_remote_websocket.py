"""Real HTTP/WebSocket server, vendored protocol, local UDP output; no GUI required."""
import base64, json, os, socket, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'remote'/'vendor'))
from wsproto import WSConnection, ConnectionType
from wsproto.events import Request, AcceptConnection, RejectConnection, TextMessage, CloseConnection, Ping

class Client:
    def __init__(self, port, origin=None):
        self.socket=socket.create_connection(('127.0.0.1',port),timeout=3)
        self.ws=WSConnection(ConnectionType.CLIENT)
        self.events=[];host=f'127.0.0.1:{port}'
        self.send(Request(host=host,target='/api/ws',extra_headers=[(b'origin',(origin or 'http://'+host).encode())]))
    def send(self,event): self.socket.sendall(self.ws.send(event))
    def next(self):
        while not self.events:
            data=self.socket.recv(4096)
            if not data: raise EOFError('connection closed')
            self.ws.receive_data(data);self.events.extend(self.ws.events())
        return self.events.pop(0)
    def json(self,data): self.send(TextMessage(data=json.dumps(data)))
    def result(self):
        text=''
        while True:
            e=self.next();assert isinstance(e,TextMessage),e
            text+=e.data
            if e.message_finished:return json.loads(text)
    def auth(self,token):
        assert isinstance(self.next(),AcceptConnection)
        self.json({'type':'auth','token':token});assert self.result()=={'type':'ready'}
    def close(self): self.socket.close()

def http_action(port,token,data):
    req=urllib.request.Request(f'http://127.0.0.1:{port}/api/action',data=json.dumps(data).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as r:return r.status,json.load(r)

with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as ctrl:
    p=Path(d); token='a'*40; (p/'status').write_text('{"sources":[]}'); (p/'token').write_text(token)
    ctrl.bind(('127.0.0.1',0));ctrl.settimeout(3)
    # Reserve a free test port. The production server can try other ports.
    with socket.socket() as reserve:reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
    proc=subprocess.Popen([sys.executable,str(root/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(p/'status'),'--qr-file',str(p/'qr'),'--token-file',str(p/'token'),'--control-port',str(ctrl.getsockname()[1]),'--port',str(port)],env=dict(os.environ,XDG_DATA_HOME=d),stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if (p/'qr').exists():break
            time.sleep(.05)
        else: raise AssertionError('server failed to start')
        # Cross-site handshakes and actions before authentication are denied.
        c=Client(port,'http://other.example');e=c.next();assert isinstance(e,RejectConnection) and e.status_code==403;c.close()
        c=Client(port);assert isinstance(c.next(),AcceptConnection);c.json({'type':'action','rid':1,'action':{'op':'allOff'}});assert c.next().code==1008;c.close()
        c=Client(port);assert isinstance(c.next(),AcceptConnection);c.json({'type':'auth','token':'b'*40});assert c.next().code==1008;c.close()
        c=Client(port);c.auth(token)
        # Test exact dispatch parity and error handling.
        cases=[({'op':'allOff'},b'AOF 1'),({'op':'allOn'},b'AON 1'),({'op':'lightMove','a':.01,'b':-.02},b'LGT 1 0.01000000 -0.02000000'),({'op':'transform','id':42,'mode':'move','a':.01,'b':-.02},b'TRF 42 move 0.01000000 -0.02000000'),({'op':'resetSection','id':42,'section':'params'},b'RST 42 params'),({'op':'lightAt','id':7,'a':.25,'b':.5},b'LGA 7 0.25000000 0.50000000'),({'op':'previewBegin','id':7,'nonce':123,'a':.25,'b':.5},b'PGB 7 123 0.25000000 0.50000000'),({'op':'previewGesture','id':7,'nonce':123,'count':2,'points':[0,0,1,1,.1,.2,.3,.4]},b'PGM 7 123 2 0.00000000 0.00000000 1.00000000 1.00000000 0.10000000 0.20000000 0.30000000 0.40000000')]
        cases.extend([
            ({'op':'timelineMarker','id':42,'revision':'123','action':'add','index':-1,'marker':{'id':7,'sec':2.5,'local':True,'radio':True,'target':0}},b'TLM 42 123 add -1 7 2.500000000 1 1 0'),
            ({'op':'timelineMarker','id':42,'revision':'456','action':'del','index':0},b'TLM 42 456 del 0'),
            ({'op':'timelineWait','id':42,'kind':'before','min':0.3,'max':5},b'TWT 42 before 0.3 5'),
            ({'op':'timelineWait','id':42,'kind':'after','min':8.2,'max':19.4},b'TWT 42 after 8.2 19.4'),
            ({'op':'shutdownAt','time':'19:45'},b'SDC 1 1185'),
            ({'op':'shutdownAt','time':'00:00'},b'SDC 1 0'),
            ({'op':'shutdownAt','time':'23:59'},b'SDC 1 1439'),
            ({'op':'shutdownTimer','minutes':0},b'SDT 1 0'),
            ({'op':'shutdownTimer','minutes':120},b'SDT 1 120'),
            ({'op':'resetParam','id':42,'name':'uAgents'},b'RSP 42 uAgents'),
            ({'op':'image','id':42,'name':'midtones','value':.5},b'IMG 42 midtones 0.5'),
            ({'op':'history','action':'undo'},b'HST 1 undo'),
            ({'op':'history','action':'redo'},b'HST 1 redo'),
            ({'op':'transform','mode':'move','a':.01,'b':0,'id':42,'gesture':4294967295},b'TRF 42 move 0.01000000 0.00000000 4294967295'),
            ({'op':'projector','id':7,'action':'crop','crop':[0,0,1,1],'gesture':5},b'OCP 7 0.0000000 0.0000000 1.0000000 1.0000000 5'),
            ({'op':'projector','id':7,'action':'warp','corner':1,'x':1,'y':0,'gesture':6},b'OWP 7 1 1.0000000 0.0000000 6'),
            ({'op':'convertRefresh','confirmed':True},b'CVR 1'),
            ({'op':'convertRefresh','confirmed':True,'profile':'720P'},b'CVR 1 720P'),
            ({'op':'convertRefresh','confirmed':True,'profile':'ORIGINAL'},b'CVR 1 ORIGINAL'),
            ({'op':'key','key':'space','shift':False,'ctrl':False},b'KEY 1 space 0 0 0'),
            ({'op':'key','key':'left','shift':True,'ctrl':False,'output':123},b'KEY 1 left 1 0 123'),
            ({'op':'key','key':'z','shift':True,'ctrl':True},b'KEY 1 z 1 1 0')])
        for rid,(payload,expected) in enumerate(cases,1):
            c.json({'type':'action','rid':rid,'action':payload});assert c.result()=={'type':'result','rid':rid,'status':200,'ok':True};assert ctrl.recv(1024)==expected
            assert http_action(port,token,payload)==(200,{'ok':True});assert ctrl.recv(1024)==expected
        # Pace validation batches within the production socket burst budget.
        time.sleep(.2)
        c.json({'type':'action','rid':20,'action':{'op':'systemPower','action':'shutdown'}});assert c.result()['status']==400
        c.json({'type':'action','rid':21,'action':{'op':'lightMove','a':2,'b':0}});assert c.result()['status']==400
        for bad in [{'op':'lightAt','id':7,'a':2,'b':0},{'op':'previewBegin','id':7,'nonce':-1,'a':0,'b':0},{'op':'previewGesture','id':7,'nonce':1,'count':2,'points':[0]*7},{'op':'previewGesture','id':7,'nonce':1,'count':1,'points':[0]*7+['nan']}]:
            c.json({'type':'action','rid':23,'action':bad});assert c.result()['status']==400
        for bad in [
            {'op':'timelineWait','id':42,'kind':'before','min':0,'max':5.1},
            {'op':'timelineWait','id':42,'kind':'after','min':9,'max':8},
            {'op':'timelineWait','id':42,'kind':'after','min':0,'max':120.1},
            {'op':'timelineWait','id':42,'kind':'before','min':False,'max':1},
            {'op':'convertRefresh','confirmed':True,'profile':'extra'},
            {'op':'convertRefresh','profile':'480P'},
            {'op':'update','action':'untrusted'},
            {'op':'history','action':'undo now'},
            {'op':'shutdownAt','time':'24:00'},
            {'op':'shutdownAt','time':'19:60'},
            {'op':'shutdownAt','time':'9:35'},
            {'op':'shutdownAt','time':'19:45Z'},
            {'op':'shutdownAt','time':True},
            {'op':'shutdownAt','time':'19:45\nPWR 1 shutdown'},
            {'op':'transform','id':42,'mode':'move','a':.01,'b':0,'gesture':True},
            {'op':'transform','id':42,'mode':'move','a':.01,'b':0,'gesture':4294967296},
            {'op':'key','key':'escape','shift':False,'ctrl':False},
            {'op':'key','key':'x\nPWR 1 shutdown','shift':False,'ctrl':False},
            {'op':'key','key':'x','shift':0,'ctrl':False},
            {'op':'key','key':'r','shift':True,'ctrl':False},
            {'op':'key','key':'a','shift':False,'ctrl':True},
            {'op':'key','key':'f','shift':False,'ctrl':False,'output':2**32},
            {'op':'key','key':'f','shift':False,'ctrl':False,'output':-1}]:
            c.json({'type':'action','rid':24,'action':bad});assert c.result()['status']==400
            try:http_action(port,token,bad);assert False
            except urllib.error.HTTPError as e:assert e.code==400
        c.json({'type':'ping'});assert c.result()=={'type':'pong'}
        # Fragmented JSON plus native ping control frame.
        c.send(TextMessage(data='{"type":"action",',message_finished=False));c.send(Ping(payload=b'test'));assert c.next().payload==b'test'
        c.send(TextMessage(data='"rid":22,"action":{"op":"lightCenter"}}',message_finished=True));assert c.result()['status']==200;assert ctrl.recv(1024)==b'LGC 1'
        # 50 Hz actual loopback traffic, no simulated transport.
        start=time.monotonic();n=100;rtts=[]
        for i in range(n):
            tick=time.monotonic();c.json({'type':'action','rid':100+i,'action':{'op':'lightMove','a':.001,'b':0}});assert c.result()['status']==200;assert ctrl.recv(1024)==b'LGT 1 0.00100000 0.00000000';rtts.append(time.monotonic()-tick)
            time.sleep(max(0,start+(i+1)*.02-time.monotonic()))
        assert time.monotonic()-start<3.0
        # A large incomplete message must not accumulate unbounded memory.
        c.send(TextMessage(data='x'*3000,message_finished=False));assert c.next().code==1009;c.close()
        # Reconnect, old HTTP path remains available.
        c=Client(port);c.auth(token);c.json({'type':'action','rid':1,'action':{'op':'lightOff'}});assert c.result()['status']==200;assert ctrl.recv(1024)==b'LGO 1';c.close()
        assert http_action(port,token,{'op':'allPause','enabled':True})==(200,{'ok':True});assert ctrl.recv(1024)==b'ALP 1 1'
        ctrl.settimeout(.1)
        try:unexpected=ctrl.recv(1024)
        except TimeoutError:pass
        else:raise AssertionError(f'unexpected UDP command {unexpected!r}')
        print(f'WebSocket + HTTP parity/auth/origin/limits/reconnect OK; 100 actual loopback commands at 50 Hz, median RTT {sorted(rtts)[n//2]*1000:.2f} ms (not Pi/WLAN/render latency)')
    finally:proc.terminate();proc.wait(timeout=5)

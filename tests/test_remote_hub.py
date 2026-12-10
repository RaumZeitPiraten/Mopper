"""Actual simultaneous remotes, persistent slots, authenticated gateway and WS."""
import os,sys,tempfile,subprocess,socket,time,json,http.client,urllib.request,urllib.error
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'remote'/'vendor'))
from wsproto import WSConnection,ConnectionType
from wsproto.events import Request,AcceptConnection,TextMessage,CloseConnection
A='a'*40; B='b'*40
def request(port,path,token=None,hub=None,body=None):
    headers={}
    if token:headers['Authorization']='Bearer '+token
    if hub:headers['X-Mopper-Hub-Key']=hub
    if body is not None:headers['Content-Type']='application/json'
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=4)
    try:
        c.request('POST' if body is not None else 'GET',path,json.dumps(body).encode() if body is not None else None,headers)
        r=c.getresponse();data=r.read();return r.status,json.loads(data)
    finally:c.close()
def wait(f,seconds=18):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        try:
            x=f()
            if x:return x
        except (OSError,http.client.HTTPException,ValueError):pass
        time.sleep(.15)
    raise AssertionError('timeout')
with tempfile.TemporaryDirectory() as d:
    p=Path(d);env=dict(os.environ,XDG_DATA_HOME=d)
    base=19865
    ctrls=[];procs=[]
    def launch(tag,token,port):
        ctrl=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);ctrl.bind(('127.0.0.1',0));ctrl.settimeout(3);ctrls.append(ctrl)
        state=p/(tag+'.state');state.write_text(json.dumps({'sources':[{'name':tag}],'fps':27 if tag=='B' else 60,'version':'test'}))
        key=p/(tag+'.key');key.write_text(token)
        proc=subprocess.Popen([sys.executable,str(root/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(state),'--qr-file',str(p/(tag+'.qr')),'--token-file',str(key),'--control-port',str(ctrl.getsockname()[1]),'--port',str(port),'--remember'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        procs.append(proc);return proc,ctrl
    def peers():
        code,body=request(base,'/api/hub/devices',A)
        return body if code==200 and len(body['devices'])>=2 else None
    try:
        a,ca=launch('A',A,base)
        wait(lambda:request(base,'/api/hub/info')[0]==200)
        b,cb=launch('B',B,base)
        wait(lambda:request(base+1,'/api/hub/info')[0]==200)
        data=wait(peers)
        peer=next(x for x in data['devices'] if not x['self']);ident=peer['id']
        assert peer['port']==base+1 and peer['fps']==27
        assert (p/'mapper/remote-pairing-2.key').read_text()==B
        assert request(base,'/api/hub/devices')[0]==403
        assert request(base,'/api/hub/pair',A,body={'id':ident,'token':A})[0]==403
        assert request(base,'/api/hub/pair',A,body={'id':ident,'token':B})[0]==200
        # No PIN before explicit local QR-open signal; then retry delay without lockout,
        # one-use redemption, and persistent credentials on the SAME hub.
        assert request(base+1,'/api/hub/redeem',body={'id':ident,'pin':'0000'})[0]==403
        def open_pin(tag):
            path=p/(tag+'.qr.pin')
            (p/(tag+'.qr.pair')).touch(mode=0o600)
            return wait(lambda:path.read_text().strip() if path.exists() else None)
        pin=open_pin('B');assert len(pin)==4 and pin.isdecimal()
        wrong='1234' if pin!='1234' else '8765'
        assert request(base,'/api/hub/pair',A,body={'id':ident,'pin':wrong})[0]==403
        assert request(base,'/api/hub/pair',A,body={'id':ident,'pin':pin})[0]==403
        time.sleep(2.1) # no lockout, same PIN remains valid
        assert request(base,'/api/hub/pair',A,body={'id':ident,'pin':pin})==(200,{'ok':True,'token':B})
        assert request(base+1,'/api/hub/redeem',body={'id':ident,'pin':pin})[0]==403
        # First/entry hub can also be paired without navigating away.
        rootid=data['self'];pin=open_pin('A')
        assert request(base,'/api/hub/redeem',body={'id':rootid,'pin':pin})==(200,{'token':A})
        assert request(base,'/api/hub/redeem',body={'id':rootid,'pin':pin})[0]==403

        route='/hub/'+ident+'/api/'
        assert request(base,route+'state',B)[0]==403
        assert request(base,route+'state',A,A)[0]==403
        assert request(base,route+'state',B,A)[1]['sources'][0]['name']=='B'
        assert request(base,route+'action',B,A,{'op':'allOff'})[0]==200
        assert cb.recv(128)==b'AOF 1'
        video=b'mock media bytes'*4096
        conn=http.client.HTTPConnection('127.0.0.1',base,timeout=5)
        try:
            conn.request('POST',route+'upload',video,{'Authorization':'Bearer '+B,'X-Mopper-Hub-Key':A,'Content-Type':'application/octet-stream','X-Filename':'test.mp4'})
            res=conn.getresponse();upload=json.loads(res.read());assert res.status==200,upload
            assert (p/'mapper/remote-uploads'/upload['filename']).read_bytes()==video
        finally:conn.close()

        assert request(base,route+'hub/name',B,A,{'name':'Buehne Nord'})[0]==200
        assert request(base+1,'/api/hub/info')[1]['name']=='Buehne Nord'
        # Real WebSocket action via gateway; peer token and hub token both required.
        def ws_test(hubkey,good):
            sock=socket.create_connection(('127.0.0.1',base),timeout=4);ws=WSConnection(ConnectionType.CLIENT)
            pending=[]
            def send(e):sock.sendall(ws.send(e))
            def get():
                while not pending:
                    raw=sock.recv(4096)
                    if not raw:raise EOFError()
                    ws.receive_data(raw);pending.extend(ws.events())
                return pending.pop(0)
            try:
                host=f'127.0.0.1:{base}';send(Request(host=host,target=route+'ws',extra_headers=[(b'origin',('http://'+host).encode())]))
                assert isinstance(get(),AcceptConnection)
                send(TextMessage(data=json.dumps({'type':'auth','token':B,'hubKey':hubkey})))
                event=get()
                if not good:assert isinstance(event,CloseConnection);return
                assert json.loads(event.data)['type']=='ready'
                send(TextMessage(data=json.dumps({'type':'action','rid':1,'action':{'op':'allOn'}})))
                assert json.loads(get().data)['status']==200
                assert cb.recv(128)==b'AON 1'
            finally:sock.close()
        ws_test(B,False);ws_test(A,True)
        b.terminate();b.wait(timeout=8)
        # Occupy former peer port to force the same instance key onto a new TCP port.
        block=socket.socket();block.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);block.bind(('0.0.0.0',base+1));block.listen()
        try:
            b2,cb2=launch('B','c'*40,base)
            wait(lambda:request(base+2,'/api/hub/info')[0]==200)
            wait(lambda:any(x['id']==ident and x['port']==base+2 for x in (peers() or {}).get('devices',[])))
            assert request(base,route+'state',B,A)[1]['sources'][0]['name']=='B'
            assert request(base,route+'action',B,A,{'op':'allPause','enabled':True})[0]==200
            assert cb2.recv(128)==b'ALP 1 1'
        finally:block.close()
    finally:
        for proc in procs:
            if proc.poll() is None:proc.terminate()
        for proc in procs:
            proc.wait(timeout=10)
        for ctrl in ctrls:ctrl.close()
print('Hub: two instances, isolated credentials, HTTP/WS exact dispatch, persistent name and identity after port change OK')

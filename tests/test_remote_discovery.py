import os,sys,tempfile,subprocess,socket,time,json,urllib.request,urllib.error,http.client
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
 p=Path(d); env=dict(os.environ,XDG_DATA_HOME=d); state=p/'state';state.write_text('{"sources":[]}'); key=p/'token';qr=p/'qr';token='a'*40
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as ctrl, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as disc:
  ctrl.bind(('127.0.0.1',0));ctrl.settimeout(3);disc.settimeout(1)
  for initial in (token,'b'*40):
   key.write_text(initial)
   proc=subprocess.Popen([sys.executable,str(root/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(state),'--qr-file',str(qr),'--token-file',str(key),'--control-port',str(ctrl.getsockname()[1]),'--port','18765','--remember'],env=env,stdout=subprocess.DEVNULL)
   try:
    for i in range(30):
     try:
      disc.sendto(b'MOPPER_DISCOVER_V1',('127.0.0.1',8766)); data,_=disc.recvfrom(1024);break
     except socket.timeout: pass
    else: raise AssertionError('no discovery')
    info=json.loads(data);assert info['service']=='MOPPER' and 'token' not in info
    url=f"http://127.0.0.1:{info['port']}/api/action"
    req=urllib.request.Request(url,data=b'{"op":"allPause","enabled":true}',headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=3) as r: assert r.status==200
    assert ctrl.recv(128)==b'ALP 1 1'
    for payload,expected in [({'op':'allOff'},b'AOF 1'),({'op':'allOn'},b'AON 1'),({'op':'lightMove','id':42,'a':.035,'b':-.012},b'LGT 42 0.03500000 -0.01200000'),({'op':'lightOff'},b'LGO 1'),({'op':'lightCenter'},b'LGC 1'),({'op':'lightMove','a':.03,'b':0},b'LGT 1 0.03000000 0.00000000'),({'op':'lightSize','a':.08},b'LGS 1 0.08000000')]+[({'op':'resetSection','id':42,'section':section},f'RST 42 {section}'.encode()) for section in ('timeline','transform','params')]:
     req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
     with urllib.request.urlopen(req,timeout=3) as r: assert r.status==200
     assert ctrl.recv(128)==expected
    conn=http.client.HTTPConnection('127.0.0.1',info['port'],timeout=3)
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
    try:
     for _ in range(3):
      conn.request('POST','/api/action',json.dumps({'op':'lightCenter'}),headers)
      response=conn.getresponse();assert response.status==200;response.read()
      assert ctrl.recv(128)==b'LGC 1'
      if _==0: first_socket=conn.sock
      else: assert conn.sock is first_socket
     conn.request('POST','/api/action','{}',headers)
     response=conn.getresponse();assert response.status==400;response.read();assert conn.sock is None
    finally:conn.close()
    for payload in ({'op':'resetSection','id':42,'section':'invalid'},{'op':'resetSection','id':0,'section':'params'}):
     req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
     try: urllib.request.urlopen(req,timeout=3)
     except urllib.error.HTTPError as e: assert e.code==400
     else: raise AssertionError('invalid reset accepted')
    for action,expected in [('resetCrop',b'OCR 42'),('reset',b'ORS 42')]:
     req=urllib.request.Request(url,data=json.dumps({'op':'projector','id':42,'action':action}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
     with urllib.request.urlopen(req,timeout=3) as r: assert r.status==200
     assert ctrl.recv(128)==expected
    try: urllib.request.urlopen(urllib.request.Request(url,data=b'{"op":"allPause","enabled":false}',headers={'Authorization':'Bearer '+'c'*40}),timeout=3)
    except urllib.error.HTTPError as e: assert e.code==403
    else: raise AssertionError('unauthorized')
   finally: proc.terminate();proc.wait(timeout=5)
 assert (p/'mapper/remote-pairing.key').stat().st_mode & 0o777==0o600
print('Persistent pairing, UDP discovery and authenticated all-pause command OK')

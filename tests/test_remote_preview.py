"""Authenticated real HTTP preview + PNG orientation; no GPU required."""
import os,sys,socket,tempfile,subprocess,time,struct,urllib.request,urllib.error,zlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as ctrl:
 p=Path(d);token='a'*40;(p/'token').write_text(token);(p/'state').write_text('{}');ctrl.bind(('127.0.0.1',0));ctrl.settimeout(3)
 with socket.socket() as reserve:reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
 proc=subprocess.Popen([sys.executable,str(root/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(p/'state'),'--qr-file',str(p/'qr'),'--token-file',str(p/'token'),'--control-port',str(ctrl.getsockname()[1]),'--port',str(port)],env=dict(os.environ,XDG_DATA_HOME=d),stdout=subprocess.DEVNULL)
 def request(mode='2',auth=True,suffix=''):
  req=urllib.request.Request(f'http://127.0.0.1:{port}/api/preview?mode={mode}{suffix}',headers={'Authorization':'Bearer '+token} if auth else {})
  try:
   with urllib.request.urlopen(req,timeout=3) as r:return r.status,r.read()
  except urllib.error.HTTPError as e:return e.code,e.read()
 try:
  for _ in range(100):
   if (p/'qr').exists():break
   time.sleep(.05)
  assert request(auth=False)[0]==403
  assert request('9')[0]==400
  assert request()[0]==204;assert ctrl.recv(512)==b'PRV 1 2'
  # bottom red, top blue; alpha intentionally not opaque
  f=p/'state.preview';f.write_bytes(struct.pack('=II',1,2)+bytes([255,0,0,0,0,0,255,1]))
  code,png=request();assert code==200 and png.startswith(b'\x89PNG\r\n\x1a\n')
  pos=8;compressed=b''
  while pos<len(png):
   n=struct.unpack_from('>I',png,pos)[0];tag=png[pos+4:pos+8];payload=png[pos+8:pos+8+n]
   if tag==b'IDAT':compressed+=payload
   pos+=12+n
  assert zlib.decompress(compressed)==bytes([0,0,0,255,0,255,0,0])
  os.utime(f,(time.time()-5,time.time()-5));assert request()[0]==204
  f.write_bytes(struct.pack('=II',721,720));assert request()[0]==204
  for output,pixel in [(11,bytes([255,0,0,255])),(22,bytes([0,255,0,255]))]:
   (p/f'state.preview.{output}').write_bytes(struct.pack('=II',1,1)+pixel)
  assert request(suffix='&output=11&target=11')[0]==200
  assert ctrl.recv(512)==b'PRV 1 2 11'
  code,a=request(suffix='&output=11&target=0');assert code==200
  assert ctrl.recv(512)==b'PRV 1 2 0'
  code,b=request(suffix='&output=22&target=0');assert code==200 and a!=b
  assert request(suffix='&output=../../token')[0]==400
  print('Preview HTTP authentication, lease, PNG orientation and stale/invalid frame handling OK')
 finally:proc.terminate();proc.wait(timeout=5)

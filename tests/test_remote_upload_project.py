"""Remote service upload, project placement, atomic completion and HTTP validation."""
import http.client,json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
base=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);root=p/'project';root.mkdir()
    marker=root/'.mopper-project';marker.write_text('MOPPER PROJECT 1\n')
    token='a'*40;(p/'token').write_text(token);(p/'state').write_text('{}')
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp,socket.socket() as reservation:
        udp.bind(('127.0.0.1',0));udp.settimeout(3)
        reservation.bind(('127.0.0.1',0));port=reservation.getsockname()[1];reservation.close()
        command=[sys.executable,str(base/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(p/'state'),
                 '--qr-file',str(p/'qr'),'--token-file',str(p/'token'),'--control-port',str(udp.getsockname()[1]),
                 '--port',str(port),'--upload-dir',str(root/'remote-uploads'),'--require-marker']
        child=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def request(url,data,headers):
            conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
            try:
                conn.request('POST',url,body=data,headers={'Authorization':'Bearer '+token,**headers})
                resp=conn.getresponse();return resp.status,json.loads(resp.read())
            finally:conn.close()
        try:
            for _ in range(50):
                if child.poll() is not None:raise RuntimeError('server not running')
                try:
                    with socket.create_connection(('127.0.0.1',port),timeout=.1):break
                except OSError:time.sleep(.1)
            status,result=request('/api/upload',b'movie bytes',{'X-Filename':'Test%20Film.mp4','Content-Type':'application/octet-stream'})
            assert status==200 and result['ok']
            filename=result['filename'];dest=root/'remote-uploads'/filename
            assert dest.read_bytes()==b'movie bytes' and list(dest.parent.iterdir())==[dest]
            status,result=request('/api/action',json.dumps({'op':'import','filename':filename}).encode(),{'Content-Type':'application/json'})
            assert status==200 and udp.recv(512)==('UPL 1 '+filename).encode()
            def action(payload, headers=None):
                return request('/api/action',json.dumps(payload).encode(),
                    {'Content-Type':'application/json',**(headers or {})})
            for cmd,wire in [
                ({'op':'systemPower','action':'reboot','confirmed':True},b'PWR 1 reboot'),
                ({'op':'systemPower','action':'shutdown','confirmed':True},b'PWR 1 shutdown'),
                ({'op':'testPattern','enabled':True},b'TST 1 1'),
                ({'op':'testPattern','enabled':False},b'TST 1 0'),
                ({'op':'image','id':7,'name':'contrast','value':0.75},b'IMG 7 contrast 0.75')]:
                assert action(cmd)[0]==200 and udp.recv(512)==wire
            assert action({'op':'replaceVideo','id':7,'filename':filename})[0]==200
            assert udp.recv(512)==('RPL 7 '+filename).encode()
            assert action({'op':'replaceVideo','id':0,'filename':filename})[0]==400
            assert action({'op':'replaceVideo','id':7,'filename':'../evil.mp4'})[0]==400
            assert action({'op':'replaceVideo','id':7,'filename':'image.png'})[0]==400
            assert action({'op':'replaceVideo','id':7,'filename':filename},{'Authorization':'Bearer wrong'})[0]==403
            assert action({'op':'systemPower','action':'reboot'})[0]==400
            assert action({'op':'systemPower','action':'reboot;echo x','confirmed':True})[0]==400
            assert action({'op':'systemPower','action':'shutdown','confirmed':True},{'Authorization':'Bearer wrong'})[0]==403
            assert action({'op':'testPattern','enabled':1})[0]==400
            print('Power, grid and contrast API: authenticated, strict enum/bool and confirmation OK (mock UDP only)')
            marker.unlink()
            status,result=request('/api/upload',b'x',{'X-Filename':'next.mp4'})
            assert status==503 and list(dest.parent.iterdir())==[dest]
            print('HTTP upload writes only complete files inside chosen project; disconnected project rejected')
        finally:
            child.terminate();child.wait(timeout=5)

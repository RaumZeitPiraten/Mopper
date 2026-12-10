import pathlib, sys, socketserver, ssl, threading, tempfile, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ip_camera_dialog import request, open_port

class Reply(socketserver.StreamRequestHandler):
    def handle(self):
        req = self.rfile.readline()
        while self.rfile.readline().strip():
            pass
        if req.startswith(b'DESCRIBE'):
            if b'/live ' in req:
                self.wfile.write(b'RTSP/1.0 200 OK\r\nCSeq: 1\r\nContent-Type: application/sdp\r\n\r\n')
            else:
                self.wfile.write(b'RTSP/1.0 404 Not Found\r\nCSeq: 1\r\n\r\n')
        elif req.startswith(b'GET /stream '):
            self.wfile.write(b'HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n')
        else:
            self.wfile.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n')

def test(secure=False, context=None):
    with socketserver.ThreadingTCPServer(('127.0.0.1',0),Reply) as s:
        if secure:
            s.socket=context.wrap_socket(s.socket,server_side=True)
        t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        p=s.server_address[1]; host='127.0.0.1'
        rtsp='rtsps' if secure else 'rtsp'; http='https' if secure else 'http'
        assert request(host,p,rtsp,'/live')[1]=='RTSP / SDP'
        assert request(host,p,rtsp,'/wrong') is None
        assert request(host,p,http,'/stream')[1]=='HTTP / MJPEG'
        assert request(host,p,http,'/') is None
        s.shutdown();t.join()

test()
with tempfile.TemporaryDirectory() as d:
    cert=d+'/cert.pem';key=d+'/key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-keyout',key,'-out',cert],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key);test(True,ctx)
print('Local RTSP/RTSPS and HTTP/HTTPS MJPEG discovery tests passed.')

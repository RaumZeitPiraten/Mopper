# Exercise the actual GStreamer description from the C++ source with a local
# synthetic HTTP multipart JPEG server. Runtime libraries suffice, no headers.
import ctypes as C, ctypes.util, io, pathlib, re, ast, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image
src=(pathlib.Path(__file__).resolve().parents[1]/'pimapper-modular.cpp').read_text()
part=src.split('}else if(device.rfind("ip:",0)==0){',1)[1].split('}else if(device=="test")',1)[0]
def quoted(line):return ''.join(ast.literal_eval(x) for x in re.findall(r'"(?:\\.|[^"\\])*"',line))
base=next(line for line in part.splitlines() if 'souphttpsrc name=pm_ip_source' in line)
queue=next(line for line in part.splitlines() if 'queue max-size-buffers' in line)
pipeline=quoted(base)+quoted(queue)+'video/x-raw,format=I420 ! appsink name=sink sync=false max-buffers=1 drop=true'
out=io.BytesIO();Image.new('RGB',(96,64),(190,60,20)).save(out,'JPEG');data=out.getvalue()
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200);self.send_header('Content-Type','multipart/x-mixed-replace; boundary=frame');self.end_headers()
        try:
            for i in range(500):
                self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(data)).encode()+b'\r\n\r\n'+data+b'\r\n');self.wfile.flush();time.sleep(.04)
        except (BrokenPipeError,ConnectionResetError):pass
    def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
gst=C.CDLL(C.util.find_library('gstreamer-1.0'));app=C.CDLL(C.util.find_library('gstapp-1.0'));gobj=C.CDLL(C.util.find_library('gobject-2.0'));P=C.c_void_p
def fn(lib,name,ret,args):
    f=getattr(lib,name);f.restype=ret;f.argtypes=args;return f
fn(gst,'gst_init',None,[P,P])(None,None)
parse=fn(gst,'gst_parse_launch',P,[C.c_char_p,C.POINTER(P)])
get=fn(gst,'gst_bin_get_by_name',P,[P,C.c_char_p]);state=fn(gst,'gst_element_set_state',C.c_int,[P,C.c_int]);unref=fn(gst,'gst_object_unref',None,[P]);pull=fn(app,'gst_app_sink_try_pull_sample',P,[P,C.c_uint64]);setprop=gobj.g_object_set;setprop.argtypes=[P,C.c_char_p];setprop.restype=None
err=P();p=parse(pipeline.encode(),C.byref(err));assert p and not err.value,pipeline
u=get(p,b'pm_ip_source');sink=get(p,b'sink');assert u and sink
setprop(u,b'location',C.c_char_p(f'http://127.0.0.1:{server.server_port}/stream'.encode()),P());unref(u)
try:
    start=time.monotonic();assert state(p,4)!=0
    for _ in range(3):
        sample=pull(sink,5_000_000_000);assert sample,'No MJPEG frame decoded'
        fn(gst,'gst_sample_unref',None,[P])(sample)
    assert time.monotonic()-start<5, 'Must decode while server is live, before EOS'
    print('HTTP MJPEG: 3 frames decoded by actual IP camera pipeline')
finally:
    state(p,1);unref(sink);unref(p);server.shutdown()

"""Optional real browser smoke test (requires local Chromium + Playwright)."""
import json, os, socket, subprocess, sys, tempfile, time, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as ctrl:
    p=Path(d); token='a'*40
    status={'sources':[],'controls':[],'selected':0,'fps':30,'version':'1.4.50','outputs':1,'allPaused':False,'canvas':{'width':720,'height':720},'monitors':[{'display':1,'x':0,'y':0,'width':720,'height':720,'active':True}], 'projectors':[{'id':1,'display':1,'name':'Monitor','width':720,'height':720,'crop':[0,0,1,1],'warp':[[0,0],[1,0],[1,1],[0,1]],'edgeMask':{'enabled':False,'edges':[.08]*4}}]}
    (p/'status').write_text(json.dumps(status)); (p/'token').write_text(token)
    ctrl.bind(('127.0.0.1',0));ctrl.settimeout(3)
    with socket.socket() as reserve:reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
    proc=subprocess.Popen([sys.executable,str(root/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(p/'status'),'--qr-file',str(p/'qr'),'--token-file',str(p/'token'),'--control-port',str(ctrl.getsockname()[1]),'--port',str(port)],env=dict(os.environ,XDG_DATA_HOME=d),stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if (p/'qr').exists():break
            time.sleep(.05)
        else: raise AssertionError('server failed to start')
        url=f'http://127.0.0.1:{port}/#{token}'
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':430,'height':860},has_touch=True,is_mobile=True)
            errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
            actions=[];page.on('request',lambda r: actions.append(r.url) if r.method=='POST' else None)
            page.goto(url);page.get_by_text('● VERBUNDEN · WS',exact=True).wait_for(timeout=6000)
            page.locator('#all-pause').click();assert ctrl.recv(1024)==b'ALP 1 1';assert not actions
            page.locator('[data-tab="transform"]').click();page.locator('#flashlight-mode').click();assert ctrl.recv(1024)==b'LGC 1'
            box=page.locator('#joystick').bounding_box();page.mouse.move(box['x']+box['width']*.75,box['y']+box['height']*.5);page.mouse.down();page.wait_for_timeout(300);page.mouse.up()
            ctrl.settimeout(.1);moves=[]
            while True:
                try:moves.append(ctrl.recv(1024))
                except TimeoutError:break
            assert len(moves)>=7 and all(x.startswith(b'LGT ') for x in moves),moves
            assert not actions and not errors,errors
            # Simulate unavailable WebSocket in real browser; existing POST path remains.
            page.close();ctrl.settimeout(3)
            page=browser.new_page();page.route_web_socket('**/api/ws',lambda ws:ws.close())
            page.goto(url);page.get_by_text('● VERBUNDEN · HTTP',exact=True).wait_for(timeout=6000)
            with page.expect_request(lambda r:r.method=='POST' and r.url.endswith('/api/action')):
                page.locator('#all-pause').click()
            assert ctrl.recv(1024)==b'ALP 1 1'
            browser.close()
            print(f'Chromium: WS control, real joystick ({len(moves)} datagrams / 300 ms), HTTP fallback, no JS error OK')
    finally:proc.terminate();proc.wait(timeout=5)

"""Real Chromium preview, clean fullscreen and WS pointer routing with two mock outputs."""
import json,os,socket,subprocess,sys,tempfile,time,struct,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as ctrl:
 p=Path(d);token='a'*40
 monitors=[dict(display=i+1,x=i*800,y=0,width=800,height=600,active=True) for i in range(2)]
 projectors=[dict(id=i+11,display=i+1,name='Monitor',width=800,height=600,crop=[0,0,1,1],warp=[[0,0],[1,0],[1,1],[0,1]],edgeMask=dict(enabled=False,edges=[.08]*4)) for i in range(2)]
 status=dict(sources=[],controls=[],selected=0,fps=30,version='1.4.53',outputs=2,allPaused=False,canvas=dict(width=1600,height=600),monitors=monitors,projectors=projectors)
 (p/'status').write_text(json.dumps(status));(p/'token').write_text(token)
 for i in range(2):(p/f'status.preview.{i+11}').write_bytes(struct.pack('=II',4,3)+bytes([255,80,50,255])*12)
 ctrl.bind(('127.0.0.1',0));ctrl.settimeout(.1)
 with socket.socket() as reserve:reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
 proc=subprocess.Popen([sys.executable,str(root/'remote_control.py'),'--parent',str(os.getpid()),'--status',str(p/'status'),'--qr-file',str(p/'qr'),'--token-file',str(p/'token'),'--control-port',str(ctrl.getsockname()[1]),'--port',str(port)],env=dict(os.environ,XDG_DATA_HOME=d),stdout=subprocess.DEVNULL)
 def drain():
  result=[]
  while True:
   try:result.append(ctrl.recv(1024).decode())
   except TimeoutError:return result
 try:
  for _ in range(100):
   if (p/'qr').exists():break
   time.sleep(.05)
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
   page=browser.new_page(viewport=dict(width=900,height=700),has_touch=True)
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(f'http://127.0.0.1:{port}/#{token}');page.wait_for_function("document.querySelector('#connection').textContent.includes('WS')")
   page.locator('[data-tab="canvas"]').click();page.locator('#preview-quality').select_option('2')
   page.locator('#preview-image').wait_for(state='visible')
   page.locator('#preview-fullscreen').click()
   page.wait_for_function("document.querySelector('#preview-card').classList.contains('preview-full')")
   assert not page.locator('#preview-target').is_visible() and not page.locator('#preview-quality').is_visible() and not page.locator('#preview-fullscreen').is_visible()
   assert page.locator('#preview-menu-toggle').is_visible() and not page.locator('#preview-menu').is_visible()
   page.locator('#preview-menu-toggle').click()
   assert 'QUER' in page.locator('#preview-orientation-label').inner_text()
   lamp=page.locator('#preview-lamp-size').bounding_box()
   page.mouse.move(lamp['x']+20,lamp['y']+lamp['height']/2);page.mouse.down()
   page.mouse.move(lamp['x']+60,lamp['y']+lamp['height']/2,steps=6);page.wait_for_timeout(120);page.mouse.up()
   assert not page.locator('#preview-menu').is_visible()
   assert any(m.startswith('LGS 1 ') and float(m.split()[2])>0 for m in drain())
   def refresh():
    for i in range(2):os.utime(p/f'status.preview.{i+11}',None)
   refresh();page.wait_for_timeout(100)
   # Image spans 900 x 337.5 centered vertically; x=.75 chooses right output.
   page.mouse.move(675,350);page.mouse.down();page.wait_for_timeout(160);page.mouse.up()
   msgs=drain();light=[x for x in msgs if x.startswith('LGA ')]
   assert light and all(x.startswith('LGA 12 ') for x in light),msgs
   _,_,x,y=light[0].split();assert abs(float(x)-.5)<.05 and abs(float(y)-.5)<.05,light
   page.mouse.dblclick(675,350);page.wait_for_function("!document.querySelector('#preview-card').classList.contains('preview-full')")
   assert page.locator('#preview-quality').is_visible()
   refresh();page.locator('#preview-fullscreen').click();page.wait_for_timeout(100)
   page.locator('#preview-menu-toggle').click()
   page.locator('#preview-menu [data-preview-mode="media"]').click()
   assert not page.locator('#preview-menu').is_visible()
   page.mouse.move(225,350);page.mouse.down();page.wait_for_timeout(80);page.mouse.move(275,370,steps=6);page.wait_for_timeout(90);page.mouse.up()
   messages=drain();starts=[m for m in messages if m.startswith('PGB 11 ')];moves=[m for m in messages if m.startswith('PGM 11 ')]
   assert starts and moves,messages
   assert starts[0].split()[2]==moves[0].split()[2]
   # Two simultaneous pointers: the gesture uses two coordinate pairs.
   cdp=page.context.new_cdp_session(page)
   def touch(kind,pts):cdp.send('Input.dispatchTouchEvent',dict(type=kind,touchPoints=[dict(x=x,y=y,id=i) for i,x,y in pts]))
   refresh();touch('touchStart',[(1,170,330)]);page.wait_for_timeout(80);touch('touchStart',[(1,170,330),(2,260,370)]);page.wait_for_timeout(50);touch('touchMove',[(1,150,310),(2,285,390)]);page.wait_for_timeout(100);touch('touchEnd',[]);page.wait_for_timeout(50)
   messages=drain();assert any(m.startswith('PGM 11 ') and m.split()[3]=='2' for m in messages),messages
   page.locator('#preview-menu-toggle').click();page.locator('#preview-menu-exit').click()
   page.wait_for_function("!document.querySelector('#preview-card').classList.contains('preview-full')")
   assert not errors,errors
   browser.close()
   print('Chromium: two-monitor absolute light, fullscreen controls hidden, double-click/ESC exit, one/two-finger media UDP routing OK')
 finally:proc.terminate();proc.wait(timeout=5)

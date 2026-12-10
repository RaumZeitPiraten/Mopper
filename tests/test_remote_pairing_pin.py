"""PIN is locally armed, expiring, one-use and rate limited."""
import sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pm_remote_hub import PairingWindow,peer_id
token='a'*40
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'qr';w=PairingWindow(p,token,peer_id(token))
 assert w.redeem(w.identity,'1234') is None
 w.request_path.touch(mode=0o600);w.tick();pin=w.pin
 assert len(pin)==4 and w.pin_path.stat().st_mode&0o777==0o600
 assert w.redeem('f'*32,pin) is None
 w.expires=time.monotonic()-1
 assert w.redeem(w.identity,pin) is None and not w.pin_path.exists()
 w.request_path.touch(mode=0o600);w.tick();pin=w.pin
 wrong='1234' if pin!='1234' else '4321'
 for _ in range(10):
  assert w.redeem(w.identity,wrong) is None
  assert w.pin==pin
  assert w.redeem(w.identity,pin) is None
  w.next_attempt=time.monotonic()-1
 assert w.redeem(w.identity,pin)==token
 assert w.redeem(w.identity,pin) is None
 w.close()
print('PIN: manual activation, file permissions, wrong identity, delay without lockout, expiry and one-time use OK')

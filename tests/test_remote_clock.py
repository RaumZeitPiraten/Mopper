"""No clock or system configuration changes during tests."""
from pathlib import Path
import sys, tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import remote_clock as c
with patch.object(c.time,'clock_settime_ns') as clock, patch.object(c.subprocess,'run') as run:
    for bad in ['time 0','time 4102444800000','zone ../etc','zone -h','zone Europe/Berlin;id','time 1700000000000 extra']:
        try: c.execute(bad);assert False
        except ValueError: pass
    for data in [dict(kind='time',value=1700000000000),dict(kind='time',value=True,confirmed=True)]:
        try: c.apply(data);assert False
        except ValueError: pass
    assert not clock.called and not run.called
    c.execute('time 1800000000123')
    clock.assert_called_once_with(c.time.CLOCK_REALTIME,1800000000123000000)
    c.execute('zone Europe/Berlin')
    assert run.call_args.args[0][-2:]==['set-timezone','Europe/Berlin']
    run.return_value.returncode=0
    with patch.object(c,'HELPER',Path(__file__)):
        assert c.apply(dict(kind='time',value=1800000000123,confirmed=True))[0]==200
        assert run.call_args.kwargs['input']=='time 1800000000123\n'
        run.return_value.returncode=1
        assert c.apply(dict(kind='zone',value='UTC',confirmed=True))[0]==409
print('Clock validation, confirmation and isolated writes OK')

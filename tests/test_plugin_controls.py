import copy, json, sys, zipfile, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plugin_controls import runtime_schema
with zipfile.ZipFile(sys.argv[1]) as z:
    meta=json.loads(z.read('manifest.json'))
    src=z.read('gstpmblob.cpp').decode()
    for f in meta['files']:
        assert hashlib.sha256(z.read(f['path'])).hexdigest()==f['sha256']
assert len(meta['controls'])==22
for c in meta['controls']:
    assert '"'+c['id']+'"' in src
schema=runtime_schema(meta)
assert schema.count('\n')==23
m=copy.deepcopy(meta);m['controls'].append(dict(id='new-gain',group='NEW',label='GAIN',type='float',min=-1,max=1,step=.25,default=0))
assert 'new-gain|GAIN|NEW|float|-1|1|0.25|0|-' in runtime_schema(m)
for update in ({'id':'../bad'},{'id':meta['controls'][0]['id']},{'label':'bad|line'},{'default':float('nan')},{'step':0}):
    bad=copy.deepcopy(m);bad['controls'][-1].update(update)
    try:runtime_schema(bad)
    except ValueError:pass
    else:raise AssertionError(update)
print('Manifest validation, checksums and arbitrary new property: OK')

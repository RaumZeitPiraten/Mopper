"""Normalize opt-in plugin control manifests into a small, bounded runtime schema."""
import math
import re

ID = re.compile(r'[a-z][a-z0-9-]{0,47}\Z')

def runtime_schema(meta):
    if meta.get('controls_api') != 1:
        return None
    rows = meta.get('controls')
    if not isinstance(rows, list) or not 1 <= len(rows) <= 56:
        raise ValueError('controls: 1–56 Einträge erwartet')
    seen, groups, out = set(), {}, []
    def label(value, limit):
        if not isinstance(value, str) or not value or len(value.encode()) > limit or any(ord(c)<32 or c in '|\x7f' for c in value):
            raise ValueError('Ungültiger Control-Text')
        return value
    def number(value):
        if type(value) not in (float,int) or not math.isfinite(value) or abs(value)>1e7:
            raise ValueError('Ungültiger Control-Wert')
        return float(value)
    for c in rows:
        ident = c['id']
        if not isinstance(ident,str) or not ID.fullmatch(ident) or ident in seen:
            raise ValueError('Ungültige/doppelte Control-ID')
        seen.add(ident)
        group = label(c.get('group','PARAMETER'), 40)
        groups[group] = groups.get(group,0)+1
        if len(groups)>8 or groups[group]>7:
            raise ValueError('Maximal 8 Gruppen mit je 7 Reglern')
        kind = c['type']
        options=[]
        if kind == 'bool':
            lo, hi, step = 0.,1.,1.
            if type(c['default']) is not bool: raise ValueError('Bool erwartet')
            default = float(c['default'])
        elif kind == 'choice':
            opts=c['values']
            if not isinstance(opts,list) or not 2<=len(opts)<=12: raise ValueError('Choice: 2–12 Werte')
            options=[label(x,32) for x in opts]
            lo,hi,step=0.,float(len(options)-1),1.
            default=number(c['default'])
        elif kind in ('int','float'):
            lo,hi=number(c['min']),number(c['max'])
            step=number(c.get('step',1 if kind=='int' else .01))
            default=number(c['default'])
        else: raise ValueError('Unbekannter Control-Typ')
        if not lo<hi or not 0<step<=hi-lo or not lo<=default<=hi:
            raise ValueError('Ungültiger Wertebereich')
        if kind in ('int','choice') and any(x!=round(x) for x in (lo,hi,step,default)):
            raise ValueError('Ganzzahl erwartet')
        # Delimiter is safe: all strings checked above.
        fields=[ident,label(c['label'],80),group,kind,*[format(x,'.17g') for x in (lo,hi,step,default)],label(c.get('unit','-') or '-',16),*options]
        out.append('|'.join(fields))
    return 'mapper-controls-v1\n'+'\n'.join(out)+'\n'

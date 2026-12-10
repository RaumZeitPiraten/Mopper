"""Compile actual legacy/new N record parser and serializer."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
a=s.index("} else if(line[0]=='N' && curWin && !curWin->layers.empty()){")
b=s.index("} else if (line[0]=='F'",a)
branch=s[a+len('} else '):b]+'}'
save=next(line.strip() for line in s.splitlines() if 'f << "N " << l->loopPauseMode' in line)
code='''#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>
#include <sstream>
struct Layer {int loopPauseMode=0;double loopPauseMin=0,loopPauseMax=0,triggerDelayMin=0,triggerDelayMax=0;};
struct Window {std::vector<Layer*> layers;};
void load(Layer& l,const std::string& line){Window w{{&l}};Window* curWin=&w;
'''+branch+'''}
std::string store(Layer* l){std::ostringstream f;
'''+save+'''return f.str();}
int main(){Layer a,b,c,d,e;
load(a,"N 0 5 10");assert(a.loopPauseMin==0&&a.loopPauseMax==0&&a.triggerDelayMax==0);
load(b,"N 1 4.5 10");assert(b.loopPauseMode==2&&b.loopPauseMin==4.5&&b.loopPauseMax==4.5&&b.triggerDelayMax==0);
load(c,"N 2 8.2 19.4");assert(c.loopPauseMin==8.2&&c.loopPauseMax==19.4);
load(d,"N 2 3 8 .3 1.5");load(e,store(&d));assert(e.loopPauseMin==3&&e.loopPauseMax==8&&e.triggerDelayMin==.3&&e.triggerDelayMax==1.5);
load(e,"N 2 0 300 -1 8");assert(e.loopPauseMax==120&&e.triggerDelayMin==0&&e.triggerDelayMax==5);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(code);exe=p.with_suffix('');subprocess.run(['g++','-std=c++17',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('Wait range session roundtrip and migration of all three legacy modes OK.')

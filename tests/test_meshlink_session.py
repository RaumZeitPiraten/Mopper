"""Compile the real session parsing branches to test old/new marker serialization."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
branches=[]
for key in ('FFT_MARK ','TL_MARK '):
    line=next(l.strip() for l in src.splitlines() if l.strip().startswith('else if(line.rfind("'+key))
    branches.append(line.removeprefix('else '))
code=r'''
#include <map>
#include <vector>
#include <string>
#include <cstdio>
#include <cassert>
#include "pm_meshlink.h"
#include "pm_mic_fft.h"
#include "pm_timeline_triggers.h"
std::vector<pm_fft::Marker> g_fftMarkers;
std::map<uint64_t,pm_tl::Track> g_tlTracks;
void load(const std::string& line){
'''+ '\n'.join(branches)+r'''
}
int main(){
    load("FFT_MARK 7 440 100 0.35 650 1 1 1");
    load("FFT_MARK 7 440 100 0.35 650 1 1 1 4");
    load("FFT_MARK 7 440 100 0.35 650 1 1 1 99");
    assert(g_fftMarkers.size()==3 && g_fftMarkers[0].target==-1 && g_fftMarkers[1].target==pm_meshlink::target_event && g_fftMarkers[2].target==-1);
    load("TL_MARK 5 7 2.5 1 1");
    load("TL_MARK 5 7 2.5 1 1 11");
    load("TL_MARK 5 7 2.5 1 1 99");
    auto& m=g_tlTracks[5].markers;
    assert(m.size()==3 && m[0].target==-1 && m[1].target==pm_meshlink::target_event && m[2].target==-1);
    assert(m[1].sec==2.5 && m[1].radio && m[1].local);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.cpp';p.write_text(code)
    exe=Path(d)/'test'
    subprocess.run(['g++','-std=c++17','-I',str(root),str(p),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)

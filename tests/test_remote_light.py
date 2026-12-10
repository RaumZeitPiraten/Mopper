"""Compile actual auto-center and native remote commands with minimal SDL stubs."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
region=s[s.index('static uint32_t g_remoteLightTick='):s.index('// GL_QUADS statt glLineWidth')]
commands=s[s.index('    if(verb=="LGC"'):s.index('    if(verb=="ALP"')]
pre=r'''
#include <cassert>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <sstream>
#include "pm_cursor_settings.h"
struct SDL_Rect{int x,y,w,h;};struct SDL_Point{int x,y;};
static SDL_Rect displays[]={{-1920,0,1920,1080},{0,0,1920,1080},{5000,0,1000,1000}};
static int SDL_GetDisplayBounds(int i,SDL_Rect* r){if(i<0||i>2)return -1;*r=displays[i];return 0;}
static void SDL_UnionRect(const SDL_Rect*a,const SDL_Rect*b,SDL_Rect*r){int x=std::min(a->x,b->x),y=std::min(a->y,b->y);*r={x,y,std::max(a->x+a->w,b->x+b->w)-x,std::max(a->y+a->h,b->y+b->h)-y};}
static bool SDL_PointInRect(const SDL_Point*p,const SDL_Rect*r){return p->x>=r->x&&p->y>=r->y&&p->x<r->x+r->w&&p->y<r->y+r->h;}
static uint32_t SDL_GetTicks(){return 100;}
struct Window{bool isOverviewTool=false,isTimelineTool=false,outputEnabled=true;int displayIdx=0;};
static std::vector<Window*> g_windows;
'''
post=r'''
int main(){Window a,b,c;b.displayIdx=1;c.displayIdx=2;c.outputEnabled=false;g_windows={&a,&b,&c};
run("LGC 1");assert(g_remoteLightX==.5f&&g_remoteLightY==.5f&&g_remoteLightTick==100);
run("LGT 1 .03 -.02");assert(std::abs(g_remoteLightX-.53f)<1e-5&&std::abs(g_remoteLightY-.48f)<1e-5);
float r=g_remoteLightRadius;run("LGS 1 .08");assert(g_remoteLightRadius>r);run("LGS 1 -.08");assert(std::abs(g_remoteLightRadius-r)<1e-4);run("LGO 1");assert(g_remoteLightTick==0);
b.outputEnabled=false;c.outputEnabled=true;run("LGC 1");assert(g_remoteLightX<.5f); // desktop center lies in gap, fall back to enabled output
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(pre+region+'\nstatic void run(const std::string& cmd){std::istringstream iss(cmd);std::string verb;uint64_t group;iss>>verb>>group;\n'+commands+'}\n'+post)
 subprocess.run(['g++','-std=c++17','-I',str(root),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('Native light center, multiple outputs, gap fallback, movement, radius and off OK')

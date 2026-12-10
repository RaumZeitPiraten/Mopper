"""Compile actual SDL topology reconciliation with controlled fake displays."""
from pathlib import Path
import subprocess,tempfile
base=Path(__file__).resolve().parents[1]
source=(base/'pimapper-modular.cpp').read_text()
start=source.index('static void pm_reconcile_outputs(bool loading){')
end=source.index('static void remove_window(Window* w) {',start)
region=source[start:end]
pre=r'''
#include "pm_output_slots.h"
#include <cstdio>
#include <cassert>
struct FakeSDL { int actual=0; unsigned flags=0; };
struct Window{FakeSDL* sdl=nullptr;int displayIdx=0;bool isEditor=false,isOverviewTool=false,isTimelineTool=false,outputEnabled=true,fullscreen=true;int layers=5;};
static std::vector<Window*> g_windows;
static Window* g_editor=nullptr;
static int displays=1;
static int SDL_GetNumVideoDisplays(){return displays;}
static int SDL_GetWindowDisplayIndex(FakeSDL* w){return w->actual;}
static constexpr unsigned SDL_WINDOW_HIDDEN=8,SDL_WINDOW_FULLSCREEN_DESKTOP=1;
static int SDL_WINDOWPOS_CENTERED_DISPLAY(int d){return d;}
static unsigned SDL_GetWindowFlags(FakeSDL* w){return w->flags;}
static void SDL_SetWindowPosition(FakeSDL* w,int d,int){w->actual=d;}
static void SDL_ShowWindow(FakeSDL* w){w->flags&=~SDL_WINDOW_HIDDEN;}
static void SDL_HideWindow(FakeSDL* w){w->flags|=SDL_WINDOW_HIDDEN;}
static int SDL_SetWindowFullscreen(FakeSDL*,unsigned){return 0;}
static const char* SDL_GetError(){return "";}
'''
post=r'''
int main(){
 FakeSDL a{0,0},b{0,8},c{0,8},d{0,8};
 Window editor{&a,0,true},missing{&b,1},duplicate{&c,0},other{&d,2};
 g_editor=&editor;g_windows={&duplicate,&editor,&missing,&other};
 pm_reconcile_outputs(true);
 assert(editor.outputEnabled && !(a.flags&8));
 for(auto* w:{&missing,&duplicate,&other})assert(!w->outputEnabled && (w->sdl->flags&8) && w->layers==5);
 assert(missing.displayIdx==1 && other.displayIdx==2);
 displays=2;missing.outputEnabled=true;pm_reconcile_outputs(true);
 assert(missing.outputEnabled && b.actual==1 && !(b.flags&8));
 // A disconnect moves the window onto editor's display. Park, don't reassign.
 displays=1;b.actual=0;pm_reconcile_outputs(false);
 assert(!missing.outputEnabled && (b.flags&8) && missing.displayIdx==1);
 puts("Native load/reconcile: missing, duplicate, reconnect, disconnect, layers preserved");
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'t.cpp';p.write_text(pre+region+post);exe=Path(td)/'test'
 subprocess.run(['g++','-std=c++17','-I',str(base),str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)

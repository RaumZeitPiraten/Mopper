"""Opt-in native button trace: test real diagnostic function via SDL/window stubs."""
from pathlib import Path
import tempfile, subprocess, os
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
a=s.index('static bool pm_input_trace_enabled()')
b=s.index('static void handle_mouse_down(',a)
shim=r'''
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using Uint32=unsigned;
enum{SDL_MOUSEBUTTONDOWN=1,SDL_MOUSEBUTTONUP,PK_ITEMS};
struct SDL_MouseButtonEvent{unsigned type,timestamp,windowID,which,button,state;int x,y;};
struct SDL_Window{};
SDL_Window native;
Uint32 SDL_GetMouseState(int* x,int* y){*x=100;*y=200;return 1;}
SDL_Window* SDL_GetMouseFocus(){return &native;}
unsigned SDL_GetWindowID(SDL_Window*){return 1;}
const char* SDL_GetCurrentVideoDriver(){return "wayland";}
void SDL_GetWindowSize(SDL_Window*,int* w,int* h){*w=960;*h=540;}
void SDL_GL_GetDrawableSize(SDL_Window*,int* w,int* h){*w=1920;*h=1080;}
struct PieItem{const char* label;};
struct PieLevel{int kind=PK_ITEMS,n=1;PieItem* items;};
struct Window{
 SDL_Window* sdl=&native;unsigned sdlId=1;int width=960,height=540,mouseX=100,mouseY=200;
 bool isEditor=true,overview=false,isTimelineTool=false,outputEnabled=true,projectionLocked=false;
 std::vector<int> layers{1};int activeLayer=0,dragMode=0,externalDrag=0;
 bool paintMode=false,triggerEdit=false;
 struct{bool active=false;}markerPie;
 struct{bool active=true;float cx=90,cy=100,rIn=52,rOut=148;int hover=0;std::vector<PieLevel> stack;}pie;
};
bool g_editMode=true,g_secretMode=false,g_confirmExit=false,g_startEditMode=false;
struct{bool active=false;}g_import,g_triggerHeld;
struct{int pid=0;}g_mediaJob;
struct{bool qrVisible=false;}g_remote;
bool pm_project_dialog_busy(){return false;}
bool calibration_output(Window&){return false;}
float pm_pie_mouse_coord(float x,float,Window&){return x;}
float pm_pie_render_scale(Window&){return 1.f;}
int pie_items_hit(Window&,float,float){return 0;}
'''
test=r'''
int main(){
 Window w;PieItem item{"SYSTEM"};w.pie.stack.push_back({PK_ITEMS,1,&item});
 SDL_MouseButtonEvent ev{SDL_MOUSEBUTTONDOWN,10,1,0,1,1,100,200};
 pm_input_trace_button("POLLED",ev,&w);
 pm_input_trace_button("DISPATCH",ev,nullptr);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(shim+s[a:b]+test)
 exe=str(Path(d)/'test');subprocess.run(['g++','-std=c++17','-Wall','-Wformat=2',str(p),'-o',exe],check=True)
 for flag in ('0','1'):
  r=subprocess.run([exe],env=dict(os.environ,MOPPER_INPUT_TRACE=flag),capture_output=True,text=True,check=True)
  if flag=='0':assert not r.stderr
  else:
   for val in ('driver=wayland','drawable=1920x1080','SDL=960x540','b=1','label=SYSTEM','no matching MOPPER window'):
    assert val in r.stderr,val
print('Input trace off by default; enabled logs raw mouse, geometry, SDL backend and actual pie hit')

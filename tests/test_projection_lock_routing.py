"""Regression: the output under the cursor guards every mapping mouse path."""
from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
a=src.index('static void handle_mouse_down(Window& w, const SDL_MouseButtonEvent& ev) {')
b=src.index('static void handle_mouse_up(',a)
handler=src[a:b]
start=handler.index('if(w.projectionLocked && !g_assignMode){')
end=handler.index('\n    }',start)+len('\n    }')
guard=handler[start:end]
for before in ('media_fullformat_hit(w,mx,my)','pick_media_crop(w,mx,my)','if(!shared)shared=canvas_media_pick_on_output(w,mx,my','pick_edge(w, mx, my','pick_corner(w, mx, my','pick_quad(w,mx,my)'):
 assert start<handler.index(before),before
for allowed in ('mask_paint_begin(', 'marker_pie_mouse_down(', 'timeline_mouse_down(', 'pie_execute(w, lv.items[h].action)'):
 assert handler.index(allowed)<start,allowed
motion=src[src.index('static void handle_mouse_motion(Window& w, const SDL_MouseMotionEvent& ev) {'):]
assert motion.index('if(w.projectionLocked && !g_assignMode && !w.overview')<motion.index('canvas_media_update_external(w,mx,my)')
shim=r'''
#include <cassert>
struct Window{bool projectionLocked=false,projectionLockWarning=false;unsigned projectionLockWarningTick=0;int mouseX=0,mouseY=0;int moves=0;};
struct Event{int x=400,y=300;};
bool g_assignMode=false;
unsigned SDL_GetTicks(){return 100;}
void traceReturn(int){}
void click(Window& w,const Event& ev,bool foreign){
'''
test=r'''
    w.moves+=foreign?2:1;
}
int main(){
 Window p1,p2;p1.projectionLocked=p2.projectionLocked=true;Event ev;
 for(Window* w:{&p1,&p2})for(bool foreign:{false,true}){
  click(*w,ev,foreign);assert(w->moves==0 && w->projectionLockWarning && w->mouseX==400 && w->mouseY==300);
 }
 p2.projectionLocked=false;p2.projectionLockWarning=false;
 click(p2,ev,true);click(p1,ev,true);
 assert(p2.moves==2 && !p2.projectionLockWarning && p1.moves==0);
 g_assignMode=true;click(p1,ev,false);assert(p1.moves==1);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text('#include <initializer_list>\n'+shim+guard+test)
 exe=str(Path(d)/'test');subprocess.run(['g++','-std=c++17',str(p),'-o',exe],check=True)
 subprocess.run([exe],check=True)
print('Output lock precedes every geometry path; local/shared mapping, two locked outputs, independent unlocking and menu/paint/Z exceptions OK')

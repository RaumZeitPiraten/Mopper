"""Compile the real warning renderer with geometry-aware stubs."""
from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
a=src.index('static void draw_projection_lock_warning(')
b=src.index('// Masken-Griff:',a)
shim=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstring>
struct Window{
 bool projectionLocked=true,projectionLockWarning=true;
 uint32_t projectionLockWarningTick=100;
 struct{bool active=false;}pie;
 int width=720,height=720,mouseX=0,mouseY=0;
};
uint32_t now=100;uint32_t SDL_GetTicks(){return now;}
float desired=1.f;float pm_window_ui_scale(const Window&){return desired;}
float factor=1,x0,y0;
struct PMUiAround {PMUiAround(float x,float y,float s){x0=x;y0=y;factor=s;}};
enum{GL_TEXTURE_2D,GL_BLEND,GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA};
void glDisable(int){}void gl_UseProgram(int){}void glEnable(int){}void glBlendFunc(int,int){}
namespace ui{
 struct Col{float r,g,b,a;};
 Col BG{},TEXT{};
 Col with_alpha(Col c,float a){c.a=a;return c;}
 int plates=0,texts=0;
 float px,py,pw,ph;
 void rrect(float x,float y,float w,float h,float,Col){px=x;py=y;pw=w*factor;ph=h*factor;plates++;}
 void rrect_stroke(float,float,float,float,float,float,Col){}
}
float ui_text_width(float scale,const char* s,float){return strlen(s)*6.f*scale;}
float ui_text_y(float y,float h,float scale){return y+h*.5f-4.7f*scale;}
void ui_text(float x,float y,float scale,ui::Col,const char* text,float){
 assert(x>=x0 && (x-x0+ui_text_width(scale,text,.5f))*factor<=ui::pw+.01f);
 assert(y>=y0 && (y-y0+10*scale)*factor<=ui::ph+.01f);ui::texts++;
}
'''
test=r'''
int main(){
 Window w;
 for(int width:{320,720,1920})for(int height:{240,720,1080})for(float scale:{.8f,1.f,1.5f,2.f}){
  desired=scale;w.width=width;w.height=height;
  for(int x:{0,width/2,width-1})for(int y:{0,height/2,height-1}){
   w.mouseX=x;w.mouseY=y;ui::plates=ui::texts=0;draw_projection_lock_warning(w);
   assert(ui::plates==1 && ui::texts==2);
   assert(ui::px>=5 && ui::py>=5 && ui::px+ui::pw<=width-4.99f && ui::py+ui::ph<=height-4.99f);
  }
 }
 ui::plates=0;w.projectionLocked=false;draw_projection_lock_warning(w);assert(ui::plates==0);
 w.projectionLocked=true;w.pie.active=true;draw_projection_lock_warning(w);assert(ui::plates==0);
 w.pie.active=false;w.projectionLockWarning=false;draw_projection_lock_warning(w);assert(ui::plates==0);
 w.projectionLockWarning=true;now=2600;draw_projection_lock_warning(w);assert(ui::plates==0);
 w.projectionLockWarningTick=UINT32_MAX-30;now=10;draw_projection_lock_warning(w);assert(ui::plates==1);
}
'''
assert 'if(w.projectionLocked && !g_assignMode){\n        w.projectionLockWarning=true;' in src
assert src.count('draw_projection_lock_warning(w);')==2
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(shim+src[a:b]+test)
 exe=str(Path(d)/'test');subprocess.run(['g++','-std=c++17','-Wall',str(p),'-o',exe],check=True)
 subprocess.run([exe],check=True)
print('Projection lock warning: 2 lines at cursor, viewport clamp, per-window state, expiry, no action when unlocked')

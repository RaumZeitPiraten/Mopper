"""Compile real hover descriptions and clamped hint layout with renderer stubs."""
from pathlib import Path
import re, subprocess, tempfile
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
def extract(a,b):
    start=src.index(a)
    return src[start:src.index(b,start)]
enum=extract('enum PieAction {','enum SliderField')
tooltip=extract('static const char* pie_tooltip(PieAction a){','// Curved envelope wedges')
scale=extract('static float pm_pie_render_scale(','static float pm_pie_mouse_coord(')
actions=set()
for array in re.findall(r'(?:static )?PieItem \w+\[\] = \{.*?\};',src,re.S):
    actions.update(re.findall(r'\bPA_\w+\b',array))
assert actions<=set(re.findall(r'case (PA_\w+):',tooltip))
shim=r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstring>
#include <string>
#include <sstream>
#include <vector>
struct Window {void* sdl=(void*)1;float width=720,height=720;struct {float cx=360,cy=360,rOut=148;} pie;};
bool g_editMode=true,g_pieSimple=false;
float desired=1.f;
float pm_window_ui_scale(const Window&){return desired;}
float pie_font_width(float sc,const char* s){return strlen(s)*6.f*sc;}
float px,py,pw,ph;
int n;
namespace ui{
enum {BG,TEXT};
int with_alpha(int a,float){return a;}
void color(int){}
void rrect(float x,float y,float w,float h,float,int){px=x;py=y;pw=w;ph=h;}
}
void draw_pie_font(float x,float y,float sc,const char* s){
    assert(x>=px && x+pie_font_width(sc,s)<=px+pw+.01f);
    assert(y>=py && y+10*sc<=py+ph+.01f);++n;
}
'''
test=r'''
int main(){
    const char* msg=pie_tooltip(PA_REMOTE_TOGGLE);
    assert(strstr(msg,"QR-CODE")&&strstr(msg,"WEBSEITE"));
    for(float width:{320.f,480.f,720.f,1920.f})for(float height:{240.f,480.f,720.f,1080.f})for(float zoom:{.8f,1.f,1.3f}){
        Window w;w.width=width;w.height=height;w.pie.rOut=148*zoom;desired=1.5f;
        const float sc=pm_pie_render_scale(w);
        const float margin=(w.pie.rOut+34)*sc,bottom=(w.pie.rOut+100)*sc;
        for(float x:{margin,width-margin})for(float y:{margin,height-bottom}){
            w.pie.cx=x;w.pie.cy=y;n=0;
            pie_draw_hint(w,msg,y+w.pie.rOut+12);
            assert(n>=2&&n<=3);
            assert(px>=x-x/sc&&px+pw<=x+(width-x)/sc);
            assert(py>=y+w.pie.rOut&&py+ph<=y+(height-y)/sc);
        }
    }
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.cpp';p.write_text(shim+enum+scale+tooltip+test)
    subprocess.run(['g++','-std=c++17',str(p),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],check=True)
print('Specific hints for every static pizza-menu action; remote explanation wraps and stays below pie within viewport')

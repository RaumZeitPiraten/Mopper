"""Compile the native default placement and reset code with SDL monitor stubs."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
region=src[src.index('static void place_new_projection_crop('):src.index('static Vec2 overview_corner(',src.index('static void place_new_projection_crop('))]
pre=r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <climits>
#include <string>
#include <cstring>
#include "source_rotation.h"
struct SDL_Rect{int x,y,w,h;};
static SDL_Rect screens[]={{-1920,0,1920,1200},{0,0,1920,1200}};
static int SDL_GetNumVideoDisplays(){return 2;}
static int SDL_GetDisplayBounds(int d,SDL_Rect* r){*r=screens[d];return 0;}
static int g_canvasW=6000,g_canvasH=3000;
struct Layer{float sourceUV[4]{.2f,.3f,.6f,.7f};float sourceRotationDeg=45.f;};
struct Window{
 bool projectionLocked=false,outputEnabled=true;
 int displayIdx=0; Layer viewCrop;
 float warp[8]{.1f,0.f,.9f,.1f,1.f,1.f,0.f,.9f};
};
static Layer* projection_layer(Window& w){return &w.viewCrop;}
static void constrain_source_crop(Layer& l){pm_constrain_crop(l.sourceUV,l.sourceRotationDeg,g_canvasW,g_canvasH);}
static int undo=0,refresh=0,saved=0;
static void layout_capture_undo(){++undo;}
static void canvas_media_refresh_all_local(){++refresh;}
static std::string g_statePath;
static bool save_state(const std::string&,bool){++saved;return true;}
'''
post=r'''
int main(){
 Window p,q;q.displayIdx=1;
 const Window qBefore=q,pBefore=p;
 assert(reset_projection_crop(p));
 assert(p.viewCrop.sourceRotationDeg==0.f);
 const auto* u=p.viewCrop.sourceUV;
 const float aspect=(u[2]-u[0])*g_canvasW/((u[3]-u[1])*g_canvasH);
 assert(std::abs(aspect-1.6f)<.001f);
 assert(std::abs(u[0]-.04f)<.001f && std::abs(u[2]-.5f)<.001f);
 assert(!std::memcmp(p.warp,pBefore.warp,sizeof(p.warp)));
 assert(!std::memcmp(q.viewCrop.sourceUV,qBefore.viewCrop.sourceUV,sizeof(q.viewCrop.sourceUV)));
 assert(q.viewCrop.sourceRotationDeg==qBefore.viewCrop.sourceRotationDeg);
 assert(undo==1&&refresh==1&&saved==1);
 q.projectionLocked=true;assert(!reset_projection_crop(q));
 q.projectionLocked=false;q.outputEnabled=false;assert(!reset_projection_crop(q));
 q.outputEnabled=true;q.displayIdx=3;assert(!reset_projection_crop(q));
 assert(undo==1&&refresh==1&&saved==1);
 q.displayIdx=1;assert(reset_projection_crop(q));
 assert(std::abs(q.viewCrop.sourceUV[0]-.5f)<.001f);
}
'''
assert 'if(w.overviewMode==0)reset_projection_crop(*out);' in src
assert 'reset_projection_crop(*w);' in src
assert 'verb=="OCR"' in src
with tempfile.TemporaryDirectory() as d:
    p=Path(d); (p/'test.cpp').write_text(pre+region+post)
    subprocess.run(['g++','-std=c++17','-I',str(root),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test')],check=True)
print('Canvas reset: native monitor aspect, selected output only, lock guard, warp preserved, undo/save OK')

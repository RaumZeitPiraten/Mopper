"""Compile the actual new native handler with minimal SDL and model doubles."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
selection=src[src.index('static void select_source_globally(Layer* chosen){'):src.index('// Stage a replacement decoder')]
region=src[src.index('// Direct preview controls'):src.index('static bool remote_valid_warp(')]
pre=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <sstream>
#include <vector>
#include "projective_mapping.h"
struct Vec2{float x=0,y=0;};
struct SDL_Rect{int x,y,w,h;};
struct Layer{
 uint64_t sourceGroup=1;bool visible=true,awaitFrame=false,canvasLocked=false,canvasMapped=false,userMoved=false;int zOrder=0;
 Vec2 corners[4]={{100,100},{300,100},{300,300},{100,300}};
 Vec2 canvasCorners[4]={{.1,.1},{.3,.1},{.3,.3},{.1,.3}};
};
enum {DRAG_NONE};
struct Window{
 bool isOverviewTool=false,isTimelineTool=false,projectorWarpReady=false;int shareGroup=1,width=1000,height=1000;
 int activeLayer=0,externalDrag=0,dragMode=DRAG_NONE;Layer* externalMedia=nullptr;Vec2 projectorWarp[4]{};Layer* editorOutputLayer=nullptr;Layer* timelineTarget=nullptr;
 std::vector<Layer*> layers;
};
static Layer a,b;
static Window w,tool;
static std::vector<Window*> g_windows{&w};
static Window* g_timelineTool=&tool;
static uint64_t g_remoteSelectedGroup=0,g_editorSelectedGroup=0;
static int g_canvasW=1000,g_canvasH=1000;
static float g_remoteLightX=0,g_remoteLightY=0;
static uint32_t g_remoteLightTick=0,now=100;
static uint32_t SDL_GetTicks(){return now;}
static Window* remote_output(uint64_t id){return id==11?&w:nullptr;}
static bool remote_light_output_rect(Window&,SDL_Rect& r){r={1000,0,1000,1000};return true;}
static bool remote_light_bounds(SDL_Rect& r){r={0,0,2000,1000};return true;}
static bool shadowed_shader_legacy(Layer*){return false;}
static bool point_in_quad(Vec2 p[4],float x,float y){return x>=p[0].x&&x<=p[2].x&&y>=p[0].y&&y<=p[2].y;}
static bool canvas_media_screen_to_uv(Window&,float x,float y,Vec2& p){p={x/1000,y/1000};return true;}
static bool canvas_media_screen_corners(Window&,const Layer& l,Vec2 p[4]){for(int i=0;i<4;i++)p[i]={l.canvasCorners[i].x*1000,l.canvasCorners[i].y*1000};return true;}
static void canvas_media_propagate_group(Layer&){}
static void canvas_media_refresh_all_local(){}
static uint32_t lastCapture=0;
static void remote_capture_layout(uint32_t nonce){lastCapture=nonce;}
static Layer* remote_find_source(uint64_t id){return id==1?&a:id==2?&b:nullptr;}
static bool renderable_editor_layer(const Window&,const Layer*){return true;}
'''
post=r'''
static void run(const char* verb,const char* args){std::istringstream s(args);remote_preview_command(verb,11,s);}
int main(){
 w.layers={&a,&b};b.sourceGroup=2;b.zOrder=1;b.canvasMapped=true;
 run("LGA",".5 .5");assert(g_remoteLightX==.75&&g_remoteLightY==.5);
 run("LGA","nan .5");assert(g_remoteLightX==.75);
 run("PGB","123 .2 .2");assert(g_remoteSelectedGroup==2&&tool.timelineTarget==&b);
 run("PGM","123 1 .2 .2 .2 .2 .3 .25 .3 .25");
 assert(lastCapture==123);
 assert(std::abs(b.canvasCorners[0].x-.2)<1e-5&&std::abs(b.canvasCorners[0].y-.15)<1e-5&&b.userMoved);
 run("PGM","123 2 .3 .25 .4 .25 .35 .15 .35 .35");assert(std::abs(b.canvasCorners[1].y-b.canvasCorners[0].y-.4)<1e-5);
 b.canvasLocked=true;run("PGB","124 .2 .2");assert(g_remoteSelectedGroup==1);
 run("PGM","123 1 .2 .2 .2 .2 .3 .25 .3 .25");assert(a.corners[0].x==100);
 run("PGM","124 1 .2 .2 .2 .2 .3 .25 .3 .25");assert(a.corners[0].x==200&&a.corners[0].y==150);
 now+=31000;run("PGM","124 1 .3 .25 .3 .25 .4 .25 .4 .25");assert(a.corners[0].x==200);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'test.cpp').write_text(pre+selection+region+post)
 subprocess.run(['g++','-std=c++17','-I',str(root),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('Native handler with model doubles: output routing, topmost pick, move, rotate/scale, locks, nonce and expiration OK')

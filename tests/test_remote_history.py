"""Exercise the production gesture, transform, undo and projector handlers."""
from pathlib import Path
import tempfile, subprocess

root = Path(__file__).resolve().parents[1]
src = (root / 'pimapper-modular.cpp').read_text()

def section(start, end):
    pos = src.index(start)
    return src[pos:src.index(end,pos)]

model = r"""
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <sstream>
#include <vector>
struct Vec2{float x=0,y=0;};
struct Layer{
 uint64_t sourceGroup=1;
 bool canvasLocked=false,canvasMapped=false,canvasFreeScale=false,canvasAspectPending=false;
 bool userMoved=false,flipX=false,flipY=false,fullformatSaved=false;
 Vec2 corners[4]={{0,0},{100,0},{100,100},{0,100}},canvasCorners[4]{},fullformatPrevious[4]{};
 float sourceUV[4]={0,0,1,1},sourceRotationDeg=0;
};
struct Window{
 bool isOverviewTool=false,isTimelineTool=false,viewCropReady=true,projectorWarpReady=false;
 bool projectionLocked=false,edgeMaskEnabled=false;
 float edgeMask[4]{};
 uint32_t sdlId=1;
 int width=1000,height=1000;
 Layer viewCrop;
 Vec2 projectorWarp[4]{};
 std::vector<Layer*> layers;
};
static Layer l;
static Window w;
static int g_canvasW=1000,g_canvasH=1000,g_statePath=0;
static std::vector<Window*> g_windows{&w};
static Layer* remote_find_source(uint64_t id){return id==1?&l:nullptr;}
static Window* remote_output(uint64_t id){return id==1?&w:nullptr;}
static Window* projection_by_id(uint32_t id){return remote_output(id);}
static Layer* projection_layer(Window& win){return &win.viewCrop;}
static void save_state(int,bool){}
static void canvas_media_propagate_group(Layer&){}
static void canvas_media_refresh_all_local(){}
static void constrain_source_crop(Layer&){}
static void apply_projector_warp(Window&,Layer&){}
static void reset_projection_crop(Window&){}
static void layout_capture_undo();
"""
test = r"""
static void projector(const char* op,const char* args){
    std::istringstream in(args);remote_projector_command(op,1,in);
}
int main(){
    w.layers={&l};
    assert(!layout_can_undo()&&!layout_can_redo());
    assert(!remote_transform(1,"move",.05,0,1)&&!layout_can_undo());
    for(int i=0;i<60;++i)assert(remote_transform(1,"move",.001,0,2));
    assert(g_layoutUndo.size()==1&&l.corners[0].x==60);
    assert(remote_transform(1,"move",.01,0,3));
    layout_undo();assert(l.corners[0].x==60&&layout_can_redo());
    layout_undo();assert(l.corners[0].x==0&&!layout_can_undo()&&!l.userMoved);
    layout_redo();assert(l.corners[0].x==60&&l.userMoved);
    projector("OCP","0 0 .4 .4 0");projector("OCP","0 0 .4 .4 12 junk");
    assert(layout_can_redo()&&w.viewCrop.sourceUV[2]==1);
    projector("OCP","0 0 .5 .5 11");projector("OCP","0 0 .75 .75 11");
    assert(!layout_can_redo()&&w.viewCrop.sourceUV[2]==.75f);
    layout_undo();assert(w.viewCrop.sourceUV[2]==1);
    layout_redo();assert(w.viewCrop.sourceUV[2]==.75f);
    projector("OWP","0 .1 .1 91");projector("OWP","0 .2 .2 91");
    assert(w.projectorWarpReady&&w.projectorWarp[0].x==.2f);
    layout_undo();assert(!w.projectorWarpReady);
    layout_redo();assert(w.projectorWarp[0].x==.2f);
    layout_capture_undo();l.flipX=true;
    layout_undo();assert(!l.flipX);layout_redo();assert(l.flipX);
}
"""
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    source = model + section('static uint32_t g_remoteLayoutGesture=', '// REMOTE projector edits') + section(
        'static bool remote_valid_warp(', '// Use the same global mode switch') + section(
        'struct LayoutUndoLayer {', 'static void set_global_paint_radius') + test
    (p / 'test.cpp').write_text(source)
    subprocess.run(['g++','-std=c++17',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test')],check=True)

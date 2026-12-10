"""Exercise the actual native EDIT frame overlay with recorded GL calls."""
from pathlib import Path
import subprocess,tempfile
base=Path(__file__).resolve().parents[1]
src=(base/'pimapper-modular.cpp').read_text()
region=src[src.index('static bool editor_source_needs_frame('):src.index('static void render_window(Window& w, int windowIndex, int windowCount) {')]
pre=r'''
#include <vector>
#include <set>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstddef>
using std::size_t;
struct Vec2 {float x=0,y=0;};
struct Layer {Vec2 corners[4]={{10,10},{20,10},{20,20},{10,20}};bool visible=true,awaitFrame=false,canvasMapped=false,excluded=false;int tex=1;float fade=1.f;uint64_t sourceGroup=0;};
struct Window {std::vector<Layer*> layers;bool isOverviewTool=false;int activeLayer=-1,shareGroup=1;Layer* externalMedia=nullptr;};
static bool g_editMode=true;
static uint64_t g_editorSelectedGroup=1;
static std::vector<Window*> g_windows;
static const float g_layerColors[8][3]={{1,0,0}};
static double compute_fade_alpha(const Layer& l){return l.fade;}
static bool renderable_editor_layer(const Window&,const Layer* l){return !l->excluded;}
static bool canvas_media_screen_corners(Window&,const Layer& l,Vec2 pts[4]){for(int i=0;i<4;i++)pts[i]=l.corners[i];return true;}
enum {GL_TEXTURE_2D,GL_BLEND,GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_LINE_LOOP,GL_QUADS};
struct Draw{int type;float width,alpha;int vertices;float first;};
static std::vector<Draw> draws;
static float width=1,alpha=1;
static void glDisable(int){}
static void glEnable(int){}
static void glBlendFunc(int,int){}
static void glColor4f(float,float,float,float a){alpha=a;}
static void glLineWidth(float w){width=w;}
static void glBegin(int type){draws.push_back({type,width,alpha,0,0});}
static void glVertex2f(float x,float){if(!draws.back().vertices)draws.back().first=x;draws.back().vertices++;}
static void glEnd(){assert(draws.back().vertices==4);}
'''
post=r'''
int main(){
 Layer active,hidden,foreign,duplicate,excluded;
 active.sourceGroup=1;hidden.sourceGroup=2;active.visible=false;active.fade=0;active.tex=0;
 hidden.visible=false;hidden.fade=0;hidden.awaitFrame=true;hidden.tex=0;hidden.corners[0].x=30;
 foreign.canvasMapped=true;foreign.visible=false;foreign.fade=0;foreign.tex=0;foreign.sourceGroup=5;foreign.corners[0].x=40;
 duplicate=foreign;excluded.excluded=true;
 Window w,other;w.layers={&active,&hidden,&excluded};w.activeLayer=0;other.layers={&foreign,&duplicate};g_windows={&w,&other};
 draw_editor_source_frames(w);
 assert(draws.size()==5);
 assert(draws[1].width==1.f && draws[1].alpha>.75f && draws[1].first==30);
 assert(draws[3].width==1.f && draws[3].alpha>.75f && draws[3].first==40);
 assert(draws[4].width==2.f && draws[4].alpha>.9f && draws[4].first==10);
 // Visible but unselected sources have no outline. Selected always does.
 for(Layer* l:{&active,&hidden,&foreign}){l->visible=true;l->tex=42;l->fade=1;l->awaitFrame=false;}
 draws.clear();draw_editor_source_frames(w);
 assert(draws.size()==1 && draws[0].width==2.f && draws[0].first==10);
 // A partial fade is still content, fully faded is a thin outline.
 hidden.fade=.4f;draws.clear();draw_editor_source_frames(w);assert(draws.size()==1);
 hidden.fade=0;draws.clear();draw_editor_source_frames(w);assert(draws.size()==3 && draws[1].width==1.f);
 foreign.fade=0;duplicate.fade=0;draws.clear();draw_editor_source_frames(w);assert(draws.size()==5);
 // Only the selected external source gets external handles; the old
 // visible local selection has no frame.
 g_editorSelectedGroup=5;w.activeLayer=-1;w.externalMedia=&foreign;draws.clear();draw_editor_source_frames(w);
 assert(draws.size()==7 && draws[2].type==GL_LINE_LOOP && draws[2].alpha>.9f);
 for(int i=3;i<7;i++)assert(draws[i].type==GL_QUADS);
 // Another monitor might still have an old activeLayer default. It must
 // never produce a second colored frame after the global selection changes.
 hidden.fade=1;foreign.fade=1;duplicate.fade=1;
 w.activeLayer=0;w.externalMedia=nullptr;draws.clear();draw_editor_source_frames(w);
 assert(draws.empty());
 other.layers={&foreign};other.activeLayer=0;draws.clear();draw_editor_source_frames(other);
 assert(draws.size()==1 && draws[0].width==2.f);
 // No overlay during projection.
 g_editMode=false;draws.clear();draw_editor_source_frames(w);assert(draws.empty());
 puts("EDIT outlines: faded/hidden/no texture, inactive, shared, selected and RUN OK");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.cpp';p.write_text(pre+region+post)
    exe=Path(d)/'test'
    subprocess.run(['g++','-std=c++17',str(p),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)

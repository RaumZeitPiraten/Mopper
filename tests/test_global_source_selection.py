"""One logical source selection shared by native mapping, tools and Remote."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
def region(a,b):
 i=src.index(a);return src[i:src.index(b,i)]
selection=region('static void select_source_globally(Layer* chosen){','// Stage a replacement decoder')
native=region('static void select_layer_ptr(Window& w,Layer* layer){','// Rechtsklick 1.3.28')
drag=region('static int bring_to_front(Window& w, int idx) {','// A source consists of a logical group')
shim=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <vector>
enum {DRAG_NONE};
struct Layer{uint64_t sourceGroup;bool canvasMapped=false;};
struct Window{
 std::vector<Layer*> layers;
 bool isOverviewTool=false,isTimelineTool=false;
 int activeLayer=0,shareGroup=1,externalDrag=0,dragMode=DRAG_NONE;
 Layer *externalMedia=nullptr,*timelineTarget=nullptr;
};
std::vector<Window*> g_windows;
Window* g_timelineTool=nullptr;
uint64_t g_editorSelectedGroup=0,g_remoteSelectedGroup=0;
bool renderable_editor_layer(const Window&,const Layer*){return true;}
bool timeline_tool_visible(){return g_timelineTool!=nullptr;}
'''
test=r'''
int main(){
 Layer a{1},b{2},shared{3,true};
 Window p1,p2,tool;p1.layers={&a,&shared};p2.layers={&b};g_windows={&p1,&p2};g_timelineTool=&tool;
 select_layer_ptr(p1,&a);
 assert(g_editorSelectedGroup==1 && g_remoteSelectedGroup==1 && p1.activeLayer==0 && p2.activeLayer==-1 && !p2.externalMedia);
 bring_to_front(p2,0);
 assert(g_editorSelectedGroup==2 && p2.activeLayer==0 && p1.activeLayer==-1 && !p1.externalMedia && tool.timelineTarget==&b);
 select_source_globally(&shared);
 assert(g_editorSelectedGroup==3 && p1.activeLayer==1 && p2.activeLayer==-1 && p2.externalMedia==&shared);
 select_layer_ptr(p2,&b);
 assert(g_editorSelectedGroup==2 && p1.activeLayer==-1 && !p1.externalMedia && p2.activeLayer==0 && !p2.externalMedia);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(shim+selection+native+drag+test)
 exe=str(Path(d)/'test');subprocess.run(['g++','-std=c++17',str(p),'-o',exe],check=True)
 subprocess.run([exe],check=True)
print('Native right-click, drag, Remote and shared canvas all switch the same global selection')

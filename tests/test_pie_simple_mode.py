"""Compile the real pie root builders, switch, preference and hit test with SDL stubs."""
from pathlib import Path
import tempfile,re,subprocess,os
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
def region(first,last,start=0):
    a=src.index(first,start)
    return src[a:src.index(last,a)]
action_enum=region('enum PieAction {','enum SliderField')
root_enum=region('enum PieRoot {','struct PieMenu {')
names=['BACKGROUND_MAIN_ITEMS','LAYER_MAIN_ITEMS','SYSTEM_ITEMS','MEDIA_ITEMS','FX_ITEMS','LAYER_ITEMS','ASSIGN_SOURCE_ITEMS','SESSION_ITEMS','ASSIGN_EMPTY_ITEMS','INFLUENCE_ITEMS','SHADER_ASSIGN_ITEMS']
arrays='\n'.join(re.search(r'static PieItem '+name+r'\[\] = \{.*?\};',src,re.S).group() for name in names)
simple=region('static bool g_pieSimple=false;','// Separater konzentrischer Editor-Pie')
builders=region('static float pm_pie_render_scale(','static float pm_pie_mouse_coord(')+region('static void pie_open_items(','// One click in the FIRST radial menu')+region('static const char* pie_media_label(','static void pie_push_slider(')
navigation=region('static bool pie_pop(','// Calibration is an output overlay')
hit=region('static void pie_item_angles(','// Radius der zwei konzentrischen')
toggle=region('static void pie_toggle_mode(','static void pie_execute(')
system=region('static bool pie_is_system_level(','static void draw_pie_items(')
shim=r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>
#include <string>
#include <fstream>
#include <filesystem>
#include "pm_project.h"
'''
window=r'''
enum {PK_ITEMS};
struct PieLevel {int kind=0,n=0;PieItem* items=nullptr;};
struct PieMenu {PieRoot root=PR_OTHER;bool active=false;float cx=0,cy=0,rIn=52,rOut=148;int hover=-1,activeSlider=-1;std::vector<PieLevel> stack;const char* contextLabel="";};
struct ShaderModule {};
struct Layer {bool isShader=false,isStillImage=false,isTest=false,blobFxEnabled=false;std::string source="video.mp4";std::shared_ptr<ShaderModule> shaderModule;int espMask=15;};
struct Window {void* sdl=(void*)1;float width=720,height=720;PieMenu pie;std::vector<PieItem> rootPieItems,sourcePieItems;std::weak_ptr<ShaderModule> pieModule;};
float g_pieScale=1.f;
bool g_editMode=true,g_secretMode=false;
std::vector<Window*> g_windows;
float pm_window_ui_scale(const Window&){return 1.f;}
enum{SDL_ENABLE=1,SDL_DISABLE=0};
void SDL_ShowCursor(int){}
'''
test=r'''
static bool has(Window& w,PieAction a){auto& lv=w.pie.stack.back();for(int i=0;i<lv.n;++i)if(lv.items[i].action==a)return true;return false;}
static void exact(Window& w,const PieItem* items,int n){
    auto& lv=w.pie.stack.back();
    assert(lv.n==n);
    for(int i=0;i<n;++i)assert(lv.items[i].action==items[i].action);
    const float r=(w.pie.rIn+w.pie.rOut)*.5f;
    assert(pie_items_hit(w,w.pie.cx,w.pie.cy-r)==0);
}
static void system_toggle(Window& w,Layer* a){
 pie_push_items(w,g_pieSimple?SIMPLE_SYSTEM_ITEMS:SYSTEM_ITEMS,g_pieSimple?pie_count(SIMPLE_SYSTEM_ITEMS):pie_count(SYSTEM_ITEMS));
 assert(has(w,PA_PIE_MODE_TOGGLE)&&w.pie.stack.back().items[0].action==PA_PIE_MODE_TOGGLE);
 pie_toggle_mode(w,a);assert(w.pie.stack.size()==2);
 assert(pie_is_system_level(w,w.pie.stack.back()));
 assert(has(w,PA_PIE_MODE_TOGGLE));assert(pie_pop(w));
}
int main(){
 Window w,z;Layer a;g_windows={&w,&z};
 pm_load_pie_mode();assert(!g_pieSimple);
 pie_open_context(w,360,360,nullptr);exact(w,BACKGROUND_MAIN_ITEMS,pie_count(BACKGROUND_MAIN_ITEMS));
 assert(!has(w,PA_PIE_MODE_TOGGLE));pie_toggle_mode(w,&a);assert(!g_pieSimple);
 pie_open_context(z,360,360,&a);assert(z.pie.active);
 system_toggle(w,&a);assert(g_pieSimple&&!z.pie.active);exact(w,SIMPLE_BACKGROUND_ITEMS,pie_count(SIMPLE_BACKGROUND_ITEMS));
 assert(!has(w,PA_OPEN_TIMELINE));assert(has(w,PA_OPEN_LAYER_PICK));
 system_toggle(w,&a);exact(w,BACKGROUND_MAIN_ITEMS,pie_count(BACKGROUND_MAIN_ITEMS));
 pie_open_context(w,360,360,&a);
 assert(has(w,PA_OPEN_TRIGGER)&&has(w,PA_OPEN_TIMELINE)&&!has(w,PA_OPEN_MODULE_TOOLS));
 const auto rootAddress=w.pie.stack[0].items;
 w.sourcePieItems.assign(ASSIGN_SOURCE_ITEMS,ASSIGN_SOURCE_ITEMS+pie_count(ASSIGN_SOURCE_ITEMS));
 pie_push_items(w,w.sourcePieItems.data(),int(w.sourcePieItems.size()));
 assert(!g_pieSimple);pie_toggle_mode(w,&a);assert(!g_pieSimple);
 assert(pie_pop(w));assert(w.pie.stack[0].items==rootAddress && has(w,PA_OPEN_TRIGGER));
 g_editMode=false;system_toggle(w,&a);
 exact(w,SIMPLE_LAYER_MAIN_ITEMS,pie_count(SIMPLE_LAYER_MAIN_ITEMS));
 assert(!has(w,PA_OPEN_TRIGGER)&&!has(w,PA_OPEN_TIMELINE)&&!has(w,PA_PIE_MODE_TOGGLE)&&a.espMask==15&&!g_editMode);
 assert(has(w,PA_OPEN_OUTPUTS)&&has(w,PA_OPEN_DELETE_CONFIRM));
 pie_push_items(w,SIMPLE_SYSTEM_ITEMS,pie_count(SIMPLE_SYSTEM_ITEMS));
 assert(pie_is_system_level(w,w.pie.stack.back()));
 assert(has(w,PA_AUTOSTART_TOGGLE)&&has(w,PA_SHUTDOWN_OPEN)&&has(w,PA_REMOTE_TOGGLE));
 assert(!has(w,PA_OPEN_PLUGINS)&&has(w,PA_UPDATE_OPEN));
 assert(pie_pop(w));
 pie_open_layer_items(w,360,360,INFLUENCE_ITEMS,pie_count(INFLUENCE_ITEMS),&a);
 exact(w,SIMPLE_LAYER_MAIN_ITEMS,pie_count(SIMPLE_LAYER_MAIN_ITEMS));
 system_toggle(w,&a);assert(has(w,PA_INF_EDGES));
 pie_open_system_root(w,360,360);exact(w,SYSTEM_ITEMS,pie_count(SYSTEM_ITEMS));assert(pie_is_system_level(w,w.pie.stack.back()));
 pie_toggle_mode(w,&a);exact(w,SIMPLE_SYSTEM_ITEMS,pie_count(SIMPLE_SYSTEM_ITEMS));assert(pie_is_system_level(w,w.pie.stack.back()));
 g_pieSimple=false;pm_load_pie_mode();assert(g_pieSimple);
 assert(pie_count(SIMPLE_SOURCE_ITEMS)==2&&SIMPLE_SOURCE_ITEMS[0].action==PA_NEW_IMAGE&&SIMPLE_SOURCE_ITEMS[1].action==PA_NEW_VIDEO);
 assert(pie_count(SIMPLE_FX_ITEMS)==7&&pie_count(SIMPLE_SESSION_ITEMS)==4&&pie_count(SIMPLE_MEDIA_ITEMS)==4);
}
'''
for a in ('PA_NEW_SOURCE','PA_OPEN_FX','PA_OPEN_LAYER','PA_OPEN_SYSTEM','PA_OPEN_MEDIA','PA_OPEN_SESSIONS'):
    pos=src.index('case '+a+':',src.index('static void pie_execute(Window& w, PieAction a) {'))
    assert 'g_pieSimple' in src[pos:pos+420],a
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.cpp';p.write_text(shim+action_enum+root_enum+arrays+simple+window+builders+navigation+hit+system+toggle+test)
    subprocess.run(['g++','-std=c++17','-I',str(root),str(p),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],env=dict(os.environ,XDG_CONFIG_HOME=d),check=True)
print('SIMPLE/ADVANCED SYSTEM-only switch, top-slice hit, Run/Edit, persistence, independent submenu storage, source and system allowlists OK')

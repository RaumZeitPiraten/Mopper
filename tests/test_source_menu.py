"""Exercise native popup geometry/dispatch with UI stubs, and Remote rows with DOM stubs."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
region=s[s.index('struct SourceMenuLayout {'):s.index('static void draw_timeline_shell(Window& w){')]
pre=r'''
#include <cassert>
#include <algorithm>
#include <vector>
#include <string>
#include <cstdint>
using namespace std;
enum PieAction {PA_REPLACE_VIDEO,PA_EDIT_IP_CAMERA,PA_DELETE};
struct Layer {uint64_t sourceGroup;string source;};
struct Window {int width=430,height=200,toolTab=0;bool timelineSourcesOpen=true;uint64_t timelineSourceMenu=0;Layer* timelineTarget=nullptr;void* sdl=nullptr;};
struct TimelineLayout{float sourceRowsY=78;int total=3,visible=3,first=0;};
static Window win;static Window* g_editor=&win;static vector<Layer*> sources;static TimelineLayout layout;
static TimelineLayout timeline_layout(const Window&){return layout;}
static vector<Layer*> timeline_sources(){return sources;}
static Layer* timeline_layer(Window& w){return w.timelineTarget;}
static bool tl_playable(const Layer& l){return l.source=="video";}
static bool replacement_video_path(const string& s){return s=="video";}
namespace pm_ip_camera{bool is_source(const string& s){return s=="ip";}}
namespace ui{constexpr int RADIUS=5,SURFACE_TOP=0,ACCENT_MID=0;void rrect(float,float,float,float,int,int){}void rrect_stroke(float,float,float,float,int,float,int){}}
static void draw_timeline_button(float,float,float,float,const char*,bool,bool){}
static Layer* remote_find_source(uint64_t id){for(auto* l:sources)if(l->sourceGroup==id)return l;return nullptr;}
struct SDL_MessageBoxButtonData{int flags,id;const char* text;};
struct SDL_MessageBoxData{int flags;void* w;const char* title;const char* message;int n;const SDL_MessageBoxButtonData* buttons;const void* colorScheme;};
constexpr int SDL_MESSAGEBOX_BUTTON_ESCAPEKEY_DEFAULT=1,SDL_MESSAGEBOX_BUTTON_RETURNKEY_DEFAULT=2,SDL_MESSAGEBOX_WARNING=4;
static int answer=0;static int SDL_ShowMessageBox(const SDL_MessageBoxData*,int* out){*out=answer;return 0;}
static string command;static void remote_command(const string& s){command=s;}
static void select_layer_ptr(Window&,Layer*){}
static PieAction dispatched=PA_DELETE;static void tool_dispatch(Window&,PieAction p){dispatched=p;}
'''
post=r'''
int main(){Layer a{1,"video"},b{2,"image"},c{3,"ip"};sources={&a,&b,&c};
win.timelineTarget=&b;win.timelineSourceMenu=1;auto m=timeline_source_menu_layout(win);assert(m.source==&a&&m.actions.size()==2);assert(m.y+m.h<=win.height);assert(timeline_source_menu_click(win,m.x+10,m.y+10));assert(dispatched==PA_REPLACE_VIDEO&&win.timelineTarget==&a&&!win.timelineSourceMenu);
win.timelineSourceMenu=2;m=timeline_source_menu_layout(win);assert(m.actions.size()==1&&m.actions[0].second==PA_DELETE);assert(timeline_source_menu_click(win,m.x+10,m.y+10));assert(command.empty());
win.timelineSourceMenu=2;answer=1;assert(timeline_source_menu_click(win,m.x+10,m.y+10));assert(command=="DEL 2"&&win.timelineTarget==&a);
win.timelineSourceMenu=3;m=timeline_source_menu_layout(win);assert(m.actions[0].second==PA_EDIT_IP_CAMERA);assert(timeline_source_menu_click(win,m.x+10,m.y+10));assert(dispatched==PA_EDIT_IP_CAMERA&&win.timelineTarget==&c);
win.timelineSourceMenu=1;sources={&b,&c};assert(!timeline_source_menu_layout(win).source);draw_timeline_source_menu(win);assert(!win.timelineSourceMenu);
win.timelineSourceMenu=2;assert(timeline_source_menu_click(win,0,0));assert(!win.timelineSourceMenu);
}
'''
js=(root/'remote/app.js').read_text();regionjs=js[js.index('function renderSources(s){'):js.index('// Native-style controls:')]
prejs=r'''
const assert=require('node:assert/strict');
class Node{constructor(t,c,x){this.tagName=t;this.className=c;this.textContent=x;this.children=[];this.dataset={};this.attributes={};} append(...c){this.children.push(...c)}replaceChildren(){this.children=[]}setAttribute(k,v){this.attributes[k]=v}addEventListener(){} }
const list=new Node('div'),count=new Node('div');const $=s=>s==='#source-list'?list:count;
const el=(...args)=>new Node(...args);let openSourceMenuId=0,openTriggerId=0,uploading=false,replaceUploadId=0,selectedId=0;
let sourceFile={click(){this.clicked=true}};let deleted=0;function removeSource(src){deleted=src.id}function sourceTriggerSummary(){return ''}function setMicMonitor(){}function confirm(){return true}function act(){}function renderTriggerPanel(){return new Node('div','triggerpanel')}
const state={selected:1,sources:[{id:1,name:'A',replaceVideo:true,visible:true},{id:2,name:'B',replaceVideo:true,visible:false},{id:3,name:'C',replaceVideo:false,visible:true}]};
'''
postjs=r'''
renderSources(state);assert.equal(list.children.length,3);list.children[1].children[4].onclick();assert.equal(list.children.length,4);let options=list.children[2];assert.equal(options.className,'source-options');options.children[0].onclick();assert.equal(replaceUploadId,2);assert(sourceFile.clicked);options.children[1].onclick();assert.equal(deleted,2);
list.children[3].children[4].onclick();assert.equal(list.children.length,4);options=list.children[3];assert.equal(options.children.length,1);options.children[0].onclick();assert.equal(deleted,3);
list.children[0].children[4].onclick();assert.equal(openSourceMenuId,1);list.children[0].children[4].onclick();assert.equal(list.children.length,3);assert.equal(openSourceMenuId,0);
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(pre+region+post);subprocess.run(['g++','-std=c++17',str(p/'test.cpp'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
 (p/'test.js').write_text(prejs+regionjs+postjs);subprocess.run(['node',str(p/'test.js')],check=True)
print('Native source popup and Remote row routing OK (UI stubs)')

"""Compile the native key parser and dispatch with minimal SDL/application stubs."""
from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
selection=src[src.index('static void select_source_globally(Layer* chosen){'):src.index('// Stage a replacement decoder')]
start=src.index('static void remote_keyboard_command(std::istream& in){')
region=src[start:src.index('static int pick_influence_layer(',start)]
shim=r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <vector>
#include <string>
#include <sstream>
#include <memory>
#include "pm_remote_keyboard.h"
using SDL_Keycode=int;
enum {SDLK_UNKNOWN=0,SDLK_RETURN=13,SDLK_LEFT=1000,SDLK_RIGHT,SDLK_UP,SDLK_DOWN,SDLK_PAGEUP,SDLK_PAGEDOWN,SDLK_PLUS,SDLK_MINUS,SDLK_EQUALS,SDLK_COMMA,SDLK_PERIOD,SDLK_LEFTBRACKET,SDLK_RIGHTBRACKET,SDLK_F1};
struct Vec2{float x=0,y=0;};
struct Layer{uint64_t sourceGroup=1;bool visible=true,canvasMapped=true,canvasLocked=false,userMoved=false;Vec2 canvasCorners[4]{},corners[4]{};struct{int width=1920,height=1080;}frame;int texW=0,texH=0;float sourceUV[4]{};};
enum {DRAG_NONE};
struct Window{bool isOverviewTool=false,isTimelineTool=false,projectionLocked=false,paintMode=false,triggerEdit=false,paramPanel=false,fxPanel=false;
int shareGroup=1,externalDrag=0,dragMode=DRAG_NONE;Layer* externalMedia=nullptr;bool viewCropReady=false;int width=720,height=720,activeLayer=0;int activeCorner=0;int sdl=1,gl=1;Layer* timelineTarget=nullptr;std::vector<Layer*> layers;};
struct {bool active=false;} g_import,g_triggerHeld;
struct {bool qrVisible=false;} g_remote;
bool g_confirmExit=false,g_editMode=false,g_allPause=false,g_startEditMode=false,g_assignMode=false;
uint64_t g_remoteSelectedGroup=1,g_editorSelectedGroup=1;
int g_canvasW=6000,g_canvasH=3000;
std::vector<Window*> g_windows;
Window* g_timelineTool=nullptr,*g_editor=nullptr;
std::string g_statePath="session";
struct Module{};std::weak_ptr<Module> g_triggerEditModule;
int saved=0,testPattern=0,undo=0,redo=0,capture=0,refresh=0,trigger=0,lastCode=0;bool lastShift=false,lastCtrl=false;Window* lastWindow=nullptr;
static void save_state(const std::string&,bool){++saved;}
static void all_pause_set(bool v){g_allPause=v;}
static void toggle_global_test_pattern(){++testPattern;}
static void set_remote_edit_mode(bool v){g_editMode=v;}
static std::vector<Layer*> timeline_sources(){std::vector<Layer*> v;for(auto* w:g_windows)for(auto* l:w->layers)v.push_back(l);return v;}
static Layer* remote_find_source(uint64_t id){for(auto* l:timeline_sources())if(l->sourceGroup==id)return l;return nullptr;}
static Window* remote_output(uint32_t output){return output==12?g_windows.back():nullptr;}
static void select_layer_ptr(Window* w,Layer*){} // unused overload
static void select_layer_ptr(Window& w,Layer*){lastWindow=&w;}
static Layer* projection_layer(Window& w){return w.layers.front();}
static void constrain_source_crop(Layer&){}
static void layer_default_corners(Layer&,int,int,int,int){}
static void layer_fit_aspect(Layer&,int,int,int,int){}
static void layout_capture_undo(){++capture;}
static void canvas_media_refresh_all_local(){++refresh;}
static void canvas_media_propagate_group(Layer&){}
static void layout_undo(){++undo;}
static void layout_redo(){++redo;}
static std::string command;
static void remote_command(const std::string& s){command=s;}
static void shared_trigger_id(Module*,int id){trigger=id;}
static void SDL_GL_MakeCurrent(int,int){}
static void handle_key(Window& w,SDL_Keycode code,bool shift,bool ctrl,bool,bool&){lastWindow=&w;lastCode=code;lastShift=shift;lastCtrl=ctrl;if(code>='1'&&code<='4')w.activeCorner=code-'1';}
static bool renderable_editor_layer(const Window&,const Layer*){return true;}
'''
test=r'''
void stroke(const char* args){std::istringstream in(args);remote_keyboard_command(in);}
int main(){
 Layer a,b;b.sourceGroup=2;Window w,z;w.layers={&a};z.layers={&b};g_windows={&w,&z};g_editor=&w;
 stroke("space 0 0 0");assert(g_allPause);
 stroke("space 0 0 0");assert(!g_allPause);
 stroke("x 0 0 0");assert(testPattern==1);
 stroke("e 0 0 0");assert(g_editMode);
 stroke("tab 0 0 0");assert(g_remoteSelectedGroup==2 && g_editorSelectedGroup==2 && w.activeLayer==-1 && w.externalMedia==&b && z.activeLayer==0 && !z.externalMedia);
 stroke("tab 1 0 0");assert(g_remoteSelectedGroup==1 && g_editorSelectedGroup==1 && w.activeLayer==0 && !w.externalMedia && z.activeLayer==-1 && z.externalMedia==&a);
 stroke("2 0 0 0");assert(w.activeCorner==1&&lastWindow==&w);
 stroke("right 1 0 0");assert(std::abs(a.canvasCorners[1].x-10.f/6000)<.00001&&capture==1&&refresh==1);
 assert(b.canvasCorners[1].x==0);
 a.canvasLocked=true;stroke("right 1 0 0");assert(capture==1);
 a.canvasLocked=false;stroke("v 0 0 0");assert(command=="VIS 1 0");
 stroke("z 0 1 0");stroke("z 1 1 0");assert(undo==1&&redo==1);
 stroke("s 0 1 0");assert(saved==1);
 stroke("f10 0 0 12");assert(b.sourceUV[0]==.5f&&a.sourceUV[0]==0&&z.viewCropReady);
 stroke("f 0 0 12");assert(lastWindow==&z&&lastCode=='f');
 stroke("f 0 0 99");assert(lastWindow==&z);
 auto module=std::make_shared<Module>();g_triggerEditModule=module;w.triggerEdit=true;
 stroke("7 0 0 0");assert(trigger==7&&!g_triggerHeld.active);
 g_confirmExit=true;stroke("space 0 0 0");assert(!g_allPause);
 g_confirmExit=false;stroke("escape 0 0 0");stroke("space 1 1 0");stroke("space 0 0 0 extra");assert(!g_allPause);
 stroke("r 1 0 0");assert(capture==2);
 w.triggerEdit=false;a.canvasMapped=false;stroke("down 1 0 0");assert(a.corners[1].y==10.f);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.cpp';p.write_text(shim+selection+region+test)
    subprocess.run(['g++','-std=c++17','-I',str(root),str(p),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],check=True)
print('Native keyboard: selection, modifiers, locks, independent projector targeting, modal/invalid command protection OK')

"""Compile the actual scoped reset and snap synchronization with minimal native stubs."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
reset=s[s.index('static void remote_reset_source('):s.index('static void remote_command(')]
sync=s[s.index('static void canvas_media_sync_group(Window& owner,Layer& chosen){'):s.index('static void canvas_media_propagate_group(const Layer& chosen){')]
pre=r'''
#include <cassert>
#include <cmath>
#include <algorithm>
#include <vector>
#include <string>
#include <set>
#include <memory>
#include <cstdint>
#include <filesystem>
struct Vec2{float x=0,y=0;};
struct Control{std::string param="test";float step=.1,minimum=0,maximum=1,initial=.5;};
struct Assignment{int source=2;float low=.2,high=.8;};
struct ShaderModule{std::vector<Control> controls{{}};Assignment a;float value=.9;};
struct Media{struct Bool{bool load(){return false;}} mappingStill;};
enum {BM_NORMAL=0};
struct Layer{int triggerWait=0,loopPauseMode=2;double loopPauseMin=1,loopPauseMax=2,triggerDelayMin=1,triggerDelayMax=2;
 uint64_t sourceGroup=1; std::string source="test.mp4";
 bool canvasLocked=false,canvasMapped=true,canvasFreeScale=true,fullformatSaved=true,canvasAspectPending=true,userMoved=false,flipX=true,flipY=true,pingpong=true,paused=false,loopPauseWaiting=false;
 Vec2 canvasCorners[4]{{.1,.1},{.2,.1},{.2,.2},{.1,.2}},corners[4]{};
 struct {int width=1920,height=1080;} frame;int texW=0,texH=0;
 double playtimeStart=1,playtimeMax=5,fadeIn=1,fadeOut=1,blurStart=1,blurEnd=1,rate=-1;
 double highlights=2,brightness=.2,contrast=.3,saturation=.4,invert=1,blurStrength=.7,maskInset=.1,maskRound=.3,maskSoft=.2,lumaThreshold=.8,lumaSoftness=.3;int blend=2,lumaMode=2;
 std::shared_ptr<Media> media;std::shared_ptr<ShaderModule> shaderModule;
};
struct Window{bool isOverviewTool=false,isTimelineTool=false;int width=1920,height=1080;std::vector<Layer*> layers;};
static std::vector<Window*> g_windows;static Window* g_overviewTool=nullptr;
static int g_canvasW=6000,g_canvasH=3000,saved=0,restarts=0,refreshes=0,parameterSets=0;
static bool g_allPause=false;static std::string g_statePath;
static void save_state(const std::string&,bool){++saved;}
static void canvas_media_propagate_group(const Layer& l){for(auto* w:g_windows)for(auto* x:w->layers)if(x!=&l&&x->sourceGroup==l.sourceGroup){std::copy(l.canvasCorners,l.canvasCorners+4,x->canvasCorners);x->canvasFreeScale=l.canvasFreeScale;}}
static void canvas_media_refresh_all_local(){++refreshes;for(auto* w:g_windows)for(auto* x:w->layers)std::copy(x->canvasCorners,x->canvasCorners+4,x->corners);}
static void center_quad(Layer&,float,float,float,float){}
static void layer_fit_aspect(Layer&,int,int,int,int){}
static bool pm_blob_active(const Layer&){return false;}
static std::vector<Control> pm_blob_controls(){return {};}
static void pm_blob_set(Layer&,const Control&,double){}
static Assignment* module_lfo(ShaderModule& m,const std::string&){return &m.a;}
static float param_snap(const Control&,float v){return v;}
static void module_set_parameter(ShaderModule& m,const std::string&,float v){m.value=v;++parameterSets;}
static bool tl_playable(const Layer&){return true;}
static void layer_restart_segment(Layer&){++restarts;}
static bool canvas_media_capture(Window&,Layer& l){std::copy(l.corners,l.corners+4,l.canvasCorners);return true;}
static void warn_media_locked(const std::string&){}
static void overview_snap_media(Window&,Layer& l,bool,int){for(auto& pt:l.canvasCorners)pt.x+=.1f;}
'''
post=r'''
int main(){
 Layer a,b,c;c.sourceGroup=2;a.shaderModule=b.shaderModule=std::make_shared<ShaderModule>();Window w,z;w.layers={&a,&c};z.layers={&b};g_windows={&w,&z};
 remote_reset_source(a,"timeline");assert(a.playtimeStart==0&&b.playtimeMax==0&&a.blurStrength==0&&!a.pingpong&&a.rate==1&&c.playtimeStart==1&&a.brightness==.2&&restarts==1);assert(a.loopPauseMax==0&&b.triggerDelayMax==0&&c.loopPauseMax==2);
 g_allPause=true;remote_reset_source(a,"timeline");assert(restarts==2);a.paused=true;remote_reset_source(a,"timeline");assert(restarts==2);a.paused=false;g_allPause=false;
 a.canvasLocked=true;remote_reset_source(a,"transform");assert(refreshes==0);a.canvasLocked=false;
 remote_reset_source(a,"transform");assert(refreshes==1&&!a.flipX&&!b.flipY&&c.flipX);assert(std::abs((a.canvasCorners[1].x-a.canvasCorners[0].x)*6000/((a.canvasCorners[3].y-a.canvasCorners[0].y)*3000)-1920./1080)<.0001);assert(a.corners[0].x==b.corners[0].x&&a.canvasCorners[0].x==a.corners[0].x);
 remote_reset_source(a,"params");assert(a.highlights==0&&b.highlights==0&&c.highlights==2&&a.brightness==0&&b.contrast==0&&a.lumaThreshold==.2&&c.brightness==.2&&a.shaderModule->value==.5&&a.shaderModule->a.source==0&&parameterSets==1);
 const float before=a.corners[0].x;canvas_media_sync_group(w,a);assert(std::abs(a.corners[0].x-before-.1f)<.0001&&a.corners[0].x==a.canvasCorners[0].x&&b.corners[0].x==a.corners[0].x);
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'t.cpp').write_text(pre+reset+sync+post)
 subprocess.run(['g++','-std=c++17',str(p/'t.cpp'),'-o',str(p/'t')],check=True)
 subprocess.run([str(p/'t')],check=True)
print('Scoped resets, source groups, lock, plugin defaults, pause guard and snapped frame synchronization OK')

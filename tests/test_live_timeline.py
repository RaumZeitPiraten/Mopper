"""Compile actual native live-source scheduler and timed-trigger expiry.
No SDL/GL/GStreamer or cameras required for deterministic clock tests."""
from pathlib import Path
import subprocess, tempfile
base = Path(__file__).resolve().parents[1]
s = (base/'pimapper-modular.cpp').read_text()
region = s[s.index('static bool tl_live(const Layer&'):s.index('static void pm_preview_resume(Layer& l,bool restoreBefore);',s.index('static bool tl_live(const Layer&'))]
expiry = s[s.index('static void layer_tick_timed_trigger('):s.index('static void layer_restart_segment(Layer& l) {')]
prefix = r'''
#include <atomic>
#include <cassert>
#include <cstdio>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include "pm_timeline_triggers.h"
struct Module{bool paused=false;};
struct Layer {
 uint64_t sourceGroup=1;
 bool visible=true,paused=false,isShader=false,triggerActive=false,isStillImage=false,isTest=false;
 void* pipeline=nullptr;
 std::string source="camera:/dev/video0";
 double playtimeMax=0,playtimeStart=0,fadeIn=0,fadeOut=0,blurStart=0,blurEnd=0;
 std::shared_ptr<Module> shaderModule;
};
struct Window {std::vector<Layer*> layers;int timelineDrag=-1;Layer* timelineTarget=nullptr;};
static std::vector<Window*> g_windows;
static Window* g_timelineTool=nullptr;
static std::map<uint64_t,pm_tl::Track> g_tlTracks;
static bool g_tlDragging=false;
static uint64_t g_tlSelectedGroup=0;
static std::atomic<bool> g_bridgeReady=true;
struct Event{int id;bool local,radio;uint64_t origin;int target=-1;};
static std::vector<Event> g_fftEvents;
static uint32_t tick=1000;
static uint32_t SDL_GetTicks(){return tick;}
static bool timed_visual_source(const Layer& l){return l.isStillImage||l.source.rfind("camera:",0)==0||l.source.rfind("window:",0)==0;}
static bool tl_playable(const Layer& l){return l.pipeline&&!l.isShader&&!timed_visual_source(l);}
static bool shadowed_shader_legacy(const Layer*){return false;}
'''
post = r'''
static void step(uint32_t dt){tick+=dt;tl_live_tick();}
static std::vector<int> ids(){std::vector<int> v;for(auto& e:g_fftEvents)v.push_back(e.id);return v;}
int main(){
 Layer camera,clone;camera.pipeline=clone.pipeline=(void*)1;
 Window w{{&camera,&clone}};g_windows={&w};
 auto& t=g_tlTracks[1];t.markers={{1,0,true,false},{2,1,true,true},{3,5,false,true}};t.markers[1].target=4;
 assert(tl_live(camera)&&tl_live_duration(camera)==5);
 step(0);assert((ids()==std::vector<int>{1}));
 step(1000);assert((ids()==std::vector<int>{1,2}));assert(g_fftEvents.back().radio&&g_fftEvents.back().origin==1&&g_fftEvents.back().target==4);
 step(3500);assert(t.live.position==4.5);step(600);
 assert((ids()==std::vector<int>{1,2,3,1}));assert(std::abs(t.live.position-.1)<1e-7);
 // Camera trigger restarts from zero. End marker is dispatched BEFORE hide.
 g_fftEvents.clear();camera.triggerActive=clone.triggerActive=true;
 tl_live_restart(camera,tick);step(0);step(1000);
 for(int i=0;i<40;++i)step(100);
 assert((ids()==std::vector<int>{1,2,3}));assert(t.live.position==5);
 layer_tick_timed_trigger(camera);layer_tick_timed_trigger(clone);
 assert(!camera.visible&&!clone.visible&&!camera.triggerActive);
 step(10000);assert(ids().size()==3&&t.live.position==0);
 // Restart, independent pause, scrubbing: no synthetic marker burst.
 camera.visible=clone.visible=true;tl_live_restart(camera,tick);step(0);
 t.live.paused=true;t.live.wasRunning=false;step(5000);assert(t.live.position==0);
 t.live.paused=false;step(0);step(500);assert(t.live.position==.5);
 g_fftEvents.clear();w.timelineTarget=&camera;w.timelineDrag=10;g_timelineTool=&w;
 tl_live_seek(camera,4);step(4000);assert(ids().empty()&&t.live.position==4);
 w.timelineDrag=-1;step(0);step(1050);assert((ids()==std::vector<int>{3,1}));
 // New cycle duration is shared across all mappings; timestamps remain
 // absolute, markers beyond the new end never trigger.
 g_fftEvents.clear();tl_live_set_duration(camera,2);assert(camera.playtimeMax==2&&clone.playtimeMax==2);
 tl_live_restart(camera,tick);step(0);step(2000);assert((ids()==std::vector<int>{1,2,1}));
 // Marker placement and duration drags suppress emissions.
 g_fftEvents.clear();g_tlDragging=true;g_tlSelectedGroup=1;step(1000);
 g_tlDragging=false;step(50);assert(ids().empty());
 // Other track types: shaders, images, test patterns and window capture.
 Layer shader,image,test,window,video;
 shader.sourceGroup=2;shader.source="shader.glsl";shader.isShader=true;shader.shaderModule=std::make_shared<Module>();
 image.sourceGroup=3;image.source="image.png";image.isStillImage=true;image.pipeline=(void*)2;
 test.sourceGroup=4;test.source="__TESTBILD__:SCHACH";test.isTest=true;
 window.sourceGroup=5;window.source="window:123";window.pipeline=(void*)3;
 video.sourceGroup=6;video.source="video.mp4";video.pipeline=(void*)4;
 camera.visible=clone.visible=false;
 w.layers={&shader,&image,&test,&window,&video};
 for(int i=2;i<=6;++i)g_tlTracks[i].markers={{i,.5}};
 tl_live_set_duration(shader,30);assert(tl_live_duration(shader)==30&&g_tlTracks[2].cycleSeconds==30);
 tl_live_restart(shader,tick);step(0);step(500);
 assert((ids()==std::vector<int>{2,3,4,5}));assert(!tl_live(video));
 shader.shaderModule->paused=true;auto pos=tl_live_position(shader);step(3000);
 assert(tl_live_position(shader)==pos);shader.shaderModule->paused=false;step(0);step(100);
 assert(std::abs(tl_live_position(shader)-pos-.1)<1e-7);
 // A clock wrap uses unsigned elapsed and emits at most one cycle on a stall.
 pm_tl::LiveClock clock;clock.restart(UINT32_MAX-199);
 int count=0;auto countRange=[&](double a,double b){assert(b>=a);++count;};
 clock.advance(300,1,true,false,false,false,countRange);
 assert(std::abs(clock.position-.5)<1e-8);
 count=0;clock.advance(100300,1,true,false,false,false,countRange);assert(count<=2);
 puts("Live scheduler: loops, one-shot final marker, duplicate outputs, pause/seek, marker edit, all source types, clock wrap OK");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    cpp=Path(tmp)/'test.cpp'; cpp.write_text(prefix+region+expiry+post)
    exe=Path(tmp)/'test'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-I',str(base),str(cpp),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)

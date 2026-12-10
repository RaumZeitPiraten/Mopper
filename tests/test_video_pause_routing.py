"""Compile the actual transport, clock and Remote CTL paths with stub decoders."""
from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
pause=s[s.index('static bool g_allPause=false;'):s.index('static void tl_emit(')]
toggle=s[s.index('static void layer_toggle_pause(Layer& l) {'):s.index('// Host-side counters')]
preview=s[s.index('static void pm_preview_resume(Layer& l,bool restoreBefore){'):s.index('struct PMPreviewJob {')]
tick=s[s.index('static void layer_tick_file_trigger(Layer& l){'):s.index('static void layer_poll_bus(Layer& l)')]
remote=s[s.index('    if(verb=="CTL"){'):s.index('    if(verb=="TWT"){')]
pre=r'''
#include <cassert>
#include <atomic>
#include <cstdint>
#include <map>
#include <set>
#include <memory>
#include <vector>
#include <string>
#include <sstream>
#include "pm_playback_timing.h"
constexpr int GST_STATE_PAUSED=1,GST_STATE_PLAYING=2;
struct GstElement{int state=GST_STATE_PLAYING;int calls=0;};
void gst_element_set_state(GstElement* p,int st){p->state=st;++p->calls;}
struct Media{std::atomic<bool> mappingStill{false};bool mappingStillResume=true;};
struct ShaderModule{bool paused=false;uint32_t lastStepTick=0;};
struct Layer{
 GstElement* pipeline=nullptr;bool isShader=false,isStillImage=false,paused=false,manualPauseActive=false,pausedByAll=false,pausedBeforeAll=false;
 bool fileTriggerActive=false,loopPauseWaiting=false,pingpong=false;
 int triggerWait=0;uint32_t triggerWaitUntil=0;
 uint32_t manualPauseSince=0,fileTriggerStarted=0,loopPauseUntil=0,micSwitchStart=0;
 double fileTriggerDuration=4,playtimeStart=0,playtimeMax=4,currentDur=4,rate=1;
 uint64_t sourceGroup=1;std::string source="video.mp4";
 std::shared_ptr<Media> media;std::shared_ptr<ShaderModule> shaderModule;
};
struct Window{std::vector<Layer*> layers;bool isOverviewTool=false;};
std::vector<Window*> g_windows;
static uint32_t timeNow=1000;static uint32_t SDL_GetTicks(){return timeNow;}
static bool g_editMode=false;
static bool timed_visual_source(const Layer& l){return l.isStillImage||l.source.rfind("camera:",0)==0;}
namespace pm_ip_camera{bool is_source(const std::string&){return false;}}
struct Preview{int pid=0;std::weak_ptr<Media> media;}g_preview;
void pm_preview_cancel(){g_preview.pid=0;}
void layer_handle_end_reached(Layer& l){l.fileTriggerActive=false;l.paused=true;gst_element_set_state(l.pipeline,GST_STATE_PAUSED);}
void layer_restart_segment(Layer&){}
static std::string g_statePath;void save_state(const std::string&,bool){}
'''
post=r'''
int main(){
 GstElement p,q,r,wait,loop,cam;
 Layer a,mirror,b,c,standby,loopLayer,camera;
 a.pipeline=mirror.pipeline=&p;a.sourceGroup=mirror.sourceGroup=1;a.media=mirror.media=std::make_shared<Media>();
 b.pipeline=&q;b.sourceGroup=2;c.pipeline=&r;c.sourceGroup=3;
 standby.pipeline=&wait;standby.sourceGroup=4;standby.paused=true;wait.state=GST_STATE_PAUSED;
 loopLayer.pipeline=&loop;loopLayer.sourceGroup=5;loopLayer.loopPauseWaiting=true;loopLayer.loopPauseUntil=5000;loop.state=GST_STATE_PAUSED;
 camera.pipeline=&cam;camera.source="camera:0";
 Window w{{&a,&b,&c,&standby,&loopLayer,&camera}},w2{{&mirror}};g_windows={&w,&w2};
 a.fileTriggerActive=mirror.fileTriggerActive=true;a.fileTriggerStarted=mirror.fileTriggerStarted=500;
 // A previously individually paused source stays paused on RESUME ALL.
 layer_toggle_pause(c);assert(c.paused&&c.manualPauseActive&&!c.pausedByAll);
 all_pause_set(true);assert(g_allPause&&a.paused&&mirror.paused&&b.paused&&c.paused&&standby.pausedByAll);
 assert(p.state==GST_STATE_PAUSED&&q.state==GST_STATE_PAUSED&&cam.state==GST_STATE_PLAYING);
 assert(loopLayer.manualPauseActive&&loopLayer.paused);
 timeNow=7000;assert(layer_playback_tick(a,timeNow)==1000);layer_tick_file_trigger(a);assert(a.fileTriggerActive);
 // The actual remote transport must override ALL PAUSE for just one decoder.
 ctl(&a,"pause 0");assert(!a.paused&&!mirror.paused&&!a.pausedByAll&&!mirror.pausedByAll&&p.state==GST_STATE_PLAYING);
 assert(a.fileTriggerStarted==6500&&mirror.fileTriggerStarted==6500&&a.fileTriggerActive);
 for(int i=0;i<5;++i)all_pause_apply();assert(!a.paused&&b.paused&&q.state==GST_STATE_PAUSED&&g_allPause);
 layer_tick_file_trigger(a);assert(a.fileTriggerActive);
 // Local PLAY/PAUSE toggles again without rejoining the global lock.
 timeNow=7200;layer_toggle_pause(a);assert(a.paused&&mirror.paused&&!a.pausedByAll);
 timeNow=9000;layer_toggle_pause(a);assert(!a.paused&&a.fileTriggerStarted==8300);
 all_pause_set(false);assert(!g_allPause&&!b.paused&&q.state==GST_STATE_PLAYING&&c.paused&&c.manualPauseActive);
 assert(standby.paused&&!standby.pausedByAll&&wait.state==GST_STATE_PAUSED);
 assert(!loopLayer.paused&&loopLayer.loopPauseWaiting&&loopLayer.loopPauseUntil==13000&&loop.state==GST_STATE_PAUSED);
 timeNow=12301;layer_tick_file_trigger(a);assert(!a.fileTriggerActive&&a.paused);
 // RUN entry releases both global and individually paused videos, not trigger standby.
 layer_toggle_pause(b);all_pause_set(true);assert(g_allPause&&b.paused&&c.paused);
 timeNow=14000;run_release_manual_video_pauses();assert(!g_allPause&&!b.paused&&!c.paused&&q.state==GST_STATE_PLAYING&&r.state==GST_STATE_PLAYING);
 assert(standby.paused&&wait.state==GST_STATE_PAUSED&&a.paused);
 // Explicit resume of a temporary mapping still also clears manual/global flags.
 a.fileTriggerActive=false;mirror.fileTriggerActive=false;a.paused=mirror.paused=false;
 layer_toggle_pause(a);a.media->mappingStill=true;a.media->mappingStillResume=false;all_pause_set(true);
 ctl(&mirror,"pause 0");assert(!a.media->mappingStill&&!a.paused&&!mirror.paused&&!a.manualPauseActive&&!a.pausedByAll);
 assert(b.paused&&g_allPause);
 all_pause_set(false);assert(!b.paused&&!g_allPause);
 // Pauses use unsigned tick deltas across SDL wraparound.
 timeNow=0xfffffff0u;layer_toggle_pause(b);b.fileTriggerActive=true;b.fileTriggerStarted=0xfffff000u;
 timeNow=0x10;layer_toggle_pause(b);assert(b.fileTriggerStarted==0xfffff020u);
}
'''
code=pre+pause+'\nstatic bool tl_live(const Layer& l){return !tl_playable(l);}\n'+preview+toggle+tick+'''\nvoid ctl(Layer* l,const std::string& args){std::istringstream iss(args);std::string verb="CTL";uint64_t group=l->sourceGroup;\n'''+remote+'}\n'+post
# Verify mode change uses the same native release path, including Remote.
mode=s[s.index('static void set_edit_mode_global(bool enabled) {'):s.index('// Floating O uses')]
assert 'if(!g_editMode){' in mode and 'run_release_manual_video_pauses();' in mode
assert 'pm_preview_resume(*l,!tl_playable(*l))' in mode
assert 'set_edit_mode_global(enabled);' in mode
assert 'playing=playing&&canTrim' in s and 'playing=playing&&!g_allPause' not in s
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(code);exe=Path(d)/'test'
 subprocess.run(['g++','-std=c++17','-I',str(root),str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)
print('Video pause: local/Remote per decoder, global override, standby, loop/trigger clocks, RUN release and tick wrap OK (stub decoders).')

from pathlib import Path
import subprocess,tempfile
# compile the actual control functions with a fake GStreamer API so control
# and state transitions are independently reproducible without dev headers.
base=Path(__file__).resolve().parents[1];s=(base/'pimapper-modular.cpp').read_text();region=s[s.index('static void pm_preview_resume(Layer& l,bool restoreBefore){'):s.index('static void layer_toggle_pause(')]
pre=r'''
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <atomic>
#include <chrono>
#include <memory>
#include <vector>
#include <map>
#include <string>
#include <filesystem>
#include <fstream>
#include <spawn.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>
#include <thread>
#include <cassert>
using gint64=int64_t;using GstSeekFlags=int;
constexpr int GST_STATE_PLAYING=4,GST_STATE_PAUSED=3,GST_STATE_CHANGE_FAILURE=0,GST_FORMAT_TIME=3,GST_SEEK_FLAG_FLUSH=1,GST_SEEK_FLAG_ACCURATE=2,GST_SEEK_TYPE_SET=1;constexpr int64_t GST_SECOND=1000000000;
struct SharedMediaSource{std::atomic<bool> mappingStill{false};bool mappingStillResume=false;double cachedDur=4,cachedPos=0;};
struct Layer{int triggerWait=0;std::shared_ptr<SharedMediaSource> media;void* pipeline=(void*)1;bool paused=false,manualPauseActive=false,pausedByAll=false,isShader=false,isTest=false,loopPauseWaiting=false;double currentDur=4,currentPos=0,playtimeStart=0,playtimeMax=0,fadeIn=0,fadeOut=0,blurStart=0,blurEnd=0,rate=1;std::string source;uint64_t sourceGroup=1;};
struct Window{std::vector<Layer*> layers;};static std::vector<Window*> g_windows;static bool g_editMode=true;
static bool timed_visual_source(const Layer&){return false;}
static uint32_t SDL_GetTicks(){return uint32_t(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());}
static int lastState=0;static double lastSeek=0;static int tlResets=0;
static void tl_reset_pipeline(Layer&,bool beginning){assert(!beginning);++tlResets;}
static int gst_element_set_state(void*,int state){lastState=state;return 1;}
static bool tl_playable(const Layer& l){return l.pipeline&&!l.isShader;}
static void layer_set_video_pause(Layer& l,bool pause){for(auto* w:g_windows)for(auto* other:w->layers)if(other->pipeline==l.pipeline){other->paused=pause;other->manualPauseActive=pause;other->pausedByAll=false;}gst_element_set_state(l.pipeline,pause?GST_STATE_PAUSED:GST_STATE_PLAYING);}
static bool gst_element_seek(void*,double,int,int,int,gint64 time,int,gint64){lastSeek=double(time)/GST_SECOND;return true;}
'''
post=r'''
int main(){
 Layer a,b;a.media=b.media=std::make_shared<SharedMediaSource>();a.source=b.source="/video.mp4";Window w{{&a,&b}};g_windows={&w};
 a.playtimeStart=1;a.playtimeMax=3;
 assert(pm_timeline_can_seek(a));assert(pm_timeline_seek(a,2));assert(a.paused&&b.paused&&lastState==GST_STATE_PAUSED&&lastSeek==2&&tlResets==1);
 assert(pm_timeline_seek(a,0));assert(lastSeek==1);assert(pm_timeline_seek(a,4));assert(lastSeek>2.95&&lastSeek<3);
 assert(a.playtimeStart==1&&a.playtimeMax==3&&a.media->mappingStillResume);
 pm_preview_resume(a,true);assert(!a.paused&&!b.paused&&lastState==GST_STATE_PLAYING);
 a.paused=b.paused=true;assert(pm_timeline_seek(a,2));assert(pm_timeline_seek(a,2.5));assert(!a.media->mappingStillResume);pm_preview_resume(a,true);assert(a.paused&&b.paused);
 g_editMode=false;assert(!pm_timeline_seek(a,2));assert(pm_timeline_can_seek(a,true));assert(pm_timeline_seek(a,2,true));assert(a.paused&&b.paused&&!g_editMode);pm_preview_resume(a,true);g_editMode=true;a.source="camera:0";assert(!pm_timeline_can_seek(a));a.source="/video.mp4";
 assert(!pm_timeline_seek(a,NAN));a.currentDur=0;a.media->cachedDur=0;assert(!pm_timeline_can_seek(a));
 puts("Scrubbing: clamp, shared decoder, repeated seek, resume, RUN guards OK");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(pre+region+post);exe=Path(d)/'test';subprocess.run(['g++','-std=c++17',str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)

"""Compile actual native timeline dispatch with minimal SDL/media stubs."""
from pathlib import Path
import subprocess,tempfile
base=Path(__file__).resolve().parents[1]
s=(base/'pimapper-modular.cpp').read_text()
region=s[s.index('static bool tl_playable('):s.index('static void all_pause_apply(')]+s[s.index('static void tl_emit('):s.index('static void tl_reset_pipeline(')]
pre=r'''
#include <map>
#include <memory>
#include <string>
#include <atomic>
#include <cstdio>
#include <cassert>
#include "pm_timeline_triggers.h"
#include "pm_playback_timing.h"
struct Media{std::atomic<bool> mappingStill{false};double cachedDur=8;};
struct Layer{int triggerWait=0;void* pipeline=(void*)1;bool isShader=false,visible=true,paused=false,loopPauseWaiting=false,fileTriggerActive=false;double rate=1,currentDur=8,playtimeMax=6.2,playtimeStart=1.8;uint32_t fileTriggerStarted=0;uint64_t sourceGroup=7;std::string source="video.mp4";std::shared_ptr<Media> media=std::make_shared<Media>();};
static bool timed_visual_source(const Layer&){return false;}
namespace pm_ip_camera{bool is_source(const std::string&){return false;}}
static std::map<uint64_t,pm_tl::Track> g_tlTracks;
static bool g_editMode=true,g_tlDragging=false;
static uint64_t g_tlSelectedGroup=7;
static std::atomic<bool> g_bridgeReady{true};
struct Event{int id;bool local,radio;uint64_t origin;int target=-1;};
static std::vector<Event> g_fftEvents;
static uint32_t tick=1000;static uint32_t SDL_GetTicks(){return tick;}
'''
post=r'''
int main(){
 Layer l;auto& t=g_tlTracks[7];t.markers={{13,3.18,true,true},{11,4.69,false,true}};t.markers[0].target=3;
 tl_emit(l,2.9);tick+=400;tl_emit(l,3.3);assert(g_fftEvents.size()==1&&g_fftEvents[0].id==13&&g_fftEvents[0].radio&&g_fftEvents[0].local&&g_fftEvents[0].origin==7&&g_fftEvents[0].target==3);assert(t.markers[0].fired&&t.markers[0].last==tick);
 tick+=1400;tl_emit(l,4.7);assert(g_fftEvents.size()==2&&g_fftEvents[1].id==11&&g_fftEvents[1].radio&&!g_fftEvents[1].local);
 // Mapping still and marker drag cannot trigger; resume at the new position.
 l.media->mappingStill=true;tl_emit(l,5);l.media->mappingStill=false;tl_emit(l,5);assert(g_fftEvents.size()==2);
 g_tlDragging=true;tl_emit(l,3);g_tlDragging=false;tl_emit(l,3);tick+=200;tl_emit(l,3.2);assert(g_fftEvents.size()==3);
 // RUN uses one-shot elapsed time, not stale decoder position.
 g_editMode=false;l.fileTriggerActive=true;l.fileTriggerStarted=tick;t.reset(true);tl_emit(l,5);tick+=1500;tl_emit(l,0);assert(g_fftEvents.size()==4&&g_fftEvents.back().id==13);
 puts("Native timeline EDIT and RUN routing, radio/local, mapping still, drag and pop timestamp OK");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t.cpp';p.write_text(pre+region+post);exe=Path(d)/'test';subprocess.run(['g++','-std=c++17','-I',str(base),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)

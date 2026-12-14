"""Compile actual ID dispatch and end handling against minimal playback stubs."""
from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
dispatch=s[s.index('            for (size_t idx=0;idx<pending.size();++idx)'):s.index('\n        // Sanftes Frame-Pacing')].rstrip()
assert dispatch.endswith('}'); dispatch=dispatch.rsplit('}',1)[0]
wait=s[s.index('static double layer_choose_loop_pause_seconds(const Layer& l){'):s.index('static bool layer_begin_loop_pause(Layer& l){')]
end=s[s.index('static void layer_handle_end_reached(Layer& l) {'):s.index('// Laufzeit-Schutz fuer getriggerte DATEI-Clips')]
code=r'''
#include <algorithm>
#include <cassert>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include "pm_loop_pause.h"
struct GstElement{};
struct ShaderModule{float trigger[4]{};std::string source;};
struct Layer{int triggerWait=0,loopPauseMode=0;uint32_t triggerWaitUntil=0;double loopPauseMin=0,loopPauseMax=0,triggerDelayMin=0,triggerDelayMax=0;bool manualPauseActive=false;GstElement* pipeline=nullptr;bool explicitlyHidden=false,isShader=false,visible=false,paused=false,pausedByAll=false,fileTriggerActive=false,triggerActive=false,loopPauseWaiting=false,micEnabled=false,micSwitchOn=false,pingpong=false;uint32_t espMask=1u<<7,micSwitchStart=0;uint64_t sourceGroup=1;double rate=1,playtimeMax=4,currentDur=4,micSwitchFadeFrom=0;std::string source="video";std::shared_ptr<ShaderModule> shaderModule;int starts=0;double fade=2,fadeIn=2;};
struct Window{std::vector<Layer*> layers;};
std::vector<Window*> g_windows;
std::map<int,std::map<int,std::weak_ptr<ShaderModule>>> g_shaderModules;
std::map<int,int> g_tlTracks;
bool g_allPause=false,g_editMode=false;
namespace pm_meshlink {constexpr int target_default=-1;}
int replies=0;
void esp_send_id(int id,int target,bool reply){assert(reply&&target==-1&&id>0);++replies;}
struct EspTrig{int id;int val1;uint64_t origin=0;int strength=-1;bool routed=true;};
bool tl_playable(const Layer& l){return l.pipeline&&!l.isShader;}
bool shader_module_event(ShaderModule&,int,int){return false;}
uint32_t now=100;uint32_t SDL_GetTicks(){return now;}
void tl_live_restart(Layer&,uint32_t){}
void tl_emit(Layer&,double,bool){}
void layer_trigger_play(Layer& l,double fade=-1.){l.triggerWait=0;++l.starts;l.visible=true;l.paused=false;l.fileTriggerActive=true;if(fade>=0)l.fade=fade;}
void layer_restart_segment(Layer&){}
bool layer_begin_loop_pause(Layer&){return false;}
constexpr int GST_STATE_PAUSED=1,GST_STATE_PLAYING=2;
void gst_element_set_state(GstElement*,int){}
'''+wait+end+'\nvoid dispatch(std::vector<EspTrig> pending,size_t radioCount=256){\n'+dispatch+r'''
}
int main(){GstElement p,q,r;Layer a,b,c,d;a.pipeline=b.pipeline=&p;c.pipeline=&q;d.pipeline=&r;d.espMask=1u<<8;Window w{{&a,&c,&d}},z{{&b}};g_windows={&w,&z};
 dispatch({{7,255,0,1,false},{7,0,0,255,true}});assert(a.starts==1&&b.starts==1&&c.starts==1&&d.starts==0&&a.fade==2);assert(replies==1);
 a.paused=true;dispatch({{7,22}});assert(a.starts==1&&b.starts==1&&c.starts==1);a.paused=false;assert(replies==1);
 layer_handle_end_reached(a);assert(!a.fileTriggerActive&&!b.fileTriggerActive&&c.fileTriggerActive);dispatch({{7,1,0,1,false},{8,12}});assert(a.starts==2&&b.starts==2&&c.starts==1&&d.starts==1);
 g_editMode=true;layer_handle_end_reached(a);dispatch({{7,99,0,1,false}});assert(a.starts==3&&b.starts==3&&c.starts==1);
 // New ranges: defaults 0/0, exact delay, random ranges, cooldown, retrigger gating.
 g_editMode=false;layer_handle_end_reached(a);a.sourceGroup=b.sourceGroup=10;c.sourceGroup=20;d.sourceGroup=30;
 layer_set_wait_range(a,true,2.,2.);layer_set_wait_range(a,false,3.,3.);
 assert(a.triggerDelayMin==2&&b.triggerDelayMax==2&&b.loopPauseMin==3&&c.loopPauseMax==0);
 layer_set_wait_range(a,true,9.,12.);assert(a.triggerDelayMin==5&&a.triggerDelayMax==5);
 layer_set_wait_range(a,true,2.,2.);
 now=1000;dispatch({{7,255,0,1,false},{7,0}});
 assert(a.triggerWait==1&&b.triggerWait==1&&a.triggerWaitUntil==3000&&b.triggerWaitUntil==3000&&!a.visible&&a.starts==3);
 now=2999;layer_tick_trigger_wait(b);dispatch({{7,1}});assert(a.starts==3&&b.starts==3);
 now=3000;layer_tick_trigger_wait(a);assert(a.starts==4&&b.starts==4&&a.fileTriggerActive&&b.fileTriggerActive&&a.triggerWait==0&&a.visible);
 dispatch({{7,2}});assert(a.starts==4&&b.starts==4);
 now=7000;layer_handle_end_reached(a);assert(a.triggerWait==2&&b.triggerWait==2&&a.triggerWaitUntil==10000&&b.triggerWaitUntil==10000&&!a.visible&&!a.fileTriggerActive);
 now=9999;layer_tick_trigger_wait(a);dispatch({{7,3}});assert(a.starts==4&&a.triggerWait==2);
 now=10000;layer_tick_trigger_wait(b);assert(a.triggerWait==0&&b.triggerWait==0&&!a.visible&&a.paused);dispatch({{7,4}});assert(a.triggerWait==1&&a.triggerWaitUntil==12000);
 // 32-bit tick wrapping and independently drawn durations within range.
 a.triggerWait=b.triggerWait=0;layer_set_wait_range(a,true,.1,5.);now=0xfffffff0u;dispatch({{7,4}});
 assert(a.triggerWait==1&&b.triggerWaitUntil==a.triggerWaitUntil);assert(uint32_t(a.triggerWaitUntil-now)>=100&&uint32_t(a.triggerWaitUntil-now)<=5000);
 now=a.triggerWaitUntil;layer_tick_trigger_wait(a);assert(a.starts==5&&b.starts==5);
 // An active triggered video cannot be restarted by the next packet regardless of FN routing.
 dispatch({{7,0,0,-1,false}});assert(a.starts==5&&b.starts==5);
}

'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.cpp';p.write_text(code);exe=Path(d)/'test'
 subprocess.run(['g++','-std=c++17','-I',str(root),str(p),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)

print("Video ID-only dispatch, start delay, shared decoder, cooldown, wraparound and retrigger gating OK (stub decoders).")

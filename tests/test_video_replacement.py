"""Compile native replacement state machine with fake decoder and layer state."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
s=(root/'pimapper-modular.cpp').read_text()
region=s[s.index('struct PMVideoReplacement {'):s.index('static void replacement_choose(')]
pre=r'''
#include <cassert>
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <memory>
#include <map>
#include <set>
#include <vector>
#include <string>
using gint64=int64_t;using GstSeekFlags=int;
constexpr auto GST_SECOND=1000000000LL;
enum{GST_MESSAGE_ERROR,GST_FORMAT_TIME,GST_SEEK_FLAG_FLUSH=1,GST_SEEK_FLAG_ACCURATE=2,GST_SEEK_TYPE_SET,GST_STATE_PAUSED,GST_STATE_PLAYING};
struct GstElement{int state=0;};struct GstMessage{};
#define GST_BIN(x) (x)
static bool decoderError=false;static gint64 duration=5*GST_SECOND;
static GstMessage msg;static GstMessage* gst_bus_pop_filtered(void*,int){return decoderError?&msg:nullptr;}
static void gst_message_unref(GstMessage*){}
static GstElement* gst_bin_get_by_name(GstElement*,const char*){return nullptr;}
static void gst_object_unref(GstElement*){}
static bool gst_element_query_duration(GstElement*,int,gint64* d){*d=duration;return true;}
static bool gst_element_seek(GstElement*,double,int,int,int,gint64,int,gint64){return true;}
static void gst_element_set_state(GstElement* p,int st){p->state=st;}
struct SharedMediaSource{std::atomic<uint64_t> serial{0};GstElement element;GstElement* pipeline=&element;GstElement* appsink=&element;void* bus=nullptr;double cachedDur=0,cachedPos=0;};
struct Layer{
 std::string source;uint64_t sourceGroup=1;bool blobFxEnabled=false;
 std::shared_ptr<SharedMediaSource> media;GstElement* pipeline=nullptr;GstElement* appsink=nullptr;void* bus=nullptr;
 uint64_t mediaSeen=0,depthOutputSeen=0,influenceSerial=0;
 bool aspectSet=false,userMoved=false,canvasAspectPending=true,loopPauseWaiting=false,fileTriggerActive=false,triggerActive=false,explicitlyHidden=false,visible=true,awaitFrame=true,paused=false,micEnabled=false;
 int triggerWait=0;uint32_t loopPauseUntil=0,espMask=0;std::shared_ptr<int> depthRunner;std::vector<int> influencePrevious,influenceDetected;
 double playtimeStart=7,playtimeMax=9,fadeIn=8,fadeOut=8,blurStart=8,blurEnd=8,currentDur=10,currentPos=8,rate=1;
 int geometry=123,contrast=456;
};
static bool tl_playable(const Layer& l){return l.pipeline;}
static bool layer_init(Layer& l,const std::string& path,bool isolated){assert(isolated);l.source=path;l.media=std::make_shared<SharedMediaSource>();l.pipeline=l.media->pipeline;return true;}
static void pm_blob_filter_properties(GstElement*,const Layer&){}
struct Window{std::vector<Layer*> layers;};static std::vector<Window*> g_windows;
static Layer* remote_find_source(uint64_t g){for(auto* w:g_windows)for(auto* l:w->layers)if(l->sourceGroup==g)return l;return nullptr;}
static std::map<std::string,std::string> g_remoteImportResults;static uint64_t g_remoteImportRevision=0;
static std::string g_remoteImportMessage,g_statePath="session";
static uint32_t tick=100;static uint32_t SDL_GetTicks(){return tick;}
static std::map<std::string,std::weak_ptr<SharedMediaSource>> g_mediaSources;
struct Track{int markers=17;bool resetCalled=false;void reset(bool){resetCalled=true;}};static std::map<uint64_t,Track> g_tlTracks;
struct Preview{int pid=0;std::weak_ptr<SharedMediaSource> media;}g_preview;static void pm_preview_cancel(){}
static bool g_allPause=false;static bool save_state(const std::string&,bool){return true;}
'''
post=r'''
int main(int argc,char** argv){
 const std::string path=std::string(argv[1])+"/new.mp4";std::ofstream(path)<<"fake";
 Layer a,b,c;Window w{{&a,&b,&c}};g_windows={&w};
 a.source=b.source=c.source="/old.mp4";a.media=b.media=c.media=std::make_shared<SharedMediaSource>();a.pipeline=b.pipeline=c.pipeline=a.media->pipeline;c.sourceGroup=2;
 auto old=a.media;
 assert(replacement_start(a,path,"upload.mp4"));replacement_tick();assert(a.media==old&&b.media==old&&g_remoteImportResults.empty());
 g_replacement.media->serial=1;replacement_tick();assert(a.media!=old&&b.media==a.media&&c.media==old&&a.source==path);
 assert(a.geometry==123&&a.contrast==456&&a.playtimeStart==0&&a.playtimeMax==5&&a.fadeIn==5&&g_tlTracks[1].markers==17);
 assert(g_remoteImportResults["upload.mp4"]=="Video ausgetauscht");
 const auto prior=a.media;const std::string bad=std::string(argv[1])+"/bad.mp4";std::ofstream(bad)<<"fake";
 assert(replacement_start(a,bad,"bad.mp4"));decoderError=true;replacement_tick();assert(a.media==prior&&a.source==path&&!g_replacement.media);
 assert(g_remoteImportResults["bad.mp4"].find("Decoderfehler")!=std::string::npos);decoderError=false;
 assert(replacement_start(a,bad,"timeout.mp4"));tick+=16000;replacement_tick();assert(a.media==prior&&!g_replacement.media);
}
'''
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'test.cpp').write_text(pre+region+post)
 subprocess.run(['g++','-std=c++17',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test'),td],check=True)
print('Video replacement: stage, shared group, unrelated layer, geometry/settings, trim clamp, decoder error and timeout OK (GStreamer stub)')

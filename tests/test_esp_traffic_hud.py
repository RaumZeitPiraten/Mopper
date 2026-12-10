"""Compile the real HUD function with a minimal renderer; check prominent IDs."""
from pathlib import Path
import tempfile
import subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
hud=src[src.index('static void pm_draw_esp_traffic('):src.index('// Editor-only geometry overlay:')]
shim=r'''
#include <algorithm>
#include <cassert>
#include <atomic>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <string>
#include <vector>
#include "pm_esp_traffic.h"
struct Window {bool isEditor=true,isOverviewTool=false,isTimelineTool=false;int width=720,height=720;};
bool g_editMode=true,g_serialLegacy=false,g_pieSimple=false;
std::atomic<bool> g_bridgeReady{true},g_serialConnected{true};
struct {int instance=1;} g_meshRouting;
pm_esp::Traffic g_espTraffic;
std::mutex g_espMtx;
float pm_window_ui_scale(Window&){return 1.f;}
uint32_t clockNow=100;
uint32_t SDL_GetTicks(){return clockNow;}
enum {GL_TEXTURE_2D,GL_BLEND,GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_QUADS};
void gl_UseProgram(int){} void glDisable(int){} void glEnable(int){}
void glBlendFunc(int,int){} void glColor4f(float,float,float,float){}
void glBegin(int){} void glVertex2f(float,float){} void glEnd(){}
struct Text {std::string value;float scale;};
std::vector<Text> texts;
float text_width(float scale,const char* s){return strlen(s)*6.f*scale;}
void draw_text(float x,float y,float scale,const char* s){
    assert(x+text_width(scale,s)<=188.f+.1f);
    texts.push_back({s,scale});
}
bool has(const char* label,float minScale=0){
    for(auto& t:texts)if(t.value==label&&t.scale>=minScale)return true;
    return false;
}
'''
test=r'''
int main(){
    using namespace pm_esp;
    Window w;
    g_pieSimple=true;pm_draw_esp_traffic(w,100);assert(texts.empty());g_pieSimple=false;
    pm_draw_esp_traffic(w,100);
    assert(has("RX --",2.f)&&has("TX --",2.f));
    texts.clear();
    g_espTraffic.add(Kind::Rx,13,0,95,71);
    for(int i=1;i<=8;++i)g_espTraffic.add(Kind::TxUsb,i,0,99,70);
    pm_draw_esp_traffic(w,100);
    assert(has("RX 13",2.f)&&has("TX 08",2.f)&&has("FN 70 USB"));
    assert(has("TX ID 08 FN 70 USB"));
    texts.clear();clockNow=100000;
    pm_draw_esp_traffic(w,100);
    assert(has("RX 13",2.f)&&has("TX 08",2.f));
    texts.clear();w.height=205;
    pm_draw_esp_traffic(w,100);
    assert(has("RX 13",2.f)&&has("TX 08",2.f));
    assert(!has("TX ID 08 FN 70 USB"));
    texts.clear();g_editMode=false;
    pm_draw_esp_traffic(w,100);assert(texts.empty());
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.cpp'
    p.write_text(shim+hud+test)
    subprocess.run(['g++','-std=c++17','-I',str(root),str(p),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],check=True)

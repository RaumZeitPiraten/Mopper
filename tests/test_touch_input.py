"""Compile the actual touch event translator against a deterministic SDL event stub."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
 p=Path(td);(p/'SDL2').mkdir()
 (p/'SDL2/SDL.h').write_text(r'''
#pragma once
#include <cstdint>
#include <deque>
using Uint32=uint32_t;using Uint8=uint8_t;using SDL_TouchID=int64_t;using SDL_FingerID=int64_t;
enum{SDL_MOUSEMOTION=1,SDL_MOUSEBUTTONDOWN,SDL_MOUSEBUTTONUP,SDL_FINGERDOWN,SDL_FINGERUP,SDL_FINGERMOTION,SDL_WINDOWEVENT,SDL_WINDOWEVENT_FOCUS_LOST,SDL_WINDOWEVENT_CLOSE};
constexpr Uint32 SDL_TOUCH_MOUSEID=Uint32(-1);constexpr SDL_TouchID SDL_MOUSE_TOUCHID=-1;
constexpr Uint8 SDL_BUTTON_LEFT=1,SDL_BUTTON_RIGHT=3,SDL_PRESSED=1,SDL_RELEASED=0;constexpr Uint32 SDL_BUTTON_LMASK=1;
struct SDL_MouseButtonEvent{Uint32 type,timestamp,windowID,which;Uint8 button,state,clicks;int x,y;};
struct SDL_MouseMotionEvent{Uint32 type,timestamp,windowID,which,state;int x,y,xrel,yrel;};
struct SDL_TouchFingerEvent{Uint32 type,timestamp;SDL_TouchID touchId;SDL_FingerID fingerId;float x,y;Uint32 windowID;};
struct SDL_WindowEvent{Uint32 type,timestamp,windowID;Uint8 event;};
union SDL_Event{Uint32 type;SDL_MouseButtonEvent button;SDL_MouseMotionEvent motion;SDL_TouchFingerEvent tfinger;SDL_WindowEvent window;};
struct SDL_Window{};inline SDL_Window window;inline Uint32 tick=100;inline std::deque<SDL_Event> events;
inline Uint32 SDL_GetTicks(){return tick;}
inline int SDL_PollEvent(SDL_Event* e){if(events.empty())return 0;*e=events.front();events.pop_front();return 1;}
inline SDL_Window* SDL_GetWindowFromID(Uint32 id){return id?&window:nullptr;}
inline SDL_Window* SDL_GetMouseFocus(){return &window;}
inline Uint32 SDL_GetWindowID(SDL_Window*){return 1;}
inline void SDL_GetWindowSize(SDL_Window*,int* w,int* h){*w=1000;*h=1000;}
''')
 (p/'test.cpp').write_text(r'''
#include "pm_touch_input.h"
#include <cassert>
#include <vector>
using namespace pm_touch;
static Input input;
static void finger(Uint32 type,float x=.5,float y=.5,int id=1){SDL_Event e{};e.tfinger={type,tick,1,id,x,y,1};events.push_back(e);}
static std::vector<SDL_Event> drain(bool edit=true,bool enabled=true,bool pie=false){std::vector<SDL_Event> out;SDL_Event e;while(input.next(e,enabled,edit,0,false,true,[&](Uint32){return pie;}))out.push_back(e);return out;}
static std::vector<Uint8> buttons(const std::vector<SDL_Event>& es){std::vector<Uint8> out;for(auto& e:es)if(e.type==SDL_MOUSEBUTTONDOWN)out.push_back(e.button.button);return out;}
int main(){
 finger(SDL_FINGERDOWN);assert(drain().empty());tick+=100;finger(SDL_FINGERUP);assert(buttons(drain())==std::vector<Uint8>{SDL_BUTTON_LEFT});
 finger(SDL_FINGERDOWN);assert(drain().empty());tick+=451;assert(buttons(drain())==std::vector<Uint8>{SDL_BUTTON_RIGHT});finger(SDL_FINGERUP);assert(drain().empty());
 finger(SDL_FINGERDOWN);drain();tick+=100;finger(SDL_FINGERMOTION,.55);assert(buttons(drain())==std::vector<Uint8>{SDL_BUTTON_LEFT});tick+=500;assert(drain().empty());finger(SDL_FINGERUP);assert(drain().back().type==SDL_MOUSEBUTTONUP);
 finger(SDL_FINGERDOWN);drain(false);tick+=100;finger(SDL_FINGERUP);assert(drain(false).empty());
 finger(SDL_FINGERDOWN);drain(false);tick+=451;assert(buttons(drain(false))==std::vector<Uint8>{SDL_BUTTON_RIGHT});finger(SDL_FINGERUP);drain(false);
 finger(SDL_FINGERDOWN);drain(false);tick+=100;finger(SDL_FINGERMOTION,.6);assert(drain(false).empty());tick+=500;assert(drain(false).empty());finger(SDL_FINGERUP);drain(false);
 finger(SDL_FINGERDOWN);drain(false,true,true);tick+=50;finger(SDL_FINGERUP);assert(buttons(drain(false,true,true))==std::vector<Uint8>{SDL_BUTTON_LEFT});
 SDL_Event e{};e.button={SDL_MOUSEBUTTONDOWN,tick,1,SDL_TOUCH_MOUSEID,SDL_BUTTON_LEFT,SDL_PRESSED,1,20,20};events.push_back(e);assert(drain().empty());events.push_back(e);assert(drain(true,false).size()==1);
 e.button.which=4;events.push_back(e);assert(drain().size()==1);
}
''')
 subprocess.run(['g++','-std=c++17','-I',str(p),'-I',str(root),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
print('Touch: tap, long press, drag, RUN guard, pie tap, real mouse and duplicate filtering OK (SDL stub)')

#pragma once
#include <SDL2/SDL.h>
#include <algorithm>
#include <cmath>
#include <deque>
namespace pm_touch {
inline constexpr Uint32 mouseId=Uint32(-2);
// No rendering changes, no native mouse-event injection into the OS. Delay
// only the first press, so long-press never starts an unintended left drag.
class Input {
    enum Phase {Idle, Pending, Left, Held};
    Phase phase=Idle;
    SDL_TouchID device=0; SDL_FingerID finger=0;
    Uint32 win=0, start=0;
    int x=0,y=0,ox=0,oy=0;
    std::deque<SDL_Event> queued;
    void button(Uint8 b,bool down,int px,int py){
        SDL_Event e{};e.type=down?SDL_MOUSEBUTTONDOWN:SDL_MOUSEBUTTONUP;
        e.button.timestamp=SDL_GetTicks();e.button.windowID=win;e.button.which=mouseId;
        e.button.button=b;e.button.state=down?SDL_PRESSED:SDL_RELEASED;
        e.button.clicks=1;e.button.x=px;e.button.y=py;queued.push_back(e);
    }
    void motion(int nx,int ny){
        SDL_Event e{};e.type=SDL_MOUSEMOTION;e.motion.timestamp=SDL_GetTicks();
        e.motion.windowID=win;e.motion.which=mouseId;e.motion.state=phase==Left?SDL_BUTTON_LMASK:0;
        e.motion.x=nx;e.motion.y=ny;e.motion.xrel=nx-x;e.motion.yrel=ny-y;
        queued.push_back(e);x=nx;y=ny;
    }
    void hold(){button(SDL_BUTTON_RIGHT,true,ox,oy);button(SDL_BUTTON_RIGHT,false,ox,oy);phase=Held;}
    void cancel(){if(phase==Left)button(SDL_BUTTON_LEFT,false,x,y);phase=Idle;}

    bool take(SDL_Event& e){if(queued.empty())return false;e=queued.front();queued.pop_front();return true;}
public:
    template<class PieOpen> bool next(SDL_Event& out,bool enabled,bool edit,Uint32 tool,bool qr,bool runAllowed,PieOpen pieOpen){
        const auto leftAllowed=[&](){return edit||qr||(tool&&win==tool)||pieOpen(win);};
        const auto allowed=[&](){return leftAllowed()||runAllowed;};
        if(phase!=Idle && (!enabled||!allowed()||!SDL_GetWindowFromID(win)))cancel();
        if(take(out))return true;
        SDL_Event e;
        while(SDL_PollEvent(&e)){
            if(!enabled){out=e;return true;}
            if(e.type==SDL_MOUSEMOTION&&e.motion.which==SDL_TOUCH_MOUSEID)continue;
            if((e.type==SDL_MOUSEBUTTONDOWN||e.type==SDL_MOUSEBUTTONUP)&&e.button.which==SDL_TOUCH_MOUSEID)continue;
            if(e.type!=SDL_FINGERDOWN&&e.type!=SDL_FINGERMOTION&&e.type!=SDL_FINGERUP){
                // Mouse stays independent. Cancel a pending finger on focus loss.
                if(phase!=Idle && e.type==SDL_WINDOWEVENT && e.window.windowID==win &&
                    (e.window.event==SDL_WINDOWEVENT_FOCUS_LOST||e.window.event==SDL_WINDOWEVENT_CLOSE)){
                    cancel();queued.push_back(e);return take(out);
                }
                out=e;return true;
            }
            const auto& f=e.tfinger;
            if(f.touchId==SDL_MOUSE_TOUCHID)continue;
            if(e.type==SDL_FINGERDOWN){
                if(phase!=Idle)continue; // one finger only
                win=f.windowID;
                if(!win){SDL_Window* w=SDL_GetMouseFocus();if(w)win=SDL_GetWindowID(w);}
                if(!win||!allowed())continue;
                SDL_Window* w=SDL_GetWindowFromID(win);if(!w)continue;
                int width=0,height=0;SDL_GetWindowSize(w,&width,&height);
                if(width<=0||height<=0)continue;
                x=ox=std::clamp(int(f.x*width),0,width-1);y=oy=std::clamp(int(f.y*height),0,height-1);
                start=f.timestamp?f.timestamp:SDL_GetTicks();device=f.touchId;finger=f.fingerId;
                phase=Pending;
                if(win==tool||qr){phase=Left;motion(x,y);button(SDL_BUTTON_LEFT,true,x,y);}
                if(take(out))return true;
                continue;
            }
            if(phase==Idle||device!=f.touchId||finger!=f.fingerId)continue;
            SDL_Window* w=SDL_GetWindowFromID(win);if(!w){cancel();continue;}
            int width=0,height=0;SDL_GetWindowSize(w,&width,&height);if(width<=0||height<=0){cancel();continue;}
            const int nx=std::clamp(int(f.x*width),0,width-1),ny=std::clamp(int(f.y*height),0,height-1);
            if(phase==Pending){
                if(std::hypot(double(nx-ox),double(ny-oy))>10){
                    if(leftAllowed()){phase=Left;motion(ox,oy);button(SDL_BUTTON_LEFT,true,ox,oy);motion(nx,ny);}
                    else phase=Held; // a swipe in RUN never edits or opens a menu
                }else if(Uint32((f.timestamp?f.timestamp:SDL_GetTicks())-start)>=450){
                    if(leftAllowed())motion(ox,oy);hold();
                }else if(e.type==SDL_FINGERUP){
                    if(leftAllowed()){phase=Left;motion(ox,oy);button(SDL_BUTTON_LEFT,true,ox,oy);}
                }
            }else if(phase==Left&&e.type==SDL_FINGERMOTION)motion(nx,ny);
            if(e.type==SDL_FINGERUP){if(phase==Left)button(SDL_BUTTON_LEFT,false,nx,ny);phase=Idle;}
            if(take(out))return true;
        }
        if(enabled&&phase==Pending&&Uint32(SDL_GetTicks()-start)>=450){if(leftAllowed())motion(ox,oy);hold();}
        return take(out);
    }
};
}

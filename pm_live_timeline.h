#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace pm_tl {
// A timeline for an unseekable medium. Its clock is independent of the
// camera/GL simulation/decoder, and is shared by all copies of one source.
inline double cycle_seconds(double v,double fallback=10.0){
    return std::isfinite(v)&&v>0 ? std::clamp(v,.1,86400.) : fallback;
}
inline double slider_seconds(double f){
    return std::round(std::pow(36000.,std::clamp(f,0.,1.)))*.1;
}
inline double seconds_slider(double s){
    return std::clamp(std::log(cycle_seconds(s)/.1)/std::log(36000.),0.,1.);
}
struct LiveClock {
    double position=0;
    uint32_t tick=0;
    bool started=false,beginning=false,wasRunning=false,paused=false;
    void stop(){position=0;started=beginning=wasRunning=false;}
    void restart(uint32_t now){
        position=0;tick=now;started=beginning=wasRunning=true;paused=false;
    }
    void seek(double sec,double dur,uint32_t now){
        position=std::clamp(sec,0.,dur);tick=now;
        started=true;beginning=false;wasRunning=false;
    }
    // A missed frame is harmless: report each actually crossed marker once,
    // with the tail before the head on wrap. Never send a backlog of many
    // complete cycles after a suspended/stalled application.
    template<class EmitRange>
    void advance(uint32_t now,double dur,bool visible,bool blocked,bool once,bool suppress,EmitRange emit){
        dur=cycle_seconds(dur);
        if(!visible){stop();return;}
        if(!started){
            const bool held=paused;restart(now);paused=held;
        }
        position=std::clamp(position,0.,dur);
        const double dt=wasRunning?double(uint32_t(now-tick))/1000.:0.;
        tick=now;
        if(blocked||paused){wasRunning=false;return;}
        wasRunning=true;
        double previous=beginning?-1e-6:position;
        beginning=false;
        const double next=position+dt;
        auto range=[&](double from,double to){if(!suppress&&to>from)emit(from,to);};
        if(once){position=next>=dur-1e-8?dur:next;range(previous,position);return;}
        if(next>=dur){
            const double phase=std::fmod(next,dur);
            if(dt>=dur){
                // At most one complete cycle worth of events, in order,
                // rather than a burst of repeated IDs after downtime.
                range(phase,dur);range(-1e-6,phase);
            }else{
                range(previous,dur);range(-1e-6,phase);
            }
            position=phase;
        }else{position=next;range(previous,position);}
    }
};
}

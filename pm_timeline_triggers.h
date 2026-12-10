#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "pm_live_timeline.h"
namespace pm_tl {
struct Marker { int id=1; double sec=0; bool local=true,radio=false; bool fired=false; uint32_t last=0; int target=-1;};
struct Track {
    std::vector<Marker> markers;
    double cycleSeconds=10.;
    LiveClock live;
    bool valid=false, beginning=false;
    double previous=0;
    uint32_t tick=0;
    void reset(bool start=false){valid=false;beginning=start;}
    template<class F> void emit_range(double from,double to,double start,double end,uint32_t now,F emit){
        std::vector<Marker*> hits;
        for(auto& m:markers)if(m.sec>=start&&m.sec<=end&&m.sec>from&&m.sec<=to&&(m.local||m.radio))hits.push_back(&m);
        std::stable_sort(hits.begin(),hits.end(),[](const Marker* a,const Marker* b){return a->sec<b->sec;});
        for(auto* m:hits){m->fired=true;m->last=now;emit(*m);}
    }
    template<class F> void advance(double pos,double start,double end,uint32_t now,F emit,bool boundary=false,bool trustedClock=false){
        if(!std::isfinite(pos)||!std::isfinite(start)||!std::isfinite(end)||end<=start)return;
        pos=std::clamp(pos,start,end);
        if(!valid){
            if(boundary)return;
            // After a flush seek an old decoder timestamp may still be visible.
            if(beginning && !trustedClock && pos>start+.35)return;
            previous=beginning?start-1e-6:pos;valid=true;beginning=false;tick=now;
        }
        if(pos<previous-0.001){previous=pos;tick=now;return;}
        // Do not turn an arbitrary forward seek into a burst of events.
        if(!trustedClock&&!boundary&&pos-previous>std::max(.45, double(now-tick)*.004+.15)){previous=pos;tick=now;return;}
        if(boundary&&end-previous>std::max(.65,double(now-tick)*.004+.25))return;
        emit_range(previous,pos,start,end,now,emit);
        previous=pos;tick=now;
    }
};
}

#pragma once
// MAPPER plugin LFO v1: optional per-parameter sinusoidal modulation.
// This header has no SDL/OpenGL dependency; modules opt in via `modulate <param>`.
#include <algorithm>
#include <cmath>
#include <string>

namespace pm_lfo {
struct Assignment {
    std::string parameter;
    int source=0; // 0=off, 1=LFO 1, 2=LFO 2
    float low=0.f, high=1.f;
};
inline float sample(double timeSeconds,float periodSeconds,float low,float high){
    const double p=std::clamp(double(periodSeconds),4.,300.);
    const double phase=std::fmod(std::max(0.,timeSeconds),p)/p;
    const float t=float(.5-.5*std::cos(6.2831853071795864769*phase));
    return low+(high-low)*t;
}
inline bool eligible(const std::string& parameter){
    // Explicit opt-in in the module cfg is still required. Reject parameters
    // that allocate GPU buffers, resize simulations or change output geometry.
    return parameter!="uAgents" && parameter!="uProjectorBounds" &&
           parameter!="uLfo1Period" && parameter!="uLfo2Period";
}
inline void normalize(Assignment& a,float minimum,float maximum){
    a.low=std::clamp(a.low,minimum,maximum);
    a.high=std::clamp(a.high,minimum,maximum);
    if(a.low>a.high)std::swap(a.low,a.high);
    a.source=std::clamp(a.source,0,2);
}
}

#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

// Delays are at most 120 seconds, far below the safe signed 32-bit SDL tick window.
namespace pm_loop_pause {
inline double choose_seconds(int mode,double minSeconds,double maxSeconds,double random01){
    const double lo=std::clamp(std::isfinite(minSeconds)?minSeconds:0.,0.,120.);
    const double hi=std::clamp(std::max(lo,std::isfinite(maxSeconds)?maxSeconds:lo),lo,120.);
    if(mode==1)return lo;
    if(mode==2)return lo+(hi-lo)*std::clamp(random01,0.,1.);
    return 0.;
}
inline bool due(uint32_t now,uint32_t deadline){
    return int32_t(now-deadline)>=0;
}
inline uint32_t deadline(uint32_t now,double seconds){
    return now+uint32_t(std::round(std::clamp(seconds,0.,120.)*1000.));
}
} // namespace pm_loop_pause

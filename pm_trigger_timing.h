#pragma once
#include <algorithm>
#include <cstdint>
#include "pm_fade_timing.h"
namespace pm_trigger {
// Unsigned subtraction handles SDL_GetTicks() wrapping after ~49 days.
inline double elapsed(uint32_t now,uint32_t started){
    return double(uint32_t(now-started))/1000.0;
}
inline bool expired(uint32_t now,uint32_t started,double duration){
    return duration>0 && elapsed(now,started)>=duration;
}
// For still images and live cameras, a fresh trigger has an independent
// display clock. No GStreamer duration, position, or EOS is required.
inline double alpha(uint32_t now,uint32_t started,double duration,double fadeIn,double fadeOut){
    const double t=elapsed(now,started);
    if(duration>0.0 && t>=duration)return 0.0;
    return pm_fade::envelope(t,duration,fadeIn,fadeOut);
}
}

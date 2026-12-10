#pragma once
// Pure fade envelope shared by file/video and triggered still/live sources.
// The requested times are clamped to the available segment to avoid an
// extremely long fade-out keeping short clips virtually invisible.
#include <algorithm>
namespace pm_fade {
inline double envelope(double elapsed,double duration,double inSeconds,double outSeconds){
    if(duration<=0.0) return 1.0; // media duration not known yet
    elapsed=std::clamp(elapsed,0.0,duration);
    // Each transition is at most half the segment. The midpoint remains
    // visible even when an old session specifies 8s fading on a 2s clip.
    const double fadeIn=std::clamp(inSeconds,0.0,duration*.5);
    const double fadeOut=std::clamp(outSeconds,0.0,duration*.5);
    double a=1.0;
    if(fadeIn>0.0001) a=std::min(a,elapsed/fadeIn);
    if(fadeOut>0.0001) a=std::min(a,(duration-elapsed)/fadeOut);
    return std::clamp(a,0.0,1.0);
}
}

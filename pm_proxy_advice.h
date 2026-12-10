#pragma once
#include "pm_video_proxy_geometry.h"
namespace pm_proxy {
enum class Advice { None, Recommend, TooSmall, Uncertain };
inline Advice advice(int w,int h,const Demand& d,bool uncertain,bool proxy){
    if(w<=0 || h<=0)return Advice::None;
    if(uncertain || !d.valid)return proxy?Advice::Uncertain:Advice::None;
    // Warn only when actual sampling demand exceeds current proxy pixels;
    // avoid warning just because the conservative 25% reserve is used up.
    if(proxy && (d.w>w*1.05 || d.h>h*1.05))return Advice::TooSmall;
    if(proxy)return Advice::None;
    // Match AUTO tiers; recommend only if the expected pixel saving is substantial.
    const double scale=std::max({1.25*d.w/w,1.25*d.h/h,320./std::max(w,h),128./std::min(w,h)});
    const double rounded=std::ceil(std::max(w,h)*scale/160.)*160./std::max(w,h);
    return rounded<=.75?Advice::Recommend:Advice::None;
}
}

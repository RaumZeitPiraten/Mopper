#pragma once
// Radiale Zeitachse: Bildschirmwinkel, 0=rechts, pi/2=unten,
// positiv im Uhrzeigersinn. Start 7 Uhr, Ende 5 Uhr, 60° frei unten.
// Kein SDL, OpenGL oder anderer MAPPER-Code notwendig: separat testbar.
#include <algorithm>
#include <cmath>
#include "pm_pie_arc.h"
namespace pm_time_ring {
constexpr float pi=3.14159265358979323846f;
constexpr float start_angle=2.f*pi/3.f; // 7 Uhr
constexpr float sweep_angle=5.f*pi/3.f; // 300 Grad, 5 Uhr am Ende
inline float angle_at(float t){return start_angle+sweep_angle*std::clamp(t,0.f,1.f);}
inline bool normalized(float angle,float& t){
    return pm_pie_arc::normalized(angle,start_angle,sweep_angle,t);
}
inline float begin_position(double seconds,double segment){
    return float(std::clamp(seconds/std::max(segment,0.0001),0.0,1.0));
}
inline float end_position(double seconds,double segment){
    return 1.f-float(std::clamp(seconds/std::max(segment,0.0001),0.0,1.0));
}
// Normalized position in the currently trimmed clip (0 at 7 o'clock,
// 1 at 5 o'clock). Does not change playback or query the media pipeline.
inline float play_position(double currentPos,double segmentStart,double segmentLength){
    if(!std::isfinite(currentPos) || !std::isfinite(segmentStart) ||
       !std::isfinite(segmentLength) || segmentLength<=0.)return 0.f;
    return float(std::clamp((currentPos-segmentStart)/segmentLength,0.0,1.0));
}
inline bool off_hit(float angle){
    const float diff=pm_pie_arc::positive_angle(angle-pi/2.f);
    return std::min(diff,pm_pie_arc::tau-diff)<.31f;
}
} // namespace pm_time_ring

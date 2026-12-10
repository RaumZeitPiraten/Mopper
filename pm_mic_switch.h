#pragma once
#include <algorithm>
#include <cstdint>

// Single loudness threshold crossing is an event, not a per-frame toggle.
// A running transition starts at its *current* alpha if retriggered.
namespace pm_mic_switch {
inline double alpha(uint32_t now, uint32_t since, double from, bool targetOn,
                    double fadeIn, double fadeOut) {
    from=std::clamp(from,0.0,1.0);
    const double to=targetOn?1.0:0.0;
    const double duration=(targetOn?fadeIn:fadeOut);
    if(duration<=0.0)return to;
    const double t=std::clamp(double(uint32_t(now-since))/1000.0/duration,0.0,1.0);
    return std::clamp(from+(to-from)*t,0.0,1.0);
}
} // namespace pm_mic_switch

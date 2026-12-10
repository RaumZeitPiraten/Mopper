#pragma once
// Runtime-Timer fuer einmalige Video-Trigger (Pi 3 / mehrere Beamer).
// Pure C++: testbar ohne SDL oder GStreamer.
#include <algorithm>
#include <cstdint>
#include "pm_fade_timing.h"
namespace pm_playback_timing {
inline double segment_length(double clipStart,double clipEnd,double mediaDuration){
    clipStart=std::max(0.0,clipStart);
    if(clipEnd>clipStart+0.001)return clipEnd-clipStart;
    if(mediaDuration>clipStart+0.001)return mediaDuration-clipStart;
    return 0.0; // Noch keine Dauer bekannt: nur per EOS stoppen.
}
inline double elapsed(uint32_t now,uint32_t started){
    return double(uint32_t(now-started))/1000.0;
}
inline bool expired(uint32_t now,uint32_t started,double duration){
    return duration>0.001 && elapsed(now,started)>=duration;
}
inline double fade_alpha(double seconds,double duration,double fadeIn,double fadeOut){
    // Wenn die Video-Dauer noch nicht bekannt ist, ist FADE IN trotzdem
    // kontinuierlich. FADE OUT beginnt erst, wenn ein Ende bekannt wird.
    if(duration<=0.001){
        if(fadeIn<=0.001)return 1.0;
        return std::clamp(seconds/std::max(0.001,fadeIn),0.0,1.0);
    }
    return pm_fade::envelope(seconds,duration,fadeIn,fadeOut);
}
}

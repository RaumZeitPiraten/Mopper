#pragma once
// Normalisierte Ring-Slider-Geometrie ohne SDL/OpenGL-Abhaengigkeiten.
// Winkel: 0 = rechts, pi/2 = unten, positiv im Uhrzeigersinn.
// Wichtig: Die absichtlich freie Luecke ist KEIN Teil des Sliders.
// Im freien Bereich wird weder auf 0 noch auf 100 % gesprungen.
#include <cmath>

namespace pm_pie_arc {
constexpr float tau = 6.28318530717958647692f;
inline float positive_angle(float angle) {
    float a = std::fmod(angle, tau);
    return a < 0.0f ? a + tau : a;
}
inline bool normalized(float angle, float start, float sweep, float& t) {
    if (!(sweep > 0.0f)) return false;
    const float rel = positive_angle(angle - start);
    // Rundungsfehler unmittelbar am Startwinkel beruecksichtigen.
    const float at_start = (rel >= tau - 0.00002f) ? 0.0f : rel;
    if (at_start > sweep + 0.00002f) return false;
    t = at_start <= 0.0f ? 0.0f : (at_start >= sweep ? 1.0f : at_start / sweep);
    return true;
}
inline bool in_ring(float dx, float dy, float r_in, float r_out) {
    const float r2 = dx*dx + dy*dy;
    return r2 >= r_in*r_in && r2 <= r_out*r_out;
}
// Verhindert den Sprung von 0 auf 100 % beim Ziehen ueber die Ringluecke.
// In der Luecke wird der Wert gehalten; nach Ueberqueren des anderen
// Endes muss die Maustaste erst losgelassen und neu angefasst werden.
struct DragState {
    float last_t=0.0f;
    bool gap_latched=false;
    bool from_low=true;
    void begin(float t) { last_t=t;gap_latched=false;from_low=t<=0.5f; }
    bool accept(bool on_arc, float t, float& result) {
        if(!on_arc){
            if(!gap_latched){from_low=last_t<=0.5f;gap_latched=true;}
            return false;
        }
        if(gap_latched && ((from_low && t>0.5f) || (!from_low && t<0.5f)))
            return false;
        gap_latched=false;
        last_t=t;
        result=t;
        return true;
    }
    void reset(){gap_latched=false;}
};
} // namespace pm_pie_arc

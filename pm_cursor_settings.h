#pragma once
// Shared, session-independent cursor settings. No SDL/GL dependency: unit-testable.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <system_error>
namespace pm_cursor {
struct Settings {
    float runRadius=38.f;       // visible white spotlight in RUN, measured in pixels
    float editLineWidth=1.8f;  // full-screen crosshair line stroke
};
inline float radius(float r){return std::clamp(std::isfinite(r)?r:38.f,12.f,240.f);}
inline float line_width(float v){return std::clamp(std::isfinite(v)?v:1.8f,1.f,12.f);}
// Bigger spots have a proportionally wider feathered rim.
inline float feather_start(float r){
    return .77f-.51f*((radius(r)-12.f)/(240.f-12.f));
}
// Cursor disappears quickly after last movement, and is entirely absent at rest.
inline float motion_alpha(uint32_t elapsed_ms){
    if(elapsed_ms>=850u)return 0.f;
    if(elapsed_ms<=240u)return 1.f;
    const float t=float(elapsed_ms-240u)/610.f;
    return 1.f-t*t*(3.f-2.f*t);
}
inline std::filesystem::path path(){
    const char* xdg=std::getenv("XDG_CONFIG_HOME");
    const char* home=std::getenv("HOME");
    return ((xdg&&*xdg)?std::filesystem::path(xdg):
        std::filesystem::path(home?home:".")/".config")/"mapper"/"cursor-settings";
}
inline void load(Settings& s){
    std::ifstream f(path());float r,w;
    if(f>>r>>w){s.runRadius=radius(r);s.editLineWidth=line_width(w);}
}
inline bool save(const Settings& s){
    std::error_code ec; const auto file=path();
    std::filesystem::create_directories(file.parent_path(),ec);
    if(ec)return false;
    std::ofstream out(file,std::ios::trunc);
    if(!out)return false;
    out<<radius(s.runRadius)<<' '<<line_width(s.editLineWidth)<<'\n';
    return bool(out);
}
}

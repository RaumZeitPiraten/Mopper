#pragma once
// UI scaling helpers. No SDL dependency: parsing and coordinate conversion
// are independently testable on x86_64/aarch64 and without a display server.
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <string>
#include <vector>

namespace pm_ui_scale {
struct Monitor {std::string connector;int nativeW=0,nativeH=0;float scale=1.f;bool primary=false;};
inline std::string tag(const std::string& s,const char* name){
    const std::string a=std::string("<")+name+">",b=std::string("</")+name+">";
    const size_t p=s.find(a);if(p==std::string::npos)return {};
    const size_t e=s.find(b,p+a.size());return e==std::string::npos?std::string{}:s.substr(p+a.size(),e-p-a.size());
}
inline std::vector<std::string> blocks(const std::string& xml,const char* name){
    std::vector<std::string> out;
    const std::string a=std::string("<")+name+">",b=std::string("</")+name+">";
    size_t pos=0;
    while((pos=xml.find(a,pos))!=std::string::npos){
        const size_t end=xml.find(b,pos+a.size());if(end==std::string::npos)break;
        out.push_back(xml.substr(pos+a.size(),end-pos-a.size()));pos=end+b.size();
    }
    return out;
}
inline float number(const std::string& s,float fallback){
    if(s.empty())return fallback;
    char* end=nullptr;const float v=std::strtof(s.c_str(),&end);
    return end!=s.c_str() && std::isfinite(v)?v:fallback;
}
inline std::vector<Monitor> read_gnome_monitors(const std::string& xml){
    // The first configuration is GNOME's active/preferred one. A stale config
    // from another monitor arrangement must never be applied at random.
    auto profiles=blocks(xml,"configuration");
    if(profiles.empty())profiles.push_back(xml);
    std::vector<Monitor> result;
    for(const auto& logical:blocks(profiles.front(),"logicalmonitor")){
        Monitor m;
        m.scale=std::clamp(number(tag(logical,"scale"),1.f),.75f,3.f);
        m.primary=tag(logical,"primary")=="yes";
        const auto subs=blocks(logical,"monitor");
        if(!subs.empty()){
            m.connector=tag(tag(subs.front(),"monitorspec"),"connector");
            const std::string mode=tag(subs.front(),"mode");
            m.nativeW=int(number(tag(mode,"width"),0.f));
            m.nativeH=int(number(tag(mode,"height"),0.f));
        }
        result.push_back(m);
    }
    return result;
}
inline bool same_name(std::string a,std::string b){
    if(a.empty()||b.empty())return false;
    // SDL may prepend a descriptive device name to the connector.
    return a==b || a.find(b)!=std::string::npos || b.find(a)!=std::string::npos;
}
inline float gnome_effective_scale(const std::string& xml,const std::string& displayName,
                                    int sdlBoundsW,int sdlBoundsH,int displayCount){
    const auto monitors=read_gnome_monitors(xml);
    const Monitor* picked=nullptr;
    for(const auto& m:monitors)if(same_name(m.connector,displayName)){picked=&m;break;}
    if(!picked){
        for(const auto& m:monitors){
            if((m.nativeW==sdlBoundsW && m.nativeH==sdlBoundsH)||
               (m.nativeW>0 && std::fabs(float(m.nativeW)/std::max(1,sdlBoundsW)-m.scale)<.08f &&
                std::fabs(float(m.nativeH)/std::max(1,sdlBoundsH)-m.scale)<.08f)){
                if(picked){picked=nullptr;break;}picked=&m;
            }
        }
    }
    if(!picked && monitors.size()==1 && displayCount==1)picked=&monitors.front();
    if(!picked)return 0.f; // no reliable match: let SDL DPI / manual option decide
    const float s=picked->scale;
    // Wayland's SDL window sizes can ALREADY be logical pixels. If the native
    // video mode / SDL bounds ratio matches GNOME's scale, don't scale twice.
    if(s>1.05f && picked->nativeW>0 && picked->nativeH>0 &&
       std::fabs(float(picked->nativeW)/std::max(1,sdlBoundsW)-s)<.08f &&
       std::fabs(float(picked->nativeH)/std::max(1,sdlBoundsH)-s)<.08f)return 1.f;
    return s;
}
inline int physical(float logical,float s){return std::max(1,int(std::lround(logical*s)));}
inline float logical(float pixel,float s){return pixel/std::max(.1f,s);}
inline float unscale_about(float pos,float center,float s){return center+(pos-center)/std::max(.1f,s);}
}

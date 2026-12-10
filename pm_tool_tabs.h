#pragma once
#include <algorithm>
#include <string>
#include <vector>
namespace pm_tool_tabs {
enum Id { MAPPER=0, SYSTEM=1, MODULE=2, BLOB=3, FFT=4 };
struct Tab { int id; std::string title; float x,w; };
inline std::vector<Tab> layout(float width,const std::string& module,bool blob){
    std::vector<Tab> out{{MAPPER,"MOPPER",0,93}};
    if(!module.empty())out.push_back({MODULE,module,0,113});
    if(blob)out.push_back({BLOB,"BLOBTRACKER",0,122});
    out.push_back({FFT,"TRIGGER",0,93});
    out.push_back({SYSTEM,"SYSTEM",0,93});
    float total=0;for(const auto& t:out)total+=t.w;
    const float scale=std::min(1.f,std::max(1.f,width-127.f)/total);
    float x=12.f;for(auto& t:out){t.x=x;t.w*=scale;x+=t.w;}
    return out;
}
inline int hit(const std::vector<Tab>& tabs,float x){
    for(const auto& t:tabs)if(x>=t.x && x<t.x+t.w)return t.id;
    return -1;
}
inline bool contains(const std::vector<Tab>& tabs,int id){
    for(const auto& t:tabs)if(t.id==id)return true;
    return false;
}
inline bool draggable(const std::vector<Tab>& tabs,float x,float y,float width){
    return y>=6.f && y<38.f && x>=12.f && x<width-115.f &&
        ((y<8.f || y>36.f) || hit(tabs,x)<0);
}
}

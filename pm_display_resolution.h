#pragma once
// Gemeinsame Simulationsaufloesung aus der tatsaechlichen Desktop-Geometrie
// der verwendeten Projektorausgaenge. Keine feste Full-HD-Annahme, keine
// automatische Qualitaetsreduzierung (das soll der Nutzer entscheiden).
#include <algorithm>
#include <cstdint>
#include <vector>
namespace pm_phys_resolution {
struct DisplayRect { int x=0,y=0,w=0,h=0; };
struct Result { int width=0,height=0,outputs=0; uint64_t pixels=0; bool valid=false; };
inline Result cover(const std::vector<DisplayRect>& displays) {
    int64_t minX=0,minY=0,maxX=0,maxY=0;
    Result r;
    for(const auto& d:displays){
        if(d.w<=0||d.h<=0)continue;
        const int64_t x=d.x,y=d.y;
        if(r.outputs==0){minX=x;minY=y;maxX=x+d.w;maxY=y+d.h;}
        else {minX=std::min(minX,x);minY=std::min(minY,y);
              maxX=std::max(maxX,x+d.w);maxY=std::max(maxY,y+d.h);}
        ++r.outputs;
    }
    if(!r.outputs||maxX<=minX||maxY<=minY ||
       maxX-minX>32768 || maxY-minY>32768)return r;
    r.width=int(maxX-minX);r.height=int(maxY-minY);
    r.pixels=uint64_t(r.width)*uint64_t(r.height);r.valid=true;
    return r;
}
}

#pragma once
#include <cmath>
namespace pm_preview_gesture {
struct Point { double x=0,y=0; };
// Similarity about the previous finger centroid: one finger translates,
// two fingers translate, rotate and scale in physical canvas pixels.
inline bool map(Point a,Point b,Point c,Point d,bool two,Point in,Point& out){
    double re=1,im=0;
    if(two){
        const double x=b.x-a.x,y=b.y-a.y,u=d.x-c.x,v=d.y-c.y;
        const double den=x*x+y*y;
        if(den<4)return false;
        re=(x*u+y*v)/den;im=(x*v-y*u)/den;
        const double scale=std::hypot(re,im);
        if(!std::isfinite(scale)||scale<.125||scale>8)return false;
        a={(a.x+b.x)*.5,(a.y+b.y)*.5};c={(c.x+d.x)*.5,(c.y+d.y)*.5};
    }
    const double x=in.x-a.x,y=in.y-a.y;
    out={c.x+re*x-im*y,c.y+im*x+re*y};
    return std::isfinite(out.x)&&std::isfinite(out.y);
}
}

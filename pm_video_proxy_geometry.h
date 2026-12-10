#pragma once
// Resolution demand of a projectively mapped video, in full-source pixels.
// UV is affine (crop/rotation/flip); bound the screen Jacobian over the whole quad.
// No viewport clipping: a zoomed/offscreen source is deliberately not undersampled.
#include "projective_mapping.h"
#include <algorithm>
#include <cmath>
namespace pm_proxy {
struct Demand { double w=0,h=0; bool valid=false; };
inline Demand demand(const float xy[8], const float uv[8]) {
    for(int i=0;i<8;++i)if(!std::isfinite(xy[i])||!std::isfinite(uv[i]))return {};
    const auto q=pm_projective_quad(xy); if(!q.valid)return {};
    const double a=uv[2]-uv[0], b=uv[6]-uv[0], c=uv[3]-uv[1], d=uv[7]-uv[1];
    const double det=a*d-b*c;
    if(std::abs(det)<1e-8 || std::abs(uv[4]-uv[0]-a-b)>1e-5 || std::abs(uv[5]-uv[1]-c-d)>1e-5)return {};
    const double den=std::min({1.,1.+q.g,1.+q.h,1.+q.g+q.h});
    if(den<=.01)return {}; // horizon, singularity or extreme warp: use original
    double width=0,height=0;
    for(int s=0;s<=1;++s)for(int t=0;t<=1;++t){
        const double sx=q.a*(1.+q.h*t)-q.g*(q.b*t+q.c), sy=q.d*(1.+q.h*t)-q.g*(q.e*t+q.f);
        const double tx=q.b*(1.+q.g*s)-q.h*(q.a*s+q.c), ty=q.e*(1.+q.g*s)-q.h*(q.d*s+q.f);
        width=std::max(width,std::hypot((d*sx-c*tx)/det,(d*sy-c*ty)/det));
        height=std::max(height,std::hypot((-b*sx+a*tx)/det,(-b*sy+a*ty)/det));
    }
    width/=den*den; height/=den*den;
    if(!std::isfinite(width)||!std::isfinite(height)||width<1.||height<1.||width>32768.||height>32768.)return {};
    return {width,height,true};
}
}

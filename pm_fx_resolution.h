#pragma once
#include <algorithm>
#include <cmath>
#include "pm_video_proxy_geometry.h"
namespace pm_fx {
struct Plan {int w=0,h=0; double visible=0;float sigmaX=0,sigmaY=0;explicit operator bool() const{return w>0&&h>0;}};
// Full-source, separable Gaussian. The intermediate grid is sized so the
// Gaussian sigma never exceeds six texels (18-texel radius = 3 sigma).
// Weak blurs retain source detail, strong blurs naturally need fewer pixels.
inline Plan plan(int sw,int sh,int vw,int vh,const float xy[8],const float uv[8],float amount){
    if(sw<2||sh<2||vw<1||vh<1||!std::isfinite(amount)||amount<=.001f)return {};
    auto demand=pm_proxy::demand(xy,uv);if(!demand.valid)return {};
    double minx=xy[0],maxx=xy[0],miny=xy[1],maxy=xy[1],area=0;
    for(int i=0;i<4;++i){int j=(i+1)%4;minx=std::min(minx,double(xy[2*i]));maxx=std::max(maxx,double(xy[2*i]));miny=std::min(miny,double(xy[2*i+1]));maxy=std::max(maxy,double(xy[2*i+1]));area+=double(xy[2*i])*xy[2*j+1]-double(xy[2*j])*xy[2*i+1];}
    double visible=std::min(std::abs(area)*.5,std::max(0.,std::min(double(vw),maxx)-std::max(0.,minx))*std::max(0.,std::min(double(vh),maxy)-std::max(0.,miny)));
    if(visible<1.)return {};
    const double sigma=.08*std::min(sw,sh)*std::pow(std::min(1.f,amount),1.35);
    if(sigma<.85)return {}; // very weak blur: existing direct fallback avoids large intermediate passes
    const double scale=std::min(1.,6./sigma);
    int w=std::max(2,int(std::round(sw*scale))),h=std::max(2,int(std::round(sh*scale)));
    // Avoid huge scratch allocations for barely blurred 4K/8K sources.
    if(w>2048||h>2048)return {};
    return {w,h,visible,float(sigma*w/sw),float(sigma*h/sh)};
}
}

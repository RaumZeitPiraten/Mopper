#pragma once
#include "projective_mapping.h"
#include <algorithm>
#include <cmath>
// Screen-space homography restricted to a subrectangle. Geometry and UVs
// shrink together, preserving the position of every surviving source pixel.
static inline bool pm_media_crop(const float pts[8],const float oldUV[4],int edge,bool flipX,bool flipY,double sx,double sy,double mx,double my,float result[8],float uv[4]){
    if(edge<0 || edge>3)return false;
    const auto q=pm_projective_quad(pts);
    double a,b,c,d;
    if(!pm_screen_to_quad(q,sx,sy,a,b)||!pm_screen_to_quad(q,mx,my,c,d))return false;
    const bool horizontal=edge==1||edge==3;
    const bool low=edge==0||edge==3;
    const bool flip=horizontal?flipX:flipY;
    const int axis=horizontal?0:1;
    const double lo=oldUV[axis],hi=oldUV[axis+2],span=hi-lo;
    if(span<=.00001 || lo<0 || hi>1)return false;
    const double minParam=flip?-(1-hi)/span:-lo/span;
    const double maxParam=flip?1+lo/span:1+(1-hi)/span;
    const double minGap=std::min(1.0,.015/span);
    double t=(horizontal?c-a:d-b)+(low?0.:1.);
    t=low?std::clamp(t,minParam,1-minGap):std::clamp(t,minGap,maxParam);
    double limits[4]={0,0,1,1};limits[axis+(low?0:2)]=t;
    for(int k=0;k<4;++k){
        double u=(k==0||k==3)?limits[0]:limits[2],v=(k<2)?limits[1]:limits[3];
        // Do not extrapolate through a homography pole.
        if(q.g*u+q.h*v+1.<1e-5)return false;
        double x,y;if(!pm_quad_to_screen(q,u,v,x,y)||std::abs(x)>1e7||std::abs(y)>1e7)return false;
        result[k*2]=float(x);result[k*2+1]=float(y);
    }
    std::copy(oldUV,oldUV+4,uv);
    uv[axis+((low!=flip)?0:2)]=float(std::clamp(flip?hi-t*span:lo+t*span,0.,1.));
    return true;
}

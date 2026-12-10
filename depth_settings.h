#pragma once
#include "depth_api.h"
#include <algorithm>
#include <cmath>
namespace depth {
inline PMDepthSettings defaults(){return {0,0,0,0,0,1,.65f,15,-10,2};}
inline float bounded(float x,float a,float b,float def){return std::isfinite(x)?std::clamp(x,a,b):def;}
inline PMDepthSettings clean(PMDepthSettings s){
 s.enabled=!!s.enabled;s.mode=!!s.mode;s.view=std::clamp(s.view,0,3);s.invert=!!s.invert;
 s.low=bounded(s.low,0,1,0);s.high=bounded(s.high,s.low,1,1);
 s.depth=bounded(s.depth,0,2,.65f);s.yaw=bounded(s.yaw,-80,80,15);s.pitch=bounded(s.pitch,-80,80,-10);
 s.radius=bounded(s.radius,1,5,2);return s;
}
inline int resolution_limit(int quality){
 if(quality<0)return 384;
 if(quality==1)return 480;
 if(quality==2)return 720;
 if(quality==3)return 1080;
#if defined(__aarch64__) || defined(__arm__)
 return 480;
#else
 return 960;
#endif
}
inline int point_density(int quality){return quality<0?160:quality==1?240:quality==3?540:quality==2?360:resolution_limit(0)/2;}
inline bool equal(const PMDepthSettings& a,const PMDepthSettings& b){
 return a.enabled==b.enabled&&a.mode==b.mode&&a.view==b.view&&a.invert==b.invert&&a.low==b.low&&a.high==b.high&&a.depth==b.depth&&a.yaw==b.yaw&&a.pitch==b.pitch&&a.radius==b.radius;
}
}

#include "pm_fx_resolution.h"
#include <cassert>
#include <iostream>
int main(){
 const float uv[]={0,0,1,0,1,1,0,1}, full[]={0,0,1920,0,1920,1080,0,1080};
 auto strong=pm_fx::plan(1920,1080,1920,1080,full,uv,1);assert(strong&&strong.w==133&&strong.h==75);
 auto medium=pm_fx::plan(1920,1080,1920,1080,full,uv,.4f);assert(medium&&medium.w>strong.w&&medium.h>strong.h);
 auto weak=pm_fx::plan(1920,1080,1920,1080,full,uv,.1f);assert(weak&&weak.w==1920&&weak.h==1080);
 assert(!pm_fx::plan(1920,1080,1920,1080,full,uv,0));
 const float off[]={2000,0,3920,0,3920,1080,2000,1080};assert(!pm_fx::plan(1920,1080,1920,1080,off,uv,1));
 const float crop[]={.25,.25,.75,.25,.75,.75,.25,.75};assert(pm_fx::plan(480,272,1920,1080,full,crop,1));
 const float rev[]={1,0,0,0,0,1,1,1};assert(pm_fx::plan(1920,1080,1920,1080,full,rev,1));
 const float degenerate[]={0,0,1,0,1,0,0,0};assert(!pm_fx::plan(1920,1080,1920,1080,degenerate,uv,1));
 auto proxy=pm_fx::plan(480,270,1920,1080,full,uv,1);assert(proxy&&proxy.w==strong.w&&proxy.h==strong.h);
 assert(strong.sigmaX<=6.05f&&strong.sigmaY<=6.05f);
 std::cout<<"Gaussian plan: full/weak/medium/strong/proxy/crop/flip/offscreen OK\n";
}

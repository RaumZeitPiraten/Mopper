#include "depth_render.h"
#include <cassert>
#include <chrono>
#include <iostream>
int main(){
 const int w=960,h=540;
 depth::Image img{w,h,std::vector<uint8_t>(size_t(w)*h*4)};
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
   size_t p=(size_t(y)*w+x)*4;
   img.rgba[p]=(x/3)%2?220:20;img.rgba[p+1]=uint8_t(y*255/h);
   img.rgba[p+2]=120;img.rgba[p+3]=255;
 }
 std::vector<float> flat(size_t(w)*h,.5f);
 auto s=depth::defaults();s.enabled=1;s.view=3;s.yaw=0;s.pitch=0;
 auto t=std::chrono::steady_clock::now();auto out=depth::render(img,flat,s,.35f,480);
 double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();
 int holes=0,bright=0,dark=0;
 for(int y=100;y<h-100;y++)for(int x=100;x<w-100;x++){
   auto p=(size_t(y)*w+x)*4;holes+=out.rgba[p+3]!=255;
   bright+=out.rgba[p]>160;dark+=out.rgba[p]<80;
 }
 assert(holes==0&&bright>1000&&dark>1000);
 s.low=.6f;auto clipped=depth::render(img,flat,s,.35f,480);
 for(size_t p=3;p<clipped.rgba.size();p+=4)assert(clipped.rgba[p]==0);
 s.low=0;s.yaw=22;s.pitch=-15;auto rotated=depth::render(img,flat,s,.35f,480);
 assert(rotated.rgba!=out.rgba);
 auto low=depth::reduce(img.rgba.data(),w,h,false,480);assert(low.w==480&&low.h==270);
 auto high=depth::reduce(img.rgba.data(),w,h,false,1080);assert(high.w==960&&high.h==540);
 assert(depth::resolution_limit(-1)==384&&depth::resolution_limit(3)==1080);
 assert(depth::point_density(3)>depth::point_density(1));
 std::cout<<"Full texture mesh has no interior holes; filtering, rotation, resolution OK. Desktop CPU "<<ms<<"ms\n";
}

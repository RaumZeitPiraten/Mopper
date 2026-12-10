#include "depth_render.h"
#include <cassert>
#include <iostream>
#include <chrono>
int main(){
 depth::Image im{4,1,{0,0,0,255, 85,85,85,255,170,170,170,255,255,255,255,255}};
 auto d=depth::luminance(im);auto s=depth::defaults();s.enabled=1;s.view=2;s.low=.3;s.high=.7;
 auto out=depth::render(im,d,s);
 assert(out.rgba[3]==0 && out.rgba[7]==255&&out.rgba[11]==255&&out.rgba[15]==0);
 s.low=.9;s.high=1;out=depth::render(im,d,s);assert(out.rgba[15]==255&&out.rgba[3]==0);
 s.invert=1;out=depth::render(im,d,s);assert(out.rgba[3]==255&&out.rgba[15]==0);
 s.invert=0;s.view=1;s.low=0;s.high=1;out=depth::render(im,d,s);assert(out.rgba[4]==85);
 s.low=.9;s.high=.2;assert(depth::clean(s).high==.9f);
 // Odd dimensions I420. Video-range black and white, chroma neutral.
 uint8_t raw[]={16,128,235,128,128,128,128};
 auto yuv=depth::resize(raw,3,1,true,3,1);assert(yuv.rgba[0]==0&&yuv.rgba[8]>=254);
 std::vector<uint8_t> data(640*480*4,255);auto image=depth::reduce(data.data(),640,480,false);
 assert(image.w==384&&image.h==288);s=depth::defaults();s.enabled=1;s.view=0;
 auto z=depth::luminance(image);auto start=std::chrono::steady_clock::now();
 for(int i=0;i<50;i++){out=depth::render(image,z,s);assert(out.w==384&&out.h==288);}
 size_t count=0;for(size_t i=3;i<out.rgba.size();i+=4)count+=out.rgba[i]>0;assert(count>0&&count<384*288);
 std::cout<<"Depth render/range/I420/points OK. Avg render "<<std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/50<<" ms desktop CPU\n";
}

#pragma once
// Small CPU sampler for GStreamer buffers. Process influence sources at reduced
// resolution without changing or copying the projection's GPU video texture.
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>
namespace pm_capture {
inline bool downsample(const std::vector<uint8_t>& in,int w,int h,bool yuv,
                       int& dw,int& dh,std::vector<uint8_t>& rgba,
                       int maxW=320,int maxH=200){
    if(w<1||h<1||w>8192||h>8192)return false;
    maxW=std::clamp(maxW,1,8192);maxH=std::clamp(maxH,1,8192);
    const double scale=std::min({1.,double(maxW)/w,double(maxH)/h});
    dw=std::max(1,int(std::round(w*scale)));dh=std::max(1,int(std::round(h*scale)));
    rgba.assign(size_t(dw)*dh*4,255);
    if(!yuv){
        if(in.size()<size_t(w)*h*4)return false;
        for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){
            int sx=std::min(w-1,int((x+.5)*w/dw));
            int sy=std::min(h-1,int((y+.5)*h/dh));
            const auto* p=&in[(size_t(sy)*w+sx)*4];auto* o=&rgba[(size_t(y)*dw+x)*4];
            std::copy(p,p+4,o);
        }
        return true;
    }
    // I420: same common strides as PiMapper's existing GL upload path.
    const int uw=(w+1)/2,uh=(h+1)/2;
    int systride=w,uvstride=uw;
    if(in.size() < size_t(w)*h+size_t(uw)*uh*2)return false;
    const int aligns[]={1,2,4,8,16,32,64,128,256};
    for(int a:aligns){
        int ys=(w+a-1)/a*a,uvs=(uw+a-1)/a*a;
        if(size_t(ys)*h+size_t(uvs)*uh*2==in.size()){
            systride=ys;uvstride=uvs;break;
        }
    }
    const size_t ustart=size_t(systride)*h,vstart=ustart+size_t(uvstride)*uh;
    if(vstart+size_t(uvstride)*uh>in.size())return false;
    for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){
        int sx=std::min(w-1,int((x+.5)*w/dw));
        int sy=std::min(h-1,int((y+.5)*h/dh));
        const float Y=float(in[size_t(sy)*systride+sx]);
        const float U=float(in[ustart+size_t(sy/2)*uvstride+sx/2])-128.f;
        const float V=float(in[vstart+size_t(sy/2)*uvstride+sx/2])-128.f;
        float yy=1.164f*(Y-16.f);
        auto* o=&rgba[(size_t(y)*dw+x)*4];
        o[0]=uint8_t(std::clamp(int(std::lround(yy+1.596f*V)),0,255));
        o[1]=uint8_t(std::clamp(int(std::lround(yy-.392f*U-.813f*V)),0,255));
        o[2]=uint8_t(std::clamp(int(std::lround(yy+2.017f*U)),0,255));
        o[3]=255;
    }
    return true;
}
}

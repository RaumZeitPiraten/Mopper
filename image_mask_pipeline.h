#pragma once
// PiMapper v1.0.5 — CPU-side image/camera -> architecture RGB mask converter.
// Pure C++17, no SDL / GL dependency. Reusable by a future camera frame source.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace pm_image {
enum Mode { DARK_LINES=0, LIGHT_LINES=1, EDGES=2, RGB_MASK=3 };
struct Settings {
    Mode mode=DARK_LINES;
    float threshold=.46f;   // 0..1, typical binarization threshold
    float softness=.08f;    // soft transition around threshold
    float strength=1.f;     // 0..1, mix into selected architecture channel
    int color=1;            // 1 green (promote), 2 red (inhibit), 3 blue (hide)
    bool replace=false;     // false = preserve existing painted areas
};
static inline float smooth(float a,float b,float x) {
    if(b<=a)return x>=b?1.f:0.f;
    float t=std::clamp((x-a)/(b-a),0.f,1.f);
    return t*t*(3.f-2.f*t);
}
static inline float brightness(const uint8_t* p) {
    return (.2126f*p[0]+.7152f*p[1]+.0722f*p[2])/255.f;
}
// Image is resampled with aspect preserved ('contain'). Uncovered pixels stay neutral.
// RGBA input bytes are top-to-bottom, 4 bytes per pixel. Transparent pixels excluded.
static inline std::vector<uint8_t> resize_contain(const uint8_t* rgba,int sw,int sh,int dw,int dh) {
    std::vector<uint8_t> out(size_t(dw)*dh*4,0);
    if(!rgba||sw<=0||sh<=0||dw<=0||dh<=0)return out;
    float scale=std::min(float(dw)/sw,float(dh)/sh);
    float rw=sw*scale,rh=sh*scale;
    float ox=(dw-rw)*.5f,oy=(dh-rh)*.5f;
    for(int y=0;y<dh;y++)for(int x=0;x<dw;x++) {
        float fx=(x+.5f-ox)/scale-.5f,fy=(y+.5f-oy)/scale-.5f;
        if(fx<-.5f||fx>=sw-.5f||fy<-.5f||fy>=sh-.5f)continue;
        int sx=std::clamp(int(std::round(fx)),0,sw-1);
        int sy=std::clamp(int(std::round(fy)),0,sh-1);
        const uint8_t* src=rgba+(size_t(sy)*sw+sx)*4;
        uint8_t* dst=out.data()+(size_t(y)*dw+x)*4;
        std::copy(src,src+4,dst);
    }
    return out;
}
static inline void convert(const std::vector<uint8_t>& image,int w,int h,
                           const std::vector<uint8_t>& existing,
                           const Settings& s,std::vector<uint8_t>& output) {
    const size_t n=size_t(w)*h;
    output.assign(n*4,0);
    if(w<=0||h<=0||image.size()!=n*4)return;
    std::vector<float> gray(n);
    for(size_t i=0;i<n;i++)gray[i]=brightness(image.data()+i*4);
    // Sobel strength normalized to [0,1] with a threshold scaled to make
    // cartographic thin black roads and building edges accessible.
    for(int y=0;y<h;y++)for(int x=0;x<w;x++) {
        const size_t i=size_t(y)*w+x;
        const uint8_t* src=image.data()+i*4;
        const uint8_t* old=existing.size()==n*4?existing.data()+i*4:nullptr;
        uint8_t* dst=output.data()+i*4;
        for(int c=0;c<3;c++)dst[c]=s.replace?0:(old?old[c]:0);
        dst[3]=255;
        if(src[3]==0)continue;
        if(s.mode==RGB_MASK){
            // Color-coded RGB masks: saturated R/G/B pixels translate directly
            // to architecture values; white/gray/black pixels are neutral.
            int minC=std::min({int(src[0]),int(src[1]),int(src[2])});
            int maxC=std::max({int(src[0]),int(src[1]),int(src[2])});
            if(maxC-minC < 35)continue;
            for(int c=0;c<3;c++) {
                float presence=std::clamp((int(src[c])-std::max(int(src[(c+1)%3]),int(src[(c+2)%3])))/255.f,0.f,1.f);
                int val=int(std::round(255.f*presence*s.strength*src[3]/255.f));
                dst[c]=uint8_t(std::clamp(std::max(int(dst[c]),val),0,255));
            }
            continue;
        }
        float level=gray[i],confidence=0.f;
        float softness=std::max(.003f,s.softness);
        if(s.mode==DARK_LINES)confidence=1.f-smooth(s.threshold-softness,s.threshold+softness,level);
        else if(s.mode==LIGHT_LINES)confidence=smooth(s.threshold-softness,s.threshold+softness,level);
        else {
            auto at=[&](int dx,int dy){return gray[size_t(std::clamp(y+dy,0,h-1))*w+std::clamp(x+dx,0,w-1)];};
            float gx=-at(-1,-1)+at(1,-1)-2*at(-1,0)+2*at(1,0)-at(-1,1)+at(1,1);
            float gy=-at(-1,-1)-2*at(0,-1)-at(1,-1)+at(-1,1)+2*at(0,1)+at(1,1);
            // Sobel of 4 for a perfectly vertical black/white edge.
            float edge=std::clamp(std::hypot(gx,gy)/4.f,0.f,1.f);
            confidence=smooth(std::max(0.f,s.threshold*.6f-softness),std::min(1.f,s.threshold*.6f+softness),edge);
        }
        int channel=s.color==2?0:s.color==3?2:1;
        int val=int(std::lround(255.f*std::clamp(confidence*s.strength*(src[3]/255.f),0.f,1.f)));
        dst[channel]=uint8_t(std::max(int(dst[channel]),val));
    }
}
}

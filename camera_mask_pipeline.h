#pragma once
// PiMapper 1.0.6 — separate live camera mask; no SDL or GStreamer dependency.
// Camera is never written into the painted/source mask. Channel-wise max
// combines independent contributions without accumulating brightness per frame.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "image_mask_pipeline.h"

namespace pm_camera {
inline std::vector<uint8_t> composite(const std::vector<uint8_t>& painting,
                                      int outW,int outH,
                                      const std::vector<uint8_t>& mask,int cameraW,int cameraH) {
    if(outW<=0||outH<=0||painting.size()!=size_t(outW)*outH*4)
        return painting;
    std::vector<uint8_t> result=painting;
    if(cameraW<=0||cameraH<=0||mask.size()!=size_t(cameraW)*cameraH*4)
        return result;
    // Exactly the same 'contain' framing as static map/image imports.
    const double s=std::min(double(outW)/cameraW,double(outH)/cameraH);
    const double ox=(outW-cameraW*s)/2.0,oy=(outH-cameraH*s)/2.0;
    for(int y=0;y<outH;y++){
        int cy=int(std::floor((y+.5-oy)/s));
        if(cy<0||cy>=cameraH)continue;
        for(int x=0;x<outW;x++){
            int cx=int(std::floor((x+.5-ox)/s));
            if(cx<0||cx>=cameraW)continue;
            const uint8_t* src=mask.data()+(size_t(cy)*cameraW+cx)*4;
            uint8_t* dst=result.data()+(size_t(y)*outW+x)*4;
            for(int c=0;c<3;c++)dst[c]=std::max(dst[c],src[c]);
            dst[3]=255;
        }
    }
    return result;
}
// A fourth detection mode allows motion/occupancy interaction without changing
// the existing dark/bright/edge modes or the original image mask converter.
inline std::vector<uint8_t> detect(const std::vector<uint8_t>& rgba,
                                   const std::vector<uint8_t>& previous,
                                   int w,int h,const pm_image::Settings& settings,
                                   bool motion){
    if(w<=0||h<=0||rgba.size()!=size_t(w)*h*4)return {};
    std::vector<uint8_t> mask;
    if(!motion){
        pm_image::convert(rgba,w,h,{},settings,mask);
        return mask;
    }
    mask.assign(size_t(w)*h*4,0);
    const int channel=settings.color==2?0:settings.color==3?2:1;
    for(size_t i=0;i<size_t(w)*h;i++){
        float confidence=0.f;
        if(previous.size()==rgba.size()){
            float a=pm_image::brightness(rgba.data()+i*4);
            float b=pm_image::brightness(previous.data()+i*4);
            confidence=pm_image::smooth(settings.threshold-settings.softness,
                                        settings.threshold+settings.softness,std::fabs(a-b));
        }
        mask[i*4+channel]=uint8_t(std::clamp(int(std::lround(255.f*confidence*settings.strength)),0,255));
        mask[i*4+3]=255;
    }
    return mask;
}
}

#pragma once
// PiMapper v1.1.0: layer-local influence metadata, independent of UI and GPU.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "camera_mask_pipeline.h"
namespace pm_influence {
enum Mode { OFF=0, EDGES=1, LIGHT=2, DARK=3, RGB=4, MOTION=5, COLOR=6 };
struct Settings {
    Mode mode=OFF;
    int color=1; // 1=green, 2=red, 3=blue; mode RGB always preserves RGB
    float threshold=.25f, strength=.8f, softness=.08f, persistence=0.f;
};
static inline const char* name(Mode m) {
    switch(m){case EDGES:return "KANTEN";case LIGHT:return "HELL";case DARK:return "DUNKEL";
      case RGB:return "RGB";case MOTION:return "BEWEGUNG";case COLOR:return "FARBE";
      default:return "AUS";}
}
// Colors detected by saturation: COLOR currently detects chromatic rather than hue-specific pixels.
static inline void detect(const std::vector<uint8_t>& rgba,const std::vector<uint8_t>& previous,
                          int w,int h,const Settings& in,std::vector<uint8_t>& out){
    if(w<=0||h<=0||rgba.size()!=size_t(w)*h*4){out.clear();return;}
    pm_image::Settings s;
    s.threshold=std::clamp(in.threshold,0.f,1.f);
    s.strength=std::clamp(in.strength,0.f,1.f);
    s.softness=std::clamp(in.softness,0.f,.5f);s.color=std::clamp(in.color,1,3);s.replace=true;
    switch(in.mode){
      case EDGES:s.mode=pm_image::EDGES;break;
      case LIGHT:s.mode=pm_image::LIGHT_LINES;break;
      case DARK:s.mode=pm_image::DARK_LINES;break;
      case RGB:s.mode=pm_image::RGB_MASK;break;
      case MOTION:out=pm_camera::detect(rgba,previous,w,h,s,true);return;
      case COLOR:{
        out.assign(size_t(w)*h*4,0);int ch=s.color==2?0:s.color==3?2:1;
        for(size_t i=0;i<size_t(w)*h;i++){
          const uint8_t* p=rgba.data()+4*i;
          int lo=std::min({int(p[0]),int(p[1]),int(p[2])});
          int hi=std::max({int(p[0]),int(p[1]),int(p[2])});
          float sat=(hi-lo)/255.f;
          float v=pm_image::smooth(s.threshold-s.softness,s.threshold+s.softness,sat)*s.strength*p[3]/255.f;
          out[4*i+ch]=uint8_t(std::lround(std::clamp(v,0.f,1.f)*255));out[4*i+3]=255;
        }return;
      }
      default:out.clear();return;
    }
    pm_image::convert(rgba,w,h,{},s,out);
}
// Temporal filtering is independent for each input layer. Decays previous
// detections, avoiding frame-to-frame flicker; does not modify painted masks.
static inline void persist(std::vector<uint8_t>& latest,const std::vector<uint8_t>& previous,float amount){
    if(latest.size()!=previous.size())return;
    float hold=std::clamp(amount,0.f,1.f)*.98f;
    for(size_t i=0;i<latest.size()/4;i++)for(int c=0;c<3;c++)
        latest[4*i+c]=std::max(latest[4*i+c],uint8_t(std::lround(previous[4*i+c]*hold)));
}
}

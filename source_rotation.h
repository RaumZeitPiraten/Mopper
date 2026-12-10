#pragma once
// PiMapper v0.9.4: UV-Drehung auf einer virtuellen Pixel-Flaeche.
// Keine SDL/OpenGL-Abhaengigkeit: mit test_source_rotation.cpp pruefbar.
#include <algorithm>
#include <cmath>
struct PmSourcePoint { float u,v; };
static inline float pm_rotation_rad(float deg) {
    return deg*0.01745329251994329577f;
}
// src: [u0,v0,u1,v1], Winkel in Grad, im Editor bildschirmseitig im Uhrzeigersinn.
static inline PmSourcePoint pm_source_corner(const float* src, float deg,
                                             float cw, float ch, int idx) {
    const float c=std::cos(pm_rotation_rad(deg)),s=std::sin(pm_rotation_rad(deg));
    float midU=(src[0]+src[2])*.5f,midV=(src[1]+src[3])*.5f;
    float dx=(idx==0||idx==3 ? -.5f:.5f)*(src[2]-src[0])*cw;
    float dy=(idx==0||idx==1 ? -.5f:.5f)*(src[3]-src[1])*ch;
    return {midU+(c*dx-s*dy)/cw,midV+(s*dx+c*dy)/ch};
}
// Projektions-Quelle in ungedrehte lokale Koordinaten zurueckrechnen:
// (0,0) = oben links des ausgewaehlten Rechtecks; (1,1)=unten rechts.
static inline PmSourcePoint pm_source_local(const float* src,float deg,
                                            float cw,float ch,float u,float v) {
    const float c=std::cos(pm_rotation_rad(deg)),s=std::sin(pm_rotation_rad(deg));
    float midU=(src[0]+src[2])*.5f,midV=(src[1]+src[3])*.5f;
    float x=(u-midU)*cw,y=(v-midV)*ch;
    float dx=c*x+s*y,dy=-s*x+c*y;
    return {dx/std::max(.0001f,(src[2]-src[0])*cw)+.5f,
            dy/std::max(.0001f,(src[3]-src[1])*ch)+.5f};
}
static inline bool pm_source_contains(const float* src,float deg,float cw,float ch,
                                       float u,float v) {
    auto p=pm_source_local(src,deg,cw,ch,u,v);
    return p.u>=0.f && p.u<=1.f && p.v>=0.f && p.v<=1.f;
}
// Das gedrehte Crop darf das logische Quellbild nicht verlassen. Falls es
// bei einer Drehung sonst ueber die Quelle hinausragen wuerde, wird es
// gleichmaessig verkleinert; die Monitorproportionen bleiben erhalten.
static inline void pm_constrain_crop(float* src,float deg,float cw,float ch) {
    cw=std::max(1.f,cw);ch=std::max(1.f,ch);
    const float angle=pm_rotation_rad(deg);
    const float c=std::fabs(std::cos(angle)),s=std::fabs(std::sin(angle));
    float width=std::max(.0001f,(src[2]-src[0])*cw);
    float height=std::max(.0001f,(src[3]-src[1])*ch);
    float midU=(src[0]+src[2])*.5f,midV=(src[1]+src[3])*.5f;
    float xextent=(c*width+s*height)*.5f;
    float yextent=(s*width+c*height)*.5f;
    float scale=std::min(1.f,std::min(cw/(2.f*xextent),ch/(2.f*yextent)));
    if(!std::isfinite(scale))scale=1.f;
    width*=scale;height*=scale;
    xextent*=scale;yextent*=scale;
    midU=std::clamp(midU,xextent/cw,1.f-xextent/cw);
    midV=std::clamp(midV,yextent/ch,1.f-yextent/ch);
    src[0]=midU-width/(2.f*cw);src[1]=midV-height/(2.f*ch);
    src[2]=midU+width/(2.f*cw);src[3]=midV+height/(2.f*ch);
}

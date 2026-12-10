#pragma once
// PiMapper: projector union -> texture-space simulation boundary.
// Independent of SDL, OpenGL and Physarum. All points use normalized UV.
// A source mapping carries its canvas quadrilateral and its fitted texture UVs.
// COVER cropping, rotation, reflection and projective mapping are respected.
#include "projective_mapping.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
namespace pm_coverage {
struct Point {float x=0.f,y=0.f;};
struct Quad {Point p[4];};
struct Mapping {Quad canvas, texture;};
inline PmProjectiveQuad projective(const Quad& q){
    float a[8];for(int i=0;i<4;i++){a[i*2]=q.p[i].x;a[i*2+1]=q.p[i].y;}
    return pm_projective_quad(a);
}
inline bool contains(const PmProjectiveQuad& q,double u,double v){
    double s=0,t=0;
    return pm_screen_to_quad(q,u,v,s,t) &&
           s>=-1.e-5 && s<=1.+1.e-5 && t>=-1.e-5 && t<=1.+1.e-5;
}
// Binary mask: 255 = particles may live here, 0 = excluded.
// A zero-area union deliberately returns no valid pixels (caller must fail open).
inline std::vector<uint8_t> rasterize(const std::vector<Mapping>& sources,
                                      const std::vector<Quad>& projectors,
                                      int w,int h){
    if(w<=0 || h<=0 || w>4096 || h>4096)return {};
    std::vector<uint8_t> out(size_t(w)*h,0);
    std::vector<PmProjectiveQuad> proj;
    for(const auto& p:projectors){auto q=projective(p);if(q.valid)proj.push_back(q);}
    if(proj.empty())return out;
    for(const auto& map:sources){
        auto tex=projective(map.texture), world=projective(map.canvas);
        if(!tex.valid || !world.valid)continue;
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            const size_t idx=size_t(y)*w+x;
            if(out[idx])continue;
            const double u=(x+.5)/double(w),v=(y+.5)/double(h);
            double s,t;
            if(!pm_screen_to_quad(tex,u,v,s,t))continue;
            if(s < -1.e-5 || s>1.+1.e-5 || t < -1.e-5 || t>1.+1.e-5)continue;
            double worldU,worldV;
            if(!pm_quad_to_screen(world,s,t,worldU,worldV))continue;
            for(const auto& q:proj){
                if(contains(q,worldU,worldV)){out[idx]=255;break;}
            }
        }
    }
    return out;
}
inline int allowed_count(const std::vector<uint8_t>& v){
    return int(std::count_if(v.begin(),v.end(),[](uint8_t c){return c!=0;}));
}
} // namespace pm_coverage

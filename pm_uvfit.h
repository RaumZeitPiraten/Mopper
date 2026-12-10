#pragma once
// GPU-free and UI-free aspect-preserving COVER UV mapping.
// FREE changes the output rectangle size, not the image aspect ratio.
#include <algorithm>
#include <cmath>
namespace pm_uvfit {
struct Point { float x,y; };
inline float physical_length(Point a,Point b,float worldW,float worldH) {
    return std::hypot((b.x-a.x)*worldW,(b.y-a.y)*worldH);
}
inline void cover(const Point quad[4],const Point sourceUV[4],
                  float canvasW,float canvasH,float texW,float texH,Point result[4]) {
    for(int k=0;k<4;k++)result[k]=sourceUV[k];
    // [0] TL [1] TR [2] BR [3] BL. Local screen axes follow the media quad.
    const float destW=physical_length(quad[0],quad[1],canvasW,canvasH);
    const float destH=physical_length(quad[0],quad[3],canvasW,canvasH);
    const float srcW=physical_length(sourceUV[0],sourceUV[1],texW,texH);
    const float srcH=physical_length(sourceUV[0],sourceUV[3],texW,texH);
    if(destW<1.e-7f || destH<1.e-7f || srcW<1.e-7f || srcH<1.e-7f)return;
    const float destAspect=destW/destH, srcAspect=srcW/srcH;
    float sx=1.f,sy=1.f;
    if(destAspect>srcAspect)sy=std::clamp(srcAspect/destAspect,.001f,1.f);
    else sx=std::clamp(destAspect/srcAspect,.001f,1.f);
    // Bilinear parametric coordinates of the ORIGINAL image.  All four source
    // points may be rotated or flipped; the crop stays centered in texture.
    for(int k=0;k<4;k++){
        const float x=((k==1||k==2)?1.f:0.f)-.5f;
        const float y=((k>=2)?1.f:0.f)-.5f;
        const float u=.5f+x*sx, v=.5f+y*sy;
        result[k]={sourceUV[0].x+u*(sourceUV[1].x-sourceUV[0].x)+v*(sourceUV[3].x-sourceUV[0].x),
                   sourceUV[0].y+u*(sourceUV[1].y-sourceUV[0].y)+v*(sourceUV[3].y-sourceUV[0].y)};
    }
}
} // namespace pm_uvfit

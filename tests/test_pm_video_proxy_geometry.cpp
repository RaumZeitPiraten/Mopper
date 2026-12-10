#include "../pm_video_proxy_geometry.h"
#include <cassert>
#include <iostream>
static bool near(double a,double b){return std::abs(a-b)<.01;}
int main(){
    float xy[]={0,0,640,0,640,360,0,360}, uv[]={0,0,1,0,1,1,0,1};
    auto d=pm_proxy::demand(xy,uv);assert(d.valid&&near(d.w,640)&&near(d.h,360));
    float crop[]={.25f,.25f,.75f,.25f,.75f,.75f,.25f,.75f};
    d=pm_proxy::demand(xy,crop);assert(d.valid&&near(d.w,1280)&&near(d.h,720));
    float flip[]={1,0,0,0,0,1,1,1};d=pm_proxy::demand(xy,flip);assert(d.valid&&near(d.w,640)&&near(d.h,360));
    float rotated[]={1,0,1,1,0,1,0,0};d=pm_proxy::demand(xy,rotated);assert(d.valid&&near(d.w,360)&&near(d.h,640));
    float trapezoid[]={100,30,500,30,640,360,0,360};d=pm_proxy::demand(trapezoid,uv);assert(d.valid&&d.w>=640&&d.h>=330);
    auto q=pm_projective_quad(trapezoid);
    for(int j=0;j<100;j++)for(int i=0;i<100;i++){
        double s=i/100.,t=j/100.,x,y,x1,y1,x2,y2;const double eps=1e-6;
        assert(pm_quad_to_screen(q,s,t,x,y)&&pm_quad_to_screen(q,s+eps,t,x1,y1)&&pm_quad_to_screen(q,s,t+eps,x2,y2));
        assert(std::hypot(x1-x,y1-y)/eps<=d.w+.01 && std::hypot(x2-x,y2-y)/eps<=d.h+.01);
    }
    float invalid[]={0,0,0,0,0,0,0,0};assert(!pm_proxy::demand(xy,invalid).valid);
    std::cout<<"Geometry: 6 cases and 10000 perspective samples OK\n";
}

#include "../pm_media_crop.h"
#include <cassert>
#include <cmath>
int main(){
 float p[8]={0,0,400,0,400,200,0,200},uv[4]={0,0,1,1},r[8],u[4];
 assert(pm_media_crop(p,uv,3,false,false,0,50,100,50,r,u));
 assert(std::abs(r[0]-100)<.001 && std::abs(u[0]-.25)<.001 && r[2]==400);
 assert(pm_media_crop(p,uv,3,true,false,0,50,100,50,r,u));
 assert(std::abs(u[2]-.75)<.001 && u[0]==0);
 assert(pm_media_crop(p,uv,0,false,true,100,0,100,50,r,u));
 assert(std::abs(u[3]-.75)<.001 && r[1]==50);
 float sub[8]={100,0,400,0,400,200,100,200},su[4]={.25,0,1,1};
 assert(pm_media_crop(sub,su,3,false,false,100,50,0,50,r,u));
 assert(std::abs(u[0])<.001 && std::abs(r[0])<.001);
 float warp[8]={10,20,450,35,360,250,30,210};auto q=pm_projective_quad(warp);double x,y,x0,y0;
 pm_quad_to_screen(q,0,.25,x0,y0);pm_quad_to_screen(q,.3,.25,x,y);
 assert(pm_media_crop(warp,uv,3,false,false,x0,y0,x,y,r,u));
 auto cropped=pm_projective_quad(r);double xx,yy;pm_quad_to_screen(cropped,.5,.6,xx,yy);pm_quad_to_screen(q,.65,.6,x,y);
 assert(std::hypot(xx-x,yy-y)<.001 && std::abs(u[0]-.3)<.001);
}

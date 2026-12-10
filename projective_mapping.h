#pragma once
// PiMapper v1.0.3.1: shared exact projective transform, independent of SDL/GL.
// Corners are TL,TR,BR,BL in screen pixel coordinates (x0,y0,...).
// Equivalent to the homography formed by OpenGL's projective glTexCoord4f.
#include <cmath>

struct PmProjectiveQuad {
    double a=0,b=0,c=0,d=0,e=0,f=0,g=0,h=0;
    bool valid=false;
};

static inline PmProjectiveQuad pm_projective_quad(const float p[8]) {
    PmProjectiveQuad q;
    const double x0=p[0],y0=p[1],x1=p[2],y1=p[3],x2=p[4],y2=p[5],x3=p[6],y3=p[7];
    const double dx1=x1-x2,dy1=y1-y2,dx2=x3-x2,dy2=y3-y2;
    const double dx3=x0-x1+x2-x3,dy3=y0-y1+y2-y3;
    if(std::abs(dx3)+std::abs(dy3)<1e-10){q.g=q.h=0.;}
    else {
        const double det=dx1*dy2-dx2*dy1;
        if(std::abs(det)<1e-10)return q;
        q.g=(dx3*dy2-dx2*dy3)/det;
        q.h=(dx1*dy3-dx3*dy1)/det;
    }
    q.a=x1-x0+q.g*x1;q.b=x3-x0+q.h*x3;q.c=x0;
    q.d=y1-y0+q.g*y1;q.e=y3-y0+q.h*y3;q.f=y0;
    q.valid=std::abs(q.a*q.e-q.b*q.d)>1e-9;
    return q;
}

static inline bool pm_quad_to_screen(const PmProjectiveQuad& q,double s,double t,double& x,double& y) {
    if(!q.valid)return false;
    double den=q.g*s+q.h*t+1.;
    if(std::abs(den)<1e-12)return false;
    x=(q.a*s+q.b*t+q.c)/den;
    y=(q.d*s+q.e*t+q.f)/den;
    return std::isfinite(x)&&std::isfinite(y);
}

static inline bool pm_screen_to_quad(const PmProjectiveQuad& q,double x,double y,double& s,double& t) {
    if(!q.valid)return false;
    // Solve the inverse homography directly as a 2x2 system at (x,y).
    double A=q.a-x*q.g,B=q.b-x*q.h,C=q.d-y*q.g,D=q.e-y*q.h;
    double det=A*D-B*C;
    if(std::abs(det)<1e-10)return false;
    double rhsX=x-q.c,rhsY=y-q.f;
    s=(rhsX*D-B*rhsY)/det;
    t=(A*rhsY-rhsX*C)/det;
    return std::isfinite(s)&&std::isfinite(t);
}

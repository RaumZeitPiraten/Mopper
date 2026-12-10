#include <algorithm>
#include <vector>
#include <deque>
#include <cmath>
#include <random>
#include <utility>
#include <cassert>
#include <iostream>
namespace worm {
struct Point { double x=0,y=0; };
static double dist2(Point a,Point b){double x=a.x-b.x,y=a.y-b.y;return x*x+y*y;}
struct Path {
 std::vector<Point> pts; std::vector<double> arc; double total=0; double minx=0,maxx=0,miny=0,maxy=0;
 bool near(Point p,double r)const{return p.x>=minx-r&&p.x<=maxx+r&&p.y>=miny-r&&p.y<=maxy+r;}
 void build(const std::vector<Point>& p){
  pts.clear();arc.clear();total=0;
  for(auto q:p)if(pts.empty()||dist2(pts.back(),q)>1e-12)pts.push_back(q);
  if(pts.size()>1&&dist2(pts.front(),pts.back())<1e-12)pts.pop_back();
  if(pts.size()<2){pts.clear();return;}
  minx=maxx=pts.front().x;miny=maxy=pts.front().y;for(auto q:pts){minx=std::min(minx,q.x);maxx=std::max(maxx,q.x);miny=std::min(miny,q.y);maxy=std::max(maxy,q.y);}
  pts.push_back(pts.front());arc.push_back(0);
  for(size_t i=1;i<pts.size();++i){total+=std::sqrt(dist2(pts[i],pts[i-1]));arc.push_back(total);}
 }
 double wrap(double s)const{if(total<=0)return 0;s=std::fmod(s,total);return s<0?s+total:s;}
 Point at(double s)const{
  if(total<=0)return {};
  s=wrap(s);size_t j=std::upper_bound(arc.begin(),arc.end(),s)-arc.begin();
  j=std::clamp<size_t>(j,1,pts.size()-1);double t=(s-arc[j-1])/(arc[j]-arc[j-1]);
  return {pts[j-1].x+t*(pts[j].x-pts[j-1].x),pts[j-1].y+t*(pts[j].y-pts[j-1].y)};
 }
 struct Match {double d2=1e100,s=0;Point tangent{};};
 Match nearest(Point p,Point direction)const{
  Match best; double bestScore=1e100;
  for(size_t i=1;i<pts.size();++i){auto a=pts[i-1],b=pts[i];double dx=b.x-a.x,dy=b.y-a.y,len=arc[i]-arc[i-1];
   double t=std::clamp(((p.x-a.x)*dx+(p.y-a.y)*dy)/(len*len),0.0,1.0);
   Point q{a.x+t*dx,a.y+t*dy};double d=dist2(p,q);
   Point tangent{dx/len,dy/len};double dot=tangent.x*direction.x+tangent.y*direction.y;
   // Direction disambiguates doubled-back open Canny edges, but distance dominates.
   double score=d+4.0*(1.0-std::abs(dot));
   if(score<bestScore){bestScore=score;best={d,arc[i-1]+t*len,tangent};}
  }return best;
 }
 std::vector<Point> segment(double head,double length,int direction)const{
  std::vector<Point> out;if(total<=0||length<=0)return out;
  length=std::min(length,total);double start=wrap(direction>0?head-length:head);
  double end=start+length;out.push_back(at(start));
  // At most two passes through ordered vertices. No straight chord across corners.
  for(int cycle=0;cycle<2;++cycle){auto it=std::upper_bound(arc.begin()+1,arc.end(),start+1e-8-cycle*total);for(;it!=arc.end()&&*it+cycle*total<end-1e-8;++it)out.push_back(pts[it-arc.begin()]);}
  out.push_back(at(end));return out;
 }
};
struct Walker {
 size_t path=0; double head=0, cooldown=0, phase=0, life=-1, remaining=0;
 int direction=1; Point previous{},tangent{1,0};
 std::deque<Point> trail; double trailLength=0;
};
struct Network {
 std::vector<Path> paths; std::vector<Walker> walkers;
 std::mt19937 rng{5489u}; double clock=0;
 int baseCount=1; double scale=1;
 double rand01(){return std::generate_canonical<double,32>(rng);}
 void reset(){*this=Network{};}
 void pose(Walker& w){
  auto& p=paths[w.path];w.previous=p.at(w.head);auto q=p.at(w.head+w.direction*.25);
  double d=std::sqrt(dist2(q,w.previous));if(d>1e-9)w.tangent={(q.x-w.previous.x)/d,(q.y-w.previous.y)/d};
 }
 void append(Walker& w,Point p){
  if(!w.trail.empty()){double d=std::sqrt(dist2(w.trail.back(),p));if(d<1e-7)return;w.trailLength+=d;}
  w.trail.push_back(p);
  while(w.trail.size()>2 && (w.trailLength>1850*scale || w.trail.size()>4096)){
   w.trailLength-=std::sqrt(dist2(w.trail.front(),w.trail[1]));w.trail.pop_front();
  }
 }
 void seedTrail(Walker& w){
  w.trail.clear();w.trailLength=0;
  auto ps=paths[w.path].segment(w.head,1800*scale,w.direction);
  if(w.direction<0)std::reverse(ps.begin(),ps.end());
  for(auto p:ps)append(w,p);
 }
 void beginTransition(Walker& w){if(w.remaining<=0)seedTrail(w);w.remaining=1800*scale;}
 void spawnBase(size_t i){
  Walker w;w.path=i%paths.size();w.phase=6.283185307179586*rand01();
  // Spread walkers both across paths and around the same contour.
  size_t per=(size_t(baseCount)+paths.size()-1)/paths.size();
  w.head=paths[w.path].total*double(i/paths.size())/std::max<size_t>(1,per);
  w.cooldown=0;pose(w);walkers.insert(walkers.begin()+i,std::move(w));
 }
 void ensure(int count,int branch){
  baseCount=std::clamp(count,1,16);
  if(paths.empty()){walkers.clear();return;}
  if(!branch)walkers.erase(std::remove_if(walkers.begin(),walkers.end(),[](auto& w){return w.life>=0;}),walkers.end());
  size_t n=0;while(n<walkers.size()&&walkers[n].life<0)++n;
  if(n>size_t(baseCount)){walkers.erase(walkers.begin()+baseCount,walkers.begin()+n);n=baseCount;}
  while(n<size_t(baseCount)){spawnBase(n);++n;}
  if(walkers.size()>size_t(baseCount*2))walkers.resize(baseCount*2);
 }
 void update(std::vector<Path> next,double radius,int count,int branch,double s){
  scale=s;
  next.erase(std::remove_if(next.begin(),next.end(),[](auto& p){return p.total<=0;}),next.end());
  std::stable_sort(next.begin(),next.end(),[](const auto& a,const auto& b){return a.total>b.total;});
  if(next.size()>128)next.resize(128);
  // Cap the analysis work in very noisy images. Retain the longest contours.
  size_t vertices=0,keep=0;for(auto& p:next){vertices+=p.pts.size();++keep;if(vertices>=64000)break;}next.resize(keep);
  if(next.empty()){paths.clear();walkers.clear();return;}
  std::vector<Walker> matched;matched.reserve(walkers.size());
  size_t baseIndex=0;
  for(auto w:walkers){
   Path::Match best;double score=1e100;size_t chosen=0;
   for(size_t i=0;i<next.size();++i){
    if(!next[i].near(w.previous,radius))continue;
    auto m=next[i].nearest(w.previous,w.tangent);
    if(m.d2>radius*radius)continue;
    double d=m.d2+4*(1-std::abs(m.tangent.x*w.tangent.x+m.tangent.y*w.tangent.y));
    if(d<score){score=d;best=m;chosen=i;}
   }
   if(score<1e99){
    Point q=next[chosen].at(best.s);double dx=q.x-w.previous.x,dy=q.y-w.previous.y;
    // Keep the short transition trail aligned with small frame-to-frame motion.
    for(auto& p:w.trail){p.x+=dx;p.y+=dy;}
    w.path=chosen;w.head=best.s;w.direction=(best.tangent.x*w.tangent.x+best.tangent.y*w.tangent.y<0)?-1:1;
    w.previous=q;matched.push_back(std::move(w));
   }else if(w.life<0){
    w.path=baseIndex%next.size();w.head=0;w.direction=1;w.trail.clear();w.trailLength=0;w.remaining=0;
    w.previous=next[w.path].at(0);matched.push_back(std::move(w));
   }
   if(w.life<0)++baseIndex;
  }
  paths=std::move(next);walkers=std::move(matched);
  for(auto& w:walkers)pose(w);
  ensure(count,branch);
 }
 struct Link {size_t path=0;Path::Match match;bool found=false;};
 Link junction(const Walker& w,double radius){
  Link link;double best=1e100;
  for(size_t j=0;j<paths.size();++j){
   if(j==w.path||!paths[j].near(w.previous,radius))continue;
   auto m=paths[j].nearest(w.previous,w.tangent);
   if(m.d2<=radius*radius&&m.d2<best){best=m.d2;link={j,m,true};}
  }return link;
 }
 void transfer(Walker& w,const Link& link){
  beginTransition(w);w.path=link.path;w.head=link.match.s;
  w.direction=(link.match.tangent.x*w.tangent.x+link.match.tangent.y*w.tangent.y<0)?-1:1;
  pose(w);append(w,w.previous);w.cooldown=45*scale;
 }
 void advance(double dt,double speed,int count,double connect,int random,int branch){
  ensure(count,branch);if(paths.empty())return;
  dt=std::clamp(dt,0.0,0.25);clock+=dt;double distance=std::max(0.0,speed*scale*dt);
  std::vector<Walker> children;
  for(auto& w:walkers){
   if(w.life>=0)w.life=std::max(0.0,w.life-dt);
   if(distance<=0)continue;
   if(random>0 && rand01()<1-std::exp(-2.0*random/100.0*dt)){
    beginTransition(w);w.direction=-w.direction;pose(w);w.cooldown=20*scale;
   }
   double left=distance;
   while(left>1e-7){
    auto& p=paths[w.path];double step=std::min(left,std::max(1.0,6*scale));
    // Keep the trail on the actual traversed contour, including corners.
    double travel=std::min(step,p.total);double dest=p.wrap(w.head+w.direction*travel);
    if(w.remaining>0){auto ps=p.segment(dest,travel,w.direction);if(w.direction<0)std::reverse(ps.begin(),ps.end());for(auto q:ps)append(w,q);w.remaining=std::max(0.0,w.remaining-step);if(w.remaining<=0){w.trail.clear();w.trailLength=0;}}
    w.head=p.wrap(w.head+w.direction*step);pose(w);left-=step;
    w.cooldown=std::max(0.0,w.cooldown-step);
    if(w.cooldown>0 || (connect<=0 && branch<=0))continue;
    auto link=junction(w,std::max(connect,branch>0?2.0:0.0)*scale);
    if(!link.found){w.cooldown=12*scale;continue;}
    if(branch>0 && walkers.size()+children.size()<size_t(baseCount*2) && rand01()<branch/100.0){
     Walker child=w;child.life=4+4*rand01();child.phase=6.283185307179586*rand01();transfer(child,link);children.push_back(std::move(child));w.cooldown=45*scale;
    }else if(connect>0 && link.match.d2<=connect*connect*scale*scale){transfer(w,link);}
    else w.cooldown=15*scale;
   }
  }
  walkers.erase(std::remove_if(walkers.begin(),walkers.end(),[](const auto& w){return w.life==0;}),walkers.end());
  for(auto& c:children)walkers.push_back(std::move(c));
 }
 std::vector<Point> body(const Walker& w,double len,int grow)const{
  len*=scale*(1.0+0.8*grow/100.0*std::sin(clock*1.5707963267948966+w.phase));
  if(w.remaining<=0){auto p=paths[w.path].segment(w.head,len,w.direction);if(w.direction<0)std::reverse(p.begin(),p.end());return p;}
  std::vector<Point> out;if(w.trail.empty())return out;out.push_back(w.trail.back());
  for(size_t j=w.trail.size()-1;j>0&&len>1e-7;--j){auto a=w.trail[j],b=w.trail[j-1];double d=std::sqrt(dist2(a,b));if(d<1e-9)continue;if(d>len){out.push_back({a.x+(b.x-a.x)*len/d,a.y+(b.y-a.y)*len/d});break;}out.push_back(b);len-=d;}
  std::reverse(out.begin(),out.end());return out;
 }
};
// Split a tail-to-head polyline into equal arc-length sections for taper.
struct Stroke {std::vector<Point> points;double fraction;};
static std::vector<Stroke> taperSections(const std::vector<Point>& points,int sections){
 std::vector<Stroke> out;if(points.size()<2)return out;
 double total=0;for(size_t i=1;i<points.size();++i)total+=std::sqrt(dist2(points[i],points[i-1]));if(total<=1e-8)return out;
 double consumed=0;int section=0;Stroke current{{points.front()},0};
 for(size_t i=1;i<points.size();++i){auto a=points[i-1],b=points[i];double d=std::sqrt(dist2(a,b));if(d<1e-9)continue;
  while(section+1<sections && consumed+d>=total*(section+1)/sections){double t=std::clamp((total*(section+1)/sections-consumed)/d,0.0,1.0);Point p{a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t};current.points.push_back(p);current.fraction=(section+.5)/sections;out.push_back(std::move(current));++section;current={{p},0};}
  current.points.push_back(b);consumed+=d;
 }
 current.fraction=1;out.push_back(std::move(current));return out;
}

}

static bool close(double a,double b){return std::abs(a-b)<1e-7;}
static double length(const std::vector<worm::Point>& ps){double s=0;for(size_t i=1;i<ps.size();++i)s+=std::sqrt(worm::dist2(ps[i],ps[i-1]));return s;}
int main(){
 using namespace worm;
 Path p;p.build({{0,0},{100,0},{100,100},{0,100},{0,0}});assert(close(p.total,400));
 for(int d:{-1,1})for(double h:{0.,10.,99.,100.,220.,399.})for(double len:{10.,120.,399.,400.,500.}){
  auto ps=p.segment(h,len,d);assert(close(length(ps),std::min(400.,len)));for(auto q:ps)assert(close(q.x,0)||close(q.x,100)||close(q.y,0)||close(q.y,100));
 }
 Network n;n.update({p},40,1,0,1);assert(n.walkers.size()==1);
 n.advance(.25,500,1,0,0,0);assert(close(n.walkers[0].head,125));assert(close(length(n.body(n.walkers[0],120,0)),120));
 Path moved;moved.build({{102,103},{102,3},{2,3},{2,103}});n.update({moved},40,1,0,1);assert(close(n.walkers[0].previous.x,102));assert(close(n.walkers[0].previous.y,25));assert(n.walkers[0].direction==-1);
 n.advance(.1,100,1,0,0,0);assert(close(n.walkers[0].previous.y,35));
 n.update({},40,1,0,1);assert(n.walkers.empty());
 n.update({p},40,8,0,1);assert(n.walkers.size()==8);for(size_t i=0;i<8;++i)assert(close(n.walkers[i].head,50*i));
 n.advance(0,0,2,0,0,0);assert(n.walkers.size()==2);n.advance(0,0,16,0,0,0);assert(n.walkers.size()==16);
 // Nearby parallel line: connect transfers and draws the short bridge.
 Path q;q.build({{0,4},{100,4},{100,80},{0,80}});
 n.reset();n.update({p,q},40,1,0,1);n.advance(.1,60,1,5,0,0);assert(n.walkers[0].path==1);assert(n.walkers[0].remaining>0);
 auto body=n.body(n.walkers[0],80,0);assert(close(length(body),80));assert(close(body.back().y,4));
 n.reset();n.update({p,q},40,1,0,1);n.advance(.1,60,1,0,0,0);assert(n.walkers[0].path==0);
 // Branch spawns a child without moving the parent. Bound it and retire it.
 n.reset();n.update({p,q},40,1,100,1);n.advance(.1,60,1,5,0,100);assert(n.walkers.size()==2);assert(n.walkers[0].path==0&&n.walkers[1].path==1);
 n.advance(.1,60,1,5,0,0);assert(n.walkers.size()==1);
 n.reset();n.update({p},40,1,0,1);bool reversed=false;for(int i=0;i<100;++i){n.advance(.1,80,1,0,100,0);if(n.walkers[0].direction==-1)reversed=true;}assert(reversed);
 n.reset();n.update({p},40,1,0,1);n.walkers[0].phase=0;auto g1=length(n.body(n.walkers[0],100,100));for(int i=0;i<4;++i)n.advance(.25,0,1,0,0,0);auto g2=length(n.body(n.walkers[0],100,100));assert(close(g1,100)&&close(g2,180));
 auto taper=taperSections({{0,0},{10,0},{10,10}},12);assert(taper.size()==12);double total=0;for(size_t i=0;i<taper.size();++i){total+=length(taper[i].points);if(i)assert(taper[i].fraction>taper[i-1].fraction);}assert(close(total,20));
 // Scale-independent travel and length.
 Path half;half.build({{0,0},{50,0},{50,50},{0,50}});n.reset();n.update({half},20,1,0,.5);n.advance(.25,500,1,0,0,0);assert(close(n.walkers[0].head,62.5));assert(close(length(n.body(n.walkers[0],120,0)),60));
 // Empty, duplicate vertices and degenerate contour.
 Path empty;empty.build({{0,0},{0,0}});n.update({empty},40,16,100,1);assert(n.walkers.empty());
 // Stress moving paths, simultaneous branch/reversal/grow/count adjustments.
 n.reset();for(int i=0;i<500;++i){double shift=std::sin(i*.05)*3;Path a,b;a.build({{shift,0},{100+shift,0},{100+shift,100},{shift,100}});b.build({{shift,4},{100+shift,4},{100+shift,80},{shift,80}});int count=1+i%16;n.update({a,b},40,count,100,1);n.advance(.05,500,count,10,80,100);assert(n.walkers.size()>=size_t(count)&&n.walkers.size()<=size_t(count*2));for(auto& w:n.walkers){auto pts=n.body(w,1000,100);assert(w.path<n.paths.size());assert(!pts.empty());for(auto pt:pts)assert(std::isfinite(pt.x)&&std::isfinite(pt.y));}}
 std::cout<<"WORM network geometry, COUNT, CONNECT, BRANCH, RANDOM, GROW, TAPER, scaling, dynamic contours: OK\n";
}

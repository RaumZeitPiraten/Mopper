#include "pm_video_texture_ring.h"
#include <cassert>
#include <set>
#include <map>
#include <iostream>
struct Image {int y=0,u=0,v=0,w=0,h=0;bool yuv=false;};
int main(){
 using namespace pm_video;
 for(unsigned count:{2u,3u}){
  TextureRing<Image,int> ring;Image a{1,2,3,720,720,true};int next=0;
  std::map<int,FenceState> fences;std::set<int> freed;
  auto ready=[&](int f){return fences.at(f);};
  auto retire=[&](){fences[++next]=FenceState::Busy;return next;};
  auto release=[&](int f){assert(fences.erase(f)==1);};
  auto rotate=[&](){return ring.rotate(a,count,ready,retire,release);};
  assert(rotate()==RingResult::Rotate && a.y==0);a={4,5,6,1280,720,true};
  if(count==3){assert(rotate()==RingResult::Rotate && a.y==0);a={7,8,9,1920,1080,true};}
  int current=a.y;assert(rotate()==RingResult::Busy && a.y==current);
  fences[1]=FenceState::Ready;assert(rotate()==RingResult::Rotate);
  assert(a.y==1 && a.u==2 && a.v==3 && a.w==720 && a.h==720 && a.yuv);
  for(auto& x:fences)x.second=FenceState::Failed;
  assert(rotate()==RingResult::Failed && ring.disabled && a.y==1);
  ring.clear([&](Image& i){if(i.y)assert(freed.insert(i.y).second);},release);
  assert(fences.empty() && freed.size()==count-1 && !freed.count(a.y));
 }
 TextureRing<Image,int> fail;Image a{1,2,3,720,720,true};
 assert(fail.rotate(a,3,[](int){return FenceState::Ready;},[](){return 0;},[](int){})==RingResult::Failed);
 assert(a.y==1 && fail.disabled);
 std::cout<<"Texture ring: double/triple rotation, busy, failed fence, metadata and cleanup OK\n";
}

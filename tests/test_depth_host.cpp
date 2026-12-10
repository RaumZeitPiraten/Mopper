#include "pm_depth_host.h"
#include <cassert>
#include <iostream>
#include <thread>
#include <chrono>
int main(){
 assert(pm_depth_host::available());
 auto a=pm_depth_host::acquire(42,"camera:/dev/video0"),b=pm_depth_host::acquire(42,"camera:/dev/video0");
 assert(a==b&&a->state);
 std::vector<uint8_t> pix={0,0,0,255,85,85,85,255,170,170,170,255,255,255,255,255};
 auto s=depth::defaults();s.enabled=1;s.view=2;s.low=.3;s.high=.7;PMDepthOutput out{};
 assert(a->process(pix.data(),4,1,false,1,1,s,out));
 auto revision=out.revision;assert(out.rgba[3]==0&&out.rgba[7]==255&&out.rgba[11]==255&&out.rgba[15]==0);
 assert(b->process(pix.data(),4,1,false,1,1,s,out)&&out.revision==revision);
 s.low=.9f;s.high=1;
 assert(a->process(pix.data(),4,1,false,1,1,s,out)&&out.revision>revision&&out.rgba[15]==255&&out.rgba[3]==0);
 s.mode=1;assert(!a->process(pix.data(),4,1,false,1,1,s,out));
 // Test transport with a synthetic prediction worker, not the actual model.
 for(int i=0;i<500;i++){
  std::this_thread::sleep_for(std::chrono::milliseconds(10));
  if(a->process(pix.data(),4,1,false,1,1,s,out)){
   assert(out.rgba[3]==0&&out.rgba[15]==255);
   s.mode=0;assert(a->process(pix.data(),4,1,false,1,1,s,out));std::cout<<"Host ABI, clone sharing, range updates, worker IPC and mode switch OK\n";return 0;
  }
 }
 return 1;
}

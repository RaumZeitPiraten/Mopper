// Standalone test: g++ -std=c++17 -O2 -pthread -I. tests/test_pm_video_mailbox.cpp -o /tmp/pm-video-test && /tmp/pm-video-test
#include "pm_video_frame_share.h"
#include <cassert>
#include <thread>
#include <atomic>
#include <iostream>
int main() {
    assert(pm_video::needs_texture_allocation(false,0,0,false,640,480,true));
    assert(pm_video::needs_texture_allocation(true,640,480,false,640,480,true));
    assert(pm_video::needs_texture_allocation(true,640,480,true,1280,720,true));
    assert(!pm_video::needs_texture_allocation(true,640,480,true,640,480,true));
    pm_video::Mailbox mailbox;
    assert(!mailbox.snapshot());
    mailbox.publish(4,2,true,std::vector<uint8_t>{10,20,30,40});
    auto old=mailbox.snapshot();
    assert(old && old->serial==1 && old->isYUV && old->pixels[0]==10);
    mailbox.publish(8,8,false,std::vector<uint8_t>{99});
    auto now=mailbox.snapshot();
    assert(now && now->serial==2 && now->width==8 && now->pixels[0]==99);
    assert(old->width==4 && old->pixels[0]==10);  // immutable prior frame survives
    std::atomic<bool> done{false};
    std::thread producer([&]{
        for(int i=0;i<10000;i++) {
            mailbox.publish(8,8,false,std::vector<uint8_t>(32,static_cast<uint8_t>(i)));
        }
        done=true;
    });
    std::uint64_t last=0;
    while(!done) {
        auto item=mailbox.snapshot();
        assert(item && item->serial>=last);
        last=item->serial;
        if(item->pixels.size()==32) {
            const uint8_t v=item->pixels[0];
            for(auto x:item->pixels) assert(x==v);
        }
    }
    producer.join();
    assert(mailbox.snapshot()->serial==10002);
    std::cout<<"pm_video::Mailbox: PASS\n";
}

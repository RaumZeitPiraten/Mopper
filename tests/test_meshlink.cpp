#include "../pm_meshlink.h"
#include <cassert>
#include <vector>
int main(){
    using namespace pm_meshlink;
    Parser parser;
    Routing r;r.instance=1;
    Packet p{};
    std::vector<Packet> got;
    uint32_t time=0;
    auto feed=[&](const std::string& s){for(char c:s)if(parser.feed(c,time++,p))got.push_back(p);};
    const std::string tail="val1 40\r\nval2 0\r\nval3 255\r\nval4 0\r\nval5 0\r\nval6 255\r\n";
    feed("triggerID 7\r\nfunctionID 70\r\n"+tail);
    assert(got.size()==1 && (got[0]==Packet{7,70,40,0,255,0,0,255}));
    assert(!r.accepts(got[0])&&fade(got[0])==40&&strength(got[0])==40);
    feed("\r\ntriggerID 2\nfunctionID 0\n"+tail);
    assert(got.size()==2 && r.accepts(p)&&fade(p)==0&&strength(p)==255);
    feed("triggerID 30\nfunctionID 52\n"+tail);
    assert(got.size()==3 && r.accepts(p)&&fade(p)==0&&strength(p)==255);
    feed("triggerID 0\nfunctionID 52\n"+tail);
    assert(got.size()==4&&!r.accepts(p));
    feed("triggerID 1\nfunctionID 21\n"+tail);
    assert(got.size()==5&&!r.accepts(p));
    feed("triggerID 31\nfunctionID 70\n"+tail);
    assert(got.size()==6&&!r.accepts(p));
    feed("triggerID 1\nfunctionID 256\n"+tail);
    feed("triggerID 1\nfunctionID 70\nval1 0\nval3 0\n"+tail);
    feed("triggerID 1\nfunctionID 70\n"+std::string(100,'x')+"\n"+tail);
    feed("  triggerID 1\n  functionID 70\n"+tail);
    feed("triggerID 1\nfunctionID 70\n");time+=2500;feed(tail);
    feed("triggerID 1\nfunctionID 70\n"+std::string("val1 0\0\n",8)+tail);
    feed("triggerID 1\nfunctionID 70\n\n"+tail);
    assert(got.size()==6);
    feed("triggerID 1\nfunctionID 70\ntriggerID 9\nfunctionID 0\n"+tail);
    assert(got.size()==7&&p[0]==9&&p[1]==0);
    for(int n=1;n<=10;++n){
        Routing a;a.instance=n;
        assert(a.send_fn()==70+2*(n-1));
        assert(a.send_fn(target_global)==0);
        for(int m=1;m<=10;++m){
            Routing b;b.instance=m;
            Packet directed{7,uint8_t(a.send_fn(target_first+m-1)),40,0,0,0,0,0};
            assert(b.accepts(directed));
            assert(a.accepts(directed)==(n==m));
            Packet event{7,uint8_t(b.send_fn()),0,0,0,0,0,0};
            assert(!a.accepts(event));
            a.other_events=true;assert(a.accepts(event)==(n!=m));a.other_events=false;
            directed[0]=0;assert(!b.accepts(directed));
        }
        a.global=false;a.mic=false;
        assert(!a.accepts(Packet{7,0,0,0,0,0,0,0}));
        assert(!a.accepts(Packet{7,51,0,0,0,0,0,0}));
        a.default_target=target_global;
        assert(a.send_fn()==0&&a.send_fn(target_event)==tx_fn(n));
    }
    for(int id=0;id<256;++id)for(int fn=0;fn<256;++fn)
        assert(video_accepts(Packet{uint8_t(id),uint8_t(fn),255,9,8,7,6,5})==(id>=1&&id<=30));
    assert(encode(7,70)=="7,70,0,0,0,0,0,0\n");
    assert(encode(7,0)=="7,0,0,0,0,0,0,0\n");
}

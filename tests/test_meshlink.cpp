#include "../pm_meshlink.h"
#include <cassert>
#include <vector>
int main(){
    using namespace pm_meshlink;
    Parser parser;
    Routing r;
    Packet p{};
    std::vector<Packet> got;
    uint32_t time=0;
    auto feed=[&](const std::string& s){for(char c:s)if(parser.feed(c,time++,p))got.push_back(p);};
    const std::string tail="val1 40\r\nval2 0\r\nval3 255\r\nval4 0\r\nval5 0\r\nval6 255\r\n";
    feed("triggerID 7\r\nfunctionID 70\r\n"+tail);
    assert(got.size()==1 && (got[0]==Packet{7,70,40,0,255,0,0,255}));
    assert(r.accepts(got[0])&&fade(got[0])==40&&strength(got[0])==40);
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
    assert(r.send_fn()==70 && r.send_fn(target_global)==0);
    for(int n=2;n<=11;++n)assert(load_target(n)==target_event);
    for(int fn=71;fn<=89;++fn){
        Packet reply{7,uint8_t(fn)};
        assert(!video_accepts(reply)&&!r.accepts(reply));
    }
    for(int fn=31;fn<=34;++fn)assert(!video_accepts(Packet{7,uint8_t(fn)}));
    assert(video_accepts(Packet{7,70})&&video_accepts(Packet{7,0}));
    r.global=r.mic=false;
    assert(!r.accepts(Packet{7,0})&&!r.accepts(Packet{7,51}));
    VideoReplies v;
    v.update((1u<<7)|(1u<<30));
    v.query(0,100);
    assert(!v.take(101)&&v.take(220)==7&&v.take(580)==30&&!v.take(600));
    v.query(8,610);assert(!v.take(620));
    v.query(7,630);assert(v.take(630)==7);
    v.query(0,640);v.update(0);assert(!v.take(1500));
    assert(encode(7,71)=="7,71,0,0,0,0,0,0\n");
    assert(encode(7,70)=="7,70,0,0,0,0,0,0\n");
    assert(encode(7,0)=="7,0,0,0,0,0,0,0\n");
}

#pragma once
#include <array>
#include <cstdint>
#include <cstdio>
namespace pm_esp {
enum class Kind { Rx, TxPending, TxQueued, TxUsb, TxError };
struct Event { Kind kind=Kind::Rx; int id=0,value=0; uint32_t tick=0; int function=-1; };
// Called with the existing serial mutex held; snapshots copy five rows and the latest event per direction.
struct Traffic {
    uint64_t rx=0,tx=0,errors=0;
    unsigned next=0,count=0;
    std::array<Event,5> rows{};
    Event lastRx{},lastTx{}; // Independent of the bounded history. Check rx for presence, since syncALL uses ID 0.
    void add(Kind kind,int id,int value,uint32_t tick,int function=-1,bool allPackets=false){
        if(kind==Kind::Rx && allPackets){if(id<0||id>255)return;}
        else if(id<1||id>30)return;
        (kind==Kind::Rx?lastRx:lastTx)={kind,id,value,tick,function};
        if(kind==Kind::Rx)++rx;else if(kind==Kind::TxQueued||kind==Kind::TxUsb)++tx;else if(kind==Kind::TxError)++errors;
        if(kind==Kind::TxQueued || kind==Kind::TxUsb || kind==Kind::TxError){
            // Complete oldest matching pending row, if it is still in view.
            for(unsigned i=count;i>0;--i){
                auto& e=rows[(next+rows.size()-i)%rows.size()];
                if(e.kind==Kind::TxPending && e.id==id && (function<0||e.function==function)){e={kind,id,value,tick,function};return;}
            }
        }
        rows[next]={kind,id,value,tick,function};next=(next+1)%rows.size();
        if(count<rows.size())++count;
    }
    Event recent(unsigned i) const {return rows[(next+rows.size()-1-i)%rows.size()];}
    bool ack(const char* line,uint32_t tick){
        int id=0;char extra=0;
        if(std::sscanf(line,"TX_QUEUED %d %c",&id,&extra)==1){add(Kind::TxQueued,id,0,tick);return true;}
        if(std::sscanf(line,"TX_ERROR %d %c",&id,&extra)==1){add(Kind::TxError,id,0,tick);return true;}
        return false;
    }
};
}

#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <string_view>

namespace pm_meshlink {
constexpr int event_fn=70, video_fn=71, query_fn=31;
constexpr int target_default=-1, target_event=0, target_global=1;
using Packet=std::array<uint8_t,8>;
inline bool video_accepts(const Packet& p){
    // Preserve ID-only video triggers except discovery, replies and retired routes.
    const int fn=p[1];
    return p[0]>=1 && p[0]<=30 && !(fn>=31&&fn<=34) && !(fn>=video_fn&&fn<=89);
}
inline bool valid_target(int n){return n>=target_default&&n<=target_global;}
inline int load_target(int n){
    if(n>=2&&n<=11)return target_event;
    return valid_target(n)?n:target_default;
}
struct Routing {
    bool global=true,mic=true;
    int default_target=target_event;
    int send_fn(int target=target_default) const {
        if(target==target_default)target=default_target;
        return target==target_global?0:event_fn;
    }
    bool accepts(const Packet& p) const {
        if(p[0]<1||p[0]>30)return false;
        int fn=p[1];
        return fn==event_fn || (fn==0&&global) || (fn>=50&&fn<=52&&mic);
    }
};
inline std::string target_label(int target){
    if(target==target_default)return "STANDARD";
    return target==target_global?"GLOBAL":"MOPPER 70";
}
// Access under the serial queue mutex. One pending reply per distinct ID.
struct VideoReplies {
    uint32_t assigned=0, pending=0;
    std::array<uint32_t,31> due{};
    void update(uint32_t mask){
        assigned=mask&0x7ffffffeu;
        pending&=assigned;
    }
    void query(int id,uint32_t now){
        if(id<0||id>30)return;
        uint32_t bits=id?(assigned&(1u<<id)):assigned;
        for(int i=1;i<=30;++i)if(bits&(1u<<i)){
            if(id||!(pending&(1u<<i)))due[i]=now+(id?0:12+15*i);
        }
        pending|=bits;
    }
    int take(uint32_t now){
        if(pending)for(int i=1;i<=30;++i)
            if((pending&(1u<<i))&&int32_t(now-due[i])>=0){
                pending&=~(1u<<i);
                return i;
            }
        return 0;
    }
};
inline int fade(const Packet& p){return p[1]==event_fn?p[2]:0;}
inline int strength(const Packet& p){return fade(p)>0?fade(p):255;}
inline std::string encode(int id,int function){
    return std::to_string(id)+","+std::to_string(function)+",0,0,0,0,0,0\n";
}
class Parser {
    inline static constexpr std::array<std::string_view,8> fields={
        "triggerID ","functionID ","val1 ","val2 ","val3 ","val4 ","val5 ","val6 "};
    Packet packet{};
    std::string line;
    unsigned field=0;
    bool discard=false;
    uint32_t last=0;
    static bool value(std::string_view s,std::string_view prefix,uint8_t& out){
        if(s.substr(0,prefix.size())!=prefix)return false;
        s.remove_prefix(prefix.size());
        if(s.empty()||s.size()>3)return false;
        unsigned n=0;
        for(char c:s){if(c<'0'||c>'9')return false;n=n*10+unsigned(c-'0');}
        if(n>255)return false;
        out=uint8_t(n);return true;
    }
public:
    bool feed(char c,uint32_t now,Packet& out){
        if((field||!line.empty()||discard) && now-last>=2000u){
            field=0;line.clear();discard=false;
        }
        last=now;
        if(c!='\n'){
            if(!discard){
                if(line.size()>=96 || (static_cast<unsigned char>(c)<32 && c!='\r')){
                    line.clear();discard=true;field=0;
                }else line+=c;
            }
            return false;
        }
        if(discard){discard=false;line.clear();field=0;return false;}
        if(!line.empty()&&line.back()=='\r')line.pop_back();
        bool complete=false;
        if(!line.empty()){
            uint8_t n=0;
            if(value(line,fields[0],n)){packet[0]=n;field=1;}
            else if(field && value(line,fields[field],n)){
                packet[field++]=n;
                if(field==8){out=packet;field=0;complete=true;}
            }else field=0;
        }else field=0;
        line.clear();return complete;
    }
};
}

#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <string_view>

namespace pm_meshlink {
constexpr int first_fn=70, instance_count=10, last_fn=89;
constexpr int target_default=-1, target_event=0, target_global=1, target_first=2, target_last=11;
using Packet=std::array<uint8_t,8>;
inline bool video_accepts(const Packet& p){return p[0]>=1 && p[0]<=30;}
inline bool valid_instance(int n){return n>=1&&n<=instance_count;}
inline bool valid_target(int n){return n>=target_default&&n<=target_last;}
inline int tx_fn(int n){return first_fn+2*(n-1);}
inline int rx_fn(int n){return tx_fn(n)+1;}
inline bool mopper_fn(int fn){return fn>=first_fn&&fn<=last_fn;}
struct Routing {
    int instance=1;
    bool global=true,mic=true,other_events=false;
    int default_target=target_event;
    int send_fn(int target=target_default) const {
        if(target==target_default)target=default_target;
        if(target==target_global)return 0;
        if(target>=target_first&&target<=target_last)return rx_fn(target-target_first+1);
        return tx_fn(instance);
    }
    bool accepts(const Packet& p) const {
        if(p[0]<1||p[0]>30)return false; // ID0 reserved for future commands/status
        int fn=p[1];
        if(fn==0)return global;
        if(fn>=50&&fn<=52)return mic;
        if(fn==rx_fn(instance))return true;
        return other_events&&mopper_fn(fn)&&fn%2==0&&fn!=tx_fn(instance);
    }
};
inline std::string target_label(int target){
    if(target==target_default)return "STANDARD";
    if(target==target_event)return "EIGENES EVENT";
    if(target==target_global)return "GLOBAL";
    return "MOPPER "+std::to_string(target-target_first+1);
}
// FN0/FN50..52 carry no MOPPER fade override. MIC val1 is a bitmask.
inline int fade(const Packet& p){return mopper_fn(p[1])?p[2]:0;}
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

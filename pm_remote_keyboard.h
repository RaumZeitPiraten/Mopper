#pragma once
#include <cstdint>
#include <istream>
#include <string>
#include <string_view>
namespace pm_remote_keys {
struct Stroke {std::string key;bool shift=false,ctrl=false;uint32_t output=0;};
inline bool allowed(std::string_view k,bool shift,bool ctrl){
    if(ctrl)return k=="z" || (k=="s"&&!shift);
    if(k=="r"&&shift)return false; // no mass reset from a shortcut in a web page
    constexpr std::string_view keys[]={"space","x","e","tab","left","right","up","down",
        "0","1","2","3","4","5","6","7","8","9","v","r","k","g","z","m","t","s","c",
        "b","f","n","h","return","pageup","pagedown","plus","minus","equals","comma",
        "period","lbracket","rbracket","f3","f4","f5","f7","f8","f9","f10","f11"};
    for(auto key:keys)if(k==key)return true;
    return false;
}
inline bool parse(std::istream& in,Stroke& out){
    std::string key,extra;int shift=-1,ctrl=-1;uint64_t output=0;
    if(!(in>>key>>shift>>ctrl>>output)||(in>>extra)||shift<0||shift>1||ctrl<0||ctrl>1||
       output>UINT32_MAX||!allowed(key,shift!=0,ctrl!=0))return false;
    out={key,shift!=0,ctrl!=0,uint32_t(output)};return true;
}
}

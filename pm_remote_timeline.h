#pragma once
#include "pm_timeline_triggers.h"
#include "pm_meshlink.h"
#include <sstream>
#include <iomanip>
#include <functional>
namespace pm_tl {
inline std::string marker_revision(const Track& t){
    std::ostringstream s;s<<std::setprecision(17);
    for(const auto& m:t.markers)s<<m.id<<':'<<m.sec<<':'<<m.local<<':'<<m.radio<<':'<<m.target<<';';
    return std::to_string(std::hash<std::string>{}(s.str()));
}
inline bool marker_command(Track& t,std::istream& in,double duration){
    std::string revision,op,extra;int index=-1;
    if(!(in>>revision>>op>>index)||revision!=marker_revision(t))return false;
    if(op=="del"){
        if((in>>extra)||index<0||index>=int(t.markers.size()))return false;
        t.markers.erase(t.markers.begin()+index);return true;
    }
    Marker m;int local=-1,radio=-1;
    if(!(in>>m.id>>m.sec>>local>>radio>>m.target)||(in>>extra)||m.id<1||m.id>30||
       !std::isfinite(m.sec)||m.sec<0||m.sec>86400||!pm_meshlink::valid_target(m.target)||
       (local!=0&&local!=1)||(radio!=0&&radio!=1))return false;
    if(op=="add"){
        if(index!=-1||t.markers.size()>=128||m.sec>duration+.001)return false;
        m.sec=std::min(m.sec,duration);
        m.local=local!=0;m.radio=radio!=0;t.markers.push_back(m);return true;
    }
    if(op!="set"||index<0||index>=int(t.markers.size()))return false;
    // Out-of-range markers from an older, longer clip may still be edited.
    if(m.sec>duration+.001 && std::abs(m.sec-t.markers[index].sec)>.001)return false;
    if(m.sec<=duration+.001)m.sec=std::min(m.sec,duration);
    m.local=local!=0;m.radio=radio!=0;t.markers[index]=m;return true;
}
}

#pragma once
#include <algorithm>
#include <cmath>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
namespace pm_plugin_controls {
struct Control {
    std::string id,label,group,kind,unit;
    double lo=0,hi=1,step=1,initial=0;
    std::vector<std::string> choices;
    bool toggle()const{return kind=="bool";}
    double snap(double v)const{
        if(!std::isfinite(v))return initial;
        v=std::clamp(v,lo,hi);
        return std::clamp(lo+std::round((v-lo)/step)*step,lo,hi);
    }
};
inline bool valid_id(const std::string& id){
    return !id.empty() && id.size()<=48 && id[0]>='a' && id[0]<='z' &&
        id.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789-")==std::string::npos;
}
inline bool num(const std::string& s,double& v){
    std::istringstream in(s);char x;
    return (in>>v) && !(in>>x) && std::isfinite(v) && std::abs(v)<=1e7;
}
inline std::vector<Control> read(std::istream& in){
    std::vector<Control> result;std::string line;
    if(!std::getline(in,line)||line!="mapper-controls-v1")return {};
    std::map<std::string,int> groups;
    while(std::getline(in,line)){
        if(line.size()>1024 || result.size()>=56)return {};
        std::vector<std::string> p;std::istringstream row(line);std::string field;
        while(std::getline(row,field,'|'))p.push_back(field);
        if(p.size()<9 || !valid_id(p[0]) || p[1].empty() || p[2].empty() ||
           std::any_of(result.begin(),result.end(),[&](const Control& c){return c.id==p[0];}))return {};
        Control c;c.id=p[0];c.label=p[1];c.group=p[2];c.kind=p[3];c.unit=p[8]=="-"?"":p[8];
        if(!num(p[4],c.lo)||!num(p[5],c.hi)||!num(p[6],c.step)||!num(p[7],c.initial)||
           !(c.hi>c.lo && c.step>0 && c.step<=c.hi-c.lo && c.initial>=c.lo && c.initial<=c.hi))return {};
        if(c.kind!="int" && c.kind!="float" && c.kind!="bool" && c.kind!="choice")return {};
        c.choices.assign(p.begin()+9,p.end());
        if(c.kind=="choice" && (c.choices.size()<2 || c.choices.size()>12 || c.lo!=0 || c.hi!=double(c.choices.size()-1) || c.step!=1))return {};
        if(c.kind!="choice" && !c.choices.empty())return {};
        if(c.toggle() && (c.lo!=0 || c.hi!=1 || c.step!=1))return {};
        if(++groups[c.group]>7 || groups.size()>8)return {};
        result.push_back(std::move(c));
    }
    return result;
}
inline std::string value_text(const Control& c,double v){
    if(c.kind=="choice" && !c.choices.empty())return c.choices[size_t(std::clamp(int(std::lround(v)),0,int(c.choices.size()-1)))];
    std::ostringstream out;out<<c.snap(v);if(!c.unit.empty())out<<" "<<c.unit;return out.str();
}
}

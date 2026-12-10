#pragma once
#include <set>
#include <cstddef>
#include <vector>
// A real display can host only one projection window. The editor reserves its
// screen even when projection is off. Invalid saved indices are never remapped.
namespace pm_outputs {
struct Slot { int display; bool editor, enabled; };
inline std::vector<bool> live(const std::vector<Slot>& slots,int displays){
    std::set<int> used;
    std::vector<bool> result(slots.size(),false);
    for(std::size_t i=0;i<slots.size();++i)
        if(slots[i].editor && slots[i].display>=0 && slots[i].display<displays){
            used.insert(slots[i].display);result[i]=slots[i].enabled;
        }
    for(std::size_t i=0;i<slots.size();++i)
        if(!slots[i].editor && slots[i].enabled && slots[i].display>=0 && slots[i].display<displays
           && used.insert(slots[i].display).second)result[i]=true;
    return result;
}
}

#pragma once
#include <cstdio>
namespace pm_video {
// The mapper uses desktop compatibility GL. ARB_sync has the same entry points
// and semantics as core GL 3.2, even on earlier desktop GL versions.
inline bool desktop_sync_supported(const char* version, bool arbSync) {
    int major=0,minor=0;
    if(!version || std::sscanf(version,"%d.%d",&major,&minor)!=2 || major<1 || minor<0)return false;
    return major>3 || (major==3 && minor>=2) || arbSync;
}
}

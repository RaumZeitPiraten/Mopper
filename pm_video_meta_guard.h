#pragma once
#include <cstdint>
#include <cstddef>
#include <limits>
namespace pm_video {
enum class MetaAction { Match, Padded, Drop };
// Only small positive padding around the same-format visible image may
// be normalized. Larger differences could be stale caps or a new format.
inline MetaAction meta_action(int w,int h,unsigned mw,unsigned mh,
                              bool sameFormat,bool samePlanes,bool zeroCropOrigin) {
    if(w<=0 || h<=0 || w>16384 || h>16384 || !sameFormat || !samePlanes)
        return MetaAction::Drop;
    if(mw==unsigned(w) && mh==unsigned(h))return MetaAction::Match;
    if(!zeroCropOrigin || mw<unsigned(w) || mh<unsigned(h) ||
       mw-unsigned(w)>64 || mh-unsigned(h)>64 || mw>16384 || mh>16384)
        return MetaAction::Drop;
    return MetaAction::Padded;
}
// Validate the entire visible byte span before any row copy, including
// negative strides. Compare integer addresses without subtracting unrelated
// pointers; the caller has already mapped the corresponding GstMemory.
inline bool plane_in_map(const void* ptr,int stride,int rowBytes,int rows,
                         const void* base,size_t size){
    if(!ptr || !base || !stride || rowBytes<=0 || rows<=0)return false;
    const auto p=reinterpret_cast<uintptr_t>(ptr), b=reinterpret_cast<uintptr_t>(base);
    if(p<b || p-b>size)return false;
    const uint64_t pitch=stride<0?uint64_t(-int64_t(stride)):uint64_t(stride);
    if(pitch<uint64_t(rowBytes))return false;
    const uint64_t span=pitch*uint64_t(rows-1);
    const uint64_t offset=p-b;
    if(stride<0)return span<=offset && uint64_t(rowBytes)<=size-offset;
    return span<=size-offset && uint64_t(rowBytes)<=size-offset-span;
}
}

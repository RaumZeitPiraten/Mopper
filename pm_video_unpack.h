// MAPPER 1.3.16: row-wise copy into tightly packed video planes.
// Kept independent from GStreamer so padding rules can be unit-tested.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
namespace pm_video {
inline bool copy_plane_tight(uint8_t* dst, const uint8_t* src,
                             int srcStride, int visibleBytes, int rows) {
    if (!dst || !src || srcStride == 0 || visibleBytes <= 0 || rows <= 0) return false;
    // gst_video_frame_map() guarantees mapped pixel storage.  A negative stride
    // is valid for bottom-up formats when src is already the first visible row.
    long long absStride = srcStride < 0 ? -static_cast<long long>(srcStride)
                                         : static_cast<long long>(srcStride);
    if (absStride < visibleBytes) return false;
    if (static_cast<size_t>(visibleBytes) > std::numeric_limits<size_t>::max() / static_cast<size_t>(rows)) return false;
    for (int y = 0; y < rows; ++y)
        std::memcpy(dst + static_cast<size_t>(y) * visibleBytes,
                    src + static_cast<ptrdiff_t>(y) * srcStride,
                    static_cast<size_t>(visibleBytes));
    return true;
}
}

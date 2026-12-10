#pragma once
// MAPPER 1.4.2: one immutable decoded frame per media source.
// The decoding thread publishes an owned vector; projector threads take a
// shared_ptr snapshot without copying the video bytes or holding the decoder
// mutex during OpenGL uploads. Historical frames are freed when readers end.
#include <cstdint>
#include <memory>
#include <mutex>
#include <utility>
#include <vector>

namespace pm_video {
struct Frame {
    int width=0;
    int height=0;
    bool isYUV=false;
    std::uint64_t serial=0;
    std::vector<std::uint8_t> pixels;
};
// Texture storage is reused unless format, size or texture object changed.
inline bool needs_texture_allocation(bool textureExists,int previousW,int previousH,
                                     bool previousYuv,int w,int h,bool isYuv) {
    return !textureExists || previousW!=w || previousH!=h || previousYuv!=isYuv;
}
class Mailbox {
public:
    void publish(int width,int height,bool isYUV,std::vector<std::uint8_t>&& pixels) {
        auto fresh=std::make_shared<Frame>();
        fresh->width=width;
        fresh->height=height;
        fresh->isYUV=isYUV;
        fresh->pixels=std::move(pixels);
        std::lock_guard<std::mutex> lock(mutex_);
        fresh->serial=++serial_;
        current_=std::move(fresh);
    }
    std::shared_ptr<const Frame> snapshot() const {
        std::lock_guard<std::mutex> lock(mutex_);
        return current_;
    }
private:
    mutable std::mutex mutex_;
    std::shared_ptr<const Frame> current_;
    std::uint64_t serial_=0;
};
}  // namespace pm_video

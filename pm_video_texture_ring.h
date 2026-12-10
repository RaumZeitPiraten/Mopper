#pragma once
#include <array>
#include <utility>
namespace pm_video {
// The current texture set is exposed via Layer's legacy fields. The other
// slots own retired textures and fences, all in the same GL context.
enum class FenceState { Ready, Busy, Failed };
enum class RingResult { Rotate, Busy, Failed };
template<class Texture, class Fence> struct TextureRing {
    struct Slot { Texture image{}; Fence fence{}; };
    std::array<Slot,2> spare{};
    unsigned next=0;
    bool disabled=false;
    template<class Ready, class Retire, class Release>
    RingResult rotate(Texture& active, unsigned slotCount, Ready ready, Retire retire, Release release) {
        if(disabled || slotCount<2 || slotCount>3)return RingResult::Failed;
        const unsigned n=slotCount-1;
        for(unsigned i=0;i<n;++i){
            const unsigned idx=(next+i)%n;
            Slot& s=spare[idx];
            if(s.fence){
                const auto status=ready(s.fence);
                if(status==FenceState::Busy)continue;
                if(status==FenceState::Failed){disabled=true;return RingResult::Failed;}
            }
            Fence retired=retire();
            if(!retired){disabled=true;return RingResult::Failed;}
            if(s.fence)release(s.fence);
            std::swap(active,s.image);
            s.fence=retired;
            next=(idx+1)%n;
            return RingResult::Rotate;
        }
        return RingResult::Busy;
    }
    template<class DeleteTexture, class Release>
    void clear(DeleteTexture del, Release release){
        for(auto& s:spare){if(s.fence)release(s.fence);del(s.image);s=Slot{};}
        next=0;disabled=false;
    }
};
}

#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdio>
namespace pm_video {
// Experimental desktop GL PBO upload. Single owning context, no persistent
// mapping or fences. glBufferData replaces storage; GL preserves queued reads.
// All calls (including release) must run on the owning current context.
struct VideoPbo {
    using Enum=unsigned; using UInt=unsigned;
    static constexpr Enum target=0x88EC, binding=0x88EF, streamDraw=0x88E0;
    void (*gen)(int,UInt*)=nullptr;
    void (*bind)(Enum,UInt)=nullptr;
    void (*data)(Enum,std::ptrdiff_t,const void*,Enum)=nullptr;
    void (*del)(int,const UInt*)=nullptr;
    void (*getInt)(Enum,int*)=nullptr;
    Enum (*error)()=nullptr;
    UInt id=0; bool active=false, failed=false;
    template<class Loader> bool load(Loader proc){
        gen=reinterpret_cast<decltype(gen)>(proc("glGenBuffers"));
        bind=reinterpret_cast<decltype(bind)>(proc("glBindBuffer"));
        data=reinterpret_cast<decltype(data)>(proc("glBufferData"));
        del=reinterpret_cast<decltype(del)>(proc("glDeleteBuffers"));
        getInt=reinterpret_cast<decltype(getInt)>(proc("glGetIntegerv"));
        error=reinterpret_cast<decltype(error)>(proc("glGetError"));
        return gen&&bind&&data&&del&&getInt&&error;
    }
    bool begin(const void* pixels,size_t bytes){
        if(failed||active||!gen||!bind||!data||!del||!getInt||!error||!pixels||!bytes)return false;
        int previous=0;getInt(binding,&previous);
        if(previous!=0)return false; // never take over a foreign buffer
        if(error()!=0){failed=true;return false;}
        if(!id)gen(1,&id);
        if(!id){failed=true;return false;}
        bind(target,id);
        data(target,static_cast<std::ptrdiff_t>(bytes),pixels,streamDraw);
        if(error()!=0){bind(target,0);failed=true;return false;}
        active=true;return true;
    }
    const void* address(const uint8_t* pixels,size_t offset) const {
        return active?reinterpret_cast<const void*>(static_cast<std::uintptr_t>(offset)):pixels+offset;
    }
    bool finish(){
        if(!active)return true;
        const auto e=error();bind(target,0);active=false;
        if(e!=0){failed=true;return false;}
        return true;
    }
    void release(){if(active)finish();if(id&&del)del(1,&id);id=0;}
};
}

#include "pm_video_texture_ring.h"
#include "pm_video_sync_caps.h"
#include <cassert>
#include <iostream>
#include <vector>
#include <dlfcn.h>
using UInt=unsigned;using Int=int;using Enum=unsigned;using Fence=void*;
template<class F> F sym(void* lib,const char* s){auto p=reinterpret_cast<F>(dlsym(lib,s));assert(p);return p;}
struct Image {UInt tex[3]{};int w=0,h=0;};
int main(){
 void* lib=dlopen("libSDL2-2.0.so.0",RTLD_NOW|RTLD_GLOBAL);assert(lib);
 auto init=sym<int(*)(UInt)>(lib,"SDL_Init");assert(init(0x20)==0);
 auto attr=sym<int(*)(int,int)>(lib,"SDL_GL_SetAttribute");attr(17,2);attr(18,1);attr(21,2);
 auto window=sym<void*(*)(const char*,int,int,int,int,UInt)>(lib,"SDL_CreateWindow")("ring",0,0,128,128,0x2|0x8);assert(window);
 auto context=sym<void*(*)(void*)>(lib,"SDL_GL_CreateContext")(window);assert(context);
 auto proc=sym<void*(*)(const char*)>(lib,"SDL_GL_GetProcAddress");
 #define P(name,...) auto name=reinterpret_cast<__VA_ARGS__>(proc(#name));assert(name)
 P(glGetString,const unsigned char*(*)(Enum)); P(glGenTextures,void(*)(int,UInt*)); P(glBindTexture,void(*)(Enum,UInt)); P(glTexImage2D,void(*)(Enum,int,int,int,int,int,Enum,Enum,const void*)); P(glTexSubImage2D,void(*)(Enum,int,int,int,int,int,Enum,Enum,const void*)); P(glGetTexImage,void(*)(Enum,int,Enum,Enum,void*)); P(glPixelStorei,void(*)(Enum,int)); P(glDeleteTextures,void(*)(int,const UInt*)); P(glFenceSync,Fence(*)(Enum,UInt)); P(glClientWaitSync,Enum(*)(Fence,UInt,unsigned long long)); P(glDeleteSync,void(*)(Fence)); P(glFinish,void(*)()); P(glGetError,Enum(*)());
 std::cout<<"GL "<<glGetString(0x1F02)<<" | "<<glGetString(0x1F01)<<"\n";
 const auto ver=reinterpret_cast<const char*>(glGetString(0x1F02));
 const bool arb=sym<int(*)(const char*)>(lib,"SDL_GL_ExtensionSupported")("GL_ARB_sync")==1;
 std::cout<<"ARB_sync="<<arb<<"\n";
 assert(arb); assert(pm_video::desktop_sync_supported(ver,arb));
 using namespace pm_video;
 for(unsigned count:{2u,3u}){
  TextureRing<Image,Fence> ring;Image a;unsigned rotations=0;
  auto del=[&](Image& i){glDeleteTextures(3,i.tex);};
  auto release=[&](Fence f){glDeleteSync(f);};
  for(int n=0;n<90;++n){
   if(a.tex[0]){auto r=ring.rotate(a,count,[&](Fence f){Enum e=glClientWaitSync(f,1,0);return e==0x911A||e==0x911C?FenceState::Ready:e==0x911B?FenceState::Busy:FenceState::Failed;},[&](){return glFenceSync(0x9117,0);},release);assert(r!=RingResult::Failed);if(r==RingResult::Busy){glFinish();--n;continue;}++rotations;}
   int w=n<45?128:96,h=64;
   glPixelStorei(0x0CF5,1);glPixelStorei(0x0D05,1);
   bool alloc=!a.tex[0]||a.w!=w||a.h!=h;
   if(!a.tex[0])glGenTextures(3,a.tex);
   for(int p=0;p<3;p++){int pw=p?w/2:w,ph=p?h/2:h;std::vector<unsigned char> data(pw*ph,static_cast<unsigned char>((n*7+p*29)%256)),back(data.size());glBindTexture(0x0DE1,a.tex[p]);if(alloc)glTexImage2D(0x0DE1,0,0x1909,pw,ph,0,0x1909,0x1401,data.data());else glTexSubImage2D(0x0DE1,0,0,0,pw,ph,0x1909,0x1401,data.data());glGetTexImage(0x0DE1,0,0x1909,0x1401,back.data());assert(back==data);}
   a.w=w;a.h=h;assert(glGetError()==0);
  }
  glFinish();ring.clear(del,release);del(a);assert(glGetError()==0);std::cout<<count<<" slots: "<<rotations<<" swaps, all Y/U/V readbacks exact, resize and cleanup OK\n";
 }
 sym<void(*)(void*)>(lib,"SDL_GL_DeleteContext")(context);sym<void(*)(void*)>(lib,"SDL_DestroyWindow")(window);sym<void(*)()>(lib,"SDL_Quit")();
}

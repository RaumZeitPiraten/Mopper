#include <algorithm>
#include "pm_video_pbo.h"
#include <cassert>
#include <vector>
#include <iostream>
#include <dlfcn.h>
using UInt=unsigned;using Enum=unsigned;
template<class F> F sym(void* lib,const char* s){auto p=reinterpret_cast<F>(dlsym(lib,s));assert(p);return p;}
int main(){
 void* lib=dlopen("libSDL2-2.0.so.0",RTLD_NOW|RTLD_GLOBAL);assert(lib);
 assert(sym<int(*)(UInt)>(lib,"SDL_Init")(0x20)==0);
 auto attr=sym<int(*)(int,int)>(lib,"SDL_GL_SetAttribute");attr(17,2);attr(18,1);attr(21,2);
 auto window=sym<void*(*)(const char*,int,int,int,int,UInt)>(lib,"SDL_CreateWindow")("pbo",0,0,128,128,0x2|0x8);assert(window);
 auto context=sym<void*(*)(void*)>(lib,"SDL_GL_CreateContext")(window);assert(context);
 auto proc=sym<void*(*)(const char*)>(lib,"SDL_GL_GetProcAddress");
 #define P(name,...) auto name=reinterpret_cast<__VA_ARGS__>(proc(#name));assert(name)
 P(glGetString,const unsigned char*(*)(Enum)); P(glGenTextures,void(*)(int,UInt*)); P(glBindTexture,void(*)(Enum,UInt)); P(glTexImage2D,void(*)(Enum,int,int,int,int,int,Enum,Enum,const void*)); P(glTexSubImage2D,void(*)(Enum,int,int,int,int,int,Enum,Enum,const void*)); P(glGetTexImage,void(*)(Enum,int,Enum,Enum,void*)); P(glPixelStorei,void(*)(Enum,int)); P(glDeleteTextures,void(*)(int,const UInt*));
 // Odd dimensions exercise tight UV ceil and non-aligned offsets.
 pm_video::VideoPbo pbo;assert(pbo.load(proc));
 std::cout<<"GL "<<glGetString(0x1F02)<<" | "<<glGetString(0x1F01)<<"\n";
 UInt tex[3];glGenTextures(3,tex);int oldw=0;std::vector<uint8_t> prev;
 glPixelStorei(0x0CF5,1);glPixelStorei(0x0D05,1);
 for(int n=0;n<120;n++){
  const int w=n<60?127:95,h=65,uw=(w+1)/2,uh=(h+1)/2;
  const size_t off[]={0,size_t(w)*h,size_t(w)*h+size_t(uw)*uh},len[]={size_t(w)*h,size_t(uw)*uh,size_t(uw)*uh};
  std::vector<uint8_t> data(off[2]+len[2]);for(size_t j=0;j<data.size();++j)data[j]=(j*37+n*23)%251;
  bool alloc=w!=oldw;bool use=!alloc&&n%3!=0;
  if(use)assert(pbo.begin(data.data(),data.size()));
  for(int p=0;p<3;p++){glBindTexture(0x0DE1,tex[p]);int pw=p?uw:w,ph=p?uh:h;if(alloc)glTexImage2D(0x0DE1,0,0x1909,pw,ph,0,0x1909,0x1401,pbo.address(data.data(),off[p]));else glTexSubImage2D(0x0DE1,0,0,0,pw,ph,0x1909,0x1401,pbo.address(data.data(),off[p]));}
  if(use)assert(pbo.finish());int bound=-1;pbo.getInt(pbo.binding,&bound);assert(bound==0);assert(pbo.error()==0);
  if(n%5==0||n==119){for(int p=0;p<3;p++){glBindTexture(0x0DE1,tex[p]);std::vector<uint8_t> back(len[p]);glGetTexImage(0x0DE1,0,0x1909,0x1401,back.data());assert(std::equal(back.begin(),back.end(),data.begin()+off[p]));}}
  oldw=w;
 }
 // Inject an invalid GL operation while PBO bound: finish must fail, unbind,
 // disable experimental path, and allow direct pointer upload again.
 std::vector<uint8_t> bytes(10,44);assert(pbo.begin(bytes.data(),bytes.size()));pbo.bind(0,0);assert(!pbo.finish());int bound=-1;pbo.getInt(pbo.binding,&bound);assert(bound==0&&pbo.failed);assert(!pbo.begin(bytes.data(),bytes.size()));assert(pbo.address(bytes.data(),3)==bytes.data()+3);
 pbo.release();glDeleteTextures(3,tex);assert(pbo.error()==0);
 std::cout<<"120 frames: PBO/direct alternating, exact I420 readbacks, resize, cleanup and failure fallback OK\n";
 sym<void(*)(void*)>(lib,"SDL_GL_DeleteContext")(context);sym<void(*)(void*)>(lib,"SDL_DestroyWindow")(window);sym<void(*)()>(lib,"SDL_Quit")();
}

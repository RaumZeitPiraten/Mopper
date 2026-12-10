#pragma once
// Capture only the active output's already rendered backbuffer. No blocking
// readback fallback: a PBO is read only after its fence signals readiness.
namespace pm_remote_preview {
struct Capture {
 SDL_GLContext owner=nullptr; GLuint fbo=0,tex=0,pbo=0; PMGLSync fence=nullptr;
 int width=0,height=0; uint32_t last=0;
 using Blit=void(APIENTRY*)(GLint,GLint,GLint,GLint,GLint,GLint,GLint,GLint,GLbitfield,GLenum);
 using Gen=void(APIENTRY*)(GLsizei,GLuint*); using Bind=void(APIENTRY*)(GLenum,GLuint);
 using Data=void(APIENTRY*)(GLenum,std::ptrdiff_t,const void*,GLenum);
 using Get=void(APIENTRY*)(GLenum,std::ptrdiff_t,std::ptrdiff_t,void*);
 using Del=void(APIENTRY*)(GLsizei,const GLuint*);
 using Map=void*(APIENTRY*)(GLenum,std::ptrdiff_t,std::ptrdiff_t,GLbitfield);
 using Unmap=GLboolean(APIENTRY*)(GLenum); Map map=nullptr; Unmap unmap=nullptr;
 Blit blit=nullptr; Gen gen=nullptr; Bind bind=nullptr; Data data=nullptr; Get get=nullptr; Del del=nullptr;
 bool load(){
  blit=reinterpret_cast<Blit>(SDL_GL_GetProcAddress("glBlitFramebuffer"));gen=reinterpret_cast<Gen>(SDL_GL_GetProcAddress("glGenBuffers"));
  bind=reinterpret_cast<Bind>(SDL_GL_GetProcAddress("glBindBuffer"));data=reinterpret_cast<Data>(SDL_GL_GetProcAddress("glBufferData"));
  get=reinterpret_cast<Get>(SDL_GL_GetProcAddress("glGetBufferSubData"));del=reinterpret_cast<Del>(SDL_GL_GetProcAddress("glDeleteBuffers"));
  map=reinterpret_cast<Map>(SDL_GL_GetProcAddress("glMapBufferRange"));unmap=reinterpret_cast<Unmap>(SDL_GL_GetProcAddress("glUnmapBuffer"));
  return blit&&gen&&bind&&data&&(get||(map&&unmap))&&del&&gl_GenFramebuffers&&gl_BindFramebuffer&&gl_FramebufferTexture2D&&gl_CheckFramebufferStatus&&gl_DeleteFramebuffers&&g_pmFenceSync&&g_pmClientWaitSync&&g_pmDeleteSync;
 }
 void release(SDL_GLContext ctx){if(owner!=ctx)return;if(fence)g_pmDeleteSync(fence);if(pbo)del(1,&pbo);if(tex)glDeleteTextures(1,&tex);if(fbo)gl_DeleteFramebuffers(1,&fbo);owner=nullptr;fence=nullptr;pbo=tex=fbo=0;width=height=0;last=0;}
 void tick(SDL_GLContext ctx,int sw,int sh,int side,int fps,uint32_t now,const std::string& path){
  if(owner&&owner!=ctx)return;
  if(!side||!fps||path.empty()){if(owner==ctx)release(ctx);return;}
  if(sw<=0||sh<=0||(!owner&&!load()))return;
  constexpr GLenum PACK=0x88EB,PACK_BIND=0x88ED,READ=0x8CA8,DRAW=0x8CA9,READ_BIND=0x8CAA,DRAW_BIND=0x8CA6;
  GLint oldPack=0,oldRead=0,oldDraw=0;glGetIntegerv(PACK_BIND,&oldPack);glGetIntegerv(READ_BIND,&oldRead);glGetIntegerv(DRAW_BIND,&oldDraw);
  if(oldPack||oldRead||oldDraw)return; // don't interfere with another GL pass
  if(!owner){owner=ctx;gen(1,&pbo);glGenTextures(1,&tex);gl_GenFramebuffers(1,&fbo);}
  if(!pbo||!tex||!fbo)return;
  if(fence){
   GLenum status=g_pmClientWaitSync(fence,0,0);
   if(status==0x911B)return; // timeout: never wait on rendering
   g_pmDeleteSync(fence);fence=nullptr;
   if(status==0x911A||status==0x911C){
    const size_t n=size_t(width)*height*4;std::vector<unsigned char> pixels(n);
    bind(PACK,pbo);bool copied=true;if(get)get(PACK,0,n,pixels.data());else {void* ptr=map(PACK,0,n,0x0001);if(ptr){std::memcpy(pixels.data(),ptr,n);copied=unmap(PACK);}else copied=false;}bind(PACK,0);
    // Small private /tmp file, atomic replacement; PNG encoding is in the HTTP process.
    const std::string tmp=path+".new";int fd=copied?::open(tmp.c_str(),O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW,0600):-1;
    if(fd>=0){uint32_t dims[2]={uint32_t(width),uint32_t(height)};bool ok=::write(fd,dims,8)==8&&::write(fd,pixels.data(),n)==ssize_t(n);::close(fd);if(ok)::rename(tmp.c_str(),path.c_str());else ::unlink(tmp.c_str());}
   }
  }
  if(last&&now-last<1000u/unsigned(fps))return;last=now;
  int nw=std::max(1,int(double(sw)*std::min(1.0,double(side)/std::max(sw,sh))));int nh=std::max(1,int(double(sh)*std::min(1.0,double(side)/std::max(sw,sh))));
  GLint samples=0;glGetIntegerv(0x80A9,&samples);if(samples>1)return; // no scaled multisample resolve
  GLint oldTex=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&oldTex);
  if(nw!=width||nh!=height){glBindTexture(GL_TEXTURE_2D,tex);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,nw,nh,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);glBindTexture(GL_TEXTURE_2D,oldTex);width=nw;height=nh;}
  gl_BindFramebuffer(DRAW,fbo);gl_FramebufferTexture2D(DRAW,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
  if(gl_CheckFramebufferStatus(DRAW)!=GL_FRAMEBUFFER_COMPLETE){gl_BindFramebuffer(DRAW,0);return;}
  GLboolean scissor=glIsEnabled(GL_SCISSOR_TEST);if(scissor)glDisable(GL_SCISSOR_TEST);
  blit(0,0,sw,sh,0,0,nw,nh,GL_COLOR_BUFFER_BIT,GL_LINEAR);
  if(scissor)glEnable(GL_SCISSOR_TEST);
  gl_BindFramebuffer(DRAW,0);gl_BindFramebuffer(READ,fbo);
  GLint alignment=0,row=0,skipRows=0,skipPixels=0;glGetIntegerv(GL_PACK_ALIGNMENT,&alignment);glGetIntegerv(0x0D02,&row);glGetIntegerv(0x0D03,&skipRows);glGetIntegerv(0x0D04,&skipPixels);
  glPixelStorei(GL_PACK_ALIGNMENT,1);glPixelStorei(0x0D02,0);glPixelStorei(0x0D03,0);glPixelStorei(0x0D04,0);
  bind(PACK,pbo);data(PACK,std::ptrdiff_t(nw)*nh*4,nullptr,0x88E1);glReadPixels(0,0,nw,nh,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
  fence=g_pmFenceSync(0x9117,0);glFlush();bind(PACK,0);gl_BindFramebuffer(READ,0);
  glPixelStorei(GL_PACK_ALIGNMENT,alignment);glPixelStorei(0x0D02,row);glPixelStorei(0x0D03,skipRows);glPixelStorei(0x0D04,skipPixels);
 }
};
}

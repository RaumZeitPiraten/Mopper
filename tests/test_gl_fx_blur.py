#!/usr/bin/env python3
# Uses SDL2 runtime and OpenGL compatibility context; no dev headers needed.
import ctypes as c, re, ast, pathlib, math, os
import numpy as np
sdl=c.CDLL('libSDL2-2.0.so.0'); sdl.SDL_Init.argtypes=[c.c_uint];assert sdl.SDL_Init(0x20)==0
sdl.SDL_GL_SetAttribute.argtypes=[c.c_int,c.c_int]
for k,v in [(17,2),(18,1),(21,2)]:sdl.SDL_GL_SetAttribute(k,v)
sdl.SDL_CreateWindow.argtypes=[c.c_char_p,c.c_int,c.c_int,c.c_int,c.c_int,c.c_uint];sdl.SDL_CreateWindow.restype=c.c_void_p
window=sdl.SDL_CreateWindow(b'FX',0,0,640,384,0x2|0x8);assert window
sdl.SDL_GL_CreateContext.argtypes=[c.c_void_p];sdl.SDL_GL_CreateContext.restype=c.c_void_p
ctx=sdl.SDL_GL_CreateContext(window);assert ctx
sdl.SDL_GL_GetProcAddress.argtypes=[c.c_char_p];sdl.SDL_GL_GetProcAddress.restype=c.c_void_p
I,U,F,P,B=c.c_int,c.c_uint,c.c_float,c.c_void_p,c.c_ubyte
pi,pu=c.POINTER(I),c.POINTER(U)
def gl(name,ret,*args):
    ptr=sdl.SDL_GL_GetProcAddress(name.encode());assert ptr,name
    return c.CFUNCTYPE(ret,*args)(ptr)
def bind(name,ret,*args):globals()[name]=gl(name,ret,*args)
for name,ret,args in [
    ('glGetString',c.c_char_p,[U]),('glGetError',U,[]),('glCreateShader',U,[U]),('glShaderSource',None,[U,I,c.POINTER(c.c_char_p),pi]),('glCompileShader',None,[U]),('glGetShaderiv',None,[U,U,pi]),('glGetShaderInfoLog',None,[U,I,pi,P]),('glCreateProgram',U,[]),('glAttachShader',None,[U,U]),('glLinkProgram',None,[U]),('glGetProgramiv',None,[U,U,pi]),('glGetProgramInfoLog',None,[U,I,pi,P]),('glUseProgram',None,[U]),('glGetUniformLocation',I,[U,c.c_char_p]),('glUniform1i',None,[I,I]),('glUniform1f',None,[I,F]),('glUniform2f',None,[I,F,F]),('glGenTextures',None,[I,pu]),('glBindTexture',None,[U,U]),('glActiveTexture',None,[U]),('glTexParameteri',None,[U,U,I]),('glTexImage2D',None,[U,I,I,I,I,I,U,U,P]),('glGenerateMipmap',None,[U]),('glGenFramebuffers',None,[I,pu]),('glBindFramebuffer',None,[U,U]),('glFramebufferTexture2D',None,[U,U,U,U,I]),('glCheckFramebufferStatus',U,[U]),('glViewport',None,[I,I,I,I]),('glMatrixMode',None,[U]),('glLoadIdentity',None,[]),('glBegin',None,[U]),('glEnd',None,[]),('glTexCoord2f',None,[F,F]),('glVertex2f',None,[F,F]),('glReadPixels',None,[I,I,I,I,U,U,P]),('glDisable',None,[U]),('glPixelStorei',None,[U,I]),('glDeleteTextures',None,[I,pu]),('glDeleteFramebuffers',None,[I,pu]),('glDeleteProgram',None,[U]),('glDeleteShader',None,[U])]:bind(name,ret,*args)
print(glGetString(0x1F02),glGetString(0x1F01));
text=(pathlib.Path(__file__).resolve().parents[1]/'pimapper-modular.cpp').read_text()
def extract(name):
    src=text.split('static const char* '+name+' =',1)[1].split('\n\nstatic GLuint',1)[0].split('static const char*',1)[0]
    return ''.join(ast.literal_eval(m.group(1)) for m in re.finditer(r'^\s*("(?:\\.|[^"\\])*")',src,re.M))
vs,fs=extract('VS_SRC'),extract('FS_SRC')
def create_shader(typ,src):
    sh=glCreateShader(typ);ss=c.c_char_p(src.encode());glShaderSource(sh,1,c.byref(ss),None);glCompileShader(sh);ok=I();glGetShaderiv(sh,0x8B81,c.byref(ok));log=c.create_string_buffer(8192);glGetShaderInfoLog(sh,8192,None,log);assert ok.value,log.value;return sh
def program(fragment):
    a,b=create_shader(0x8B31,vs),create_shader(0x8B30,fragment);p=glCreateProgram();glAttachShader(p,a);glAttachShader(p,b);glLinkProgram(p);ok=I();glGetProgramiv(p,0x8B82,c.byref(ok));log=c.create_string_buffer(8192);glGetProgramInfoLog(p,8192,None,log);assert ok.value,log.value;glDeleteShader(a);glDeleteShader(b);return p
p=program(fs);classic=program(fs.replace('#version 120\n','#version 120\n#define PM_FX_NO_CACHE\n',1))
T=0xDE1; FB=0x8D40
textures=[];fbos=[]
def tex(unit,w,h,data=None,mip=False):
    t=U();glGenTextures(1,c.byref(t));textures.append(t);glActiveTexture(0x84C0+unit);glBindTexture(T,t)
    for param,val in [(0x2801,0x2703 if mip else 0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:glTexParameteri(T,param,val)
    glTexImage2D(T,0,0x1909 if data is not None else 0x8058,w,h,0,0x1909 if data is not None else 0x1908,0x1401,data.ctypes.data if data is not None else None)
    if mip:glGenerateMipmap(T)
    return t
def target(w,h):
    t=tex(3,w,h);f=U();glGenFramebuffers(1,c.byref(f));fbos.append(f);glBindFramebuffer(FB,f);glFramebufferTexture2D(FB,0x8CE0,T,t,0);assert glCheckFramebufferStatus(FB)==0x8CD5;glBindTexture(T,0);glActiveTexture(0x84C0);return t,f
def uniform(p,n,v):
    loc=glGetUniformLocation(p,n.encode());
    if isinstance(v,int):glUniform1i(loc,v)
    elif isinstance(v,tuple):glUniform2f(loc,*v)
    else:glUniform1f(loc,v)
def quad(w,h,flip=False):
    glViewport(0,0,w,h);glMatrixMode(0x1701);glLoadIdentity();glMatrixMode(0x1700);glLoadIdentity();glBegin(7)
    for u,v in [(0,0),(1,0),(1,1),(0,1)]:glTexCoord2f(1-u if flip else u,v);glVertex2f(2*u-1,2*v-1)
    glEnd()
def read(w,h):
    data=np.empty((h,w,4),np.uint8);glReadPixels(0,0,w,h,0x1908,0x1401,data.ctypes.data);assert glGetError()==0;return data
sw,sh=320,192;ow,oh=640,384;rw,rh=125,75
xx,yy=np.meshgrid(np.arange(sw),np.arange(sh))
# Asymmetric source, sharp edge, slow gradient and chroma variations.
y=np.clip(40+xx*.3+yy*.3+40*((xx>160)&(yy<90)),16,235).astype(np.uint8);u=np.full((sh//2,sw//2),100,np.uint8);u[:,80:]=155;v=np.full_like(u,140);v[48:,:]=110
for i,data in enumerate([y,u,v]):tex(i,data.shape[1],data.shape[0],data,True)
small,smallf=target(rw,rh);out,outf=target(ow,oh)
for cap in [0x0BE2,0x0B71,0x0C11,0x0BD0]:glDisable(cap)
def init(p,amount):
    glUseProgram(p)
    for n,val in [('uTex',0),('uTexU',1),('uTexV',2),('uBlurCache',3),('uIsYUV',1.),('uAlpha',.8),('uBlur',amount),('uBlurMip',1.),('uFxTexel',(1/sw,1/sh)),('uLumaMode',1.),('uLumaThreshold',.3),('uLumaSoftness',.1),('uLumaBlack',0.),('uLumaWhite',1.),('uMaskInset',.03),('uMaskRound',.2),('uMaskSoft',.05),('uBrightness',.15),('uSaturation',-.2),('uInvert',.0)]:uniform(p,n,val)
# Test the exact 3-pass ping-pong used by MAPPER, using two textures.
# Compare the two Gaussian axes with a dense CPU convolution of the
# resampled source (same GL mipmap/linear sampling for the first pass).
from scipy.ndimage import gaussian_filter
scratch,scratchf=target(rw,rh)
def gaussian(amount, flip=False, rgb=False):
    init(p,amount);uniform(p,'uIsYUV',0. if rgb else 1.);uniform(p,'uBlurCached',0.);uniform(p,'uBlurPrepass',1.)
    glBindFramebuffer(FB,smallf);quad(rw,rh);base=read(rw,rh)
    sigma=.08*min(sw,sh)*amount**1.35
    sx,sy=sigma*rw/sw,sigma*rh/sh
    for dest,src,step,sg in [(scratchf,small,(1/rw,0.),sx),(smallf,scratch,(0.,1/rh),sy)]:
        glBindFramebuffer(FB,dest);glActiveTexture(0x84C3);glBindTexture(T,src);glActiveTexture(0x84C0)
        uniform(p,'uBlurPrepass',2.);uniform(p,'uBlurStep',step);uniform(p,'uBlurSigma',sg);quad(rw,rh)
        filtered=read(rw,rh)
    expected=gaussian_filter(base.astype(float),sigma=(sy,sx,0),mode='nearest',radius=(18,18,0))
    err=np.abs(expected-filtered);print('Gaussian',amount,'max error',round(err.max(),3),'MAE',round(err.mean(),3));assert err.max()<2.1
    glBindFramebuffer(FB,outf);uniform(p,'uBlurPrepass',0.);uniform(p,'uBlurCached',1.);glActiveTexture(0x84C3);glBindTexture(T,small);glActiveTexture(0x84C0);quad(ow,oh,flip);result=read(ow,oh)
    uniform(p,'uBlurCached',0.);glActiveTexture(0x84C3);glBindTexture(T,0);glActiveTexture(0x84C0)
    return result,filtered
for amount in [.35,.8,1.]:
    result,filtered=gaussian(amount)
    flipped,_=gaussian(amount,True)
    assert np.abs(result[:,::-1].astype(int)-flipped.astype(int)).max()<=1
for amount in [0.,.1,.8,1.]:
    init(classic,amount);glBindFramebuffer(FB,outf);quad(ow,oh);reference=read(ow,oh)
    init(p,amount);uniform(p,'uBlurCached',0.);uniform(p,'uBlurPrepass',0.);glBindFramebuffer(FB,outf);quad(ow,oh);assert np.array_equal(reference,read(ow,oh))
# Check key/mask/color path against the previous release when provided.
baseline_path=os.getenv('MAPPER_FX_BASELINE_CPP')
if baseline_path:
    previous_text=text;text=pathlib.Path(baseline_path).read_text();old=program(extract('FS_SRC'));text=previous_text
    for mode in [0.,1.,2.]:
        for brightness,saturation,invert in [(0.,0.,0.),(.15,-.2,0.),(.2,.3,1.)]:
            outputs=[]
            for prog in [old,p]:
                init(prog,0.);uniform(prog,'uLumaMode',mode);uniform(prog,'uBrightness',brightness);uniform(prog,'uSaturation',saturation);uniform(prog,'uInvert',invert);glBindFramebuffer(FB,outf);quad(ow,oh);outputs.append(read(ow,oh))
            err=np.abs(outputs[0].astype(int)-outputs[1].astype(int));assert err.max()<=1,(mode,brightness,err.max())
    print('No blur: previous release vs new, both luma modes + masks + neutral/nonneutral color, max <=1 RGB/alpha step')
    glDeleteProgram(old)
# 1.4.13 bipolar brightness: a neutral midpoint preserves RGB, negative
# levels darken even whites (zero -> black), without changing alpha.
outputs=[]
for br in [-1.,-.5,0.,.5]:
    init(p,0.);uniform(p,'uLumaMode',0.);uniform(p,'uBrightness',br);uniform(p,'uSaturation',0.);uniform(p,'uInvert',0.);uniform(p,'uBlurCached',0.);uniform(p,'uBlurPrepass',0.);glBindFramebuffer(FB,outf);quad(ow,oh);outputs.append(read(ow,oh))
assert np.max(outputs[0][:,:,:3])==0
assert np.max(np.abs(outputs[1][:,:,:3].astype(float)-outputs[2][:,:,:3]*.5))<=1
assert np.all(outputs[3][:,:,:3]>=outputs[2][:,:,:3])
assert all(np.array_equal(x[:,:,3],outputs[2][:,:,3]) for x in outputs)
print('Bipolar brightness: full black, half level, neutral and lift; unchanged alpha OK')
# Contrast: midpoint identity, -1 flat middle grey, positive doubles distance.
contrast_outputs=[]
for contrast in [-1.,-.5,0.,1.]:
    init(p,0.);uniform(p,'uLumaMode',0.);uniform(p,'uBrightness',0.);uniform(p,'uSaturation',0.);uniform(p,'uInvert',0.);uniform(p,'uContrast',contrast);uniform(p,'uBlurCached',0.);uniform(p,'uBlurPrepass',0.);glBindFramebuffer(FB,outf);quad(ow,oh);contrast_outputs.append(read(ow,oh))
neutral=contrast_outputs[2][:,:,:3].astype(float)
for contrast_value,output in zip([-1.,-.5,0.,1.],contrast_outputs):
    expected=np.clip((neutral-127.5)*(1+contrast_value)+127.5,0,255)
    assert np.abs(output[:,:,:3].astype(float)-expected).max()<=2
    assert np.array_equal(output[:,:,3],contrast_outputs[2][:,:,3])
uniform(p,'uContrast',0.)
print('Bipolar contrast: flat, reduced, neutral, increased contrast; unchanged alpha OK')
# Actual shader: a shadow-protected lift must preserve dark RGB, alpha, and gain brighter areas.
highlight_outputs=[]
for gain in [0.,1.,3.]:
    init(p,0.);uniform(p,'uLumaMode',0.);uniform(p,'uBrightness',0.);uniform(p,'uSaturation',0.);uniform(p,'uInvert',0.);uniform(p,'uHighlights',gain);uniform(p,'uBlurCached',0.);uniform(p,'uBlurPrepass',0.);glBindFramebuffer(FB,outf);quad(ow,oh);highlight_outputs.append(read(ow,oh))
base=highlight_outputs[0][:,:,:3].astype(float);lum=np.sum(base*np.array([.2126,.7152,.0722]),axis=2)/255
for gain,img in zip([1.,3.],highlight_outputs[1:]):
    t=np.clip((lum-.15)/.5,0,1);fac=np.minimum(1+gain*t*t*(3-2*t),255/np.maximum(np.max(base,axis=2),.0001))
    assert np.abs(img[:,:,:3]-base*fac[:,:,None]).max()<=4
    assert np.array_equal(img[:,:,3],highlight_outputs[0][:,:,3])
    assert np.max(img[:,:,:3].astype(float)-base)>15
uniform(p,'uHighlights',0.)
print('Highlights: GPU luminance-weighted gain, channel cap and alpha OK')

# A small bright spot must produce one continuous halo, without detached
# maxima along the horizontal or vertical centerline.
y=np.full((sh,sw),16,np.uint8);y[sh//2-3:sh//2+3,sw//2-3:sw//2+3]=235
for i,data in enumerate([y,np.full((sh//2,sw//2),128,np.uint8),np.full((sh//2,sw//2),128,np.uint8)]):tex(i,data.shape[1],data.shape[0],data,True)
# Inspect the actual Gaussian cache, not the old emergency direct path.
spot=gaussian(1.)[1][:,:,0].astype(int);ow,oh=rw,rh
for line in [spot[oh//2,ow//2:],spot[oh//2:,ow//2],spot[oh//2,ow//2::-1],spot[oh//2::-1,ow//2]]:
    rises=np.maximum(np.diff(line),0);print('Spot profile peak',line.max(),'max outward rise',rises.max());assert rises.max()<=1 and line.max()>0
# RGB still/camera input also uses the same filter; high-frequency stripe
# pattern must have a smooth interior, not a sparse grid of residual stripes.
# Restore output size after the isolated-spot check.
ow,oh=640,384
rgb=np.empty((sh,sw,4),np.uint8);rgb[:,:,:3]=((xx//3)%2*255)[:,:,None];rgb[:,:,3]=255
tr=tex(0,sw,sh);glTexImage2D(T,0,0x8058,sw,sh,0,0x1908,0x1401,rgb.ctypes.data);glTexParameteri(T,0x2801,0x2703);glGenerateMipmap(T)
_,stripe=gaussian(.95,rgb=True)
assert np.ptp(stripe[rh//3:2*rh//3,rw//3:2*rw//3,0])<=2
assert np.all(stripe[:,:,3]==255)
print('RGB stripe pattern: smooth interior and opaque alpha OK')
# Luma key: exact endpoints, monotonic soft transition, both modes and formats.
grad=np.clip((xx-12)*255/(sw-25),0,255).astype(np.uint8)
for is_yuv in [0.,1.]:
    if is_yuv:
        y=np.round(16+grad.astype(float)*219/255).astype(np.uint8)
        for i,data in enumerate([y,np.full((sh//2,sw//2),128,np.uint8),np.full((sh//2,sw//2),128,np.uint8)]):tex(i,data.shape[1],data.shape[0],data)
    else:
        rgb=np.empty((sh,sw,4),np.uint8);rgb[:,:,:3]=grad[:,:,None];rgb[:,:,3]=255
        tex(0,sw,sh);glTexImage2D(T,0,0x8058,sw,sh,0,0x1908,0x1401,rgb.ctypes.data)
    for threshold in [.1,.5,.9]:
        widths=[]
        for softness in [0.,.06,.5]:
            modes=[]
            for mode in [1.,2.]:
                init(p,0.)
                for n,val in [('uIsYUV',is_yuv),('uAlpha',1.),('uMaskInset',0.),('uBrightness',0.),('uSaturation',0.),('uInvert',0.),('uLumaMode',mode),('uLumaThreshold',threshold),('uLumaSoftness',softness),('uBlurCached',0.),('uBlurPrepass',0.)]:uniform(p,n,val)
                glBindFramebuffer(FB,outf);quad(ow,oh);modes.append(read(ow,oh)[oh//2,:,3].astype(int))
            a,b=modes
            assert a[0]<=1 and a[-1]>=254,(is_yuv,threshold,softness,a[0],a[-1])
            assert np.min(np.diff(a))>=-1 and np.max(np.abs(a+b-255))<=1
            widths.append(np.count_nonzero((a>2)&(a<253)))
        assert widths[0]<widths[1]<widths[2],(is_yuv,threshold,widths)
    print('Luma key', 'YUV' if is_yuv else 'RGB', ': endpoints, both modes, monotonicity and softness OK')
# Crop changes source coordinates, not the mask in the visible quad.
bind('glUniform4f',None,I,F,F,F,F)
for prog in (p,classic):
    for is_yuv in (0.,1.):
        init(prog,0.)
        for n,vv in [('uIsYUV',is_yuv),('uAlpha',1.),('uLumaMode',0.),('uMaskInset',.2),('uMaskRound',1.),('uMaskSoft',.08)]:uniform(prog,n,vv)
        results=[]
        for origin,ax,ay,bx,by in [((0.,0.),1.,0.,0.,1.),((.3,.1),.6,0.,0.,.8),((.9,.1),-.6,0.,0.,.8),((.8,.9),-.5,0.,0.,-.7),((.5,.1),.4,.2,-.2,.4)]:
            det=ax*by-ay*bx
            uniform(prog,'uMaskUVOrigin',origin)
            glUniform4f(glGetUniformLocation(prog,b'uMaskUVInverse'),by/det,-bx/det,-ay/det,ax/det)
            glBindFramebuffer(FB,outf);glViewport(0,0,ow,oh);glBegin(7)
            for u,v in [(0,0),(1,0),(1,1),(0,1)]:
                glTexCoord2f(origin[0]+ax*u+bx*v,origin[1]+ay*u+by*v);glVertex2f(2*u-1,2*v-1)
            glEnd();results.append(read(ow,oh)[:,:,3])
        for alpha in results[1:]:assert np.max(np.abs(alpha.astype(int)-results[0].astype(int)))<=1
        assert results[0][oh//2,ow//2]==255 and results[0][0,0]==0
print('Crop mask: unchanged normalized alpha for crop, flips and rotated UV, RGB/YUV, both shaders')
for f in fbos:glDeleteFramebuffers(1,c.byref(f))
for t in textures:glDeleteTextures(1,c.byref(t))
for shader in [p,classic]:glDeleteProgram(shader)
assert glGetError()==0
print('Gaussian ping-pong, CPU reference, direct fallback, key/mask, flipped UV, spot profile and GL cleanup OK')

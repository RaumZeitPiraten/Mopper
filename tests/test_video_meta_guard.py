"""Compile actual unpack/decoder callbacks against minimal GStreamer test doubles.
Test a 716x720 visible H264 frame in a 720x720 allocation and short planes.
"""
from pathlib import Path
import tempfile, subprocess
base=Path(__file__).resolve().parents[1]
s=(base/'pimapper-modular.cpp').read_text()
region=s[s.index('static bool pm_video_safe_decoder()'):s.index('static GstFlowReturn on_new_sample(')]
pre=r'''
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <climits>
#include <atomic>
#include <string>
#include <vector>
#include "pm_video_meta_guard.h"
#include "pm_video_unpack.h"
using gpointer=void*;
using gboolean=int;
enum{FALSE=0,TRUE=1,G_PARAM_WRITABLE=1,G_PARAM_READABLE=2,G_TYPE_BOOLEAN=1};
struct GParamSpec{int flags=3;int type=1;};
struct GstBin{};
struct GstElementFactory{const char* name;};
struct GstElement{GstElementFactory factory;bool direct=true,hasProperty=true;};
#define GST_PLUGIN_FEATURE(f) (f)
#define G_OBJECT_GET_CLASS(e) (e)
#define G_PARAM_SPEC_VALUE_TYPE(p) ((p)->type)
static GstElementFactory* gst_element_get_factory(GstElement* e){return &e->factory;}
static const char* gst_plugin_feature_get_name(GstElementFactory* f){return f->name;}
static GParamSpec* g_object_class_find_property(GstElement* e,const char*){static GParamSpec p;return e->hasProperty?&p:nullptr;}
static void g_object_set(GstElement* e,const char*,int v,void*){e->direct=v;}
static void g_object_get(GstElement* e,const char*,gboolean* v,void*){*v=e->direct;}
struct SharedMediaSource{std::string videoDiagnosticName="test.mp4";};
enum GstVideoFormat{GST_VIDEO_FORMAT_I420,GST_VIDEO_FORMAT_RGBA};
struct GstVideoInfo{int width,height;GstVideoFormat fmt;unsigned planes;};
using GstCaps=GstVideoInfo;
struct GstVideoMeta{unsigned width,height;GstVideoFormat format;unsigned n_planes;};
struct GstVideoCropMeta{unsigned x,y;};
struct GstMapInfo{const uint8_t* data=nullptr;size_t size=0;};
struct GstBuffer{GstVideoMeta* meta=nullptr;GstVideoCropMeta* crop=nullptr;std::vector<uint8_t> bytes;int stride[3]{};size_t offset[3]{};bool shortMap=false;};
struct GstSample{GstCaps* caps;GstBuffer* buf;};
struct GstVideoFrame{GstMapInfo map[3];const uint8_t* data[3]{};int stride[3]{};};
#define GST_VIDEO_INFO_WIDTH(i) ((i)->width)
#define GST_VIDEO_INFO_HEIGHT(i) ((i)->height)
#define GST_VIDEO_INFO_FORMAT(i) ((i)->fmt)
#define GST_VIDEO_INFO_N_PLANES(i) ((i)->planes)
#define GST_VIDEO_FRAME_PLANE_DATA(f,p) ((f)->data[p])
#define GST_VIDEO_FRAME_PLANE_STRIDE(f,p) ((f)->stride[p])
enum{GST_MAP_READ};
static GstVideoMeta* gst_buffer_get_video_meta(GstBuffer* b){return b->meta;}
static GstVideoCropMeta* gst_buffer_get_video_crop_meta(GstBuffer* b){return b->crop;}
static GstCaps* gst_sample_get_caps(GstSample* s){return s->caps;}
static GstBuffer* gst_sample_get_buffer(GstSample* s){return s->buf;}
static bool gst_video_info_from_caps(GstVideoInfo* i,GstCaps* c){*i=*c;return true;}
static const char* gst_video_format_to_string(GstVideoFormat){return "test";}
static int maps=0,unmaps=0;
static bool gst_video_frame_map(GstVideoFrame* f,GstVideoInfo* i,GstBuffer* b,int){
    ++maps;
    // Simulate the reported *fatal* library behavior if inconsistent.
    if(b->meta)assert(unsigned(i->width)==b->meta->width && unsigned(i->height)==b->meta->height);
    for(unsigned p=0;p<i->planes;++p){f->data[p]=b->bytes.data()+b->offset[p];f->stride[p]=b->stride[p];f->map[b->meta?p:0]={b->bytes.data(),b->shortMap?1:b->bytes.size()};}
    return true;
}
static void gst_video_frame_unmap(GstVideoFrame*){++unmaps;}
'''
post=r'''
int main(){
    SharedMediaSource media;GstElement decoder{{"avdec_h264"}},other{{"v4l2h264dec"}};
    setenv("MAPPER_VIDEO_DIRECT_RENDERING","0",1);
    pm_video_decoder_added(nullptr,nullptr,&decoder,&media);assert(!decoder.direct);
    pm_video_decoder_added(nullptr,nullptr,&other,&media);assert(other.direct);
    setenv("MAPPER_VIDEO_DIRECT_RENDERING","1",1);decoder.direct=true;
    pm_video_decoder_added(nullptr,nullptr,&decoder,&media);assert(decoder.direct);
    unsetenv("MAPPER_VIDEO_DIRECT_RENDERING");
    GstVideoInfo caps{716,720,GST_VIDEO_FORMAT_I420,3};GstVideoMeta meta{720,720,GST_VIDEO_FORMAT_I420,3};
    GstBuffer b;b.meta=&meta;b.stride[0]=720;b.stride[1]=b.stride[2]=360;
    b.offset[1]=720*720;b.offset[2]=b.offset[1]+360*360;
    b.bytes.resize(720*720+2*360*360,0x55);
    for(int y=0;y<720;y++){for(int x=0;x<716;x++)b.bytes[y*720+x]=uint8_t(y%255);for(int x=716;x<720;x++)b.bytes[y*720+x]=255;}
    GstSample sample{&caps,&b};std::vector<uint8_t> out;int w=0,h=0;bool yuv=false;std::atomic<uint64_t> padding{0};
    assert(pm_unpack_video_sample(&sample,w,h,yuv,out,true,&media.videoDiagnosticName,&padding));
    assert(w==716&&h==720&&yuv&&padding==1&&maps==1&&unmaps==1);
    assert(out.size()==716*720+2*358*360);
    for(int y=0;y<720;y++)for(int x=0;x<716;x++)assert(out[y*716+x]==uint8_t(y%255));
    assert(out[716*720]==0x55&&meta.width==720);
    // Smaller allocation, wrong format, shifted crop: rejected BEFORE fatal map.
    meta.width=712;assert(!pm_unpack_video_sample(&sample,w,h,yuv,out));assert(maps==1);
    meta.width=720;meta.format=GST_VIDEO_FORMAT_RGBA;assert(!pm_unpack_video_sample(&sample,w,h,yuv,out));assert(maps==1);
    meta.format=GST_VIDEO_FORMAT_I420;GstVideoCropMeta crop{2,0};b.crop=&crop;
    assert(!pm_unpack_video_sample(&sample,w,h,yuv,out));assert(maps==1);
    b.crop=nullptr;b.shortMap=true;assert(!pm_unpack_video_sample(&sample,w,h,yuv,out));assert(out.empty()&&maps==2&&unmaps==2);
    // No meta and valid packed I420 layout, normal case.
    b.shortMap=false;b.meta=nullptr;caps.width=720;
    assert(pm_unpack_video_sample(&sample,w,h,yuv,out));assert(maps==3&&unmaps==3&&out.size()==b.bytes.size());
    // Correct negative stride boundaries.
    uint8_t arr[12]{};assert(pm_video::plane_in_map(arr+8,-4,4,3,arr,12));assert(!pm_video::plane_in_map(arr+7,-4,4,3,arr,12));
    puts("Padded 716x720, frame format/crop checks, undersized map, normal frame and decoder policy OK");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'t.cpp';p.write_text(pre+region+post);e=Path(d)/'t'
    subprocess.run(['g++','-std=c++17','-I',str(base),str(p),'-o',str(e)],check=True)
    subprocess.run([str(e)],check=True)

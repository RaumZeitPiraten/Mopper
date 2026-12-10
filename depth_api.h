#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
// MOPPER depth FX, optional independent ABI. All input/output rows are top-down.
// Input data is tightly packed RGBA or I420. Returned pointer remains valid
// until the next process call on THIS instance.
typedef struct PMDepthSettings {
    int enabled, mode, view, invert; // mode: 0 luminance, 1 AI; view: 0 points, 1 depth, 2 colour, 3 surface (optional extension)
    float low, high, depth, yaw, pitch, radius;
} PMDepthSettings;
typedef struct PMDepthOutput {
    const uint8_t* rgba;
    int width,height;
    uint64_t revision;
    const char* status;
} PMDepthOutput;
int pm_depth_api_version(void);
void* pm_depth_create(const char* plugin_dir);
void pm_depth_destroy(void* instance);
// Optional extension: quality 0 AUTO, 1 480, 2 720, 3 1080. Old hosts keep 384.
void pm_depth_set_quality(void* instance,int quality,float smoothing);
int pm_depth_process(void* instance,const uint8_t* pixels,int w,int h,int yuv,
                     uint64_t serial,uint64_t epoch,const PMDepthSettings* settings,PMDepthOutput* out);
#ifdef __cplusplus
}
#endif

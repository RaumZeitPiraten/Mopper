#pragma once
// PiMapper native source ABI v1: plain C types across dlopen boundary.
// Plugins are compiled for their target machine (x86-64 / Pi arm64).
#ifdef __cplusplus
extern "C" {
#endif

typedef struct PM_Event {
    float x;        // simulation UV, 0..1
    float y;
    float strength; // normalized 0..1, already faded by mapper
    float radius;   // UV fraction
    int mode;       // 1=grow, 2=erase, 3=attract, 4=repel
} PM_Event;

// Required exports:
int pm_api_version(void);                                 // returns 1
void* pm_create(int width, int height);                  // returns instance
void pm_destroy(void* instance);
void pm_set_param(void* instance, const char* name, float value);
void pm_set_mask(void* instance, const unsigned char* rgba, int width, int height, int stride);
void pm_step(void* instance, float seconds, const PM_Event* events, int event_count);
const unsigned char* pm_frame(void* instance);           // RGBA8 w*h*4; valid until next pm_step/destroy

#ifdef __cplusplus
}
#endif

// Optional native GPU ABI v1: used only by configurations with "native_gpu".
// The host keeps the OpenGL context active for create/step/destroy.
// All GPU resources are owned by the plugin and are shared by all contexts
// of the current PiMapper share group. CPU-native v1 remains unchanged.
#ifdef __cplusplus
extern "C" {
#endif
typedef void* (*PM_GLGetProc)(const char* name);
int pm_gpu_api_version(void);
void* pm_gpu_create(int width, int height, const char* directory, PM_GLGetProc get_proc);
void pm_gpu_destroy(void* instance);
void pm_gpu_set_param(void* instance, const char* name, float value);
void pm_gpu_set_mask(void* instance, const unsigned char* rgba, int w, int h, int stride);
void pm_gpu_step(void* instance, float seconds, const PM_Event* events, int event_count);
unsigned int pm_gpu_texture(void* instance);
#ifdef __cplusplus
}
#endif

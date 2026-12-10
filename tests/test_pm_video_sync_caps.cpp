#include "pm_video_sync_caps.h"
#include <cassert>
int main(){
using pm_video::desktop_sync_supported;
assert(desktop_sync_supported("3.1 Mesa",true));
assert(desktop_sync_supported("2.1 Mesa",true));
assert(!desktop_sync_supported("3.1 Mesa",false));
assert(!desktop_sync_supported("2.1 Mesa",false));
assert(desktop_sync_supported("3.2 Mesa",false));
assert(desktop_sync_supported("4.5 (Compatibility Profile) Mesa",false));
assert(!desktop_sync_supported("OpenGL ES 3.1 Mesa",true));
assert(!desktop_sync_supported(nullptr,true));
}

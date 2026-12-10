#include "../pm_ip_camera.h"
#include <cassert>
int main(){using namespace pm_ip_camera;
assert(valid_uri("rtsp://192.168.1.8:554/live"));assert(valid_uri("http://192.168.1.8:81/stream"));assert(valid_uri("https://cam.local:8443/mjpeg?size=640"));
assert(valid_uri("rtsps://[fd00::1]:322/stream"));assert(!valid_uri("file:///etc/passwd"));assert(!valid_uri("http://"));assert(!valid_uri("http://user:pass@cam/stream"));assert(!valid_uri("rtsp://host/\" ! filesink"));assert(!valid_uri("http://host/\nstream"));assert(!valid_uri("rtsp://user%40cam/stream"));assert(is_source("camera:ip:rtsp://cam/test"));assert(!is_source("camera:/dev/video0"));
assert(uri("camera:ip:rtsp://cam/live")=="rtsp://cam/live");
assert(!insecure("camera:ip:rtsps://cam/live"));
assert(insecure("camera:ip:insecure:rtsps://cam/live"));
assert(uri("camera:ip:insecure:rtsps://cam/live")=="rtsps://cam/live");
assert(uri("camera:/dev/video0").empty());
}

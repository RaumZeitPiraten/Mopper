#pragma once
#include <gst/gst.h>
#include <cstdint>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace pm_macos {
std::string choose_file(int type);
std::vector<std::string> camera_names();
std::vector<std::pair<uint32_t,std::string>> windows();
std::shared_ptr<void> capture_window(uint32_t id, GstElement* source);
}

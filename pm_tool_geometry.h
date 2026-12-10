#pragma once
#include <algorithm>
#include <cmath>
namespace pm_tool_geometry {
// Auto-fit until a real user/WM resize changes the physical height.
// A manually resized viewport remains fixed regardless of document size.
inline bool manual_after_size(bool wasManual,int expectedHeight,int actualHeight){
 return wasManual || (expectedHeight>0 && std::abs(actualHeight-expectedHeight)>1);
}
inline float viewport(bool manual,int currentHeight,int maxAutoHeight,float docHeight){
 if(manual)return std::max(118.f,float(currentHeight));
 return std::min(std::max(320.f,float(maxAutoHeight)),std::max(118.f,docHeight));
}
inline float scroll(float old,float document,float viewportHeight){
 return std::clamp(old,0.f,std::max(0.f,document-viewportHeight));
}
}

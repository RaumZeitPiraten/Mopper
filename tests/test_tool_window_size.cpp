#include "../pm_tool_geometry.h"
#include "../pm_tool_tabs.h"
#include <cassert>
#include <iostream>
int main(){
 using namespace pm_tool_geometry;
 assert(viewport(false,362,720,530)==530);
 assert(viewport(false,530,720,1400)==720);
 assert(!manual_after_size(false,530,530));assert(!manual_after_size(false,530,531));
 bool manual=manual_after_size(false,530,410);assert(manual);
 assert(manual_after_size(manual,410,410));
 for(float doc:{200.f,500.f,1400.f})assert(viewport(manual,410,720,doc)==410);
 assert(viewport(manual,820,720,200)==820);
 assert(scroll(2000,1400,410)==990);
 assert(scroll(100,200,410)==0);
 for(float w:{430.f,520.f,700.f})for(bool blob:{false,true}){
  auto tabs=pm_tool_tabs::layout(w,"PHYSARUM",blob);
  assert(pm_tool_tabs::hit(tabs,20)==-1);
  assert(pm_tool_tabs::draggable(tabs,20,20,w));
  for(auto t:tabs)assert(!pm_tool_tabs::draggable(tabs,t.x+t.w*.5f,20,w));
 }
 std::cout<<"Manual tool sizing survives all content changes; accessible grab handle OK\n";
}

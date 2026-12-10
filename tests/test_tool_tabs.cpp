#include "../pm_tool_tabs.h"
#include <cassert>
#include <iostream>
using namespace pm_tool_tabs;
int main(){
    for(float width:{430.f,440.f,600.f,900.f}){
        for(auto module:{std::string(),std::string("PHYSARUM"),std::string("OTHER_PLUGIN")}){
            for(bool blob:{false,true}){
                const auto t=layout(width,module,blob);
                assert(t.size()==size_t(3+!module.empty()+blob));
                assert(t.front().id==MAPPER && t.back().id==SYSTEM);
                assert(contains(t,MODULE)==!module.empty());
                assert(contains(t,BLOB)==blob);
                assert(t.back().x+t.back().w<=width-115.f+.001f);
                for(const auto& a:t){
                    assert(a.w>0 && hit(t,a.x+a.w/2)==a.id);
                    for(float scale:{1.f,1.66f,2.f}){
                        const float x=(a.x+a.w/2)*scale;
                        const float y=20*scale;
                        assert(hit(t,x/scale)==a.id);
                        assert(!draggable(t,x/scale,y/scale,width));
                    }
                }
                assert(hit(t,width-75)==-1);
                assert(!draggable(t,width-75,20,width));
                assert(draggable(t,25,7,width));
            }
        }
    }
    std::cout<<"Tab layout/hit tests passed\n";
}

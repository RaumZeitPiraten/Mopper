#include "../pm_output_slots.h"
#include <cassert>
int main(){
 using pm_outputs::Slot; using pm_outputs::live;
 assert(live({{0,true,true},{1,false,true},{0,false,true}},1)==(std::vector<bool>{true,false,false}));
 assert(live({{1,false,true},{0,false,true},{0,true,true},{1,false,true}},2)==(std::vector<bool>{true,false,true,false}));
 assert(live({{0,true,false},{0,false,true},{1,false,true}},2)==(std::vector<bool>{false,false,true}));
 assert(live({{0,true,true},{1,false,false},{1,false,true},{2,false,true}},2)==(std::vector<bool>{true,false,true,false}));
}

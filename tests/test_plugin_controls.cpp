#include "../pm_plugin_controls.h"
#include <cassert>
#include <iostream>
int main(int argc,char** argv){
    using namespace pm_plugin_controls;
    assert(argc==2);std::ifstream f(argv[1]);auto cs=read(f);assert(cs.size()==22);
    auto c=std::find_if(cs.begin(),cs.end(),[](const Control& c){return c.id=="worm-count";});
    assert(c!=cs.end() && c->snap(9.6)==10 && c->snap(99)==16 && c->snap(-4)==1);
    auto col=std::find_if(cs.begin(),cs.end(),[](const Control& c){return c.id=="line-color";});
    assert(col!=cs.end() && value_text(*col,2)=="ORANGE");
    std::istringstream newc("mapper-controls-v1\nnew-gain|GAIN|TEST|float|-1|1|0.25|0|-\n");
    auto d=read(newc);assert(d.size()==1 && d[0].snap(.43)==.5);
    std::istringstream bad("mapper-controls-v1\n../evil|GAIN|TEST|int|0|1|1|0|-\n");assert(read(bad).empty());
    std::istringstream dup("mapper-controls-v1\na|GAIN|TEST|int|0|1|1|0|-\na|GAIN|TEST|int|0|1|1|0|-\n");assert(read(dup).empty());
    std::cout<<"schema, choices, limits and new property: OK\n";
}

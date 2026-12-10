#include "../pm_proxy_advice.h"
#include <cassert>
int main(){
    using namespace pm_proxy;
    assert(advice(1920,1080,{303,136,true},false,false)==Advice::Recommend);
    assert(advice(480,204,{303,136,true},false,true)==Advice::None);
    assert(advice(480,204,{511,250,true},false,true)==Advice::TooSmall);
    assert(advice(480,204,{482,205,true},false,true)==Advice::None);
    assert(advice(1920,1080,{1900,1000,true},false,false)==Advice::None);
    assert(advice(480,204,{},true,true)==Advice::Uncertain);
    assert(advice(1920,1080,{},true,false)==Advice::None);
    assert(advice(0,0,{},true,true)==Advice::None);
    assert(advice(1920,1080,{5000,5000,true},false,false)==Advice::None);
}

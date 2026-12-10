#include "../pm_remote_timeline.h"
#include <cassert>
int main(){
    using namespace pm_tl;
    Track t;
    auto first=marker_revision(t);
    auto run=[&](std::string command){std::istringstream in(marker_revision(t)+" "+command);return marker_command(t,in,10);};
    assert(run("add -1 7 2.5 1 1 4"));
    assert(t.markers.size()==1&&t.markers[0].target==4&&t.markers[0].sec==2.5);
    std::istringstream stale(first+" del 0");assert(!marker_command(t,stale,10));
    assert(run("set 0 30 5 0 1 11"));
    assert(t.markers[0].id==30&&t.markers[0].radio&&!t.markers[0].local);
    auto rev=marker_revision(t);t.markers[0].fired=true;t.markers[0].last=123;
    assert(marker_revision(t)==rev);
    assert(!run("set 0 31 5 1 1 4"));
    assert(!run("add -1 1 11 1 1 0"));
    assert(!run("set 0 7 2 0 1 12"));
    assert(!run("del 1"));assert(run("del 0"));
    assert(t.markers.empty());
}

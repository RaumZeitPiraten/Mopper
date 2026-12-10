#include "../pm_avahi_setup.h"
#include <cassert>
#include <cstring>
int main(){
    pm_avahi::Setup job;
    assert(!job.running());
    assert(!job.poll());
    assert(std::strstr(job.label(),"NETZWERKERKENNUNG"));
    assert(std::strcmp(pm_avahi::command,"sudo apt install avahi-daemon avahi-utils")==0);
    // Never invoke privileged commands in automated tests.
    job.pid=123456;
    assert(job.running()&&!job.start());
    assert(std::strstr(job.label(),"INSTALLIERT WIRD"));
    job.pid=-1;
}

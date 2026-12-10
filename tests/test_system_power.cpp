#include "pm_system_power.h"
#include <cassert>
#include <string>
int main(){
    using namespace pm_system_power;
    assert(std::string(command(true)).find(" reboot ")!=std::string::npos);
    assert(std::string(command(false)).find(" poweroff ")!=std::string::npos);
    // Harmless substitutes: never run the real power commands during tests.
    assert(run("printf success; exit 0").ok);
    auto denied=run("printf 'Interactive authentication required.\\n'; exit 1");
    assert(!denied.ok && denied.detail=="Interactive authentication required.");
    assert(!run("exit 7").ok && run("exit 7").detail.find("7")!=std::string::npos);
}

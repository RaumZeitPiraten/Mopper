#include "pm_shutdown_settings.h"
#include "pm_shutdown_timer.h"
#include <cassert>
#include <iostream>
using namespace pm_shutdown;
static std::time_t instant(int y,int m,int d,int h,int minute,int sec=0,int dst=-1){
    std::tm t{};
    t.tm_year=y-1900;t.tm_mon=m-1;t.tm_mday=d;
    t.tm_hour=h;t.tm_min=minute;t.tm_sec=sec;t.tm_isdst=dst;
    return std::mktime(&t);
}
int main(){
    char path[]="/tmp/mopper-clock-XXXXXX";
    assert(mkdtemp(path));setenv("XDG_CONFIG_HOME",path,1);
    setenv("TZ","Europe/Berlin",1);tzset();
    auto now=instant(2026,12,18,19,44,55);
    const int at=19*60+45;
    Timer timer;
    Timer::TimePoint tick{};
    assert(!timer.active()&&!timer.arm_clock(-1,now)&&!timer.arm_clock(1440,now));
    assert(timer.arm_clock(at,now));
    assert(timer.remaining_seconds(tick,now)==5);
    assert(!timer.expired(tick,now+4)&&timer.expired(tick,now+5));
    timer.finish_attempt();
    assert(!timer.active()&&timer.clock_minute()==at&&!timer.expired(tick,now+6));
    assert(timer.arm_clock(at,now));
    assert(!timer.expired(Timer::Clock::now(),now+35));
    assert(timer.target()==instant(2026,12,19,19,45));
    assert(timer.arm_clock(at,now+5));
    assert(timer.target()==instant(2026,12,19,19,45));
    assert(zone_label(now).find("UTC+01:00")!=std::string::npos);
    assert(!timer.expired(tick,now-120)); // clock corrected backwards
    assert(timer.target()==now+5);
    assert(!timer.expired(tick,instant(2026,12,26,20,0))); // stale Pi date synced
    assert(timer.target()==instant(2026,12,27,19,45));
    assert(timer.arm_clock(0,instant(2026,12,31,23,59,59)));
    assert(timer.target()==instant(2027,1,1,0,0)&&hhmm(timer.clock_minute())=="00:00");
    assert(next_local(150,instant(2026,3,29,1,0))==instant(2026,3,30,2,30));
    assert(next_local(150,instant(2026,10,25,1,0))==instant(2026,10,25,2,30,0,1));
    assert(next_local(150,instant(2026,10,25,2,31,0,1))==instant(2026,10,25,2,30,0,0));
    assert(timer.arm_clock(at,now));
    setenv("TZ","Asia/Kathmandu",1);tzset();
    assert(!timer.expired(tick,now+1));
    assert(zone_label(now).find("UTC+05:45")!=std::string::npos);
    assert(timer.target()==instant(2026,12,19,19,45));
    timer.arm_minutes(120,tick);
    assert(timer.clock_minute()==-1&&timer.remaining_seconds(tick)==7200);
    assert(!timer.expired(tick,now+99999)&&timer.expired(tick+std::chrono::hours(2),now));
    timer.cancel();assert(!timer.active()&&!timer.expired());
    assert(save_setting({120,-1})&&load_setting().duration==120);
    assert(save_setting({0,at})&&load_setting().clockMinute==at&&load_setting().duration==0);
    Timer restarted;assert(restarted.arm_clock(load_setting().clockMinute,now));
    assert(restarted.target()==instant(2026,12,19,19,45));
    assert(!save_setting({0,1440})&&!save_setting({1,at})&&load_setting().clockMinute==at);
    assert(save_setting({0,0})&&load_setting().clockMinute==0);
    assert(save_setting({0,-1})&&load_setting().clockMinute==-1);
    for(auto line:{"clockMinute=","clockMinute=-1","clockMinute=1440","minutes=601","clockMinute=bad"}){
        std::ofstream(settings_path())<<line;
        auto settings=load_setting();
        assert(settings.clockMinute==-1&&settings.duration==0);
    }
    std::filesystem::remove_all(path);
    std::cout<<"Wall clock, restart, DST, NTP, zone changes, duration and cancellation OK\n";
}

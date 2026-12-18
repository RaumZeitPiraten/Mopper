#pragma once
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <ctime>
#include <string>

namespace pm_shutdown {
// The local calendar and zone always belong to the computer running MOPPER.
inline std::string local_label(std::time_t when,const char* format){
    std::tm local{};
    char text[96]{};
    if(!localtime_r(&when,&local)||!std::strftime(text,sizeof(text),format,&local))return {};
    return text;
}
inline std::string zone_label(std::time_t when){
    auto offset=local_label(when,"%z");
    if(offset.size()==5)offset.insert(3,":");
    const auto zone=local_label(when,"%Z");
    return offset.empty()?zone:(zone.empty()?"":zone+" ")+"UTC"+offset;
}
inline std::string hhmm(int minutes){
    if(minutes<0||minutes>=1440)return {};
    char text[6];
    std::snprintf(text,sizeof(text),"%02d:%02d",minutes/60,minutes%60);
    return text;
}
// Compute a strictly future local time. Round-trip candidates to reject
// nonexistent spring-forward times and handle both hours in the autumn fold.
inline std::time_t next_local(int minutes,std::time_t now){
    std::tm today{};
    if(minutes<0||minutes>=1440||!localtime_r(&now,&today))return -1;
    for(int day=0;day<3;++day){
        auto date=today;
        date.tm_mday+=day;
        date.tm_hour=12;date.tm_min=date.tm_sec=0;date.tm_isdst=-1;
        if(std::mktime(&date)==-1)continue;
        std::time_t best=-1;
        for(int dst=-1;dst<=1;++dst){
            auto candidate=date;
            candidate.tm_hour=minutes/60;candidate.tm_min=minutes%60;candidate.tm_isdst=dst;
            auto time=std::mktime(&candidate);
            std::tm check{};
            if(time==-1||time<=now||!localtime_r(&time,&check))continue;
            if(check.tm_year!=date.tm_year||check.tm_yday!=date.tm_yday||
               check.tm_hour!=minutes/60||check.tm_min!=minutes%60||check.tm_sec!=0)continue;
            if(best==-1||time<best)best=time;
        }
        if(best!=-1)return best;
    }
    return -1;
}

class Timer {
public:
    using Clock = std::chrono::steady_clock;
    using TimePoint = Clock::time_point;
    void arm_minutes(int minutes, TimePoint now = Clock::now()) {
        cancel();
        if(minutes<=0||minutes>600)return;
        deadline_=now+std::chrono::minutes(minutes);
        armed_=true;
    }
    bool arm_clock(int minutes,std::time_t wall=std::time(nullptr)){
        auto next=next_local(minutes,wall);
        if(next==-1)return false;
        clockMinute_=minutes;
        target_=next;
        lastWall_=wall;
        lastTick_=Clock::now();
        offset_=local_label(wall,"%z");
        armed_=true;
        return true;
    }
    void cancel(){armed_=false;clockMinute_=-1;target_=-1;}
    // Stop trying after one power request. Keep the saved choice visible if the OS declines it.
    void finish_attempt(){armed_=false;}
    bool active() const {return armed_;}
    int clock_minute() const {return clockMinute_;}
    std::time_t target() const {return target_;}
    bool expired(TimePoint now=Clock::now(),std::time_t wall=std::time(nullptr)){
        if(!armed_)return false;
        if(clockMinute_<0)return now>=deadline_;
        if(wall==lastWall_)return wall>=target_;
        // A Pi can boot with an old clock. Reschedule after a clock correction
        // or zone change instead of powering off for a missed date at NTP sync.
        auto offset=local_label(wall,"%z");
        const auto elapsed=std::chrono::duration_cast<std::chrono::seconds>(now-lastTick_).count();
        const auto advance=wall-lastWall_;
        if(offset!=offset_||advance<0||advance>90||advance>elapsed+2||advance<elapsed-2){
            if(wall==target_&&local_label(wall,"%H:%M")==hhmm(clockMinute_))return true;
            if(!arm_clock(clockMinute_,wall))return false;
        }
        lastWall_=wall;
        lastTick_=now;
        return wall>=target_;
    }
    std::int64_t remaining_seconds(TimePoint now=Clock::now(),std::time_t wall=std::time(nullptr)) const {
        if(!armed_)return 0;
        if(clockMinute_>=0)return target_>wall?target_-wall:0;
        if(now>=deadline_)return 0;
        auto delta=deadline_-now;
        return std::chrono::duration_cast<std::chrono::seconds>(
            delta+std::chrono::seconds(1)-Clock::duration(1)).count();
    }
private:
    TimePoint deadline_{},lastTick_{};
    bool armed_=false;
    int clockMinute_=-1;
    std::time_t target_=-1,lastWall_=0;
    std::string offset_;
};
}

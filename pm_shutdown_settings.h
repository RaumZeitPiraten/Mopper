#pragma once
// Exactly one setting per host account. Read original minutes= files unchanged.
#include <filesystem>
#include <fstream>
#include <cstdlib>
#include <string>
#include <system_error>
#include <climits>

namespace pm_shutdown {
inline std::filesystem::path settings_path() {
    const char* xdg = std::getenv("XDG_CONFIG_HOME");
    if (xdg && *xdg) return std::filesystem::path(xdg)/"pimapper"/"shutdown-timer.conf";
    const char* home = std::getenv("HOME");
    if (home && *home) return std::filesystem::path(home)/".config"/"pimapper"/"shutdown-timer.conf";
    return {}; // No valid home directory: default to timer disabled.
}
struct Setting {int duration=0,clockMinute=-1;};
inline Setting load_setting(){
    std::ifstream in(settings_path());
    std::string line;
    if(!std::getline(in,line))return {};
    const bool clock=line.rfind("clockMinute=",0)==0;
    if(!clock&&line.rfind("minutes=",0)!=0)return {};
    const auto value=line.substr(clock?12:8);
    if(value.empty()||value.size()>(clock?4u:3u))return {};
    int minutes=0;
    for(char c:value){
        if(c<'0'||c>'9')return {};
        minutes=minutes*10+(c-'0');
    }
    if(clock&&minutes<1440)return {0,minutes};
    if(!clock&&minutes<=600)return {minutes,-1};
    return {};
}
inline bool save_setting(Setting setting){
    if(setting.duration<0||setting.duration>600||setting.clockMinute< -1||
       setting.clockMinute>=1440||(setting.clockMinute>=0&&setting.duration!=0))return false;
    const auto file = settings_path();
    if(file.empty())return false;
    std::error_code ec;
    std::filesystem::create_directories(file.parent_path(),ec);
    if(ec)return false;
    // Replacing one tiny configuration file atomically avoids partially written values.
    auto tmp=file;tmp += ".tmp";
    {
        std::ofstream out(tmp,std::ios::trunc);
        if(!out)return false;
        if(setting.clockMinute>=0)out<<"clockMinute="<<setting.clockMinute<<'\n';
        else out<<"minutes="<<setting.duration<<'\n';
        out.close();
        if(!out.good()){
            std::filesystem::remove(tmp,ec);
            return false;
        }
    }
    std::filesystem::rename(tmp,file,ec);
    if(ec){
        std::filesystem::remove(tmp,ec);
        return false;
    }
    return true;
}
}

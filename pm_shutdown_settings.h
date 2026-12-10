#pragma once
// PiMapper: persist shutdown duration between launches, not the running deadline.
// Storing a duration rather than a timestamp ensures a fresh countdown on every start.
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
inline int load_minutes() {
    const auto file = settings_path();
    if(file.empty()) return 0;
    std::ifstream in(file);
    std::string line;
    if(!std::getline(in,line) || line.rfind("minutes=",0)!=0) return 0;
    const std::string value=line.substr(8);
    if(value.empty() || value.size()>3) return 0;
    int minutes=0;
    for(char c:value){
        if(c<'0' || c>'9')return 0;
        minutes=minutes*10+(c-'0');
    }
    return (minutes>=0 && minutes<=600)?minutes:0;
}
inline bool save_minutes(int minutes){
    if(minutes<0 || minutes>600)return false;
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
        out<<"minutes="<<minutes<<'\n';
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

#pragma once
#include <filesystem>
#include <fstream>
#include <string>
#include <cstdlib>
#include <cmath>
#include <system_error>
namespace pm_project {
namespace fs=std::filesystem;
inline fs::path base(const char* env,const char* fallback){
    const char* v=std::getenv(env),*home=std::getenv("HOME");
    return v&&*v?fs::path(v):fs::path(home?home:".")/fallback;
}
inline fs::path default_root(){return base("XDG_DATA_HOME",".local/share")/"mapper";}
inline fs::path config(){return base("XDG_CONFIG_HOME",".config")/"mapper";}
inline constexpr const char* marker=".mopper-project";
inline fs::path root(){
    std::ifstream f(config()/"project-folder");std::string p;
    if(std::getline(f,p)&&!p.empty())return fs::path(p);
    return default_root();
}
inline bool is_default(const fs::path& p){
    return p.lexically_normal()==default_root().lexically_normal();
}
inline bool ready(const fs::path& p){
    std::error_code ec;
    return p.is_absolute() && fs::is_directory(p,ec) && !ec &&
        (is_default(p)||fs::is_regular_file(p/marker,ec));
}
inline bool save_setting(const char* name,const std::string& value){
    std::error_code ec;fs::create_directories(config(),ec);if(ec)return false;
    const auto dest=config()/name, temp=config()/(std::string(name)+".tmp");
    {std::ofstream f(temp,std::ios::binary|std::ios::trunc);if(!f)return false;f<<value<<"\n";f.flush();if(!f)return false;}
    fs::rename(temp,dest,ec);return !ec;
}
inline bool set_root(const fs::path& p){
    const auto s=p.string();
    return ready(p)&&s.find_first_of("\r\n\"")==std::string::npos&&save_setting("project-folder",s);
}
inline int fps_mode(){
    std::ifstream f(config()/"fps-cap");int n=-1;if(f>>n && (n==-1||n==0||n==30||n==60))return n;return -1;
}
inline int effective_fps(int mode,bool arm){
    return mode==-1?(arm?30:60):mode;
}
inline int effective_fps(int mode){
#if defined(__aarch64__) || defined(__arm__)
    return effective_fps(mode,true);
#else
    return effective_fps(mode,false);
#endif
}
}

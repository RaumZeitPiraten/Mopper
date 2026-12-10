#pragma once
// MAPPER v1.3.9 - unabhängige Sessions, nur Dateizugriffe bei Session-Aktionen.
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <algorithm>
#include <system_error>
#include <chrono>
#include <ctime>
#include <fcntl.h>
#include <unistd.h>
#include "pm_project.h"

namespace pm_sessions {
namespace fs=std::filesystem;

inline fs::path xdg_data(){
    const char* env=getenv("XDG_DATA_HOME");
    if(env && *env)return fs::path(env);
    const char* home=getenv("HOME");return fs::path(home?home:".")/".local/share";
}
inline fs::path xdg_config(){
    const char* env=getenv("XDG_CONFIG_HOME");
    if(env && *env)return fs::path(env);
    const char* home=getenv("HOME");return fs::path(home?home:".")/".config";
}
inline std::string trim(std::string value){
    const auto first=value.find_first_not_of(" \t\r\n");
    if(first==std::string::npos)return {};
    const auto last=value.find_last_not_of(" \t\r\n");
    return value.substr(first,last-first+1);
}
inline bool valid_name(const std::string& name){
    if(name.empty() || name.size()>90 || name=="." || name==".." || name.front()=='.')return false;
    if(name.back()=='.' || name.back()==' ')return false;
    for(unsigned char c:name)if(c<32 || c==127 || c=='/' || c=='\\' || c==':' || c=='"')return false;
    return name.find("..") == std::string::npos;
}
inline bool atomic_text(const fs::path& path,const std::string& value){
    const fs::path temp=fs::path(path.string()+".tmp");
    {std::ofstream out(temp,std::ios::trunc|std::ios::binary);
     if(!out)return false;
     out<<value;out.flush();if(!out.good())return false;
    }
    std::error_code ec;fs::rename(temp,path,ec);return !ec;
}
struct Manager {
    fs::path project_root=pm_project::root();
    fs::path directory=project_root/"sessions";
    fs::path config_dir=xdg_config()/"mapper";
    fs::path active_file=pm_project::is_default(project_root)?config_dir/"active-session":project_root/".active-session";
    std::string active_name="Standard";
    std::string error;
    fs::path path_for(const std::string& name) const {return directory/(name+".mapper");}
    fs::path current_path() const{return path_for(active_name);}
    bool initialize(const fs::path& legacy){
        std::error_code ec;
        if(!pm_project::is_default(project_root)&&!pm_project::ready(project_root)){
            error="Projektordner nicht erreichbar: "+project_root.string()+" (Laufwerk einhaengen oder project-folder in der MOPPER-Konfiguration korrigieren)";return false;
        }
        fs::create_directories(directory,ec);
        if(ec){error="Session-Ordner konnte nicht angelegt werden: "+ec.message();return false;}
        fs::create_directories(config_dir,ec);
        if(ec){error="Konfiguration konnte nicht angelegt werden: "+ec.message();return false;}
        const auto standard=path_for("Standard");
        // Never move/delete the old ~/.pimapper-state file.
        if(pm_project::is_default(project_root) && !fs::exists(standard) && fs::is_regular_file(legacy)){
            fs::copy_file(legacy,standard,fs::copy_options::none,ec);
            if(ec){error="Alte Projektdatei konnte nicht kopiert werden: "+ec.message();return false;}
            // The Physarum mask is stored NEXT TO the state and must be migrated too.
            const std::string prefix=legacy.filename().string()+".paint-";
            for(auto& e:fs::directory_iterator(legacy.parent_path(),ec)){
                if(ec)break;
                if(e.is_regular_file() && e.path().filename().string().rfind(prefix,0)==0){
                    std::string suffix=e.path().filename().string().substr(legacy.filename().string().size());
                    std::error_code mask_ec;
                    fs::copy_file(e.path(),fs::path(standard.string()+suffix),fs::copy_options::skip_existing,mask_ec);
                    if(mask_ec){error="Projektmaske konnte nicht uebernommen werden: "+mask_ec.message();return false;}
                }
            }
        }
        std::ifstream in(active_file);std::string chosen;
        if(in && std::getline(in,chosen)){
            chosen=trim(chosen);
            if(valid_name(chosen) && fs::is_regular_file(path_for(chosen)))active_name=chosen;
        }
        if(!fs::is_regular_file(current_path())){
            const auto names=list();if(!names.empty())return write_active(names.front());
            active_name="Standard";
            // A brand new install gets a valid empty state to remain selectable.
            if(!create_empty("Standard"))return false;
        }
        return write_active(active_name);
    }
    bool write_active(const std::string& name){
        if(!valid_name(name)||!fs::is_regular_file(path_for(name))){error="Session nicht vorhanden";return false;}
        if(!atomic_text(active_file,name+"\n")){error="Aktive Session konnte nicht gespeichert werden";return false;}
        active_name=name;return true;
    }
    bool create_empty(const std::string& name){
        if(!valid_name(name)){error="Sessionname ungueltig";return false;}
        const auto p=path_for(name);
        const int fd=open(p.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
        if(fd<0){error="Session existiert bereits oder ist nicht beschreibbar";return false;}
        const char header[]="pimapper-state v19\n";
        const ssize_t n=write(fd,header,sizeof(header)-1);
        const int status=close(fd);
        if(n!=ssize_t(sizeof(header)-1)||status!=0){std::error_code ec;fs::remove(p,ec);error="Leere Session konnte nicht gespeichert werden";return false;}
        return true;
    }
    std::vector<std::string> list() const {
        std::vector<std::string> out;std::error_code ec;
        for(const auto& e:fs::directory_iterator(directory,ec)){
            if(ec)break;
            if(!e.is_regular_file())continue;
            const auto p=e.path();
            if(p.extension()==".mapper"){
                auto name=p.stem().string();if(valid_name(name))out.push_back(name);
            }
        }
        std::sort(out.begin(),out.end());return out;
    }
    bool copy_project(const fs::path& from,const fs::path& to){
        std::error_code ec;
        if(!fs::copy_file(from,to,fs::copy_options::none,ec)){
            error="Session konnte nicht kopiert werden: "+ec.message();return false;
        }
        // Project-specific BMP masks are per state; never link mutable masks.
        const auto prefix=from.filename().string()+".paint-";
        std::vector<fs::path> created{to};
        for(const auto& e:fs::directory_iterator(from.parent_path(),ec)){
            if(ec)break;
            if(!e.is_regular_file())continue;
            const auto filename=e.path().filename().string();
            if(filename.rfind(prefix,0)!=0)continue;
            const auto target=fs::path(to.string()+filename.substr(from.filename().string().size()));
            ec.clear();fs::copy_file(e.path(),target,fs::copy_options::none,ec);
            if(ec){error="Sessionmaske konnte nicht kopiert werden: "+ec.message();break;}
            created.push_back(target);
        }
        if(ec){for(const auto& p:created){std::error_code ignored;fs::remove(p,ignored);}return false;}
        return true;
    }
    bool backup_current(){
        const auto from=current_path();
        if(!fs::is_regular_file(from)){error="Projektdatei fehlt";return false;}
        const auto backup=directory/"backups";
        std::error_code ec;fs::create_directories(backup,ec);
        if(ec){error="Backup-Ordner nicht beschreibbar";return false;}
        const auto now=std::chrono::system_clock::to_time_t(std::chrono::system_clock::now());
        std::tm tm{};localtime_r(&now,&tm);
        char stamp[32];strftime(stamp,sizeof(stamp),"%Y%m%d-%H%M%S",&tm);
        for(int i=0;i<100;i++){
            const auto target=backup/(active_name+"-"+stamp+(i?"-"+std::to_string(i):"")+".mapper");
            if(fs::exists(target))continue;
            return copy_project(from,target);
        }
        error="Zu viele Backups mit gleichem Zeitstempel";return false;
    }
};
} // namespace pm_sessions

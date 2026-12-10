#pragma once
// MAPPER local plugin registry: intentionally no network and no global updater.
// The Python installer validates manifests and builds native plugins. This
// header only exposes installed plugin locations for the MAPPER process.
// Never use manifest metadata as shell commands or arbitrary library paths.
#include <filesystem>
#include <fstream>
#include <regex>
#include <string>
#include <vector>
#include <cstdlib>

namespace mapper_plugins {
struct Plugin {
    std::string id;
    std::string version;
    std::string kind;
    std::filesystem::path directory;
};
inline bool safe_id(const std::string& id){
    if(id.size()<2 || id.size()>40 || id[0]<'a' || id[0]>'z')return false;
    for(char c:id)if(!((c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return false;
    return true;
}
inline std::filesystem::path root(){
    const char* xdg=std::getenv("XDG_DATA_HOME"),*home=std::getenv("HOME");
    const auto data=(xdg&&*xdg)?std::filesystem::path(xdg):
        std::filesystem::path(home?home:".")/".local/share";
    return data/"mapper/plugins";
}
inline std::string attribute(const std::string& json,const char* name){
    const std::regex re(std::string("\\\"")+name+"\\\"\\s*:\\s*\\\"([^\\\"]{1,80})\\\"");
    std::smatch m;
    return std::regex_search(json,m,re)?m[1].str():std::string();
}
inline Plugin inspect(const std::string& id){
    if(!safe_id(id))return {};
    const auto dir=root()/id;
    std::error_code ec;
    if(!std::filesystem::is_regular_file(dir/"manifest.json",ec))return {};
    std::ifstream file(dir/"manifest.json",std::ios::binary);
    std::string data(131073,'\0');file.read(&data[0],131073);
    if(file.gcount()<=0 || file.gcount()>131072)return {};
    data.resize(size_t(file.gcount()));
    if(attribute(data,"id")!=id)return {};
    if(attribute(data,"format")!="mapper-local-plugin-v1")return {};
    return {id,attribute(data,"version"),attribute(data,"kind"),dir};
}
inline std::vector<Plugin> installed(){
    std::vector<Plugin> result;
    std::error_code ec;
    if(!std::filesystem::is_directory(root(),ec))return result;
    for(const auto& e:std::filesystem::directory_iterator(root(),ec)){
        if(!e.is_directory(ec) || e.is_symlink(ec))continue;
        Plugin p=inspect(e.path().filename().string());
        if(!p.id.empty())result.push_back(p);
    }
    return result;
}
inline std::filesystem::path binary(const std::string& id,const std::string& name){
    if(!safe_id(id) || name.empty() || name.find('/')!=std::string::npos ||
       name.find('\\')!=std::string::npos || name=="." || name=="..")return {};
    const Plugin p=inspect(id);
    if(p.id.empty())return {};
    const auto file=p.directory/name;
    std::error_code ec;
    if(!std::filesystem::is_regular_file(file,ec) || std::filesystem::is_symlink(file,ec))return {};
    return file;
}
} // namespace mapper_plugins

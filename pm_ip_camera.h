#pragma once
#include <string>
#include <cctype>
namespace pm_ip_camera {
inline bool is_source(const std::string& s){return s.rfind("camera:ip:",0)==0;}
inline bool insecure(const std::string& s){return s.rfind("camera:ip:insecure:",0)==0;}
inline std::string uri(const std::string& s){return is_source(s)?s.substr(insecure(s)?19:10):std::string();}
inline bool valid_uri(const std::string& s){
    if(s.empty()||s.size()>2048)return false;
    for(unsigned char c:s)if(c<=32||c>=127||c=='"'||c=='\\'||c=='\'')return false;
    const auto sep=s.find("://");if(sep==std::string::npos)return false;
    const auto scheme=s.substr(0,sep);
    if(scheme!="rtsp"&&scheme!="rtsps"&&scheme!="http"&&scheme!="https")return false;
    const auto authority=s.substr(sep+3,s.find_first_of("/?#",sep+3)-(sep+3));
    // Credentials are intentionally not accepted in the authority. Session
    // files and diagnostics store the URL as plaintext; query tokens are also
    // unsuitable for this first version.
    if(authority.empty()||authority.find('@')!=std::string::npos||authority.find('%')!=std::string::npos)return false;
    return true;
}
}

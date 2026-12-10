#pragma once
#include <cstdio>
#include <string>
#include <sys/wait.h>

namespace pm_system_power {
struct Result { bool ok; std::string detail; };
// Fixed commands only; never elevate privileges, bypass inhibitors or replay.
inline const char* command(bool reboot) {
#ifdef __APPLE__
    return reboot ? "/usr/bin/osascript -e 'tell application \"System Events\" to restart' 2>&1"
                  : "/usr/bin/osascript -e 'tell application \"System Events\" to shut down' 2>&1";
#else
    return reboot ? "LC_ALL=C systemctl --no-ask-password reboot 2>&1"
                  : "LC_ALL=C systemctl --no-ask-password poweroff 2>&1";
#endif
}
inline Result run(const char* cmd) {
    FILE* pipe=popen(cmd,"r");
    if(!pipe)return {false,"Systemaktion konnte nicht gestartet werden."};
    std::string output;
    char line[256];
    while(fgets(line,sizeof(line),pipe)){
        if(output.size()<600)output.append(line);
    }
    const int status=pclose(pipe);
    if(status!=-1 && WIFEXITED(status) && WEXITSTATUS(status)==0)return {true,{}};
    while(!output.empty()&&(output.back()=='\n'||output.back()=='\r'||output.back()==' '))output.pop_back();
    for(char& c:output)if(static_cast<unsigned char>(c)<32)c=' ';
    if(output.size()>600)output.resize(600);
    if(output.empty())output="Systemaktion Exitstatus "+std::to_string(status!=-1&&WIFEXITED(status)?WEXITSTATUS(status):status)+"; Systemrechte pruefen.";
    return {false,output};
}
inline Result request(bool reboot){return run(command(reboot));}
}

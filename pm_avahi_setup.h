#pragma once
#include <cerrno>
#include <cstdlib>
#include <string>
#include <spawn.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>

extern char** environ;
namespace pm_avahi {
inline constexpr char command[]="sudo apt install avahi-daemon avahi-utils";
inline bool installed(){
    return access("/usr/bin/avahi-publish-service",X_OK)==0 &&
           (access("/usr/sbin/avahi-daemon",X_OK)==0 || access("/usr/bin/avahi-daemon",X_OK)==0);
}
inline bool can_install(){
    return access("/usr/bin/pkexec",X_OK)==0 && access("/usr/bin/apt-get",X_OK)==0;
}
struct Setup {
    pid_t pid=-1;
    int result=-1;
    std::string log;
    bool running()const{return pid>0;}
    bool start(){
        if(running() || installed() || !can_install())return false;
        result=-1;
        char path[]="/tmp/mopper-avahi-install-XXXXXX";
        int fd=mkstemp(path);
        if(fd<0){result=1;return false;}
        log=path;
        // Fixed executable and arguments: no shell, user input, or remote action.
        char pk[]="/usr/bin/pkexec", disable[]="--disable-internal-agent", apt[]="/usr/bin/apt-get";
        char install[]="install", yes[]="-y", daemon[]="avahi-daemon", utils[]="avahi-utils";
        char* argv[]={pk,disable,apt,install,yes,daemon,utils,nullptr};
        posix_spawn_file_actions_t actions;
        int err=posix_spawn_file_actions_init(&actions);
        if(!err){
            err=posix_spawn_file_actions_adddup2(&actions,fd,STDOUT_FILENO);
            if(!err)err=posix_spawn_file_actions_adddup2(&actions,fd,STDERR_FILENO);
            if(!err)err=posix_spawn_file_actions_addclose(&actions,fd);
            if(!err)err=posix_spawn_file_actions_addopen(&actions,STDIN_FILENO,"/dev/null",O_RDONLY,0);
            if(!err)err=posix_spawn(&pid,pk,&actions,nullptr,argv,environ);
            posix_spawn_file_actions_destroy(&actions);
        }
        close(fd);
        if(err){pid=-1;result=1;return false;}
        return true;
    }
    bool poll(){
        if(!running())return false;
        int status=0;pid_t done=waitpid(pid,&status,WNOHANG);
        if(done==0 || (done<0 && errno==EINTR))return false;
        pid=-1;
        result=done>0 && WIFEXITED(status) && WEXITSTATUS(status)==0 && installed()?0:1;
        return true;
    }
    const char* label()const{
        if(running())return "NETZWERKERKENNUNG · INSTALLIERT WIRD …";
        if(installed())return "NETZWERKERKENNUNG (AVAHI) · INSTALLIERT";
        if(result==1)return "AVAHI · ERNEUT INSTALLIEREN";
        return "NETZWERKERKENNUNG INSTALLIEREN";
    }
};
inline Setup& setup(){static Setup job;return job;}
}

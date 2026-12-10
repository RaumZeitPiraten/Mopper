#pragma once
#include "depth_settings.h"
#include "plugin_registry.h"
#include <dlfcn.h>
#include <memory>
#include <map>
#include <string>
#include <cstdio>
#include <spawn.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
extern char** environ;
// Optional library; old installs and other plugin ABIs remain unaffected.
namespace pm_depth_host {
struct Api {
 void* handle=nullptr;
 decltype(&pm_depth_create) create=nullptr;
 decltype(&pm_depth_destroy) destroy=nullptr;
 decltype(&pm_depth_process) process=nullptr;
 decltype(&pm_depth_set_quality) setQuality=nullptr;
 std::string dir;
 Api(){
  auto path=mapper_plugins::binary("depth","libpmdepth.so");if(path.empty())return;
  handle=dlopen(path.c_str(),RTLD_NOW|RTLD_LOCAL);
  if(!handle){std::fprintf(stderr,"[Depth] %s\n",dlerror());return;}
  auto version=reinterpret_cast<decltype(&pm_depth_api_version)>(dlsym(handle,"pm_depth_api_version"));
  create=reinterpret_cast<decltype(create)>(dlsym(handle,"pm_depth_create"));
  destroy=reinterpret_cast<decltype(destroy)>(dlsym(handle,"pm_depth_destroy"));
  process=reinterpret_cast<decltype(process)>(dlsym(handle,"pm_depth_process"));
  if(!version||version()!=1||!create||!destroy||!process){
   std::fprintf(stderr,"[Depth] Inkompatible Plugin-API\n");dlclose(handle);handle=nullptr;create=nullptr;destroy=nullptr;process=nullptr;return;
  }
  setQuality=reinterpret_cast<decltype(setQuality)>(dlsym(handle,"pm_depth_set_quality"));
  dir=path.parent_path().string();
 }
 // Keep library resident for all source instances until process termination.
};
inline Api& api(){static Api a;return a;}
inline bool available(){return api().process!=nullptr;}
inline bool extended(){return api().setQuality!=nullptr;}
inline std::filesystem::path ai_root(){return mapper_plugins::root().parent_path()/"depth-ai";}
inline bool ai_installed(){
 std::error_code ec;
 return std::filesystem::is_regular_file(ai_root()/"venv/bin/python",ec)&&
        std::filesystem::is_regular_file(ai_root()/"model-small.onnx",ec)&&
        std::filesystem::file_size(ai_root()/"model-small.onnx",ec)>0&&!ec;
}
inline std::string setup_command(){
 std::string quoted="'";for(char c:(std::filesystem::path(api().dir)/"KI_Aktivieren.sh").string()){
  if(c=='\'')quoted+="'\"'\"'";else quoted+=c;
 }return "bash "+quoted+"'";
}
struct Setup {
 pid_t pid=-1;int result=-1;std::string detail;
 bool running()const{return pid>0;}
 std::filesystem::path log()const{return ai_root()/"install.log";}
 bool start(){
  if(running())return false;
  detail.clear();result=-1;
  auto script=(std::filesystem::path(api().dir)/"KI_Aktivieren.sh").string();
  std::error_code ec;std::filesystem::create_directories(ai_root(),ec);
  if(ec||!std::filesystem::is_regular_file(script,ec)){detail="Installationsskript fehlt oder Ordner nicht beschreibbar.";result=1;return false;}
  std::string logPath=log().string();
  char bash[]="/bin/bash";char* args[]={bash,script.data(),nullptr};
  posix_spawn_file_actions_t actions;
  if(posix_spawn_file_actions_init(&actions)!=0){result=1;detail="Prozess konnte nicht vorbereitet werden.";return false;}
  int err=posix_spawn_file_actions_addopen(&actions,STDOUT_FILENO,logPath.c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);
  if(!err)err=posix_spawn_file_actions_adddup2(&actions,STDOUT_FILENO,STDERR_FILENO);
  if(!err)err=posix_spawn_file_actions_addopen(&actions,STDIN_FILENO,"/dev/null",O_RDONLY,0);
  if(!err)err=posix_spawn(&pid,bash,&actions,nullptr,args,environ);
  posix_spawn_file_actions_destroy(&actions);
  if(err){pid=-1;result=1;detail="Installationsprozess konnte nicht gestartet werden.";return false;}
  return true;
 }
 bool poll(){
  if(!running())return false;
  int status=0;pid_t done=waitpid(pid,&status,WNOHANG);
  if(done==0||(done<0&&errno==EINTR))return false;
  pid=-1;result=done>0&&WIFEXITED(status)&&WEXITSTATUS(status)==0&&ai_installed()?0:1;
  detail=result==0?"KI INSTALLIERT":"KI-INSTALLATION FEHLGESCHLAGEN";
  return true;
 }
};
inline Setup& setup(){static Setup job;return job;}
struct Runner{
 void* state=nullptr;
 std::string source,status="TIEFE BEREIT";
 Runner(std::string s):source(std::move(s)){auto& a=api();if(a.create)state=a.create(a.dir.c_str());}
 ~Runner(){if(state)api().destroy(state);}
 bool process(const uint8_t* data,int w,int h,bool yuv,uint64_t serial,uint64_t epoch,const PMDepthSettings& settings,PMDepthOutput& out,int quality=0,float smoothing=.35f){
  if(!state||!api().process)return false;
  PMDepthSettings cfg=settings;
  if(api().setQuality)api().setQuality(state,quality,smoothing);
  else if(cfg.view>2)cfg.view=0;
  const bool valid=api().process(state,data,w,h,yuv?1:0,serial,epoch,&cfg,&out)>0;
  status=out.status?out.status:"TIEFE BEREIT";return valid;
 }
};
inline std::shared_ptr<Runner> acquire(uint64_t group,const std::string& source){
 static std::map<std::pair<uint64_t,std::string>,std::weak_ptr<Runner>> instances;
 if(!available())return {};
 for(auto it=instances.begin();it!=instances.end();)if(it->second.expired())it=instances.erase(it);else ++it;
 if(!group)return std::make_shared<Runner>(source);
 auto& ref=instances[{group,source}];auto p=ref.lock();
 if(!p){p=std::make_shared<Runner>(source);ref=p;}return p;
}
}

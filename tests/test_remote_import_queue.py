"""Exercise actual C++ remote poll scheduling with a minimal remote stub."""
from pathlib import Path
import subprocess,tempfile
base=Path(__file__).resolve().parents[1]
s=(base/'pimapper-modular.cpp').read_text()
region=s[s.index('static void remote_tick(){'):s.index('static bool remote_start_enabled(',s.index('static void remote_tick(){'))]
pre=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <map>
#include <string>
#include <vector>
static uint32_t tick=1000;
static uint32_t SDL_GetTicks(){return tick;}
static uint64_t g_remoteImportRevision=0;
static std::string g_remoteImportMessage;
static std::vector<std::string> g_remoteImportQueue;
static std::map<std::string,std::string> g_remoteImportResults;
static uint32_t g_remoteLastImport=0;
struct Remote{
    bool enabled=true;uint32_t lastPublish=0;std::vector<std::string> commands;
    template<class F>void poll(F f){for(const auto& c:commands)f(c);commands.clear();}
    void pollQr(uint32_t){}
    void publish(std::string,uint32_t now){lastPublish=now;}
}g_remote;
static bool busy=false;static bool remote_conversion_busy(){return busy;}
static std::string remote_status_json(){return "{}";}
static std::vector<std::string> imported;
static std::string power;
static void replacement_remote(const std::string&){}
static void remote_command(const std::string& cmd){
    if(cmd.rfind("PWR 1 ",0)==0)power=cmd;
    if(cmd.rfind("UPL 1 ",0)==0){imported.push_back(cmd);++g_remoteImportRevision;g_remoteImportMessage="Medium hinzugefuegt";}
}
'''
post=r'''
int main(){
    g_remote.commands={"UPL 1 a.mp4","UPL 1 b.mp4","UPL 1 a.mp4","UPL 1 c.mp4","UPL 1 ../malicious"};
    remote_tick();assert(imported.size()==1&&g_remoteImportQueue.size()==2&&g_remoteImportResults.count("a.mp4"));
    tick+=500;remote_tick();assert(imported.size()==1);
    tick+=300;remote_tick();assert(imported.size()==2&&g_remoteImportResults.count("b.mp4"));
    tick+=800;g_remote.commands={"UPL 1 a.mp4","UPL 1 b.mp4"};remote_tick();
    assert(imported.size()==3&&g_remoteImportQueue.empty()&&g_remoteImportResults.count("c.mp4"));
    busy=true;g_remote.commands={"UPL 1 d.mp4","PWR 1 reboot"};tick+=800;remote_tick();assert(imported.size()==3&&g_remoteImportResults.count("d.mp4")&&power=="PWR 1 reboot");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    cpp=Path(tmp)/'test.cpp';cpp.write_text(pre+region+post)
    exe=Path(tmp)/'test';subprocess.run(['g++','-std=c++17',str(cpp),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
print('Remote native queue: serial imports, 800 ms spacing, duplicate/invalid request protection OK')

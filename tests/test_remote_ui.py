"""Exercise the actual native Remote switch + QR actions with a stub backend."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
src=(root/'pimapper-modular.cpp').read_text()
region=src[src.index('static bool remote_start_enabled('):src.index('static bool param_inside',src.index('static bool remote_start_enabled('))]
pre=r'''
#include <cassert>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <cstdio>
#include <cstdint>
struct SDL_Window{};
#define SDL_MESSAGEBOX_ERROR 0
#define SDL_BUTTON_LMASK 1
static SDL_Window window;
static void SDL_ShowSimpleMessageBox(int,const char*,const char*,SDL_Window*){}
static SDL_Window* SDL_GetMouseFocus(){return &window;}
static unsigned SDL_GetWindowID(SDL_Window*){return 42;}
static unsigned SDL_GetMouseState(int*,int*){return 1;}
static uint32_t SDL_GetTicks(){return 1000;}
static bool g_remoteQrWaitForRelease=false,g_remoteQrDismissClick=false,g_remoteMicPreview=false,g_micTrigger=false;
static unsigned g_remoteQrWindow=0;
static void mic_stop(){}
static std::vector<std::string> g_remoteImportQueue,g_remoteImportResults;
struct Remote {
    bool enabled=false,failed=false,qrVisible=false,qrReady=false,qrError=false;
    unsigned qrLastRead=0,qrStartTick=0,starts=0;
    bool start(std::string,std::string,bool){++starts;enabled=true;qrVisible=true;return true;}
    void requestPairingPin(){}
    void stop(){enabled=false;qrVisible=false;}
} g_remote;
namespace pm_project {
    bool ready(std::filesystem::path){return true;}
    bool is_default(std::filesystem::path){return true;}
}
struct Session {std::filesystem::path project_root;} g_sessionManager;
static std::filesystem::path remote_enabled_path(){return g_sessionManager.project_root/"remote-enabled";}
'''
post=r'''
int main(int argc,char** argv){
    g_sessionManager.project_root=argv[1];
    remote_toggle(&window);
    assert(g_remote.enabled&&!g_remote.qrVisible&&g_remote.starts==1);
    assert(std::filesystem::exists(remote_enabled_path()));
    remote_show_qr(&window);
    assert(g_remote.enabled&&g_remote.qrVisible&&g_remote.starts==1&&g_remoteQrWindow==42);
    g_remote.qrVisible=false; // close overlay
    assert(g_remote.enabled&&std::filesystem::exists(remote_enabled_path()));
    remote_show_qr(&window);
    assert(g_remote.starts==1&&g_remote.qrVisible);
    remote_toggle(&window);
    assert(!g_remote.enabled&&!g_remote.qrVisible&&!std::filesystem::exists(remote_enabled_path()));
    remote_show_qr(&window);
    assert(g_remote.enabled&&g_remote.qrVisible&&g_remote.starts==2);
    remote_toggle(&window);
    assert(!std::filesystem::exists(remote_enabled_path()));
}
'''
assert 'if(e.action==PA_REMOTE_TOGGLE)return g_remote.enabled;' in src
assert 'heading(TG_REMOTE,"REMOTE")' in src
assert 'heading(TG_GENERAL,"SYSTEMSTART / SHUTDOWN")' in src
with tempfile.TemporaryDirectory() as d:
    p=Path(d); (p/'test.cpp').write_text(pre+region+post)
    subprocess.run(['g++','-std=c++17',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test'),d],check=True)
print('Independent remote switch / persistent flag / QR on demand OK')

"""Run project chooser with a fake GTK client; compile native async lifecycle."""
from pathlib import Path
import os
import subprocess
import tempfile
import shutil
import sys

base=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    source=root/'source';(source/'sessions').mkdir(parents=True)
    (source/'sessions/Test.mapper').write_text('pimapper-state v19\n')
    dest=root/'new project';dest.mkdir()
    existing=root/'existing';existing.mkdir();(existing/'.mopper-project').write_text('MOPPER PROJECT 1\n')
    invalid=root/'invalid';invalid.mkdir();(invalid/'unrelated').write_text('do not touch')
    result=root/'result'
    fake=root/'zenity'
    fake.write_text('''#!/usr/bin/env python3
import os,sys,time
a=sys.argv
if '--file-selection' in a:
    time.sleep(float(os.environ.get('DELAY','0')))
    if os.environ.get('CANCEL')=='1':sys.exit(1)
    print(os.environ['DEST'])
elif '--radiolist' in a:print(os.environ.get('MODE','BESTAND KOPIEREN'))
elif '--progress' in a:sys.stdin.read()
elif '--question' in a:sys.exit(int(os.environ.get('DECLINE','0')))
''')
    fake.chmod(0o755)
    env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],DEST=str(dest))
    args=[sys.executable,str(base/'project_dialog.py'),'--source',str(source),'--active','Test','--result',str(result)]
    def invoke(**kw):return subprocess.run(args,env=dict(env,**kw)).returncode
    assert invoke(CANCEL='1')==1 and not result.exists()
    assert invoke()==0 and result.read_text().strip()==str(dest)
    assert (dest/'sessions/Test.mapper').is_file()
    result.unlink()
    assert invoke(DEST=str(existing),DECLINE='1')==1 and not result.exists()
    assert invoke(DEST=str(existing))==0 and result.read_text().strip()==str(existing)
    result.unlink()
    assert invoke(DEST=str(invalid))==2 and not result.exists() and (invalid/'unrelated').read_text()=='do not touch'
    # Real async child; use same native code with SDL calls recorded.
    for name in ('project_dialog.py','project_storage.py'):shutil.copy2(base/name,root/name)
    src=(base/'pimapper-modular.cpp').read_text()
    region=src[src.index('struct PMProjectDialog {'):src.index('static void pm_session_switch(')]
    pre=r'''
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <cassert>
#include <chrono>
#include <thread>
#include <cerrno>
#include <cstdlib>
#include <cstdio>
#include <unistd.h>
#include <spawn.h>
#include <signal.h>
#include <sys/wait.h>
#include "pm_project.h"
struct Window{Window* sdl=this;bool timelinePinned=true;unsigned flags=1;};
enum{SDL_WINDOW_SHOWN=1,SDL_WINDOW_HIDDEN=2,SDL_FALSE=0,SDL_ENABLE=1};
static unsigned SDL_GetWindowFlags(Window* w){return w->flags;}
static void SDL_ShowWindow(Window* w){w->flags=SDL_WINDOW_SHOWN;}
static void SDL_HideWindow(Window* w){w->flags=SDL_WINDOW_HIDDEN;}
static void SDL_CaptureMouse(int){}
static void SDL_ShowCursor(int){}
static void timeline_set_pinned(Window& w,bool pin){assert(w.timelinePinned==pin);}
static Window editor,tool,overview;
static Window* g_editor=&editor,*g_timelineTool=&tool,*g_overviewTool=&overview;
static void close_timeline_tool(){SDL_HideWindow(g_timelineTool);}
static bool g_sessionEnabled=true,g_editMode=true;
static struct {bool enabled=false;}g_remote;
static struct {std::filesystem::path project_root;std::string active_name="Test";}g_sessionManager;
static std::string g_pendingSessionPath;
static void pm_session_error(Window&,const std::string& e){fprintf(stderr,"error: %s\n",e.c_str());assert(false);}
static bool pm_session_save_project(Window&){return true;}
'''
    post=r'''
int main(int argc,char** argv){
    g_sessionManager.project_root=argv[1];
    setenv("DEST",argv[2],1);setenv("DELAY","0.6",1);setenv("CANCEL","1",1);
    auto start=std::chrono::steady_clock::now();
    pm_project_choose(editor);
    assert(pm_project_dialog_busy());
    assert(tool.flags==SDL_WINDOW_HIDDEN && overview.flags==SDL_WINDOW_HIDDEN);
    pm_project_poll_dialog();
    assert(pm_project_dialog_busy());
    assert(std::chrono::steady_clock::now()-start<std::chrono::milliseconds(400));
    // Second click cannot launch a second chooser.
    auto child=g_projectDialog.pid;pm_project_choose(editor);assert(g_projectDialog.pid==child);
    while(pm_project_dialog_busy()){pm_project_poll_dialog();std::this_thread::sleep_for(std::chrono::milliseconds(20));}
    assert(tool.flags==SDL_WINDOW_SHOWN && overview.flags==SDL_WINDOW_SHOWN && tool.timelinePinned);
    assert(g_pendingSessionPath.empty());
    unsetenv("CANCEL");setenv("DELAY","0",1);
    pm_project_choose(editor);
    while(pm_project_dialog_busy()){pm_project_poll_dialog();std::this_thread::sleep_for(std::chrono::milliseconds(20));}
    assert(pm_project::root()==argv[2]);
    assert(g_pendingSessionPath==(std::filesystem::path(argv[2])/"sessions").string());
    puts("Native chooser nonblocking, hidden tools, cancel restore, confirmed project restart OK");
}
'''
    cpp=root/'test.cpp';cpp.write_text(pre+region+post)
    exe=root/'native_test'
    subprocess.run(['g++','-std=c++17','-I',str(base),str(cpp),'-o',str(exe)],check=True)
    subprocess.run([str(exe),str(source),str(existing)],env=dict(env,XDG_CONFIG_HOME=str(root/'config')),check=True)
print('Project chooser confirmation, migration, cancellation, invalid folder and event-loop lifecycle OK')

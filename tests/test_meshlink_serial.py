"""Compile the actual native serial loop with a clock shim and exercise a PTY."""
from pathlib import Path
import tempfile, subprocess, os
source = (Path(__file__).resolve().parents[1] / 'pimapper-modular.cpp').read_text()
section=source[source.index('static std::string g_serialPort;'):source.index('static const float g_layerColors')]
preamble=r'''
#include <algorithm>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <mutex>
#include <thread>
#include <vector>
#include <fcntl.h>
#include <termios.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <pty.h>
#include "pm_meshlink.h"
#include "pm_esp_traffic.h"
#include "pm_project.h"
static uint32_t SDL_GetTicks(){
    using namespace std::chrono;
    static const auto start=steady_clock::now();
    return duration_cast<milliseconds>(steady_clock::now()-start).count();
}
'''
test=r'''
static bool until(auto test,int ms=3000){
    for(int i=0;i<ms/10;++i){if(test())return true;usleep(10000);}
    return test();
}
int main(){
    int master,slave;
    assert(openpty(&master,&slave,nullptr,nullptr,nullptr)==0);
    fcntl(master,F_SETFL,O_NONBLOCK);fcntl(slave,F_SETFL,O_NONBLOCK);
    g_serialRunning=true;
    std::thread t([&](){serial_session(slave);});
    assert(until([](){return g_bridgeReady.load();}));
    char buf[256];assert(read(master,buf,sizeof(buf))<0); // no legacy ping
    const std::string packet="triggerID 7\r\nfunctionID 71\r\nval1 0\r\nval2 0\r\nval3 0\r\nval4 0\r\nval5 0\r\nval6 0\r\n";
    assert(write(master,packet.data(),10)==10);
    usleep(30000);
    assert(write(master,packet.data()+10,packet.size()-10)==int(packet.size()-10));
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTriggerQueue.size()==1;}));
    {std::lock_guard<std::mutex> l(g_espMtx);auto a=g_espTriggerQueue[0];assert(a.id==7&&a.val1==0&&a.strength==255&&g_espTraffic.recent(0).function==71);}
    esp_send_id(7);
    std::string tx;
    assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.find('\n')!=std::string::npos;}));
    assert(tx=="7,70,0,0,0,0,0,0\n");
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTraffic.tx==1 && g_espTraffic.recent(0).kind==pm_esp::Kind::TxUsb;}));
    esp_send_id(8,pm_meshlink::target_global);tx.clear();
    assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.find('\n')!=std::string::npos;}));
    assert(tx=="8,0,0,0,0,0,0,0\n");
    // addressed MOPPER 2, own event, and status are not accepted on MOPPER 1.
    auto send=[&](int fn,int id=7){
        std::string msg="triggerID "+std::to_string(id)+"\r\nfunctionID "+std::to_string(fn)+"\r\nval1 0\r\nval2 0\r\nval3 0\r\nval4 0\r\nval5 0\r\nval6 0\r\n";
        assert(write(master,msg.data(),msg.size())==int(msg.size()));
    };
    send(73);send(70);send(72);send(71,0);
    usleep(100000);
    {std::lock_guard<std::mutex> l(g_espMtx);assert(g_espTriggerQueue.size()==4);for(size_t i=1;i<4;++i)assert(!g_espTriggerQueue[i].routed);}
    auto r=g_meshRouting;r.instance=2;assert(esp_save_routing(r));
    send(71);send(73);
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTriggerQueue.size()==2 && g_espTraffic.recent(0).function==73 && !g_espTriggerQueue[0].routed && g_espTriggerQueue[1].routed;}));
    esp_send_id(9,pm_meshlink::target_first+2);tx.clear();
    assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.find('\n')!=std::string::npos;}));
    assert(tx=="9,75,0,0,0,0,0,0\n");
    esp_send_id(10);tx.clear();
    assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.find('\n')!=std::string::npos;}));
    assert(tx=="10,72,0,0,0,0,0,0\n");
    r.other_events=true;r.global=false;r.mic=false;assert(esp_save_routing(r));
    auto saved=esp_load_routing();assert(saved.instance==2&&saved.other_events&&!saved.global&&!saved.mic);
    send(70);send(72);send(0);send(50);send(75);
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTriggerQueue.size()==7;}));
    usleep(100000);
    {std::lock_guard<std::mutex> l(g_espMtx);assert(g_espTriggerQueue.size()==7);assert(g_espTriggerQueue[2].routed);for(size_t i=3;i<7;++i)assert(!g_espTriggerQueue[i].routed);}
    close(master);t.join();close(slave);
}
'''
# Avoid an abbreviated template parameter (C++20): build in production dialect.
test=test.replace('static bool until(auto test','template<class F> static bool until(F test')
with tempfile.TemporaryDirectory() as work:
    src=Path(work)/'test.cpp'
    src.write_text(preamble+section+test)
    subprocess.run(['g++','-std=c++17','-pthread','-I',str(Path(__file__).resolve().parents[1]),str(src),'-lutil','-o',str(Path(work)/'test')],check=True)
    subprocess.run([str(Path(work)/'test')],check=True,timeout=15,env={**os.environ,'XDG_CONFIG_HOME':work})

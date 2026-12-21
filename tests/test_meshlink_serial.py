"""Compile the actual native serial loop with a clock shim and exercise a PTY."""
from pathlib import Path
import tempfile, subprocess, os, hmac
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
#include <sys/wait.h>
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
    const std::string packet="triggerID 7\r\nfunctionID 70\r\nval1 0\r\nval2 0\r\nval3 0\r\nval4 0\r\nval5 0\r\nval6 0\r\n";
    assert(write(master,packet.data(),10)==10);
    usleep(30000);
    assert(write(master,packet.data()+10,packet.size()-10)==int(packet.size()-10));
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTriggerQueue.size()==1;}));
    {std::lock_guard<std::mutex> l(g_espMtx);auto a=g_espTriggerQueue[0];assert(a.id==7&&a.val1==0&&a.strength==255&&g_espTraffic.recent(0).function==70);}
    esp_send_id(7);
    std::string tx;
    assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.find('\n')!=std::string::npos;}));
    assert(tx=="7,70,0,0,0,0,0,0\n");
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTraffic.tx==1 && g_espTraffic.recent(0).kind==pm_esp::Kind::TxUsb;}));
    esp_send_id(8,pm_meshlink::target_global);tx.clear();
    assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.find('\n')!=std::string::npos;}));
    assert(tx=="8,0,0,0,0,0,0,0\n");
    auto send=[&](int fn,int id=7){
        std::string msg="triggerID "+std::to_string(id)+"\r\nfunctionID "+std::to_string(fn)+"\r\nval1 0\r\nval2 0\r\nval3 0\r\nval4 0\r\nval5 0\r\nval6 0\r\n";
        assert(write(master,msg.data(),msg.size())==int(msg.size()));
    };
    {std::lock_guard<std::mutex> l(g_espMtx);g_videoReplies.update((1u<<7)|(1u<<12));}
    auto expect=[&](std::string value){
        tx.clear();
        assert(until([&](){int n=read(master,buf,sizeof(buf));if(n>0)tx.append(buf,n);return tx.size()>=value.size();}));
        assert(tx==value);
    };
    send(71);send(73);send(31,8);send(31,7);
    expect(pm_meshlink::encode(7,71));
    send(31,0);
    expect(pm_meshlink::encode(7,71)+pm_meshlink::encode(12,71));
    {std::lock_guard<std::mutex> l(g_espMtx);
        assert(g_remoteTraffic.rx==6 && g_remoteTraffic.lastRx.id==0 && g_remoteTraffic.lastRx.function==31);
        assert(g_remoteTraffic.lastTx.function==71 && g_espTraffic.rx==1 && g_espTriggerQueue.size()==1);
    }
    esp_send_id(9,pm_meshlink::target_default,true);
    expect(pm_meshlink::encode(9,71));
    auto r=g_meshRouting;r.global=false;r.mic=false;assert(esp_save_routing(r));
    auto saved=esp_load_routing();assert(!saved.global&&!saved.mic);
    send(70);send(0);send(50);
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTriggerQueue.size()==4;}));
    {std::lock_guard<std::mutex> l(g_espMtx);assert(g_espTriggerQueue[1].routed&&!g_espTriggerQueue[2].routed&&!g_espTriggerQueue[3].routed);}
    // Actual meshLINK frame format. The test only contains the serial loop, never a power command.
    auto control=[&](int fn,const std::array<int,6>& values){
        std::string msg="triggerID 252\r\nfunctionID "+std::to_string(fn)+"\r\n";
        for(int i=0;i<6;++i)msg+="val"+std::to_string(i+1)+" "+std::to_string(values[i])+"\r\n";
        assert(write(master,msg.data(),msg.size())==int(msg.size()));
    };
    const std::array<int,6> nonce{1,2,3,4,5,6},tag{TEST_TAG};
    control(81,tag);control(80,nonce);control(81,{0,0,0,0,0,0});
    send(70);
    assert(until([](){std::lock_guard<std::mutex> l(g_espMtx);return g_espTriggerQueue.size()==5;}));
    assert(!g_meshPiShutdown.load());
    for(int i=0;i<3;i++){control(80,nonce);control(81,tag);}
    assert(until([](){return g_meshPiShutdown.load();}));
    close(master);t.join();close(slave);
    g_meshPiShutdown=false;
    MeshPiReceiver restarted;
    pm_meshlink::Packet n{252,80,1,2,3,4,5,6},mac{252,81,TEST_TAG};
    restarted.receive(n,100);restarted.receive(mac,110);
    assert(!g_meshPiShutdown.load());
    restarted.receive(n,200);restarted.receive(mac,5200);
    assert(restarted.pending.empty());
}
'''
# Avoid an abbreviated template parameter (C++20): build in production dialect.
test=test.replace('static bool until(auto test','template<class F> static bool until(F test')
with tempfile.TemporaryDirectory() as work:
    src=Path(work)/'test.cpp'
    key=os.urandom(32)
    (Path(work)/'meshPi.key').write_text(key.hex())
    verifier=(Path(__file__).resolve().parents[1]/'meshpi_verify.py').read_text()
    verifier=verifier.replace('/etc/meshpi/meshPi.key','meshPi.key').replace('/var/lib/meshpi/seen.sqlite3','seen.sqlite3')
    (Path(work)/'meshpi_verify.py').write_text(verifier)
    section=section.replace('/etc/meshpi/meshPi.key','meshPi.key')
    tag=hmac.digest(key,b'PIOFF1'+bytes(range(1,7)),'sha256')[:6]
    src.write_text(preamble+section+test.replace('TEST_TAG',','.join(map(str,tag))))
    subprocess.run(['g++','-std=c++17','-pthread','-I',str(Path(__file__).resolve().parents[1]),str(src),'-lutil','-o',str(Path(work)/'test')],check=True)
    subprocess.run([str(Path(work)/'test')],check=True,timeout=15,cwd=work,env={**os.environ,'XDG_CONFIG_HOME':work})

#include "pm_remote_bridge.h"
#include <cassert>
int main(){
    char path[]="/tmp/mopper-test-qr-XXXXXX";
    int fd=mkstemp(path);assert(fd>=0);close(fd);
    pm_remote::Bridge bridge;bridge.enabled=true;bridge.qrPath=path;
    {std::ofstream f(path);f<<"MAPPER_QR_V1\n192.168.1.15:8765\n21\n";for(int i=0;i<21;i++)f<<std::string(21,'0')<<'\n';}
    bridge.qrVisible=false;bridge.pollQr(1000);
    assert(bridge.qrAddress=="192.168.1.15:8765" && !bridge.qrReady && bridge.qrPin.empty());
    bridge.requestPairingPin();assert(std::filesystem::exists(std::string(path)+".pair"));
    {std::ofstream f(std::string(path)+".pin");f<<"0123\n";}
    bridge.qrVisible=true;bridge.pollQr(2100);
    assert(bridge.qrReady && bridge.qrPin=="0123");
    bridge.qrVisible=false;bridge.qrStartTick=1000;
    bridge.expirePinDisplay(11001);assert(bridge.pinVisible&&bridge.qrPin=="0123");
    bridge.pollQr(12000);assert(bridge.pinVisible&&bridge.qrPin=="0123");
    bridge.expirePinDisplay(46000);assert(!bridge.pinVisible&&bridge.qrPin.empty());
    bridge.requestPairingPin();assert(bridge.qrPin.empty());
    {std::ofstream f(path);f<<"MAPPER_QR_V1\n192.168.1.16:8766\n21\n";}
    bridge.pollQr(47000);assert(bridge.qrAddress=="192.168.1.16:8766");
    bridge.stop();
}

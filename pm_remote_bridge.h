#pragma once
// MAPPER LAN remote bridge, beta 1.3.89. Network I/O lives in a separate
// Python HTTP process; the rendering thread receives only local UDP commands.
// No SDL/OpenGL access from background threads. Disabled unless explicitly enabled.
#include <cstdint>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <signal.h>
#include <fcntl.h>
#include <unistd.h>
#include <spawn.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include <utility>
#include <functional>
#include <filesystem>

extern char **environ;
namespace pm_remote {
struct Bridge {
    int controlFd=-1;
    pid_t child=-1;
    std::string statusPath;
    std::string qrPath;
    std::string qrPin; // one-use PIN, only displayed in the manually opened QR overlay
    std::string qrAddress; // non-secret LAN endpoint label for the overlay
    std::vector<std::string> qrMatrix;
    bool qrVisible=false;
    bool pinVisible=false; // separate display lifetime; QR stays at ten seconds
    static constexpr uint32_t PinDisplayMs=45000u;
    bool qrReady=false;
    bool qrError=false;
    int qrSide=250; // wheel-adjustable displayed size, in logical SDL pixels
    uint32_t qrStartTick=0;
    uint32_t qrLastRead=0;
    unsigned controlPort=0;
    bool enabled=false;
    bool failed=false; // unexpected backend exit; native overlay keeps the error visible
    uint32_t lastPublish=0;

    ~Bridge(){ stop(); }
    bool start(const std::string& root=".",const std::string& uploadDir="",bool requireMarker=false) {
        if(enabled)return true;
        if(access((root+"/remote_control.py").c_str(),R_OK)!=0){
            std::fprintf(stderr,"[REMOTE] remote_control.py fehlt\n");return false;
        }
        int fd=::socket(AF_INET,SOCK_DGRAM,0);
        if(fd<0)return false;
        sockaddr_in addr{}; addr.sin_family=AF_INET;
        addr.sin_addr.s_addr=htonl(INADDR_LOOPBACK); addr.sin_port=0;
        if(::bind(fd,reinterpret_cast<sockaddr*>(&addr),sizeof(addr))!=0){::close(fd);return false;}
        socklen_t len=sizeof(addr);
        if(::getsockname(fd,reinterpret_cast<sockaddr*>(&addr),&len)!=0){::close(fd);return false;}
        controlPort=ntohs(addr.sin_port);
        int flags=::fcntl(fd,F_GETFL,0);
        ::fcntl(fd,F_SETFL,flags|O_NONBLOCK);
        ::fcntl(fd,F_SETFD,FD_CLOEXEC);
        // Private short-lived pairing token in a 0600 file, removed on child start.
        char tokenTemplate[]="/tmp/mapper-remote-key-XXXXXX";
        int keyFd=::mkstemp(tokenTemplate);
        if(keyFd<0){::close(fd);return false;}
        unsigned char randomBytes[20]{};
        std::ifstream urandom("/dev/urandom",std::ios::binary);
        urandom.read(reinterpret_cast<char*>(randomBytes),sizeof(randomBytes));
        if(!urandom || urandom.gcount()!=sizeof(randomBytes)){
            ::close(keyFd);::unlink(tokenTemplate);::close(fd);return false;
        }
        char hex[41]{};
        for(int i=0;i<20;i++)std::snprintf(hex+2*i,3,"%02x",randomBytes[i]);
        const bool keyOk=::write(keyFd,hex,40)==40;
        ::close(keyFd);
        if(!keyOk){::unlink(tokenTemplate);::close(fd);return false;}
        char statusTemplate[]="/tmp/mapper-remote-state-XXXXXX";
        int statusFd=::mkstemp(statusTemplate);
        if(statusFd<0){::unlink(tokenTemplate);::close(fd);return false;}
        ::close(statusFd);
        char qrTemplate[]="/tmp/mapper-remote-qr-XXXXXX";
        int qrFd=::mkstemp(qrTemplate);
        if(qrFd<0){::unlink(tokenTemplate);::unlink(statusTemplate);::close(fd);return false;}
        ::close(qrFd);
        const std::string pp=std::to_string(::getpid()),cp=std::to_string(controlPort);
        const std::string script=root+"/remote_control.py";
        std::vector<std::string> args={"python3",script,"--parent",pp,
            "--status",statusTemplate,"--qr-file",qrTemplate,
            "--token-file",tokenTemplate,"--remember",
            "--control-port",cp};
        if(!uploadDir.empty()){args.push_back("--upload-dir");args.push_back(uploadDir);}
        if(requireMarker)args.push_back("--require-marker");
        std::vector<char*> av;
        for(std::string& s:args)av.push_back(s.data());
        av.push_back(nullptr);
        pid_t spawned=-1;
        const int err=::posix_spawnp(&spawned,"python3",nullptr,nullptr,av.data(),environ);
        if(err!=0){
            std::fprintf(stderr,"[REMOTE] Python-Start: %s\n",std::strerror(err));
            ::unlink(tokenTemplate);::unlink(statusTemplate);::unlink(qrTemplate);
            ::close(fd);return false;
        }
        controlFd=fd;child=spawned;statusPath=statusTemplate;qrPath=qrTemplate;
        qrMatrix.clear();qrAddress.clear();qrPin.clear();pinVisible=false;qrReady=false;qrError=false;
        enabled=true;failed=false;qrVisible=true;lastPublish=0;qrLastRead=0;
        std::fprintf(stderr,"[REMOTE] gestartet: PID %ld, Kontrollport 127.0.0.1:%u\n",
           long(child),controlPort);
        return true;
    }
    void stop(){
        if(child>0){::kill(child,SIGTERM);::waitpid(child,nullptr,WNOHANG);child=-1;}
        if(controlFd>=0){::close(controlFd);controlFd=-1;}
        if(!statusPath.empty()){::unlink((statusPath+".preview").c_str());::unlink((statusPath+".preview.new").c_str());::unlink(statusPath.c_str());statusPath.clear();}
        if(!qrPath.empty()){::unlink((qrPath+".pair").c_str());::unlink((qrPath+".pin").c_str());::unlink(qrPath.c_str());qrPath.clear();}
        qrVisible=false;pinVisible=false;qrReady=false;qrError=false;qrMatrix.clear();qrAddress.clear();qrPin.clear();
        enabled=false;
    }
    void requestPairingPin(){
        qrPin.clear();
        if(!enabled || qrPath.empty())return;
        ::unlink((qrPath+".pin").c_str());
        const int fd=::open((qrPath+".pair").c_str(),O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW,0600);
        if(fd>=0){::close(fd);pinVisible=true;}
    }
    void expirePinDisplay(uint32_t now){
        if(pinVisible && now-qrStartTick>=PinDisplayMs){pinVisible=false;qrPin.clear();}
    }
    // Poll once per 180 ms; the child atomically publishes this small, private file.
    // Keep the pixels entirely in the native renderer, without creating any window.
    void pollQr(uint32_t now){
        if(!enabled || (qrLastRead && now-qrLastRead<((qrVisible&&!qrReady)?180u:1000u)))return;
        qrLastRead=now;
        if(pinVisible){
            std::ifstream pinIn(qrPath+".pin");
            std::string pin;
            if(std::getline(pinIn,pin) && pin.size()==4 && pin.find_first_not_of("0123456789")==std::string::npos)qrPin=pin;
            else if(!qrPin.empty()){qrPin.clear();pinVisible=false;} // consumed/expired
        }
        std::ifstream in(qrPath);
        if(!in)return;
        std::string tag;
        if(!std::getline(in,tag))return; // child not ready yet
        if(tag=="MAPPER_QR_ERROR"){qrError=true;return;}
        if(tag!="MAPPER_QR_V1"){qrError=true;return;}
        std::string address,dim;
        if(!std::getline(in,address)||!std::getline(in,dim))return;
        int count=0;
        try{count=std::stoi(dim);}catch(...){qrError=true;return;}
        if(count<21 || count>177 || address.size()>96 || address.find_first_not_of("0123456789.:")!=std::string::npos){qrError=true;return;}
        qrAddress=address;
        if(!qrVisible)return;
        std::vector<std::string> rows;
        for(int y=0;y<count;y++){
            std::string row;
            if(!std::getline(in,row))return;
            if(int(row.size())!=count || row.find_first_not_of("01")!=std::string::npos){
                qrError=true;return;
            }
            rows.push_back(std::move(row));
        }
        qrAddress=std::move(address);
        qrMatrix=std::move(rows);
        qrReady=true;qrError=false;
    }
    void poll(const std::function<void(const std::string&)>& fn){
        if(!enabled)return;
        char buf[512];
        for(int n=0;n<12;n++){
            sockaddr_in from{};socklen_t fromLen=sizeof(from);
            ssize_t len=::recvfrom(controlFd,buf,sizeof(buf)-1,MSG_DONTWAIT,
                             reinterpret_cast<sockaddr*>(&from),&fromLen);
            if(len<=0)break;
            if(ntohl(from.sin_addr.s_addr)!=INADDR_LOOPBACK)continue;
            buf[len]=0;
            fn(std::string(buf,size_t(len)));
        }
        // Missing/closed child can mean HTTP bind error; don't leave UI falsely 'on'.
        if(child>0){int status=0;pid_t done=::waitpid(child,&status,WNOHANG);
            if(done==child){
                const bool exited=WIFEXITED(status);
                const int code=exited?WEXITSTATUS(status):-1;
                child=-1;stop();failed=true;
                std::fprintf(stderr,"[REMOTE] Webserver unerwartet beendet (Exit %d) - QR-Fehler bleibt sichtbar\n",code);
            }}
    }
    void publish(const std::string& json,uint32_t ms){
        if(!enabled || (ms-lastPublish<250))return;
        lastPublish=ms;
        const std::string tmp=statusPath+".new";
        int f=::open(tmp.c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);
        if(f<0)return;
        const bool ok=::write(f,json.data(),json.size())==ssize_t(json.size());
        ::close(f);
        if(ok)::rename(tmp.c_str(),statusPath.c_str());
        else ::unlink(tmp.c_str());
    }
};
inline std::string json_escape(const std::string& s){
    static const char* digits="0123456789abcdef";
    std::string out="\"";
    for(unsigned char c:s){
        if(c=='"'||c=='\\'){out+='\\';out+=char(c);}
        else if(c=='\n')out+="\\n";
        else if(c=='\r')out+="\\r";
        else if(c=='\t')out+="\\t";
        else if(c<32){out+="\\u00";out+=digits[c>>4];out+=digits[c&15];}
        else out+=char(c);
    }
    return out+"\"";
}
} // namespace pm_remote

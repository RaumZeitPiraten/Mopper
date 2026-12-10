#pragma once
// PiMapper window capture: GNOME/Wayland through xdg-desktop-portal ScreenCast
// and PipeWire; X11 fallback through xwininfo/ximagesrc.
// The portal session and its PipeWire FD must outlive the GStreamer pipeline.
#include <gio/gio.h>
#include <gio/gunixfdlist.h>
#include <string>
#include <memory>
#include <cstdlib>
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <unistd.h>
#include <sys/wait.h>
#include <poll.h>
#include <algorithm>

namespace pm_window {
static inline bool is_source(const std::string& path) {
    return path.rfind("window:mac:",0)==0 || path.rfind("window:portal:",0)==0 || path.rfind("window:x11:",0)==0;
}
static inline std::string hex_encode(const std::string& s) {
    static const char digits[]="0123456789abcdef";
    std::string result;result.reserve(s.size()*2);
    for(unsigned char c:s){result+=digits[c>>4];result+=digits[c&15];}
    return result;
}
static inline std::string hex_decode(const std::string& s) {
    if(s.size()%2!=0 || s.size()>8192)return {};
    auto nib=[](char c)->int{if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;if(c>='A'&&c<='F')return c-'A'+10;return -1;};
    std::string result;result.reserve(s.size()/2);
    for(size_t i=0;i<s.size();i+=2){int a=nib(s[i]),b=nib(s[i+1]);if(a<0||b<0)return {};result+=(char)(a*16+b);}
    return result;
}
struct PortalSession {
    GDBusConnection* bus=nullptr;
    std::string session;
    int pipewireFd=-1;
    uint32_t node=0;
    std::string restoreToken;
    ~PortalSession(){
        // Keep the portal alive until after the capture pipeline is closed.
        if(bus && !session.empty()){
            g_dbus_connection_call(bus,"org.freedesktop.portal.Desktop",session.c_str(),
                 "org.freedesktop.portal.Session","Close",nullptr,nullptr,
                 G_DBUS_CALL_FLAGS_NONE,1500,nullptr,nullptr,nullptr);
        }
        if(pipewireFd>=0)close(pipewireFd);
        if(bus)g_object_unref(bus);
    }
};
struct PortalReply {
    std::string expected;
    bool done=false;
    unsigned response=2;
    GVariant* data=nullptr;
    ~PortalReply(){if(data)g_variant_unref(data);}
};
static void on_reply(GDBusConnection*,const gchar*,const gchar* path,
                     const gchar*,const gchar*,GVariant* p,gpointer user) {
    auto& reply=*static_cast<PortalReply*>(user);
    if(reply.expected!=path)return;
    if(reply.data){g_variant_unref(reply.data);reply.data=nullptr;}
    reply.done=true;
    g_variant_get(p,"(u@a{sv})",&reply.response,&reply.data);
}
static bool request(GDBusConnection* bus,const char* method,GVariant* args,
                    GVariant** results,const char* title) {
    PortalReply pending;
    guint signal=g_dbus_connection_signal_subscribe(bus,"org.freedesktop.portal.Desktop",
        "org.freedesktop.portal.Request","Response",nullptr,nullptr,
        G_DBUS_SIGNAL_FLAGS_NONE,on_reply,&pending,nullptr);
    GError* err=nullptr;
    GVariant* v=g_dbus_connection_call_sync(bus,"org.freedesktop.portal.Desktop",
        "/org/freedesktop/portal/desktop","org.freedesktop.portal.ScreenCast",
        method,args,G_VARIANT_TYPE("(o)"),G_DBUS_CALL_FLAGS_NONE,20000,nullptr,&err);
    if(!v){
        fprintf(stderr,"[Fensterquelle] Portal %s: %s\n",method,err?err->message:"keine Antwort");
        if(err)g_error_free(err);
        g_dbus_connection_signal_unsubscribe(bus,signal);return false;
    }
    const gchar* path=nullptr;g_variant_get(v,"(&o)",&path);
    pending.expected=path?path:"";
    g_variant_unref(v);
    // The GNOME selection dialog runs in another process. Dispatch DBus
    // signals here even though PiMapper uses an SDL, not a GLib, main loop.
    const gint64 deadline=g_get_monotonic_time()+120*G_USEC_PER_SEC;
    while(!pending.done && g_get_monotonic_time()<deadline){
        while(g_main_context_iteration(nullptr,FALSE)){}
        if(!pending.done)g_usleep(10000);
    }
    g_dbus_connection_signal_unsubscribe(bus,signal);
    if(!pending.done || pending.response!=0){
        fprintf(stderr,"[Fensterquelle] %s: Auswahl abgebrochen oder Zeitlimit.\n",title);
        return false;
    }
    *results=pending.data;
    pending.data=nullptr;
    return true;
}
static std::shared_ptr<PortalSession> open_portal(const std::string& savedToken={}) {
    GError* err=nullptr;
    GDBusConnection* bus=g_bus_get_sync(G_BUS_TYPE_SESSION,nullptr,&err);
    if(!bus){fprintf(stderr,"[Fensterquelle] Session-Bus: %s\n",err?err->message:"nicht erreichbar");
        if(err)g_error_free(err);
        return nullptr;
    }
    auto session=std::make_shared<PortalSession>();session->bus=bus;
    static unsigned serial=0;
    const std::string token="pimapper_"+std::to_string((unsigned)getpid())+"_"+std::to_string(++serial);
    GVariantBuilder opts;g_variant_builder_init(&opts,G_VARIANT_TYPE_VARDICT);
    g_variant_builder_add(&opts,"{sv}","handle_token",g_variant_new_string((token+"_create").c_str()));
    g_variant_builder_add(&opts,"{sv}","session_handle_token",g_variant_new_string((token+"_session").c_str()));
    GVariant* result=nullptr;
    if(!request(bus,"CreateSession",g_variant_new("(a{sv})",&opts),&result,"Sitzung"))return {};
    gchar* sessionPath=nullptr;
    if(!g_variant_lookup(result,"session_handle","s",&sessionPath) || !sessionPath){
        fprintf(stderr,"[Fensterquelle] Portal liefert keine Session.\n");g_variant_unref(result);return {};
    }
    session->session=sessionPath;g_free(sessionPath);g_variant_unref(result);
    g_variant_builder_init(&opts,G_VARIANT_TYPE_VARDICT);
    g_variant_builder_add(&opts,"{sv}","handle_token",g_variant_new_string((token+"_select").c_str()));
    g_variant_builder_add(&opts,"{sv}","types",g_variant_new_uint32(2)); // window, not entire monitor
    g_variant_builder_add(&opts,"{sv}","multiple",g_variant_new_boolean(FALSE));
    g_variant_builder_add(&opts,"{sv}","cursor_mode",g_variant_new_uint32(1)); // hidden pointer
    // ScreenCast portal v4+: request persistence when supported. Older
    // portals may ignore these options and simply ask again on each startup.
    g_variant_builder_add(&opts,"{sv}","persist_mode",g_variant_new_uint32(2));
    if(!savedToken.empty())g_variant_builder_add(&opts,"{sv}","restore_token",g_variant_new_string(savedToken.c_str()));
    if(!request(bus,"SelectSources",g_variant_new("(oa{sv})",session->session.c_str(),&opts),&result,"Fensterauswahl"))return {};
    g_variant_unref(result);
    g_variant_builder_init(&opts,G_VARIANT_TYPE_VARDICT);
    g_variant_builder_add(&opts,"{sv}","handle_token",g_variant_new_string((token+"_start").c_str()));
    if(!request(bus,"Start",g_variant_new("(osa{sv})",session->session.c_str(),"",&opts),&result,"Aufnahme"))return {};
    GVariant* streams=g_variant_lookup_value(result,"streams",G_VARIANT_TYPE("a(ua{sv})"));
    if(streams){
        GVariantIter it;g_variant_iter_init(&it,streams);
        GVariant* props=nullptr;
        guint32 node=0;
        if(g_variant_iter_next(&it,"(u@a{sv})",&node,&props)){
            session->node=node;if(props)g_variant_unref(props);
        }
        g_variant_unref(streams);
    }
    const gchar* restored=nullptr;
    if(g_variant_lookup(result,"restore_token","&s",&restored) && restored)session->restoreToken=restored;
    g_variant_unref(result);
    if(!session->node){fprintf(stderr,"[Fensterquelle] Portal liefert keinen PipeWire-Stream.\n");return {};}
    g_variant_builder_init(&opts,G_VARIANT_TYPE_VARDICT);
    GUnixFDList* outFds=nullptr;
    GVariant* remote=g_dbus_connection_call_with_unix_fd_list_sync(bus,"org.freedesktop.portal.Desktop",
        "/org/freedesktop/portal/desktop","org.freedesktop.portal.ScreenCast",
        "OpenPipeWireRemote",g_variant_new("(oa{sv})",session->session.c_str(),&opts),
        G_VARIANT_TYPE("(h)"),G_DBUS_CALL_FLAGS_NONE,20000,nullptr,&outFds,nullptr,&err);
    if(!remote || !outFds){
        fprintf(stderr,"[Fensterquelle] PipeWire-Zugriff: %s\n",err?err->message:"kein Dateideskriptor");
        if(err)g_error_free(err);
        if(remote)g_variant_unref(remote);
        if(outFds)g_object_unref(outFds);
        return {};
    }
    gint32 idx=-1;g_variant_get(remote,"(h)",&idx);g_variant_unref(remote);
    session->pipewireFd=g_unix_fd_list_get(outFds,idx,&err);g_object_unref(outFds);
    if(session->pipewireFd<0){fprintf(stderr,"[Fensterquelle] PipeWire-FD: %s\n",err?err->message:"nicht verfuegbar");
        if(err)g_error_free(err);
        return {};
    }
    fprintf(stderr,"[Fensterquelle] Wayland-Portal: PipeWire-Node %u verbunden.\n",session->node);
    return session;
}
static inline std::string pipeline_portal(const PortalSession& s) {
    return "pipewiresrc fd="+std::to_string(s.pipewireFd)+" path="+std::to_string(s.node)+
        " do-timestamp=true ! queue leaky=downstream max-size-buffers=2 ! "
        "videoconvert ! video/x-raw,format=I420 ! "
        "appsink name=sink sync=false max-buffers=2 drop=true";
}
static inline bool x11_id(const std::string& path,std::string& id) {
    const std::string prefix="window:x11:";
    if(path.rfind(prefix,0)!=0)return false;
    id=path.substr(prefix.size());
    if(id.size()<3 || id.size()>18 || id.rfind("0x",0)!=0)return false;
    for(char c:id.substr(2))if(!std::isxdigit((unsigned char)c))return false;
    return true;
}
static inline std::string pipeline_x11(const std::string& xid) {
    return "ximagesrc xid="+xid+" use-damage=false show-pointer=false ! "
        "queue leaky=downstream max-size-buffers=2 ! videoconvert ! "
        "video/x-raw,format=I420 ! appsink name=sink sync=false max-buffers=2 drop=true";
}
// On X11 the user clicks the desired source window after launching xwininfo.
// Nothing is injected into the Pygame program; it keeps normal keyboard focus.
static std::string select_x11_window(){
    FILE* f=popen("xwininfo 2>/dev/null","r");
    if(!f){fprintf(stderr,"[Fensterquelle] xwininfo nicht installiert.\n");return {};}
    char buf[512];std::string output;
    while(fgets(buf,sizeof(buf),f) && output.size()<8192)output+=buf;
    int status=pclose(f);
    if(status!=0)return {};
    const std::string needle="Window id: ";
    auto p=output.find(needle);if(p==std::string::npos)return {};
    p+=needle.size();while(p<output.size()&&output[p]==' ')++p;
    size_t end=p;while(end<output.size() && !isspace((unsigned char)output[end]))++end;
    std::string id=output.substr(p,end-p);
    if(id.rfind("0x",0)!=0)return {};
    return "window:x11:"+id;
}
}

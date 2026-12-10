#include "../pm_ui_scale.h"
#include <cassert>
#include <cmath>
#include <iostream>
static void close(float a,float b){assert(std::fabs(a-b)<.03f);}
int main(){
  const std::string xml=R"(<monitors version="2"><configuration>
  <logicalmonitor><x>0</x><y>0</y><scale>1.6666667</scale><primary>yes</primary>
   <monitor><monitorspec><connector>eDP-1</connector><vendor>LEN</vendor></monitorspec>
   <mode><width>2560</width><height>1600</height><rate>60</rate></mode></monitor>
  </logicalmonitor></configuration></monitors>)";
  auto mons=pm_ui_scale::read_gnome_monitors(xml);
  assert(mons.size()==1 && mons[0].connector=="eDP-1");
  assert(mons[0].nativeW==2560 && mons[0].nativeH==1600);
  close(pm_ui_scale::gnome_effective_scale(xml,"eDP-1",2560,1600,1),1.66667f);
  // SDL on Wayland uses logical dimensions: already scaled, no double zoom.
  close(pm_ui_scale::gnome_effective_scale(xml,"eDP-1",1536,960,1),1.f);
  // Fallback to the only display even if SDL reports a generic label.
  close(pm_ui_scale::gnome_effective_scale(xml,"Display 0",2560,1600,1),1.66667f);
  close(pm_ui_scale::gnome_effective_scale(xml,"Display 0",2560,1600,2),1.66667f);
  close(pm_ui_scale::gnome_effective_scale("", "eDP-1",2560,1600,1),0.f);
  const auto dual=R"(<monitors><configuration><logicalmonitor><scale>1.5</scale><monitor>
   <monitorspec><connector>eDP-1</connector></monitorspec><mode><width>2560</width><height>1600</height></mode>
   </monitor></logicalmonitor><logicalmonitor><scale>1</scale><monitor>
   <monitorspec><connector>HDMI-1</connector></monitorspec><mode><width>1920</width><height>1080</height></mode>
   </monitor></logicalmonitor></configuration></monitors>)";
  close(pm_ui_scale::gnome_effective_scale(dual,"eDP-1",2560,1600,2),1.5f);
  close(pm_ui_scale::gnome_effective_scale(dual,"HDMI-1",1920,1080,2),1.f);
  close(pm_ui_scale::gnome_effective_scale(dual,"Unknown",1920,1080,2),1.f);
  close(pm_ui_scale::gnome_effective_scale(dual,"Unknown",4000,2000,2),0.f);
  assert(std::fabs(pm_ui_scale::logical(pm_ui_scale::physical(520,1.66667f),1.66667f)-520.f)<.5f);
  // Scaled radial menu hit testing: inverse GL scale maps mouse to ring.
  close(pm_ui_scale::unscale_about(400.f+120.f*1.66667f,400.f,1.66667f),520.f);
  assert(pm_ui_scale::physical(306,1.66667f)==510);
  std::cout<<"MAPPER UI scale: passed GNOME fractional/XWayland/Wayland/multimonitor/input tests\n";
}

#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstdint>
#include <vector>
namespace pm_fft {
constexpr int N=4096, rate=48000, hop=1024;
struct Marker {int id=1; float hz=440, width=100, threshold=.35f; int cooldown=650; bool active=true, above=false, fired=false; uint32_t last=0; bool local=true,radio=false;int target=-1;};
struct Analyzer {
 std::array<float,N> ring{},window{}; std::array<std::complex<float>,N> a{}; std::array<float,N/2+1> spectrum{},peak{}; int pos=0, count=0, pending=0;
 Analyzer(){for(int i=0;i<N;++i)window[i]=.5f-.5f*std::cos(6.28318530718f*i/(N-1));}
 void reset(){pos=count=pending=0;spectrum.fill(0);peak.fill(0);}
 void transform(){
  for(int i=0,j=0;i<N;++i){a[j]={ring[(pos+i)%N]*window[i],0};int bit=N/2;while(bit && (j&bit)){j^=bit;bit>>=1;}j^=bit;}
  for(int len=2;len<=N;len*=2){const float ang=-6.28318530718f/len;const std::complex<float> root(std::cos(ang),std::sin(ang));for(int i=0;i<N;i+=len){std::complex<float> w(1,0);for(int j=0;j<len/2;++j){auto u=a[i+j],v=a[i+j+len/2]*w;a[i+j]=u+v;a[i+j+len/2]=u-v;w*=root;}}}
  for(int i=0;i<=N/2;++i){float db=20*std::log10(std::max(1e-8f,std::abs(a[i])*4/N));spectrum[i]=std::clamp((db+80)/80,0.f,1.f);peak[i]=std::max(spectrum[i],peak[i]-.008f);}
 }
 template<class F> void feed(const int16_t* s,int n,F onFrame){for(int i=0;i<n;++i){ring[pos]=s[i]/32768.f;pos=(pos+1)%N;count=std::min(N,count+1);++pending;if(count==N && pending>=hop){pending=0;transform();onFrame();}}}
 float level(float hz,float width)const{int lo=std::clamp(int(std::ceil((hz-width*.5f)*N/rate)),1,N/2),hi=std::clamp(int(std::floor((hz+width*.5f)*N/rate)),1,N/2);if(lo>hi)lo=hi=std::clamp(int(std::lround(hz*N/rate)),1,N/2);float v=0;for(int i=lo;i<=hi;++i)v=std::max(v,spectrum[i]);return v;}
};
inline bool update(Marker& m,float v,uint32_t now){if(!m.active){m.above=false;return false;}if(v<m.threshold-.04f)m.above=false;if(v>=m.threshold && !m.above){m.above=true;if(!m.fired || now-m.last>=uint32_t(m.cooldown)){m.last=now;m.fired=true;return true;}}return false;}
}

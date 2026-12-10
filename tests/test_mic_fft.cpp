#include "../pm_mic_fft.h"
#include <cassert>
#include <iostream>
int main(){
 pm_fft::Analyzer a; std::array<int16_t,pm_fft::N> samples{};int frames=0;
 for(int i=0;i<pm_fft::N;++i)samples[i]=int16_t(16000*std::sin(6.28318530718*1000*i/pm_fft::rate));
 a.feed(samples.data(),samples.size(),[&]{++frames;});assert(frames==1);assert(a.level(1000,100)>.85f);assert(a.level(100,50)<.15f);assert(a.level(6000,100)<.15f);
 pm_fft::Marker m;m.threshold=.5f;m.cooldown=650;assert(pm_fft::update(m,.9f,0));assert(!pm_fft::update(m,.9f,1000));assert(!pm_fft::update(m,.1f,1001));assert(pm_fft::update(m,.9f,1002));assert(!pm_fft::update(m,.1f,1003));assert(!pm_fft::update(m,.9f,1100));m.active=false;assert(!pm_fft::update(m,.9f,2000));
 a.reset();samples.fill(0);a.feed(samples.data(),samples.size(),[]{});assert(a.level(1000,100)==0);std::cout<<"FFT, frequency isolation, silence, hysteresis and cooldown passed\n";
}

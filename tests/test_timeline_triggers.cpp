#include "../pm_timeline_triggers.h"
#include <cassert>
#include <vector>
int main(){pm_tl::Track t; t.markers={{1,0},{2,.1},{3,.3},{4,.4},{5,.5}}; std::vector<int> ids;auto f=[&](auto& m){ids.push_back(m.id);};
 t.reset(true); t.advance(.9,0,1,0,f);assert(ids.empty());t.advance(.01,0,1,10,f);t.advance(.2,0,1,200,f);t.advance(.2,0,1,210,f);t.advance(.5,0,1,500,f);assert((ids==std::vector<int>{1,2,3,4,5}));
 t.reset(true);t.advance(0,0,1,1000,f);t.advance(.15,0,1,1150,f);assert(ids.size()==7);
 t.reset();t.advance(.05,0,1,2000,f);t.advance(.95,0,1,2010,f);assert(ids.size()==7);
 t.reset(true);t.advance(0,0,.5,3000,f);t.advance(.35,0,.5,3350,f);t.advance(.5,0,.5,3500,f,true);assert(ids.size()==12);
 t.reset();t.advance(.45,0,1,4000,f);t.advance(.5,0,1,4050,f);assert(ids.size()==13);
 t.markers[4].local=false;t.markers[4].radio=false;t.reset();t.advance(.45,0,1,5000,f);t.advance(.5,0,1,5050,f);assert(ids.size()==13);
 // Triggered clip: a decoder may remain at a stale timestamp; the
 // monotonic playback clock is authoritative for the displayed playhead.
 pm_tl::Track one;one.markers={{13,3.18,false,true},{14,3.9,true,true}};
 std::vector<int> radio;auto tx=[&](auto& m){if(m.radio)radio.push_back(m.id);};
 one.reset(true);one.advance(2.2,1.8,3.9,400,tx,false,true);
 one.advance(3.2,1.8,3.9,1400,tx,false,true);
 one.advance(3.2,1.8,3.9,1400,tx,false,true);
 one.advance(3.9,1.8,3.9,2100,tx,false,true);
 assert((radio==std::vector<int>{13,14}));
 one.reset(true);one.advance(3.25,1.8,3.9,3500,tx,false,true);
 assert((radio==std::vector<int>{13,14,13}));
 one.advance(3.9,1.8,3.9,4200,tx,false,true);
 assert((radio==std::vector<int>{13,14,13,14}));
}

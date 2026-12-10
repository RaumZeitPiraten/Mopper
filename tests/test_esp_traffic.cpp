#include "../pm_esp_traffic.h"
#include <cassert>
int main(){
 using namespace pm_esp;
 Traffic t;
 assert(t.lastRx.id==0 && t.lastTx.id==0);
 t.add(Kind::Rx,1,40,10,71);
 assert(t.lastRx.id==1 && t.lastRx.function==71 && t.lastTx.id==0);
 t.add(Kind::TxPending,7,0,15);
 assert(t.recent(0).kind==Kind::TxPending && t.tx==0);
 assert(t.ack("TX_QUEUED 7",30));
 assert(t.tx==1 && t.count==2 && t.recent(0).kind==Kind::TxQueued);
 assert(t.rx==1 && t.recent(1).value==40);
 assert(t.lastTx.id==7 && t.lastTx.kind==Kind::TxQueued && t.lastTx.tick==30);
 assert(t.ack("TX_ERROR 9",50) && t.errors==1);
 assert(!t.ack("MOPPER_BRIDGE 1",55));
 assert(!t.ack("TX RADIO STATUS 0",55));
 for(int i=1;i<=30;++i)t.add(Kind::Rx,i,0,100+i);
 assert(t.count==5 && t.rx==31 && t.recent(0).id==30 && t.recent(4).id==26);
 assert(t.lastTx.id==9 && t.lastTx.kind==Kind::TxError);
 t.add(Kind::TxError,31,0,200);assert(t.errors==1 && t.lastTx.id==9);
 for(int i=1;i<=30;++i){t.add(Kind::TxPending,i,0,300+i,70);t.add(Kind::TxUsb,i,0,400+i,70);}
 assert(t.lastRx.id==30 && t.lastRx.tick==130);
 assert(t.lastTx.id==30 && t.lastTx.function==70 && t.lastTx.kind==Kind::TxUsb);
 assert(t.lastTx.tick==430);
}

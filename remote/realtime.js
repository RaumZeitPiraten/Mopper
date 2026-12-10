'use strict';
// One authenticated socket for action traffic. HTTP remains available for
// state, uploads and actions when the socket has not completed authentication.
globalThis.MopperRealtime = class MopperRealtime {
  constructor(token, onChange=()=>{}, endpoint="/api/ws", hubKey="") {
    this.endpoint=endpoint;this.hubKey=hubKey;
    this.token=token; this.onChange=onChange; this.ws=null; this.ready=false;
    this.pending=new Map(); this.seq=0; this.delay=500; this.retry=null;
    this.handshake=null; this.heartbeat=null; this.lastPong=0; this.rtt=null; this.pingAt=null; this.enabled=false;
  }
  start(){this.enabled=true;this.connect();}
  stop(){this.enabled=false;clearTimeout(this.retry);this.retry=null;this.disconnect();}
  connect(){
    if(!this.enabled||!this.token||this.ws||typeof WebSocket==='undefined')return;
    clearTimeout(this.retry);this.retry=null;
    let ws;
    try{ws=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+this.endpoint);}
    catch(_){this.schedule();return;}
    this.ws=ws;
    this.handshake=setTimeout(()=>{if(this.ws===ws)this.disconnect();},3500);
    ws.onopen=()=>{
      if(this.ws!==ws)return;
      try{ws.send(JSON.stringify({type:'auth',token:this.token,...(this.hubKey?{hubKey:this.hubKey}:{})}));}catch(_){this.disconnect();}
    };
    ws.onmessage=e=>{
      if(this.ws!==ws)return;
      let msg;try{msg=JSON.parse(e.data);}catch(_){this.disconnect();return;}
      if(!msg||typeof msg!=='object'){this.disconnect();return;}
      if(msg.type==='ready'&&!this.ready){
        clearTimeout(this.handshake);this.handshake=null;
        this.ready=true;this.delay=500;this.lastPong=Date.now();this.onChange(true);
        this.heartbeat=setInterval(()=>{
          if(this.ws!==ws||!this.ready)return;
          if(Date.now()-this.lastPong>25000||ws.bufferedAmount>8192){this.disconnect();return;}
          try{this.pingAt=performance.now();ws.send('{"type":"ping"}');}catch(_){this.disconnect();}
        },5000);
        return;
      }
      if(!this.ready)return;
      if(msg.type==='pong'){this.lastPong=Date.now();if(this.pingAt!==null)this.rtt=Math.round(performance.now()-this.pingAt);return;}
      if(msg.type==='result'){
        const p=this.pending.get(msg.rid);if(!p)return;
        this.pending.delete(msg.rid);clearTimeout(p.timer);
        if(msg.status===200)p.resolve({ok:true});
        else p.reject(new Error(msg.error||`Netzwerkfehler (${msg.status})`));
      }
    };
    ws.onclose=e=>{if(this.ws===ws){console.info("MOPPER WS geschlossen",e?.code,e?.reason);this.disconnect();}};
    ws.onerror=()=>{if(this.ws===ws){console.info("MOPPER WS Netzwerkfehler");this.disconnect();}};
  }
  schedule(){
    if(!this.enabled||this.retry!==null)return;
    const delay=this.delay;this.delay=Math.min(10000,this.delay*2);
    this.retry=setTimeout(()=>{this.retry=null;this.connect();},delay);
  }
  disconnect(){
    const ws=this.ws;this.ws=null;
    clearTimeout(this.handshake);this.handshake=null;
    clearInterval(this.heartbeat);this.heartbeat=null;
    const wasReady=this.ready;this.ready=false;this.rtt=null;this.pingAt=null;
    if(ws){try{ws.close();}catch(_){}}
    for(const p of this.pending.values()){
      clearTimeout(p.timer);p.reject(new Error('Verbindung unterbrochen · Befehl nicht wiederholt'));
    }
    this.pending.clear();if(wasReady)this.onChange(false);this.schedule();
  }
  action(data){
    const ws=this.ws;
    // null means no attempt was made, so HTTP fallback is safe.
    if(!this.ready||!ws||ws.readyState!==WebSocket.OPEN)return null;
    // No replay or unbounded queue of old relative movements.
    if(this.pending.size>=16||ws.bufferedAmount>8192){this.disconnect();return Promise.reject(new Error('Verbindung zu langsam · Befehl verworfen'));}
    this.seq=this.seq>=Number.MAX_SAFE_INTEGER?1:this.seq+1;
    const rid=this.seq;
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>{if(this.pending.has(rid))this.disconnect();},4000);
      this.pending.set(rid,{resolve,reject,timer});
      try{ws.send(JSON.stringify({type:'action',rid,action:data}));}
      catch(_){this.disconnect();}
    });
  }
};

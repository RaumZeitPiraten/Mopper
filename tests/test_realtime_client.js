'use strict';
const assert=require('node:assert/strict');
require('../remote/realtime.js');
globalThis.location={protocol:'http:',host:'mopper.local:8765'};
class MockSocket{
  static OPEN=1;
  static instances=[];
  constructor(url){this.url=url;this.readyState=0;this.bufferedAmount=0;this.sent=[];MockSocket.instances.push(this);}
  send(text){this.sent.push(JSON.parse(text));}
  open(){this.readyState=1;this.onopen();}
  receive(data){this.onmessage({data:JSON.stringify(data)});}
  close(){this.readyState=3;}
}
globalThis.WebSocket=MockSocket;
(async()=>{
  const token='a'.repeat(40),changes=[];
  const rt=new MopperRealtime(token,x=>changes.push(x));
  assert.equal(rt.action({op:'allOn'}),null);
  rt.start();let ws=MockSocket.instances.at(-1);
  assert.equal(ws.url,'ws://mopper.local:8765/api/ws');
  assert.equal(rt.action({op:'allOn'}),null);ws.open();assert.deepEqual(ws.sent[0],{type:'auth',token});
  assert.equal(rt.action({op:'allOn'}),null);ws.receive({type:'ready'});assert(rt.ready);
  const first=rt.action({op:'lightMove',a:.01,b:0});let req=ws.sent.at(-1);
  ws.receive({type:'result',rid:req.rid,status:200,ok:true});assert.deepEqual(await first,{ok:true});
  const bad=rt.action({op:'bad'});req=ws.sent.at(-1);ws.receive({type:'result',rid:req.rid,status:400,error:'invalid'});await assert.rejects(bad,/invalid/);
  const uncertain=rt.action({op:'allOn'});ws.onclose();await assert.rejects(uncertain,/nicht wiederholt/);
  assert(!rt.ready);assert.equal(rt.action({op:'allOff'}),null);
  await new Promise(r=>setTimeout(r,600));ws=MockSocket.instances.at(-1);ws.open();ws.receive({type:'ready'});
  assert.equal(ws.sent.length,1); // no replay on reconnect
  ws.bufferedAmount=9000;await assert.rejects(rt.action({op:'lightMove'}),/zu langsam/);assert(!rt.ready);
  rt.stop();assert.deepEqual(changes,[true,false,true,false]);assert.equal(rt.action({op:'allOn'}),null);
  rt.start();ws=MockSocket.instances.at(-1);ws.open();ws.receive({type:'ready'});
  const timeout=rt.action({op:'allOff'});await assert.rejects(timeout,/nicht wiederholt/);assert(!rt.ready);rt.stop();
  console.log('Browser client: auth, fallback, acknowledgements, rejection, reconnect without replay, bounded queue, timeout OK (mock socket)');
})().catch(e=>{console.error(e);process.exit(1);});

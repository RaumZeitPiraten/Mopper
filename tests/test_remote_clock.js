const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync(require('path').join(__dirname,'../remote/app.js'),'utf8');
const els={},requests=[];
const $=id=>els[id]??={selectedOptions:[],classList:{toggle(k,v){this[k]=v}}};
const ctx={$,Date,Intl,AbortController,setTimeout,clearTimeout,confirm:()=>false,apiUrl:x=>x,apiHeaders:()=>({}),
 hub:{clockTargets:()=>[{path:'/api/action',name:'Pi1'},{path:'/hub/other/api/action',name:'Pi2'}]},
 fetch:async(path,o)=>{requests.push([path,JSON.parse(o.body)]);return {ok:true,json:async()=>({ok:true})}}};
vm.runInNewContext(source.slice(source.indexOf('// Clock sync uses'),source.indexOf('// Local times arrive')),ctx);
(async()=>{
 ctx.paintClock({clockReady:true,systemEpochMs:Date.now()-62000});
 assert($('#clock-diff').classList.warning);
 await $('#clock-all').onclick();assert(!requests.length);
 ctx.confirm=()=>true;
 await $('#clock-all').onclick();assert.equal(requests.length,2);
 assert(requests.every(([,cmd])=>cmd.kind==='time'&&cmd.confirmed&&Number.isInteger(cmd.value)));
 await $('#clock-zone').onclick();assert.equal(requests[2][1].kind,'zone');
 ctx.paintClock(null);assert($('#clock-single').disabled);
 console.log('Clock drift, confirmation and HUB targets OK');
})().catch(e=>{console.error(e);process.exit(1)});

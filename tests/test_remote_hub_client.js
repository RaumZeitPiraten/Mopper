const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const code=fs.readFileSync(require('path').join(__dirname,'../remote/hub.js'),'utf8');
const A='a'.repeat(40),B='b'.repeat(40),i='1'.repeat(32),j='2'.repeat(32);
const memory={};
function boot(path,hash=''){
  const elements={};const location={pathname:path,hash,assign:p=>location.next=p,reload:()=>location.reloaded=true};
  const storage={getItem:k=>memory[k]||null,setItem:(k,v)=>memory[k]=v};
  const el=()=>({options:[],handlers:{},value:'',textContent:'',hidden:false,disabled:false,
    replaceChildren(){this.options=[]},appendChild(o){this.options.push(o)},addEventListener(n,f){this.handlers[n]=f}});
  const document={querySelector:s=>elements[s]??=el(),createElement:()=>el(),addEventListener(){},hidden:false};
  const requests=[];
  const ctx={document,location,history:{replaceState(){}},window:{localStorage:storage,sessionStorage:storage,prompt:()=>null},setInterval(){},URL,fetch:async(url,opts)=>{
    requests.push({url,opts});
    const body=url.endsWith('/devices')?{self:i,devices:[{id:i,name:'A',self:true,online:true,fps:60},{id:j,name:'B',online:true,fps:30}]}:url.endsWith('/pair')?{ok:true,token:B}:url.endsWith('/redeem')?{token:A}:url.endsWith('/info')?{id:i}:{ok:true};
    return {ok:true,json:async()=>body};
  }};
  vm.createContext(ctx);vm.runInContext(code,ctx);const h=ctx.MopperHub;h.start();
  document.querySelector('#hub-pair-key');return {h,e:elements,requests,location};
}
const tick=()=>new Promise(r=>setImmediate(r));
(async()=>{
 let page=boot('/','#'+A);await tick();
 assert.equal(page.h.token,A);assert.equal(page.e['#hub-device'].options.length,2);
 assert.equal(page.e['#hub-device'].options[1].textContent,'● B · 30 FPS · KOPPELN');
 page.e['#hub-device'].value=j;page.e['#hub-device'].handlers.change();
 assert.equal(page.location.next,'/hub/'+j+'/');
 page=boot('/hub/'+j+'/');await tick();
 assert.equal(page.h.token,'');assert.equal(page.e['#hub-pair'].hidden,false);
 page.e['#hub-pair-key'].value='1234';
 await page.e['#hub-pair-form'].handlers.submit({preventDefault(){}});
 assert(page.location.reloaded);assert.equal(memory['mopper-hub-key-'+j],B);assert.equal(JSON.parse(page.requests.find(x=>x.url.endsWith('/pair')).opts.body).pin,'1234');
 page=boot('/hub/'+j+'/');await tick();
 assert.equal(page.h.token,B);assert.equal(page.h.url('/api/state'),'/hub/'+j+'/api/state');
 assert.equal(page.h.headers().Authorization,'Bearer '+B);assert.equal(page.h.headers()['X-Mopper-Hub-Key'],A);
 assert.equal(page.e['#hub-pair'].hidden,true);
 page=boot('/');await tick();assert.equal(page.h.token,A);assert.equal(memory['mopper-hub-key-'+j],B);
 delete memory.mapper_key;page=boot('/');await tick();assert.equal(page.e['#hub-pair'].hidden,false);
 page.e['#hub-pair-key'].value='8765';await page.e['#hub-pair-form'].handlers.submit({preventDefault(){}});
 assert(page.location.reloaded);assert.equal(memory.mapper_key,A);assert.equal(memory['mopper-hub-key-'+j],B);
 console.log('Hub UI: select, PIN pair, per-ID storage, same hub reload, root PIN recovery OK');
})().catch(e=>{console.error(e);process.exit(1)});

const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname,'../remote/app.js'),'utf8');
const nodes = new Map();
function element(){
  return {dataset:{}, setAttribute(k,v){this[k]=v;}};
}
function $(id){
  if(!nodes.has(id))nodes.set(id,element());
  return nodes.get(id);
}
const profiles = ['AUTO','480P','720P','ORIGINAL'].map(profile=>({...element(),dataset:{profile}}));
const commands = [];
const document = {
  documentElement:{requestFullscreen(){document.fullscreenElement=this;}},
  exitFullscreen(){this.fullscreenElement=null;},
  querySelectorAll(){return profiles;},
  addEventListener(){}
};
const state={sources:[{}],conversion:{profile:'ORIGINAL'},update:{phase:'idle'}};
const ctx=vm.createContext({document,$,state,uploading:false,uploadButton:element(),performance,
  confirm:()=>false,api:async(method,url,body)=>commands.push(body)});
vm.runInContext(source.slice(source.indexOf('const fullButton='),source.indexOf('// Remote keyboard capture')),ctx);
(async()=>{
  await $('#remote-full').onclick();
  assert.equal($('#remote-full')['aria-pressed'],'true');
  await $('#remote-full').onclick();
  assert.equal($('#remote-full')['aria-pressed'],'false');
  ctx.paintConversion(state);
  profiles[1].onclick();
  await $('#convert-refresh').onclick();
  assert.equal(commands.length,0);
  ctx.confirm=()=>true;
  await $('#convert-refresh').onclick();
  assert.equal(commands.pop().profile,'480P');
  for(const [phase,action] of [['idle','check'],['available','install'],['installed','restart']]){
    state.update={phase,version:'1.5.0'};
    ctx.paintUpdate(state);
    await $('#update-action').onclick();
    const sent=commands.pop();
    assert.equal(sent.action,action);
    assert.equal(sent.confirmed,action!=='check');
  }
  console.log('Remote fullscreen, conversion and update controls OK');
})().catch(err=>{console.error(err);process.exitCode=1;});

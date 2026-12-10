'use strict';
const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync(require('path').join(__dirname,'../remote/app.js'),'utf8');
class Element{
  constructor(){this.handlers={};this.flags=new Set();this.classList={contains:k=>this.flags.has(k),toggle:(k,on)=>on?this.flags.add(k):this.flags.delete(k)};this.dataset={};this.attrs={};this.value='0';this.open=false;}
  addEventListener(name,fn){(this.handlers[name]??=[]).push(fn)}
  emit(name,e={}){for(const f of this.handlers[name]||[])f(e)}
  setAttribute(k,v){this.attrs[k]=v}
  blur(){}
  click(){this.clicked=(this.clicked||0)+1;this.onclick?.();}
}
const elements=Object.fromEntries(['#keyboard-toggle','#keyboard-help','#keyboard-feedback','#preview-card','#preview-menu-exit','#preview-target','.tab.active','.tab[data-tab="projectors"]','.tab[data-tab="timeline"]','.tab[data-tab="plugin"]'].map(k=>[k,new Element()]));
const document=new Element(),window=new Element(),connection=new Element();
document.hidden=false;document.querySelector=k=>elements[k];connection.flags.add('ok');
elements['.tab.active'].dataset.tab='sources';
let time=100,sent=[],fail=false,pendingResolve=null,defer=false;
const context={document,window,connection,state:{keyboard:true},$:s=>elements[s],projectorSelected:12,performance:{now:()=>time},
  api:async(m,p,a)=>{sent.push(a);if(fail)throw Error('offline');if(defer)await new Promise(r=>pendingResolve=r)},
  alertText:t=>{context.error=t}};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf('// Remote keyboard capture:'),source.indexOf('async function poll(){')),context);
const kb=elements['#keyboard-toggle'];
const idle=()=>new Promise(r=>setImmediate(r));
function key(k,opts={}){
  time+=50;let prevented=false;
  document.emit('keydown',{key:k,target:{closest:()=>null},preventDefault:()=>{prevented=true},...opts});
  return prevented;
}
(async()=>{
  vm.runInContext('paintKeyboard()',context);assert(!kb.disabled);
  assert(!key(' ')&&sent.length===0);kb.click();assert.equal(kb.attrs['aria-pressed'],'true');
  assert(key(' '));await idle();assert.equal(sent.at(-1).key,'space');
  assert(key(' ',{repeat:true}));await idle();assert.equal(sent.length,1);
  assert(!key('e',{target:{closest:()=>true}}));assert(!key('r',{ctrlKey:true}));assert(!key('t',{altKey:true}));
  assert(!key('R',{shiftKey:true}));assert(!key('e',{isComposing:true}));assert.equal(sent.length,1);
  assert(key('ArrowLeft',{shiftKey:true}));await idle();assert.equal(sent.at(-1).key,'left');assert(sent.at(-1).shift);
  assert(key('ArrowLeft',{shiftKey:true,repeat:true}));await idle();assert.equal(sent.length,3);
  assert(key('z',{ctrlKey:true,shiftKey:true}));await idle();assert(sent.at(-1).ctrl&&sent.at(-1).shift);
  assert(key('o'));assert.equal(elements['.tab[data-tab="projectors"]'].clicked,1);
  elements['.tab.active'].dataset.tab='projectors';
  assert(key('F10'));await idle();assert.equal(sent.at(-1).output,12);
  assert(key('h'));assert(elements['#keyboard-help'].open);
  defer=true;key('2');key('ArrowRight');key('ArrowRight',{repeat:true});
  const n=sent.length;window.emit('blur');assert.equal(kb.attrs['aria-pressed'],'false');pendingResolve();await idle();assert.equal(sent.length,n);
  defer=false;kb.click();assert(!key('Escape'));assert.equal(kb.attrs['aria-pressed'],'false');
  kb.click();document.hidden=true;document.emit('visibilitychange');assert(kb.disabled);assert(!key('v'));
  document.hidden=false;document.emit('visibilitychange');kb.click();
  fail=true;key('v');await idle();assert.equal(kb.attrs['aria-pressed'],'false');assert.equal(context.error,'offline');
  console.log('Keyboard client: opt-in, modifiers, form/browser protection, repeat limits, local tabs, output routing, blur/disconnect queue cancellation OK');
})().catch(e=>{console.error(e);process.exit(1)});

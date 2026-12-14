const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../remote/app.js'),'utf8');
const nodes=new Map(),commands=[];
function el(tag,cl,textContent){
  const flags=new Set();
  return {className:cl,textContent,children:[],classList:{
    toggle(name,on){if(on)flags.add(name);else flags.delete(name)},contains:name=>flags.has(name)
  },setAttribute(k,v){this[k]=v},replaceChildren(...args){this.children=args},append(...args){this.children.push(...args)}};
}
function $(s){
  if(!nodes.has(s))nodes.set(s,{...el(),id:s.slice(1)});
  return nodes.get(s);
}
const ctx={$,el,act:c=>commands.push(c),padPointer:null,rotPointer:null,sizePointer:null,
           projectorPointer:null,projectorBusy:false,projectorPending:null,padBusy:false,rotBusy:false,sizeBusy:false};
vm.runInNewContext(source.slice(source.indexOf('// Mapping history and read-only'),source.indexOf('function paintMode(s)')),ctx);
const state={history:{undo:true,redo:false},esp:{connected:true,ready:true,rx:1,tx:2,
  lastRx:{kind:'rx',id:0,fn:31,ageMs:2000,value:0},lastTx:{kind:'usb',id:7,fn:71,ageMs:0},recent:[]},
  advice:{warnings:0,total:1,items:[{name:'<b>clip.mp4</b>',detail:'AUTO EMPFOHLEN'}]}};
const tab=$('.tab[data-tab="system"]');
ctx.paintDiagnostics(state);
assert(!tab.classList.contains('warning'));
assert.equal($('#advice-list').children[0].children[1].textContent,'<b>clip.mp4</b>');
assert.match($('#esp-last-rx').textContent,/ID 0 · FN31/);
assert.match($('#esp-last-tx').textContent,/FN71\nUSB/);
assert($('#esp-link').classList.contains('ready'));
assert($('#redo').disabled);
$('#undo').onclick();assert.equal(commands[0].action,'undo');
state.history={undo:false,redo:true};
state.advice.warnings=1;state.advice.items[0].warning=true;
state.esp.recent=[state.esp.lastRx,state.esp.lastTx];
ctx.paintDiagnostics(state);
assert.equal($('#esp-events').children.length,2);
assert(tab.classList.contains('warning')&&!$('#system-badge').hidden);
$('#redo').onclick();assert.equal(commands[1].action,'redo');
state.conversion={busy:true};state.advice={warnings:0,total:0,items:[]};
ctx.paintDiagnostics(state);
assert($('#redo').disabled&&!tab.classList.contains('warning'));
ctx.paintDiagnostics(null);
assert(!$('#esp-link').classList.contains('ready'));
assert.equal($('#esp-last-rx').textContent,'—');
assert($('#undo').disabled&&$('#redo').disabled);

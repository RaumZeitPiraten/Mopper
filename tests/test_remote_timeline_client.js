const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../remote/app.js'),'utf8');
class Elem{
 constructor(tag='',cl='',text=''){this.tag=tag;this.className=cl;this.textContent=text;this.children=[];this.handlers={};this.style={};this.dataset={};this.value='';this.classList={contains:n=>this.className.split(' ').includes(n),add:n=>{this.className+=' '+n},toggle:(n,b)=>{}};}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 addEventListener(n,f){(this.handlers[n]??=[]).push(f)}
 emit(n,e={}){for(const f of this.handlers[n]||[])f({type:n,target:this,preventDefault(){},stopPropagation(){},...e});}
 getBoundingClientRect(){return {left:0,top:0,width:400,height:34}}
 setPointerCapture(){}setAttribute(){} 
}
const elements=Object.fromEntries(['#timeline','#timeline-ranges','#timeline-source','#timeline-kind','#timeline-pause','#timeline-pingpong','#time-current','#time-length'].map(k=>[k,new Elem()]));
const wrap=elements['#timeline-ranges'];
function nodes(root,fn){return [root,...root.children.flatMap(n=>nodes(n,fn))].filter(fn)}
const query=s=>nodes(wrap,n=>n.className.split(' ').includes(s.slice(1)));
let commands=[],clock=1000,raf;
const state={selected:7,sources:[{id:7,name:'Video'}],timeline:{canTrim:true,canPause:true,canSeek:true,live:false,paused:false,pingpong:false,visible:true,duration:20,position:2,rate:1,running:true,trimStart:0,trimEnd:20,fadeIn:0,fadeOut:0,blurStart:0,blurEnd:0,markerRevision:'123',markerDefaultFn:70,markers:[{id:4,sec:3,local:true,radio:false,target:-1}]}};
const context={state,focused:false,lastTimelineSources:'',lastTimelineSig:'',el:(...a)=>new Elem(...a),$:s=>elements[s]||query(s)[0]||null,document:{hidden:false,querySelectorAll:query},performance:{now:()=>clock},requestAnimationFrame:f=>(raf=f,1),act:d=>commands.push(d)};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf('// Timings are edited'),source.indexOf('// 1.3.94: three independent')),context);
vm.runInContext('renderTimeline(state);syncTimelineClock(state.timeline)',context);
assert(query('.marker-rail').length&&query('.timeline-editor').length);
const head=query('.timeline-playhead')[0],first=parseFloat(head.style.left);
clock+=180;raf();assert(parseFloat(head.style.left)>first);
clock+=1100;raf();const limit=parseFloat(head.style.left);assert(limit<16.0);
let button=query('.marker-head')[0];button.emit('pointerdown',{pointerId:1,clientX:60});button.emit('pointerup',{pointerId:1,clientX:60});
assert(query('.marker-form').length);
const form=query('.marker-form')[0];assert.equal(form.children[3].children.length,3);form.children[3].value='1';form.children[3].onchange();
assert(commands.at(-1).op==='timelineMarker'&&commands.at(-1).marker.target===1&&commands.at(-1).revision==='123');
vm.runInContext('markerPending=null',context);
button=query('.marker-head')[0];button.emit('pointerdown',{pointerId:2,clientX:60});button.emit('pointermove',{pointerId:2,clientX:200});button.emit('pointerup',{pointerId:2,clientX:200});
assert(commands.at(-1).marker.sec===10);
vm.runInContext('markerPending=null;renderTimeline(state)',context);
let waitRails=query('.wait-rail');assert.equal(waitRails.length,2);
const before=waitRails[1];before.emit('pointerdown',{pointerId:6,clientX:0});before.emit('pointermove',{pointerId:6,clientX:120});before.emit('pointerup',{pointerId:6,clientX:120});
assert.equal(commands.at(-1).op,'timelineWait');assert.equal(commands.at(-1).kind,'before');assert.equal(commands.at(-1).min,0);assert.equal(commands.at(-1).max,1.5);
// Move minimum to the same point, then drag the coincident handles apart.
before.emit('pointerdown',{pointerId:7,clientX:0});before.emit('pointermove',{pointerId:7,clientX:120});before.emit('pointerup',{pointerId:7,clientX:120});
assert.equal(commands.at(-1).min,1.5);assert.equal(commands.at(-1).max,1.5);
before.emit('pointerdown',{pointerId:8,clientX:120});before.emit('pointermove',{pointerId:8,clientX:40});before.emit('pointerup',{pointerId:8,clientX:40});
assert.equal(commands.at(-1).min,.5);assert.equal(commands.at(-1).max,1.5);
before.emit('pointerdown',{pointerId:9,clientX:120});before.emit('pointermove',{pointerId:9,clientX:600});before.emit('pointerup',{pointerId:9,clientX:600});assert.equal(commands.at(-1).max,5);
const after=waitRails[0];after.emit('pointerdown',{pointerId:10,clientX:0});after.emit('pointermove',{pointerId:10,clientX:200});after.emit('pointerup',{pointerId:10,clientX:200});assert.equal(commands.at(-1).kind,'after');assert.equal(commands.at(-1).max,60);
vm.runInContext('markerPending=null;state.timeline.canTrim=false;state.timeline.live=true;state.timeline.duration=10;state.timeline.trimEnd=10;renderTimeline(state)',context);
assert(query('.marker-head').length&&query('.timeline-editor')[0].className==='timeline-editor live');
assert(elements['#timeline-pingpong'].disabled);
console.log('Remote timeline marker selection, target, drag, live rail and bounded smooth clock OK');

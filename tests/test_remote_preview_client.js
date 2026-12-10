// Run the real preview closure with a minimal DOM/transport harness.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../remote/app.js'),'utf8');
class Classes{constructor(){this.s=new Set()}add(x){this.s.add(x)}remove(x){this.s.delete(x)}contains(x){return this.s.has(x)}toggle(x,v){v?this.add(x):this.remove(x)}}
let viewport={width:900,height:700};
class Elem{
 constructor(){this.classList=new Classes();this.handlers={};this.style={};this.value='0';this.hidden=false;this.width=480;this.height=180;this.dataset={};this.attributes={};}
 addEventListener(n,f){(this.handlers[n]??=[]).push(f)}
 emit(n,e={}){for(const f of this.handlers[n]||[])f({target:this,preventDefault(){},stopPropagation(){},...e});}
 getBoundingClientRect(){return {left:0,top:0,width:viewport.width,height:viewport.height}}
 getContext(){return {drawImage(){},clearRect(){}}}
 setPointerCapture(){}setAttribute(k,v){this.attributes[k]=v}focus(){}
 replaceChildren(){}
}
const elements=Object.fromEntries(['#preview-quality','#preview-image','#preview-status','#preview-target','#preview-card','#preview-fullscreen','#preview-hint','#canvas','#preview-corner','#preview-menu','#preview-menu-toggle','#preview-menu-exit','#preview-stage','#preview-lamp-size','#preview-orientation','#preview-orientation-label'].map(s=>[s,new Elem()]));
const card=elements['#preview-card'],canvas=elements['#preview-image'],quality=elements['#preview-quality'];
const menu=elements['#preview-menu'],toggle=elements['#preview-menu-toggle'],exit=elements['#preview-menu-exit'];menu.hidden=true;
const lamp=elements['#preview-lamp-size'],orient=elements['#preview-orientation'],orientLabel=elements['#preview-orientation-label'];
const buttons=['view','light','media','view','light','media'].map((m,i)=>{const b=i===4?lamp:new Elem();b.dataset.previewMode=m;return b});
card.querySelectorAll=()=>buttons;
const document=new Elem();document.body=new Elem();document.querySelectorAll=()=>[];document.hidden=false;
const connection=new Elem();connection.classList.add('ok');
let clock=100,commands=[],interval;
const context={apiUrl:p=>p,apiHeaders:()=>({Authorization:"Bearer test"}),document,window:new Elem(),state:{projectors:[{id:11,display:1,width:800,height:600},{id:12,display:2,width:800,height:600}],monitors:[{display:1,x:0,y:0,width:800,height:600},{display:2,x:800,y:0,width:800,height:600}]},connection,$:s=>elements[s],Option:class{},AbortController,token:'test',performance:{now:()=>clock},setTimeout:()=>0,clearTimeout(){},setInterval:f=>{interval=f},fetch:async()=>({status:200,blob:async()=>({})}),createImageBitmap:async()=>({close(){}}),api:async(m,p,a)=>{commands.push(a);return {ok:true}},alertText:t=>{throw Error(t)}};
vm.runInNewContext(source.slice(source.indexOf('// One in-flight frame')),context);
const idle=()=>new Promise(r=>setImmediate(r));
const pointer=(n,id,x,y)=>canvas.emit(n,{button:0,pointerId:id,clientX:x,clientY:y});
const lampPointer=(n,id,x,y)=>lamp.emit(n,{button:0,pointerId:id,clientX:x,clientY:y});
(async()=>{
 quality.value='2';quality.emit('change');await idle();assert(!canvas.hidden);
 await elements['#preview-fullscreen'].onclick();assert(card.classList.contains('preview-full'));
 toggle.onclick();assert(!menu.hidden);assert.equal(toggle.attributes['aria-expanded'],'true');
 lampPointer('pointerdown',7,100,100);lampPointer('pointerup',7,100,100);assert(menu.hidden);assert(buttons[1].classList.contains('on')&&buttons[4].classList.contains('on'));
 // Drag right and left; every delta is bounded and changing size does not send movement.
 toggle.onclick();let before=commands.length;
 lampPointer('pointerdown',7,100,100);lampPointer('pointermove',7,140,100);await idle();lampPointer('pointerup',7,140,100);await idle();
 const grow=commands.slice(before);assert(grow.length&&grow.every(c=>c.op==='lightSize'&&c.a>0&&c.a<=.12));assert(menu.hidden);
 toggle.onclick();before=commands.length;
 lampPointer('pointerdown',7,140,100);lampPointer('pointermove',7,100,100);await idle();lampPointer('pointerup',7,100,100);await idle();
 assert(commands.slice(before).length&&commands.slice(before).every(c=>c.op==='lightSize'&&c.a<0&&c.a>=-.12));
 pointer('pointerdown',1,675,350);await idle();const light=commands.find(c=>c.op==='lightAt');assert(light&&light.id===12&&Math.abs(light.a-.5)<.01&&Math.abs(light.b-.5)<.01);
 pointer('pointerup',1,675,350);clock+=100;pointer('pointerdown',1,675,350);await idle();pointer('pointerup',1,675,350);assert(!card.classList.contains('preview-full'));
 await elements['#preview-fullscreen'].onclick();toggle.onclick();
 buttons[5].onclick();assert(menu.hidden);assert(buttons[2].classList.contains('on'));
 toggle.onclick();const beforeDismiss=commands.length;pointer('pointerdown',1,225,350);pointer('pointerup',1,225,350);await idle();assert(menu.hidden);assert.equal(commands.length,beforeDismiss);
 pointer('pointerdown',1,225,350);await idle();const begin=commands.find(c=>c.op==='previewBegin');assert.equal(begin.id,11);
 clock+=40;pointer('pointermove',1,250,360);await idle();let moves=commands.filter(c=>c.op==='previewGesture');assert.equal(moves.length,1);assert.equal(moves[0].count,1);assert.equal(moves[0].nonce,begin.nonce);
 pointer('pointerdown',2,300,370);clock+=40;pointer('pointermove',2,320,380);await idle();moves=commands.filter(c=>c.op==='previewGesture');assert.equal(moves.at(-1).count,2);
 pointer('pointercancel',1,250,360);const count=commands.length;clock+=40;interval();await idle();assert.equal(commands.length,count);
 toggle.onclick();document.emit('keydown',{key:'Escape'});assert(menu.hidden);assert(card.classList.contains('preview-full'));
 toggle.onclick();await exit.onclick();assert(menu.hidden);assert(!card.classList.contains('preview-full'));
 // On a portrait viewport a wide stream rotates, including coordinates.
 viewport={width:700,height:900};await elements['#preview-fullscreen'].onclick();assert(card.classList.contains('preview-rotated'));assert.equal(orientLabel.textContent,'AUTO · QUER');
 toggle.onclick();orient.onclick();assert(!card.classList.contains('preview-rotated'));assert.equal(orientLabel.textContent,'HOCH');
 orient.onclick();assert(card.classList.contains('preview-rotated'));assert.equal(orientLabel.textContent,'QUER');
 before=commands.length;lampPointer('pointerdown',7,500,100);lampPointer('pointermove',7,500,140);await idle();lampPointer('pointerup',7,500,140);await idle();
 assert(commands.slice(before).some(c=>c.op==='lightSize'&&c.a>0));
 // Logical x=675, y=350 is physical x=350, y=675 after 90° rotation.
 before=commands.length;clock+=100;pointer('pointerdown',1,350,675);await idle();pointer('pointerup',1,350,675);
 const rotatedLight=commands.slice(before).find(c=>c.op==='lightAt');assert(rotatedLight&&rotatedLight.id===12&&Math.abs(rotatedLight.a-.5)<.01&&Math.abs(rotatedLight.b-.5)<.01);
 document.emit('keydown',{key:'Escape'});assert(!card.classList.contains('preview-full'));assert(!card.classList.contains('preview-rotated'));
 // A portrait stream in a portrait viewport stays unrotated automatically.
 context.state.projectors=[{id:11,display:1,width:600,height:800}];context.state.monitors=[{display:1,x:0,y:0,width:600,height:800}];await elements['#preview-fullscreen'].onclick();
 assert(!card.classList.contains('preview-rotated'));assert.equal(orientLabel.textContent,'AUTO · HOCH');
 document.emit('keydown',{key:'Escape'});
 console.log('Preview client harness: letterbox + monitor routing, clean-fullscreen state, double-tap/ESC, media one/two pointer, lamp-size drag, automatic/manual rotation and rotated coordinates OK');
})().catch(e=>{console.error(e);process.exit(1)});

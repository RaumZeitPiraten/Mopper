'use strict';
let token = location.hash.slice(1) || sessionStorage.getItem('mapper_key') || '';
if (token) {sessionStorage.setItem('mapper_key', token);history.replaceState(null,'',location.pathname);}
const $=s=>document.querySelector(s), connection=$('#connection');
let state=null,lastSig='',focused=false,selectedId=0,lastTimelineSig='',lastTimelineSources='';
function alertText(t){const e=$('#alert');e.textContent=t;setTimeout(()=>{if(e.textContent===t)e.textContent=''},2800)}
async function api(method,path,body){
  const opts={method,headers:{Authorization:'Bearer '+token}};
  if(body){opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body)}
  const res=await fetch(path,opts);if(!res.ok)throw new Error(res.status===403?'QR-Code erneut scannen':`Netzwerkfehler (${res.status})`);
  return res.json();
}
async function act(data){try{await api('POST','/api/action',data)}catch(e){alertText(e.message)}}
const el=(tag,cl,text)=>{const e=document.createElement(tag);if(cl)e.className=cl;if(text!=null)e.textContent=String(text);return e};
function sourceSig(s){return JSON.stringify([s.sources,s.selected,s.editMode]);}
let sourceDrag=null,sourceDeleting=0,openTriggerId=0;
function setMicMonitor(enabled){act({op:'micMonitor',enabled});}
function paintMicMeter(level){const box=document.querySelector('.mic-meter');if(!box)return;
  const n=Math.max(0,Math.min(.4,Number(level)||0));
  box.querySelector('.mic-meter-fill').style.width=(n/.4*100)+'%';
  const text=box.nextElementSibling;if(text?.classList.contains('mic-meter-caption'))text.lastChild.textContent=n.toFixed(3);
}
function clearSourceDrop(){
  document.querySelectorAll('#source-list .source').forEach(row=>
    row.classList.remove('source-drop-before','source-drop-after','source-being-dragged'));
}
function sourceDropAt(clientY){
  if(!sourceDrag)return;
  const rows=[...document.querySelectorAll('#source-list .source')];
  const other=rows.filter(row=>Number(row.dataset.sourceId)!==sourceDrag.id);
  clearSourceDrop();
  const dragged=rows.find(row=>Number(row.dataset.sourceId)===sourceDrag.id);
  dragged?.classList.add('source-being-dragged');
  if(!other.length){sourceDrag.target=null;return;}
  let target=other[other.length-1],position='after';
  for(const row of other){
    const rect=row.getBoundingClientRect();
    if(clientY < rect.top+rect.height/2){target=row;position='before';break;}
  }
  target.classList.add(position==='before'?'source-drop-before':'source-drop-after');
  sourceDrag.target={id:Number(target.dataset.sourceId),position};
}
function stopSourceDrag(cancel=false){
  const d=sourceDrag;if(!d)return;
  if(d.frame)cancelAnimationFrame(d.frame);
  sourceDrag=null;focused=false;
  document.body.classList.remove('source-dragging');
  clearSourceDrop();
  if(!cancel && d.moved && d.target && state?.editMode){
    act({op:'reorder',id:d.id,target:d.target.id,position:d.target.position});
  }
}
function startSourceDrag(e,id,grip){
  if(sourceDrag || !state?.editMode)return;
  e.preventDefault();e.stopPropagation();
  sourceDrag={id,pointerId:e.pointerId,startX:e.clientX,startY:e.clientY,
    clientY:e.clientY,target:null,moved:false,frame:0};
  focused=true;
  document.body.classList.add('source-dragging');
  grip.setPointerCapture(e.pointerId);
  // Keeping a finger at an edge scrolls long source lists without releasing it.
  const autoScroll=()=>{
    const d=sourceDrag;if(!d)return;
    if(d.moved){
      const h=window.innerHeight,edge=75;
      if(d.clientY>h-edge)window.scrollBy(0,Math.min(14,(d.clientY-(h-edge))*.45));
      else if(d.clientY<edge+65)window.scrollBy(0,-Math.min(14,(edge+65-d.clientY)*.45));
      sourceDropAt(d.clientY);
    }
    d.frame=requestAnimationFrame(autoScroll);
  };
  sourceDrag.frame=requestAnimationFrame(autoScroll);
}
async function removeSource(src){
  if(!state?.editMode){alertText('Quellen können nur in EDIT entfernt werden.');return;}
  if(sourceDeleting || sourceDrag)return;
  if(!window.confirm(`Quelle „${src.name}“ aus der Szene entfernen?\n\nDie Mediendatei auf dem Hauptrechner bleibt erhalten.`))return;
  sourceDeleting=src.id;
  try{await api('POST','/api/action',{op:'remove',id:src.id});
    alertText('Entfernen angefordert · Datei bleibt gespeichert');
  }catch(e){alertText(e.message)}finally{sourceDeleting=0}
}
function sourceTriggerSummary(src){
  const ids=src.espIds||[],mic=src.mic||{};
  const parts=[];
  if(ids.length)parts.push('ESP '+ids.join(','));
  if(mic.enabled)parts.push('MIC '+(mic.mode==='switch'?'SCHALTER':'IMPULS'));
  return parts.join(' · ')||'KEIN TRIGGER';
}
function triggerCommand(src,kind,props){
  if(!state?.editMode){alertText('Trigger nur im EDIT-Modus ändern.');return;}
  act({op:'trigger',id:src.id,kind,...props});
}
function renderTriggerPanel(src,s){
  const box=el('div','source-trigger-panel');box.dataset.forSource=String(src.id);
  const editing=!!s.editMode,mic=src.mic||{},ids=src.espIds||[];
  const intro=el('div','source-trigger-heading','TRIGGER · '+src.name);box.append(intro);
  const espTitle=el('div','source-trigger-subtitle','ESP-NOW · MEHRFACHAUSWAHL 1–30');box.append(espTitle);
  const grid=el('div','source-esp-grid');
  for(let i=1;i<=30;i++){
    const active=ids.includes(i),b=el('button','source-esp'+(active?' on':''),String(i));
    b.type='button';b.disabled=!editing;b.setAttribute('aria-pressed',String(active));
    b.setAttribute('aria-label',`ESP-NOW ID ${i} ${active?'entfernen':'zuweisen'}`);
    b.onclick=()=>{const next=!b.classList.contains('on');b.classList.toggle('on',next);
      b.setAttribute('aria-pressed',String(next));triggerCommand(src,'esp',{number:i,enabled:next});};
    grid.append(b);
  }
  box.append(grid);
  const micRow=el('div','source-mic-row');
  micRow.append(el('span','','MIKROFON'));
  const micSwitch=el('button','mac-switch'+(mic.enabled?' on':''));
  micSwitch.type='button';micSwitch.disabled=!editing||!mic.available;
  micSwitch.setAttribute('role','switch');micSwitch.setAttribute('aria-checked',String(!!mic.enabled));
  micSwitch.setAttribute('aria-label','Mikrofon-Trigger '+(mic.enabled?'ausschalten':'einschalten'));
  micSwitch.append(el('span','mac-switch-thumb'));
  micSwitch.onclick=()=>{const next=!micSwitch.classList.contains('on');micSwitch.classList.toggle('on',next);
    micSwitch.setAttribute('aria-checked',String(next));triggerCommand(src,'mic',{enabled:next});};
  micRow.append(micSwitch);box.append(micRow);
  if(!mic.available){box.append(el('small','muted','MIC ist für Shader nicht verfügbar.'));return box;}
  const modeRow=el('div','source-mic-row');modeRow.append(el('span','','MIC MODUS'));
  const modeButtons=el('div','source-mic-modes');
  [['pulse','IMPULS'],['switch','SCHALTER']].forEach(([value,label])=>{
    const b=el('button','source-mic-mode'+(mic.mode===value?' on':''),label);
    b.type='button';b.disabled=!editing;
    b.onclick=()=>{modeButtons.querySelectorAll('button').forEach(n=>n.classList.remove('on'));
      b.classList.add('on');triggerCommand(src,'micMode',{mode:value});};
    modeButtons.append(b);
  });modeRow.append(modeButtons);box.append(modeRow);
  const thresholdRow=el('div','source-mic-row source-mic-threshold');
  const thresholdLabel=el('label','',`SCHWELLE ${(Number(mic.threshold)||0.075).toFixed(3)}`);
  const range=el('input');range.type='range';range.min='0.01';range.max='0.4';range.step='0.005';
  range.value=String(mic.threshold ?? 0.075);range.disabled=!editing;
  range.addEventListener('input',()=>{thresholdLabel.textContent='SCHWELLE '+Number(range.value).toFixed(3)});
  range.addEventListener('change',()=>triggerCommand(src,'micThreshold',{value:Number(range.value)}));
  thresholdRow.append(range,thresholdLabel);box.append(thresholdRow);
  const meter=el('div','mic-meter'),bar=el('div','mic-meter-fill'),mark=el('div','mic-meter-marker');
  meter.append(bar,mark);box.append(meter);
  const caption=el('div','mic-meter-caption');caption.append(el('span','','LIVE-PEGEL (RMS)'),el('span','','0.000'));box.append(caption);
  const updateMark=()=>mark.style.left=(Math.min(.4,Number(range.value))/.4*100)+'%';
  updateMark();range.addEventListener('input',updateMark);
  paintMicMeter(s.micLevel);
  return box;
}
function renderSources(s){
  const list=$('#source-list');list.replaceChildren();$('#sourcecount').textContent=s.sources.length+' MEDIEN';
  const editing=!!s.editMode;
  s.sources.forEach((src,index)=>{
    const card=el('div','card source'+(src.id===s.selected?' selected':''));
    card.dataset.sourceId=String(src.id);
    const grip=el('button','source-grip','⠿');grip.type='button';
    grip.title='Quelle greifen und Reihenfolge verschieben';
    grip.setAttribute('aria-label',src.name+' verschieben');
    grip.disabled=!editing;
    grip.addEventListener('pointerdown',e=>startSourceDrag(e,src.id,grip));
    grip.addEventListener('pointermove',e=>{
      const d=sourceDrag;if(!d||d.pointerId!==e.pointerId)return;
      e.preventDefault();d.clientY=e.clientY;
      if(Math.hypot(e.clientX-d.startX,e.clientY-d.startY)>7)d.moved=true;
      if(d.moved)sourceDropAt(e.clientY);
    });
    grip.addEventListener('pointerup',e=>{
      if(!sourceDrag||sourceDrag.pointerId!==e.pointerId)return;
      e.preventDefault();stopSourceDrag(false);
    });
    grip.addEventListener('pointercancel',e=>{
      if(sourceDrag?.pointerId===e.pointerId)stopSourceDrag(true);
    });
    grip.addEventListener('lostpointercapture',()=>{
      if(sourceDrag?.id===src.id)stopSourceDrag(true);
    });
    const name=el('button','name',src.name);name.type='button';
    const info=el('small','',src.kind+(src.visible?'':' · HIDE'));name.append(info);
    name.onclick=()=>{selectedId=src.id;act({op:'select',id:src.id});};
    const toggle=el('button','switch'+(src.visible?' on':''),src.visible?'AN':'AUS');toggle.type='button';
    toggle.onclick=()=>act({op:'visible',id:src.id,value:!src.visible});
    const del=el('button','source-delete','×');del.type='button';
    del.title='Quelle aus der Szene entfernen (Datei behalten)';
    del.setAttribute('aria-label',src.name+' aus der Szene entfernen');
    del.disabled=!editing;
    del.onclick=()=>removeSource(src);
    const trigger=el('button','source-trigger'+((src.espIds||[]).length||src.mic?.enabled?' active':''),'⚡');
    trigger.type='button';trigger.title=sourceTriggerSummary(src);
    trigger.setAttribute('aria-label',src.name+' Trigger-Einstellungen öffnen');
    trigger.setAttribute('aria-expanded',String(openTriggerId===src.id));
    trigger.onclick=()=>{openTriggerId=openTriggerId===src.id?0:src.id;
      setMicMonitor(!!openTriggerId && !!state?.sources.find(x=>x.id===openTriggerId)?.mic?.available);
      renderSources(state)};
    card.append(grip,name,trigger,toggle,del);list.append(card);
    if(openTriggerId===src.id)list.append(renderTriggerPanel(src,s));
  });
  if(!s.sources.length)list.append(el('p','muted','Noch keine Quellen geladen.'));
}
// Native-style controls: boolean switches, segmented enums and two LFO limits.
function paramText(p,v){return Number(v).toFixed(p.step>=1?0:((p.step||.01)<.01?3:2));}
function sendParam(p,source,value){act({op:p.kind==='image'?'image':'set',id:source,name:p.id,value});}
function renderParams(s){
  const container=$('#param-list');container.replaceChildren();
  $('#plugin-help').textContent=s.controls.length?'':'Wähle zuerst eine Quelle.';
  $('#plugin-title').textContent=s.plugin ? 'PARAMETER · '+s.plugin.toUpperCase() : 'PARAMETER';
  let previousSection='';
  s.controls.forEach(p=>{
    const group=p.section||(p.kind==='image'?'BILD':'PLUGIN');
    if(group!==previousSection){container.append(el('div','param-group',group));previousSection=group;}
    const row=el('div','param'),title=el('div','param-head');
    title.append(el('span','',p.label));
    const setValue=v=>{const node=title.querySelector('.value');if(node)node.textContent=paramText(p,v)};
    const opts=p.controlType==='choice'&&Array.isArray(p.choices)?p.choices:p.id==='blend'?['NORMAL','ADD','MULTIPLY','SCREEN']:
      p.id==='lumaMode'?['AUS','SCHWARZ','WEISS']:null;
    const isBool=p.controlType?p.controlType==='bool':(p.min===0&&p.max===1&&p.step>=1&&!p.lfoCapable);
    const isEnum=!!opts || (!p.controlType && !p.lfoCapable && p.step>=1 && p.min===0 && p.max===2);
    if(isBool){
      row.classList.add('param-switch');
      const sw=el('button','mac-switch'+(Number(p.value)?' on':''));sw.type='button';
      sw.setAttribute('role','switch');sw.setAttribute('aria-checked',String(!!Number(p.value)));
      const thumb=el('span','mac-switch-thumb');sw.append(thumb);
      sw.append(el('span','sr-only','Schalter für '+p.label));
      sw.onclick=()=>{p.value=Number(!Number(p.value));sw.classList.toggle('on',!!p.value);
        sw.setAttribute('aria-checked',String(!!p.value));sendParam(p,s.selected,p.value)};
      row.append(sw,title);container.append(row);return;
    }
    if(isEnum){
      row.classList.add('param-enum');
      const labels=opts||['AUS','1','2'],seg=el('div','segment-control');
      labels.forEach((label,index)=>{const b=el('button','segment'+(Number(p.value)===index?' on':''),label);b.type='button';
        b.setAttribute('aria-pressed',String(Number(p.value)===index));
        b.onclick=()=>{p.value=index;seg.querySelectorAll('button').forEach((a,i)=>{
          a.classList.toggle('on',i===index);a.setAttribute('aria-pressed',String(i===index));
        });sendParam(p,s.selected,index)};seg.append(b);
      });
      row.append(seg,title);container.append(row);return;
    }
    title.append(el('span','value',paramText(p,p.value)));
    row.classList.add('param-slider');
    let rangeBox=null;
    let updateVisible=()=>{};
    if(p.lfoCapable){
      const choices=el('div','lfo-modes'),caps=['AUS','LFO 1','LFO 2'];
      choices.append(el('span','lfo-caption','LFO'));
      caps.forEach((label,index)=>{const b=el('button','lfo-mode'+(p.lfoSource===index?' on':''),label);b.type='button';
        b.onclick=()=>{p.lfoSource=index;
          choices.querySelectorAll('button').forEach((x,i)=>x.classList.toggle('on',i===index));
          updateVisible();act({op:'lfo',id:s.selected,name:p.id,mode:index});
        };choices.append(b);
      });row.append(choices);
      rangeBox=el('div','lfo-dual');const track=el('div','lfo-dual-track');
      const fill=el('div','lfo-span'),low=el('button','lfo-grip low'),high=el('button','lfo-grip high');
      low.type=high.type='button';low.setAttribute('aria-label',p.label+' LFO Minimum');
      high.setAttribute('aria-label',p.label+' LFO Maximum');
      track.append(fill,low,high);rangeBox.append(track);
      const numbers=el('div','lfo-values');rangeBox.append(numbers);
      const limit=(v)=>Math.max(p.min,Math.min(p.max,Math.round((v-p.min)/(p.step||.01))*(p.step||.01)+p.min));
      const place=()=>{
        const span=Math.max(.00001,p.max-p.min),a=(p.lfoLow-p.min)/span*100,b=(p.lfoHigh-p.min)/span*100;
        low.style.left=a+'%';high.style.left=b+'%';fill.style.left=a+'%';fill.style.width=Math.max(0,b-a)+'%';
        numbers.textContent=`MIN ${paramText(p,p.lfoLow)}     MAX ${paramText(p,p.lfoHigh)}`;
      };place();
      let busy=false,pending=null;
      async function sendLimit(){if(busy||pending===null)return;
        const item=pending;pending=null;busy=true;
        try{await api('POST','/api/action',{op:'lfoRange',id:s.selected,name:p.id,which:item.which,value:item.value})}
        catch(e){alertText(e.message)}finally{busy=false;if(pending)sendLimit()}
      }
      for(const [grip,which] of [[low,'low'],[high,'high']]){
        let dragging=null;
        const position=e=>{
          const r=track.getBoundingClientRect();const fraction=Math.max(0,Math.min(1,(e.clientX-r.left)/Math.max(1,r.width)));
          let value=limit(p.min+(p.max-p.min)*fraction);
          if(which==='low')p.lfoLow=Math.min(value,p.lfoHigh);else p.lfoHigh=Math.max(value,p.lfoLow);
          place();pending={which,value:which==='low'?p.lfoLow:p.lfoHigh};sendLimit();
        };
        grip.addEventListener('pointerdown',e=>{if(dragging!==null)return;
          e.preventDefault();e.stopPropagation();focused=true;dragging=e.pointerId;grip.setPointerCapture(e.pointerId);position(e);
        });
        grip.addEventListener('pointermove',e=>{if(e.pointerId===dragging){e.preventDefault();position(e)}});
        const finish=e=>{if(e.pointerId!==dragging)return;e.preventDefault();position(e);
          dragging=null;focused=false;sendLimit();};
        grip.addEventListener('pointerup',finish);grip.addEventListener('pointercancel',finish);
      }
      updateVisible=()=>{rangeBox.classList.toggle('hidden',p.lfoSource===0);baseSlider.classList.toggle('hidden',p.lfoSource!==0);
        title.querySelector('.value').textContent=p.lfoSource?'LFO '+p.lfoSource:paramText(p,p.value)};
      // Declared below; updateVisible is called after initialization.
      var baseSlider;
    }
    const slider=el('input');slider.type='range';slider.min=p.min;slider.max=p.max;slider.step=p.step||.01;slider.value=p.value;
    if(p.id==='brightness'&&p.kind==='image'){slider.classList.add('brightness-centered');slider.setAttribute('aria-label','Helligkeit: 0 unverändert');}
    let lastSend=0,pendingChange=null;
    slider.addEventListener('input',()=>{setValue(slider.value);
      const t=Date.now();if(t-lastSend>100){lastSend=t;sendParam(p,s.selected,Number(slider.value));}
      else {if(pendingChange)clearTimeout(pendingChange);
        pendingChange=setTimeout(()=>sendParam(p,s.selected,Number(slider.value)),115);}
    });
    slider.addEventListener('change',()=>sendParam(p,s.selected,Number(slider.value)));
    const control=el('div','param-control'),line=el('div','param-inline');
    control.append(slider);if(rangeBox)control.append(rangeBox);
    line.append(control,title);row.prepend(line);
    if(p.lfoCapable){baseSlider=slider;updateVisible();}
    container.append(row);
  });
}
// Timings are edited by the same native code path as the desktop timeline.
const fmtTime=v=>Number(v||0).toFixed(1)+' s';
// One composite desktop-style timeline rail: fade TOP, trim CENTER, blur BOTTOM.
// Touch gestures begin only on distinct handle buttons; any other vertical swipe
// (especially the permanently empty page gutters) scrolls normally.
let timelinePointer=null;
function renderTimeline(s){
  const t=s.timeline,wrap=$('#timeline-ranges'),sourceList=$('#timeline-source');
  if(!t){wrap.replaceChildren(el('p','muted','Keine Quelle ausgewählt.'));return;}
  const sourceIds=JSON.stringify(s.sources.map(x=>[x.id,x.name]));
  if(sourceIds!==lastTimelineSources){
    lastTimelineSources=sourceIds;sourceList.replaceChildren();
    s.sources.forEach(src=>{const o=el('option','',src.name);o.value=String(src.id);sourceList.append(o)});
  }
  sourceList.value=String(s.selected);
  $('#timeline-kind').textContent=t.canTrim?'VIDEO':t.canPause?'LIVE':'MEDIUM';
  const pause=$('#timeline-pause'),ping=$('#timeline-pingpong'),visible=$('#timeline-visible');
  pause.disabled=!t.canPause;pause.textContent=t.paused?'WEITER':'PAUSE';pause.classList.toggle('on',!!t.paused);
  ping.textContent='PINGPONG';ping.classList.toggle('on',!!t.pingpong);
  visible.textContent=t.visible?'SICHTBAR':'HIDE';visible.classList.toggle('on',!!t.visible);
  wrap.replaceChildren();
  if(!t.canTrim){wrap.append(el('p','muted','Diese Quelle hat keine bekannte Videodauer. Die Zeitgriffe sind deaktiviert.'));return;}
  const rail=el('div','timeline-editor'),background=el('div','timeline-rail');
  const duration=Math.max(.1,t.duration),start=t.trimStart,end=t.trimEnd;
  const percent=x=>(Math.max(0,Math.min(duration,x))/duration*100).toFixed(4)+'%';
  const block=el('div','timeline-clip');block.style.left=percent(start);block.style.width=percent(end-start);
  background.append(block);
  const fade1=el('div','fade-graphic'),fade2=el('div','fade-graphic');
  fade1.style.left=percent(start);fade1.style.width=percent(t.fadeIn);fade1.style.clipPath='polygon(0 100%,100% 0,100% 100%)';
  fade2.style.left=percent(end-t.fadeOut);fade2.style.width=percent(t.fadeOut);fade2.style.clipPath='polygon(0 0,0 100%,100% 100%)';
  background.append(fade1,fade2);
  const blur1=el('div','blur-graphic'),blur2=el('div','blur-graphic');
  blur1.style.left=percent(start);blur1.style.width=percent(t.blurStart);
  blur2.style.left=percent(end-t.blurEnd);blur2.style.width=percent(t.blurEnd);
  background.append(blur1,blur2);
  rail.append(background);
  const play=el('div','timeline-playhead');play.style.left=percent(t.position);rail.append(play);
  if(t.canSeek){
    const grip=el('button','timeline-seek-grip','▲');grip.type='button';
    grip.title='Playhead verschieben';grip.setAttribute('aria-label','Abspielposition verschieben');
    grip.style.left=percent(t.position);rail.append(grip);
    // One request in flight; intermediate pointer positions are coalesced.
    // The release always sends the final position after earlier requests.
    let queued=null,sending=false,drag=null;
    const flush=async()=>{
      if(sending)return;sending=true;
      try{while(queued!==null){const v=queued;queued=null;await act({op:'seek',id:s.selected,value:v});}}
      finally{sending=false;}
    };
    const update=e=>{
      const bb=rail.getBoundingClientRect();
      const raw=duration*Math.max(0,Math.min(1,(e.clientX-bb.left)/Math.max(1,bb.width)));
      const value=Math.max(start,Math.min(end-Math.min(.04,(end-start)*.5),raw));
      drag.value=value;play.style.left=grip.style.left=percent(value);
      $('#time-current').textContent=fmtTime(value);
      const now=Date.now();if(now-drag.last>=150){drag.last=now;queued=value;void flush();}
    };
    grip.addEventListener('pointerdown',e=>{
      if(timelinePointer || !state?.timeline?.canSeek)return;
      e.preventDefault();e.stopPropagation();
      drag={pointerId:e.pointerId,last:0,value:t.position};timelinePointer=drag;focused=true;
      grip.setPointerCapture(e.pointerId);update(e);
    });
    grip.addEventListener('pointermove',e=>{if(drag?.pointerId===e.pointerId){e.preventDefault();update(e);}});
    const finish=e=>{
      if(drag?.pointerId!==e.pointerId)return;e.preventDefault();
      if(e.type==='pointerup')update(e);
      queued=drag.value;drag=null;void flush();timelinePointer=null;focused=false;
    };
    grip.addEventListener('pointerup',finish);grip.addEventListener('pointercancel',finish);
    grip.addEventListener('lostpointercapture',finish);
  }
  rail.append(el('span','tl-small-label tl-label-fade','FADE'),el('span','tl-small-label tl-label-blur','BLUR'));
  const cfg=[['fadeIn',start+t.fadeIn,'◢','Fade-In'],['fadeOut',end-t.fadeOut,'◣','Fade-Out'],
    ['trimStart',start,'┃','Start'],['trimEnd',end,'┃','Ende'],
    ['blurStart',start+t.blurStart,'◆','Blur-Start'],['blurEnd',end-t.blurEnd,'◆','Blur-Ende']];
  let shown={...t};
  const position=(type,model)=>{
    if(type==='trimStart')return model.trimStart;
    if(type==='trimEnd')return model.trimEnd;
    if(type==='fadeIn')return model.trimStart+model.fadeIn;
    if(type==='fadeOut')return model.trimEnd-model.fadeOut;
    if(type==='blurStart')return model.trimStart+model.blurStart;
    return model.trimEnd-model.blurEnd;
  };
  const handles=[];
  cfg.forEach(([name,pos,symbol,desc])=>{
    const btn=el('button','tl-handle',symbol);btn.type='button';btn.dataset.type=name;
    btn.style.left=percent(pos);btn.setAttribute('aria-label',desc+' verschieben');btn.title=desc;
    const move=e=>{
      if(!timelinePointer || timelinePointer.pointerId!==e.pointerId)return;
      e.preventDefault();
      const bb=rail.getBoundingClientRect();
      const raw=duration*Math.max(0,Math.min(1,(e.clientX-bb.left)/Math.max(1,bb.width)));
      let next=raw;
      if(name==='trimStart')next=Math.max(0,Math.min(shown.trimEnd-.1,raw));
      else if(name==='trimEnd')next=Math.min(duration,Math.max(shown.trimStart+.1,raw));
      else if(name==='fadeIn')next=Math.min(shown.trimEnd-shown.trimStart,Math.max(0,raw-shown.trimStart));
      else if(name==='fadeOut')next=Math.min(shown.trimEnd-shown.trimStart,Math.max(0,shown.trimEnd-raw));
      else if(name==='blurStart')next=Math.min(8,shown.trimEnd-shown.trimStart,Math.max(0,raw-shown.trimStart));
      else next=Math.min(8,shown.trimEnd-shown.trimStart,Math.max(0,shown.trimEnd-raw));
      shown[name]=next;
      btn.style.left=percent(position(name,shown));
      const now=Date.now();if(now-timelinePointer.lastSent>95){timelinePointer.lastSent=now;
        act({op:'timeline',id:s.selected,name,value:Number(next.toFixed(3))});}
      else timelinePointer.pending=next;
    };
    btn.addEventListener('pointerdown',e=>{
      if(timelinePointer)return;e.preventDefault();e.stopPropagation();
      timelinePointer={pointerId:e.pointerId,lastSent:0,pending:null,src:s.selected,name};focused=true;
      btn.setPointerCapture(e.pointerId);
    });
    btn.addEventListener('pointermove',move);
    const finish=e=>{
      if(!timelinePointer || timelinePointer.pointerId!==e.pointerId)return;
      e.preventDefault();
      act({op:'timeline',id:s.selected,name,value:Number(shown[name].toFixed(3))});
      timelinePointer=null;focused=false;
    };
    btn.addEventListener('pointerup',finish);btn.addEventListener('pointercancel',finish);
    rail.append(btn);handles.push(btn);
  });
  wrap.append(rail);
  const times=el('div','tl-times');times.append(el('span','',`START ${fmtTime(start)} · FADE ${fmtTime(t.fadeIn)} · BLUR ${fmtTime(t.blurStart)}`),
      el('span','',`BLUR ${fmtTime(t.blurEnd)} · FADE ${fmtTime(t.fadeOut)} · ENDE ${fmtTime(end)}`));
  wrap.append(times);
  // Keep playhead in sync with every poll, without rebuilding the active drag.
}
function syncTimelineClock(t){
  if(!t)return;
  if(!timelinePointer || timelinePointer.value===undefined)$('#time-current').textContent=fmtTime(t.position);
  $('#time-length').textContent=fmtTime(t.duration);
  const progress=$('#timeline-progress');progress.value=t.duration>0?Math.max(0,Math.min(100,t.position/t.duration*100)):0;
  const pos=(t.duration>0?Math.max(0,Math.min(100,t.position/t.duration*100)):0)+'%';
  const head=$('.timeline-playhead'),grip=$('.timeline-seek-grip');
  if(!timelinePointer){if(head)head.style.left=pos;if(grip)grip.style.left=pos;}
}
$('#timeline-source').addEventListener('change',e=>act({op:'select',id:Number(e.target.value)}));
$('#timeline-pause').onclick=()=>{if(state?.timeline?.canPause)act({op:'transport',id:state.selected,name:'pause',value:!state.timeline.paused})};
$('#timeline-pingpong').onclick=()=>{if(state?.timeline)act({op:'transport',id:state.selected,name:'pingpong',value:!state.timeline.pingpong})};
$('#timeline-visible').onclick=()=>{if(state?.timeline)act({op:'visible',id:state.selected,value:!state.timeline.visible})};
// 1.3.94: three independent touch controls. No latched velocities in MOPPER.
const motionRates={fine:0,normal:1,fast:2};
let padSpeed='normal',padPointer=null,padAxis={x:0,y:0},padTimer=null,padBusy=false;
let rotPointer=null,rotLast=0,rotAccum=0,rotTimer=null,rotBusy=false;
let sizePointer=null,sizeAxis=0,sizeTimer=null,sizeBusy=false;
function curve(v){const dead=.12;return Math.abs(v)<dead?0:Math.sign(v)*Math.pow((Math.abs(v)-dead)/(1-dead),1.5)}
function motionAllowed(){return !document.hidden && state?.selected && state?.transform?.available && !state?.transform?.locked}
function stopPad(){
  if(padTimer!==null){clearInterval(padTimer);padTimer=null;}
  padPointer=null;padAxis={x:0,y:0};
  $('#joystick-knob').style.transform='translate(-50%,-50%)';
}
function stopRotation(){
  if(rotTimer!==null){clearInterval(rotTimer);rotTimer=null;}
  rotPointer=null;rotLast=0;rotAccum=0;
  $('#rotation-knob').style.left='50%';$('#rotation-knob').style.top='3px';
  $('#rotation-track').setAttribute('aria-valuenow','0');
}
function stopSize(){
  if(sizeTimer!==null){clearInterval(sizeTimer);sizeTimer=null;}
  sizePointer=null;sizeAxis=0;$('#size-knob').style.top='50%';
  $('#size-track').setAttribute('aria-valuenow','0');
}
function stopMotion(){stopPad();stopRotation();stopSize();focused=false;}
function motionTick(){
  if(!motionAllowed()||padPointer===null||padBusy)return;
  const vx=curve(padAxis.x),vy=curve(padAxis.y);
  if(!vx&&!vy)return;
  const speed=motionRates[padSpeed]??1,mv=[.0009,.003,.009];
  padBusy=true;
  api('POST','/api/action',{op:'transform',id:state.selected,mode:'move',a:vx*mv[speed],b:vy*mv[speed]})
    .catch(e=>{alertText(e.message);stopMotion()}).finally(()=>{padBusy=false});
}
function padPosition(e){
  const r=$('#joystick').getBoundingClientRect();
  const radius=Math.max(1,Math.min(r.width,r.height)*.35);
  let x=(e.clientX-r.left-r.width/2)/radius,y=(e.clientY-r.top-r.height/2)/radius;
  const len=Math.hypot(x,y);if(len>1){x/=len;y/=len;}
  padAxis={x,y};
  $('#joystick-knob').style.transform=`translate(calc(-50% + ${x*radius}px),calc(-50% + ${y*radius}px))`;
}
const pad=$('#joystick');
pad.addEventListener('pointerdown',e=>{
  if(!motionAllowed()||padPointer!==null)return;
  e.preventDefault();padPointer=e.pointerId;focused=true;pad.setPointerCapture(e.pointerId);
  padPosition(e);motionTick();padTimer=setInterval(motionTick,85);
});
pad.addEventListener('pointermove',e=>{if(e.pointerId===padPointer){e.preventDefault();padPosition(e)}});
pad.addEventListener('pointerup',e=>{if(e.pointerId===padPointer){e.preventDefault();stopPad()}});
pad.addEventListener('pointercancel',e=>{if(e.pointerId===padPointer)stopPad()});
function dialAngle(e){
  const r=$('#rotation-dial').getBoundingClientRect();
  return Math.atan2(e.clientX-r.left-r.width/2, -(e.clientY-r.top-r.height/2));
}
function dialVisual(angle){
  const dial=$('#rotation-dial').getBoundingClientRect(),radius=Math.min(dial.width,dial.height)/2-3;
  $('#rotation-knob').style.left=`calc(50% + ${radius*Math.sin(angle)}px)`;
  $('#rotation-knob').style.top=`calc(50% - ${radius*Math.cos(angle)}px)`;
  $('#rotation-track').setAttribute('aria-valuenow',Math.round(angle*180/Math.PI));
}
function rotationTick(){
  if(!motionAllowed()||rotPointer===null||rotBusy||Math.abs(rotAccum)<.02)return;
  const delta=Math.max(-12,Math.min(12,rotAccum));rotAccum-=delta;
  const speed=motionRates[padSpeed]??1;
  const multiplier=[.25,1,1.6][speed];
  rotBusy=true;
  api('POST','/api/action',{op:'transform',id:state.selected,mode:'shape',a:delta*multiplier,b:0})
    .catch(e=>{alertText(e.message);stopMotion()}).finally(()=>{rotBusy=false});
}
function dialPosition(e){
  const next=dialAngle(e);
  let delta=(next-rotLast)*180/Math.PI;
  if(delta>180)delta-=360;if(delta<-180)delta+=360;
  rotLast=next;
  // Guard against jumps when a finger suddenly teleports across the dial.
  rotAccum+=Math.max(-80,Math.min(80,delta));
  dialVisual(next);
  rotationTick();
}
const ring=$('#rotation-track');
ring.addEventListener('pointerdown',e=>{
  if(!motionAllowed()||rotPointer!==null)return;
  e.preventDefault();rotPointer=e.pointerId;focused=true;ring.setPointerCapture(e.pointerId);
  rotLast=dialAngle(e);dialVisual(rotLast);rotTimer=setInterval(rotationTick,60);
});
ring.addEventListener('pointermove',e=>{if(e.pointerId===rotPointer){e.preventDefault();dialPosition(e)}});
ring.addEventListener('pointerup',e=>{
  if(e.pointerId===rotPointer){e.preventDefault();rotationTick();stopRotation()}
});
ring.addEventListener('pointercancel',e=>{if(e.pointerId===rotPointer)stopRotation()});
function sizePosition(e){
  const r=$('#size-track').getBoundingClientRect();
  sizeAxis=Math.max(-1,Math.min(1,(r.top+r.height/2-e.clientY)/(r.height*.39)));
  $('#size-knob').style.top=`calc(50% - ${sizeAxis*(r.height*.39)}px)`;
  $('#size-track').setAttribute('aria-valuenow',Math.round(sizeAxis*100));
}
function sizeTick(){
  if(!motionAllowed()||sizePointer===null||sizeBusy)return;
  const v=curve(sizeAxis);if(!v)return;
  const speed=motionRates[padSpeed]??1,rate=[.003,.009,.022][speed];
  sizeBusy=true;
  api('POST','/api/action',{op:'transform',id:state.selected,mode:'shape',a:0,b:v*rate})
    .catch(e=>{alertText(e.message);stopMotion()}).finally(()=>{sizeBusy=false});
}
const sizeTrack=$('#size-track');
// Firefox/Chrome may otherwise treat a swipe as page panning or pull-to-refresh.
// Only suppress native touch scroll while a size gesture is actually active.
document.addEventListener('touchmove',e=>{if(sizePointer!==null)e.preventDefault();},{passive:false});
sizeTrack.addEventListener('pointerdown',e=>{
  if(!motionAllowed()||sizePointer!==null)return;
  e.preventDefault();sizePointer=e.pointerId;focused=true;sizeTrack.setPointerCapture(e.pointerId);
  sizePosition(e);sizeTick();sizeTimer=setInterval(sizeTick,90);
});
sizeTrack.addEventListener('pointermove',e=>{if(e.pointerId===sizePointer){e.preventDefault();sizePosition(e)}});
sizeTrack.addEventListener('pointerup',e=>{if(e.pointerId===sizePointer){e.preventDefault();stopSize()}});
sizeTrack.addEventListener('pointercancel',e=>{if(e.pointerId===sizePointer)stopSize()});
window.addEventListener('blur',stopMotion);
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopMotion()});
document.querySelectorAll('.speed').forEach(btn=>btn.onclick=()=>{
  padSpeed=btn.dataset.speed;
  document.querySelectorAll('.speed').forEach(x=>x.classList.toggle('on',x===btn));
});
let lastPadSourceSig='';
function renderTransform(s){
  const list=$('#transform-source'),srcSig=JSON.stringify(s.sources.map(v=>[v.id,v.name]));
  if(srcSig!==lastPadSourceSig){lastPadSourceSig=srcSig;list.replaceChildren();
    s.sources.forEach(x=>{const opt=el('option','',x.name);opt.value=String(x.id);list.append(opt)});
  }
  list.value=String(s.selected);
  const t=s.transform;
  paintMirrors(t);
  const still=$('#mapping-still'),show=!!s.editMode&&!!t?.stillAvailable;
  $('#mapping-still-row').classList.toggle('hidden',!show);
  still.disabled=!show||!!t?.stillOtherBusy||stillSending;
  still.classList.toggle('on',!!t?.stillActive);
  still.textContent=t?.stillActive?'WEITER ABSPIELEN':t?.stillBusy?'SUCHE · ABBRECHEN':'STANDBILD SUCHEN';
  still.setAttribute('aria-pressed',String(!!t?.stillActive));
  $('#mapping-still-status').textContent=t?.stillStatus||'';
  for(const id of ['joystick','rotation-track','size-track'])$('#'+id).classList.toggle('disabled',!t?.available||!!t?.locked);
  $('#transform-info').textContent=!t?.available?'Keine bearbeitbare Quelle ausgewählt':t.locked?
    'QUELLE GESPERRT – bitte in MOPPER entsperren':
    `X ${(100*t.x).toFixed(1)}% · Y ${(100*t.y).toFixed(1)}% · Winkel ${t.angle.toFixed(1)}° · Breite ${(100*t.width).toFixed(1)}%`;
}
let stillSending=false;
$('#mapping-still').onclick=async()=>{
  if(!state?.editMode||!state?.transform?.stillAvailable||stillSending)return;
  stillSending=true;$('#mapping-still').disabled=true;
  try{await api('POST','/api/action',{op:'still',id:state.selected});await poll();}
  catch(e){alertText(e.message);}
  finally{stillSending=false;if(state)renderTransform(state);}
};
$('#transform-source').addEventListener('change',e=>{stopPad();act({op:'select',id:Number(e.target.value)})});
function paintMirrors(t){for(const [suffix,key] of [['horizontal','flipX'],['vertical','flipY']]){
  const b=$('#mirror-'+suffix),on=!!t?.[key];b.classList.toggle('on',on);
  b.setAttribute('aria-pressed',String(on));b.disabled=!t?.available||!!t?.locked;
}}
for(const [suffix,key] of [['horizontal','flipX'],['vertical','flipY']]){
  $('#mirror-'+suffix).onclick=()=>{const t=state?.transform;if(!t?.available||t.locked)return;
    const value=!t[key];t[key]=value;paintMirrors(t);
    act({op:'image',id:state.selected,name:key,value:Number(value)});
  };
}
// REMOTE O: the same four crop UVs and four projector warp corners as native O.
// SDL physical monitor positions are informational: this changes ONLY mapping.
let projectorData=[],projectorMonitors=[],projectorCanvas={width:6000,height:3000},projectorSelected=0,
    projectorMode='crop',projectorPointer=null,lastProjectorChoices='';
const ns='http://www.w3.org/2000/svg';
function svgNode(tag,attrs={}){const n=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));return n;}
function projectorCurrent(){return projectorData.find(p=>Number(p.id)===Number(projectorSelected))}
function projectorStageInfo(){
  if(projectorMode==='crop'){
    const height=1000*Math.max(1,projectorCanvas.height)/Math.max(1,projectorCanvas.width);
    return {width:1000,height,originX:0,originY:0,spanX:1000,spanY:height};
  }
  const p=projectorCurrent(),ratio=(p&&p.width>0&&p.height>0)?p.height/p.width:.625;
  const spanX=850,spanY=spanX*ratio,height=spanY+100;
  return {width:1000,height,originX:75,originY:50,spanX,spanY};
}
function drawMonitorOverview(){
  const wrap=$('#monitor-overview');wrap.replaceChildren();
  const monitors=projectorMonitors||[];
  $('#monitor-count').textContent=monitors.length+' MONITOR'+(monitors.length===1?'':'E');
  if(!monitors.length){wrap.append(el('div','muted','Keine physischen Monitore gemeldet'));return}
  const minX=Math.min(...monitors.map(m=>m.x)),minY=Math.min(...monitors.map(m=>m.y));
  const maxX=Math.max(...monitors.map(m=>m.x+m.width)),maxY=Math.max(...monitors.map(m=>m.y+m.height));
  const ww=Math.max(1,maxX-minX),hh=Math.max(1,maxY-minY);
  const viewW=1000,viewH=Math.max(125,Math.min(550,viewW*hh/ww));
  const scale=Math.min(910/ww,(viewH-44)/hh),ox=(viewW-ww*scale)/2,oy=(viewH-hh*scale)/2;
  const svg=svgNode('svg',{viewBox:`0 0 ${viewW} ${viewH}`,role:'img','aria-label':'Monitoranordnung nach Desktop-Position'});
  for(const m of monitors){
    const x=ox+(m.x-minX)*scale,y=oy+(m.y-minY)*scale,w=m.width*scale,h=m.height*scale;
    const p=projectorData.find(p=>p.display===m.display),selected=p&&p.id===projectorSelected;
    const g=svgNode('g',{'data-display':m.display,class:'o-monitor'+(selected?' selected':'')+(m.active?' active':' inactive')});
    g.append(svgNode('rect',{x,y,width:w,height:h,rx:8}));
    const font=Math.max(24,Math.min(49,w*.095));
    const caption=svgNode('text',{x:x+w/2,y:y+h/2+font*.1,'text-anchor':'middle','font-size':font});
    caption.textContent=`MONITOR ${m.display}`;g.append(caption);
    const status=svgNode('text',{x:x+w/2,y:y+h/2+font*.9,'text-anchor':'middle','font-size':Math.max(19,font*.56)});
    status.textContent=m.active?'AN · PROJEKTOR':'AUS';g.append(status);
    svg.append(g);
  }
  wrap.append(svg);
}
function makeGrip(svg,x,y,output,kind,index,viewW,pixelWidth){
  // On a 300px mobile stage this is a 52px diameter finger target.
  const hit=Math.max(24,26*viewW/Math.max(1,pixelWidth));
  const visible=Math.max(8,11*viewW/Math.max(1,pixelWidth));
  const grip=svgNode('g',{'data-output':output,'data-kind':kind,'data-corner':index,class:'o-grip-group'});
  grip.append(svgNode('circle',{cx:x,cy:y,r:hit,class:'o-grip-hit'}));
  grip.append(svgNode('circle',{cx:x,cy:y,r:visible,class:'o-grip'}));
  svg.append(grip);
}
function paintProjectors(){
  const stage=$('#projector-stage'),p=projectorCurrent();
  const sig=JSON.stringify(projectorData.map(x=>[x.id,x.display,x.name,x.width,x.height]));
  if(sig!==lastProjectorChoices){lastProjectorChoices=sig;
    const select=$('#projector-select');select.replaceChildren();
    projectorData.forEach(x=>{const opt=el('option','',`P${x.display} · ${x.name} · ${x.width}×${x.height}`);
      opt.value=String(x.id);select.append(opt)});
  }
  $('#projector-select').value=String(projectorSelected);
  paintEdgeControls(p);
  // A short projector list already has direct buttons: don't repeat a huge select.
  $('#projector-chooser').classList.toggle('hidden',projectorData.length<=4);
  const chips=$('#projector-chips');chips.replaceChildren();
  for(const out of projectorData){const b=el('button','projector-chip'+(out.id===projectorSelected?' on':''),`P${out.display}${out.locked?' 🔒':''}`);
    b.type='button';b.onclick=()=>{if(projectorPointer)return;projectorSelected=out.id;paintProjectors()};chips.append(b);
  }
  const reset=$('#projector-reset'),lock=$('#projector-lock');
  lock.disabled=!p;reset.disabled=!p||!!p.locked;
  lock.textContent=p?.locked?'ENTSPERREN':'AUSSCHNITT SPERREN';
  drawMonitorOverview();
  const info=projectorStageInfo();
  const svg=svgNode('svg',{viewBox:`0 0 ${info.width} ${info.height}`,'aria-label':projectorMode==='crop'?'Canvas-Ausschnitte':'Warp-Ecken'});
  svg.append(svgNode('rect',{x:0,y:0,width:info.width,height:info.height,fill:'#08171e'}));
  const grid=svgNode('g',{stroke:'#1d3941','stroke-width':1});
  for(let i=1;i<10;i++)grid.append(svgNode('line',{x1:i*info.width/10,x2:i*info.width/10,y1:0,y2:info.height}));
  for(let i=1;i<5;i++)grid.append(svgNode('line',{x1:0,x2:info.width,y1:i*info.height/5,y2:i*info.height/5}));
  svg.append(grid);
  const gripWidth=stage.clientWidth||260;
  if(projectorMode==='crop'){
    // Draw selected last, so its handles are reachable even with overlapping crops.
    const ordered=[...projectorData].sort((a,b)=>Number(a.id===projectorSelected)-Number(b.id===projectorSelected));
    for(const out of ordered){
      const [u0,v0,u1,v1]=out.crop||[0,0,1,1],x=u0*1000,y=v0*info.height,
            width=(u1-u0)*1000,height=(v1-v0)*info.height;
      const rect=svgNode('rect',{x,y,width,height,rx:2,class:`o-face${out.id===projectorSelected?' selected':''}`});
      rect.dataset.output=String(out.id);rect.dataset.kind='crop-move';svg.append(rect);
      const label=svgNode('text',{x:x+11,y:y+35,class:'o-label'});
      label.textContent=`P${out.display}${out.locked?' 🔒':''}`;svg.append(label);
      if(out.id===projectorSelected&&!out.locked){
        [[u0,v0],[u1,v0],[u1,v1],[u0,v1]].forEach(([u,v],k)=>
          makeGrip(svg,u*1000,v*info.height,out.id,'crop-corner',k,info.width,gripWidth));
      }
    }
  }else if(p){
    const x=info.originX,y=info.originY,w=info.spanX,h=info.spanY;
    svg.append(svgNode('rect',{x,y,width:w,height:h,class:'o-outline'}));
    const coords=p.warp.map(([a,b])=>[x+a*w,y+b*h]);
    svg.append(svgNode('polygon',{points:coords.map(a=>a.join(',')).join(' '),class:'o-warp-face'}));
    coords.forEach(([a,b],k)=>{
      if(!p.locked)makeGrip(svg,a,b,p.id,'warp-corner',k,info.width,gripWidth);
      else svg.append(svgNode('circle',{cx:a,cy:b,r:18,class:'o-grip'}));
      const text=svgNode('text',{x:a+24,y:b-22,class:'o-label'});text.textContent=String(k+1);svg.append(text);
    });
  }
  stage.replaceChildren(svg);
  $('#projector-readout').textContent=p?`P${p.display} · ${p.width}×${p.height} · ${projectorMode==='crop'?'AUSSCHNITT':'WARP'}${p.locked?' · GESPERRT':''}`:
    'Keine aktiven Projektorausgänge. In MOPPER einen Projektor einschalten.';
}
// Do not replace an optimistic change with stale 700-ms status polls.
// Only discard it after confirmation or a bounded error timeout.
const edgePending=new Map();
let projectorEdgeDragging=false;
function rememberEdge(id,changes){
  edgePending.set(id,{...(edgePending.get(id)||{}),...changes,at:Date.now()});
}
function paintEdgeControls(p){
  const toggle=$('#projector-edge-toggle'),box=$('#projector-edge-controls');
  if(!toggle||!box)return;
  const on=!!p?.edgeMask?.enabled;
  toggle.disabled=!p;toggle.classList.toggle('on',on);
  toggle.setAttribute('aria-checked',String(on));
  box.classList.toggle('is-off',!on);
  box.replaceChildren();
  if(!p)return;
  const v=Number(p.edgeMask?.edges?.[0]??.08),row=el('label','edge-row');
  const range=el('input');range.type='range';range.min='0';range.max='.35';range.step='.005';range.value=String(v);
  const title=el('span','',`${Math.round(v*100)} %`);
  const sync=()=>{const value=Number(range.value);
    title.textContent=`${Math.round(value*100)} %`;
    p.edgeMask.edges=[value,value,value,value];
  };
  range.addEventListener('input',sync);
  range.addEventListener('pointerdown',()=>{projectorEdgeDragging=true;focused=true;});
  const dragEnd=()=>{projectorEdgeDragging=false;};
  range.addEventListener('pointerup',dragEnd);range.addEventListener('pointercancel',dragEnd);
  range.addEventListener('change',()=>{
    sync();rememberEdge(p.id,{value:Number(range.value)});
    act({op:'projector',id:p.id,action:'edgeAll',value:Number(range.value)});
  });
  row.append(range,title);box.append(row);
}
$('#projector-edge-toggle').onclick=()=>{
  const p=projectorCurrent();if(!p)return;
  p.edgeMask=p.edgeMask||{enabled:false,edges:[.08,.08,.08,.08]};
  p.edgeMask.enabled=!p.edgeMask.enabled;
  rememberEdge(p.id,{enabled:p.edgeMask.enabled});
  act({op:'projector',id:p.id,action:'edgeEnabled',enabled:p.edgeMask.enabled});
  paintEdgeControls(p);
};
function renderProjectors(s){
  if(projectorPointer || projectorEdgeDragging)return; // do not replace active touch controls
  for(const [id,pending] of edgePending){
    const server=(s.projectors||[]).find(p=>p.id===id)?.edgeMask;
    if(server){
      if(pending.enabled!==undefined && server.enabled===pending.enabled)delete pending.enabled;
      if(pending.value!==undefined &&
        Math.abs(Number(server.edges?.[0])-pending.value)<.0006)delete pending.value;
    }
    if(pending.enabled===undefined && pending.value===undefined)edgePending.delete(id);
    else if(Date.now()-pending.at>4500){
      edgePending.delete(id);alertText('Kantenmaske: Änderung nicht bestätigt');
    }
  }
  projectorData=(s.projectors||[]).map(p=>{
    const item={...p,crop:[...p.crop],warp:p.warp.map(x=>[...x]),
      edgeMask:{enabled:!!p.edgeMask?.enabled,edges:[...(p.edgeMask?.edges||[.08,.08,.08,.08])]}};
    const pending=edgePending.get(p.id);
    if(pending){
      if(pending.enabled!==undefined)item.edgeMask.enabled=pending.enabled;
      if(pending.value!==undefined)item.edgeMask.edges=Array(4).fill(pending.value);
    }
    return item;
  });
  projectorMonitors=s.monitors||[];
  projectorCanvas=s.canvas||{width:6000,height:3000};
  if(!projectorData.some(p=>p.id===projectorSelected))projectorSelected=projectorData[0]?.id||0;
  paintProjectors();
}
function projectorConvex(points){
  let direction=0;
  for(let i=0;i<4;i++){
    const a=points[i],b=points[(i+1)%4],c=points[(i+2)%4];
    const cross=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]);
    if(!Number.isFinite(cross)||cross<.005)return false;
    if(i===0)direction=cross;
    else if(direction*cross<=0)return false;
  }
  return true;
}
// Coalesce pointer commands to avoid reordering while a frame/network request is pending.
let projectorBusy=false,projectorPending=null;
async function flushProjector(){
  if(projectorBusy||!projectorPending)return;
  const cmd=projectorPending;projectorPending=null;projectorBusy=true;
  try{await api('POST','/api/action',cmd)}catch(e){alertText(e.message)}
  finally{projectorBusy=false;if(projectorPending)flushProjector()}
}
function queueProjector(cmd){projectorPending=cmd;flushProjector()}
const projectorStage=$('#projector-stage');
projectorStage.addEventListener('pointerdown',e=>{
  // The entire editor is a non-scrolling touch surface. Missing a handle must
  // never start the browser's pull-to-refresh or page scroll gesture.
  e.preventDefault();
  if(projectorPointer || !state?.projectors?.length)return;
  const hit=e.target.closest('[data-kind]');if(!hit)return;
  const p=projectorData.find(x=>x.id===Number(hit.dataset.output));if(!p)return;
  if(projectorSelected!==p.id){projectorSelected=p.id;paintProjectors();return}
  if(p.locked)return;
  e.preventDefault();focused=true;
  projectorPointer={id:e.pointerId,output:p.id,kind:hit.dataset.kind,corner:Number(hit.dataset.corner||0),
    startX:e.clientX,startY:e.clientY,crop:[...p.crop],warp:p.warp.map(x=>[...x])};
  projectorStage.setPointerCapture(e.pointerId);
});
projectorStage.addEventListener('pointermove',e=>{
  const d=projectorPointer;if(!d||d.id!==e.pointerId)return;
  e.preventDefault();
  const p=projectorCurrent();if(!p||p.id!==d.output)return;
  const box=projectorStage.querySelector('svg').getBoundingClientRect(),info=projectorStageInfo();
  const dx=(e.clientX-d.startX)/Math.max(1,box.width),dy=(e.clientY-d.startY)/Math.max(1,box.height);
  if(d.kind==='crop-move'){
    const old=d.crop,w=old[2]-old[0],h=old[3]-old[1];
    const u=Math.max(-1,Math.min(2-w,old[0]+dx)),v=Math.max(-1,Math.min(2-h,old[1]+dy));
    p.crop=[u,v,u+w,v+h];
    queueProjector({op:'projector',id:p.id,action:'crop',crop:p.crop});
  }else if(d.kind==='crop-corner'){
    let [u0,v0,u1,v1]=d.crop;
    if(d.corner===0||d.corner===3)u0=Math.min(u1-.015,Math.max(-1,u0+dx));
    else u1=Math.max(u0+.015,Math.min(2,u1+dx));
    if(d.corner===0||d.corner===1)v0=Math.min(v1-.015,Math.max(-1,v0+dy));
    else v1=Math.max(v0+.015,Math.min(2,v1+dy));
    p.crop=[u0,v0,u1,v1];
    queueProjector({op:'projector',id:p.id,action:'crop',crop:p.crop});
  }else if(d.kind==='warp-corner'){
    const x=d.warp[d.corner][0]+dx/(info.spanX/info.width);
    const y=d.warp[d.corner][1]+dy/(info.spanY/info.height);
    const w=d.warp.map(x=>[...x]);w[d.corner]=[Math.max(-.5,Math.min(1.5,x)),Math.max(-.5,Math.min(1.5,y))];
    if(!projectorConvex(w))return;
    p.warp=w;
    queueProjector({op:'projector',id:p.id,action:'warp',corner:d.corner,x:w[d.corner][0],y:w[d.corner][1]});
  }
  paintProjectors();
});
function releaseProjector(e){
  if(!projectorPointer||projectorPointer.id!==e.pointerId)return;
  projectorPointer=null;focused=false;
  // The final pending geometries will be sent before the next poll redraw.
}
projectorStage.addEventListener('pointerup',releaseProjector);
projectorStage.addEventListener('pointercancel',releaseProjector);
$('#monitor-overview').addEventListener('click',e=>{
  const g=e.target.closest('[data-display]');if(!g)return;
  const n=Number(g.dataset.display),p=projectorData.find(x=>x.display===n);
  if(!p){alertText(`MONITOR ${n} ist nicht als Projektor aktiviert`);return;}
  projectorSelected=p.id;paintProjectors();
});
$('#projector-select').addEventListener('change',e=>{projectorSelected=Number(e.target.value);paintProjectors()});
document.querySelectorAll('.projector-mode').forEach(b=>b.onclick=()=>{
  projectorMode=b.dataset.pmode;
  document.querySelectorAll('.projector-mode').forEach(x=>x.classList.toggle('on',x===b));
  paintProjectors();
});
$('#projector-reset').onclick=()=>{
  const p=projectorCurrent();if(!p||p.locked)return;
  p.warp=[[0,0],[1,0],[1,1],[0,1]];paintProjectors();
  act({op:'projector',id:p.id,action:'reset'});
};
$('#projector-lock').onclick=()=>{
  const p=projectorCurrent();if(!p)return;
  p.locked=!p.locked;paintProjectors();
  act({op:'projector',id:p.id,action:'lock',value:p.locked});
};

// 1.3.97: Global RUN/EDIT switch and file transfer to the MOPPER host.
let pendingMode=false,uploading=false,importWaitingRev=null;
const modeButton=$('#mode-toggle'), modeLabel=$('#mode-label');
function paintMode(s){
  const editing=!!s.editMode;
  modeLabel.textContent=editing?'MODUS · EDIT':'MODUS · RUN AKTIV';
  modeLabel.classList.toggle('is-run',!editing);
  modeButton.textContent=editing?'▶ RUN STARTEN':'✎ EDIT';
  modeButton.classList.toggle('running',!editing);
  modeButton.disabled=pendingMode;
}
modeButton.onclick=async()=>{
  if(!state||pendingMode)return;
  pendingMode=true;modeButton.disabled=true;
  try{await api('POST','/api/action',{op:'mode',value:state.editMode?'run':'edit'});}
  catch(e){alertText(e.message)}finally{pendingMode=false}
};
const sourceFile=$('#source-file'),uploadButton=$('#source-upload'),uploadProgress=$('#upload-progress');
uploadButton.onclick=()=>{if(!uploading)sourceFile.click()};
sourceFile.addEventListener('change',async()=>{
  const file=sourceFile.files?.[0];if(!file || uploading)return;
  if(state?.editMode!==true){alertText('Zum Hinzufügen zuerst EDIT aktivieren.');sourceFile.value='';return;}
  if(file.size<1 || file.size>2*1024*1024*1024){alertText('Datei muss zwischen 1 Byte und 2 GB groß sein');sourceFile.value='';return;}
  uploading=true;uploadButton.disabled=true;uploadProgress.textContent='0 %';
  const before=Number(state?.importRevision||0);
  try{
    const result=await new Promise((resolve,reject)=>{
      const xhr=new XMLHttpRequest();xhr.open('POST','/api/upload');
      xhr.setRequestHeader('Authorization','Bearer '+token);
      xhr.setRequestHeader('X-Filename',encodeURIComponent(file.name));
      xhr.setRequestHeader('Content-Type','application/octet-stream');
      xhr.timeout=30*60*1000;
      xhr.upload.onprogress=e=>{if(e.lengthComputable)uploadProgress.textContent=Math.round(e.loaded/e.total*100)+' %'};
      xhr.onerror=()=>reject(new Error('Verbindung unterbrochen'));
      xhr.ontimeout=()=>reject(new Error('Upload-Zeitüberschreitung'));
      xhr.onload=()=>{let data={};try{data=JSON.parse(xhr.responseText)}catch(_){/* invalid */}
        if(xhr.status!==200 || !data.ok)reject(new Error(data.error||'Upload fehlgeschlagen'));
        else resolve(data)};
      xhr.send(file);
    });
    uploadProgress.textContent='100 % · IMPORT';
    await api('POST','/api/action',{op:'import',filename:result.filename});
    importWaitingRev=before;
  }catch(e){uploadProgress.textContent='FEHLER';alertText(e.message)}
  finally{uploading=false;uploadButton.disabled=false;sourceFile.value=''}
});
async function poll(){
  try{const s=await api('GET','/api/state');if(!s.sources)throw new Error(s.error||'Keine Daten');
    state=s;connection.textContent='● VERBUNDEN';connection.classList.add('ok');
    paintMode(s);
    if(importWaitingRev!==null && Number(s.importRevision||0)>importWaitingRev){
      uploadProgress.textContent=s.importMessage||'IMPORT';
      if(s.importMessage!=='Medium hinzugefuegt')alertText(s.importMessage||'Import fehlgeschlagen');
      importWaitingRev=null;
    }
    paintSystem(s);
    if(!sourceDrag && sourceSig(s)!==lastSig){lastSig=sourceSig(s);renderSources(s);}
    if(openTriggerId)paintMicMeter(s.micLevel);
    if(!projectorPointer)renderProjectors(s);
    if(!focused && s.timeline){
      const sig=JSON.stringify({...s.timeline,position:0})+'|'+s.selected+'|'+JSON.stringify(s.sources.map(v=>v.name));
      if(sig!==lastTimelineSig){lastTimelineSig=sig;renderTimeline(s)}
    }
    syncTimelineClock(s.timeline);
    if(padPointer===null&&rotPointer===null&&sizePointer===null)renderTransform(s);
    if(!focused && JSON.stringify(s.controls)!==window.lastControlsSig){window.lastControlsSig=JSON.stringify(s.controls);renderParams(s);}
  }catch(e){connection.textContent='● '+(e.message==='Failed to fetch'?'OFFLINE':e.message);
    connection.title='Keine Verbindung zum MOPPER-Rechner. WLAN/Hotspot und REMOTE in MOPPER prüfen.';
    connection.classList.remove('ok');}
}
// 1.4: The slider is its own commit control. Stale state polls must not
// snap it back to zero between the finger release and the native acknowledgement.
const timerInput=$('#system-timer'),timerOutput=$('#system-timer-label');
const timerLabel=min=>min<=0?'AUS':`${Math.floor(min/60)} h ${String(min%60).padStart(2,'0')} min`;
let timerDragging=false,timerPending=null;
const timerFeedback=$('#system-timer-feedback');
timerInput.addEventListener('input',()=>{
  timerDragging=true;
  timerOutput.textContent=timerLabel(Number(timerInput.value));
  timerFeedback.textContent='Beim Loslassen übernehmen';
});
timerInput.addEventListener('change',async()=>{
  timerDragging=false;
  const minutes=Number(timerInput.value);
  timerPending={minutes,at:Date.now()};
  timerFeedback.textContent='Wird übernommen …';
  try{await api('POST','/api/action',{op:'shutdownTimer',minutes});}
  catch(e){timerPending=null;timerFeedback.textContent='Fehler beim Einstellen';alertText(e.message);}
});
$('#system-autostart').onclick=()=>{if(!state)return;const desired=!state.autostart;
  act({op:'autostart',enabled:desired});};
$('#system-save').onclick=async()=>{if(state?.editMode!==true){alertText('Zum Speichern zuerst EDIT aktivieren');return;}
  try{await api('POST','/api/action',{op:'saveSession'});alertText('Speichern angefordert');}
  catch(e){alertText(e.message)}
};
function paintSystem(s){
  $('#system-info').textContent=`MOPPER ${s.version} · ${s.outputs} Ausgänge · ${s.sources.length} Quellen · ${Math.round(s.fps||0)} FPS`;
  const sw=$('#system-autostart');sw.classList.toggle('on',!!s.autostart);
  sw.setAttribute('aria-checked',String(!!s.autostart));
  const remaining=Math.max(0,Number(s.shutdownRemaining)||0);
  $('#system-countdown').textContent=remaining?`AUS IN ${Math.floor(remaining/3600)}:${String(Math.floor(remaining/60)%60).padStart(2,'0')}:${String(remaining%60).padStart(2,'0')}`:'AUS';
  if(timerPending){
    if(Number(s.shutdownMinutes)===timerPending.minutes){
      timerPending=null;timerFeedback.textContent='Übernommen';
    }else if(Date.now()-timerPending.at>4500){
      timerPending=null;timerFeedback.textContent='Nicht übernommen – Verbindung prüfen';
    }
  }
  if(!timerDragging && !timerPending && document.activeElement!==timerInput){
    timerInput.value=String(s.shutdownMinutes||0);
    timerOutput.textContent=timerLabel(Number(s.shutdownMinutes||0));
  }
  $('#system-save').disabled=!s.editMode;
}
document.addEventListener('pointerdown',e=>{if(e.target.type==='range')focused=true});
document.addEventListener('pointerup',()=>{if(!timelinePointer&&padPointer===null&&rotPointer===null&&sizePointer===null&&!projectorPointer&&!sourceDrag)focused=false});
document.addEventListener('pointercancel',()=>{if(!timelinePointer&&padPointer===null&&rotPointer===null&&sizePointer===null&&!projectorPointer&&!sourceDrag)focused=false});
document.querySelectorAll('.tab').forEach(button=>button.onclick=()=>{
  stopMotion();
  if(openTriggerId)setMicMonitor(button.dataset.tab==='sources' && !!state?.sources.find(x=>x.id===openTriggerId)?.mic?.available);
  document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x===button));
  document.querySelectorAll('.page').forEach(x=>x.classList.toggle('hidden',x.id!==button.dataset.tab));
});
document.addEventListener('visibilitychange',()=>{if(openTriggerId)setMicMonitor(!document.hidden && document.querySelector('.tab.active')?.dataset.tab==='sources');});
if(!token)alertText('Bitte QR-Code aus MOPPER scannen.');
else{(async function loop(){await poll();setTimeout(loop,openTriggerId?260:700)})()}

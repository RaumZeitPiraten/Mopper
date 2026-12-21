'use strict';
const hub=globalThis.MopperHub;
let token=hub.token;
const apiUrl=hub.url,apiHeaders=hub.headers;
const $=s=>document.querySelector(s), connection=$('#connection');
let state=null,lastSig='',focused=false,selectedId=0,lastTimelineSig='',lastTimelineSources='';
function alertText(t){const e=$('#alert');e.textContent=t;setTimeout(()=>{if(e.textContent===t)e.textContent=''},2800)}
const realtime=typeof MopperRealtime==='function'?new MopperRealtime(token,ready=>{
  if(!ready)stopMotion();
  if(connection.classList.contains('ok'))connection.textContent=ready?'● VERBUNDEN · WS':'● VERBUNDEN · HTTP';
},apiUrl('/api/ws'),hub.target?hub.hubKey:''):null;
async function api(method,path,body){
  if(method==='POST'&&path==='/api/action'&&state?.conversion?.busy&&body?.op!=='convertRefresh')throw new Error('Konvertierung läuft · bitte warten');
  if(method==='POST'&&path==='/api/action'&&realtime){
    const result=realtime.action(body);if(result!==null)return result;
  }
  const opts={method,headers:apiHeaders()};
  if(body){opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body)}
  const res=await fetch(apiUrl(path),opts);if(!res.ok)throw new Error(res.status===403?'QR-Code erneut scannen':`Netzwerkfehler (${res.status})`);
  return res.json();
}
async function act(data){try{await api('POST','/api/action',data)}catch(e){alertText(e.message)}}
const el=(tag,cl,text)=>{const e=document.createElement(tag);if(cl)e.className=cl;if(text!=null)e.textContent=String(text);return e};
function sourceSig(s){return JSON.stringify([s.sources,s.selected]);}
let sourceDrag=null,sourceDeleting=0,openTriggerId=0,openSourceMenuId=0;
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
  if(!cancel && d.moved && d.target && state){
    act({op:'reorder',id:d.id,target:d.target.id,position:d.target.position});
  }
}
function startSourceDrag(e,id,grip){
  if(sourceDrag || !state)return;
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
  if(!state)return;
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
  if(!state)return;
  act({op:'trigger',id:src.id,kind,...props});
}
function renderTriggerPanel(src,s){
  const box=el('div','source-trigger-panel');box.dataset.forSource=String(src.id);
  const mic=src.mic||{},ids=src.espIds||[];
  const intro=el('div','source-trigger-heading','TRIGGER · '+src.name);box.append(intro);
  const espTitle=el('div','source-trigger-subtitle','ESP-NOW · MEHRFACHAUSWAHL 1–30');box.append(espTitle);
  const grid=el('div','source-esp-grid');
  for(let i=1;i<=30;i++){
    const active=ids.includes(i),b=el('button','source-esp'+(active?' on':''),String(i));
    b.type='button';b.setAttribute('aria-pressed',String(active));
    b.setAttribute('aria-label',`ESP-NOW ID ${i} ${active?'entfernen':'zuweisen'}`);
    b.onclick=()=>{const next=!b.classList.contains('on');b.classList.toggle('on',next);
      b.setAttribute('aria-pressed',String(next));triggerCommand(src,'esp',{number:i,enabled:next});};
    grid.append(b);
  }
  box.append(grid);
  const micRow=el('div','source-mic-row');
  micRow.append(el('span','','MIKROFON'));
  const micSwitch=el('button','mac-switch'+(mic.enabled?' on':''));
  micSwitch.type='button';micSwitch.disabled=!mic.available;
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
    b.type='button';
    b.onclick=()=>{modeButtons.querySelectorAll('button').forEach(n=>n.classList.remove('on'));
      b.classList.add('on');triggerCommand(src,'micMode',{mode:value});};
    modeButtons.append(b);
  });modeRow.append(modeButtons);box.append(modeRow);
  const thresholdRow=el('div','source-mic-row source-mic-threshold');
  const thresholdLabel=el('label','',`SCHWELLE ${(Number(mic.threshold)||0.075).toFixed(3)}`);
  const range=el('input');range.type='range';range.min='0.01';range.max='0.4';range.step='0.005';
  range.value=String(mic.threshold ?? 0.075);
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
  if(!s.sources.some(src=>src.id===openSourceMenuId))openSourceMenuId=0;
  s.sources.forEach((src,index)=>{
    const card=el('div','card source'+(src.id===s.selected?' selected':''));
    card.dataset.sourceId=String(src.id);
    const grip=el('button','source-grip','⠿');grip.type='button';
    grip.title='Quelle greifen und Reihenfolge verschieben';
    grip.setAttribute('aria-label',src.name+' verschieben');
    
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
    name.title=src.name;
    name.onclick=()=>{selectedId=src.id;act({op:'select',id:src.id});};
    const toggle=el('button','switch'+(src.visible?' on':''),src.visible?'AN':'AUS');toggle.type='button';
    toggle.onclick=()=>act({op:'visible',id:src.id,value:!src.visible});
    const more=el('button','source-more',openSourceMenuId===src.id?'▴':'▾');more.type='button';
    more.title='Weitere Quellenoptionen';
    more.setAttribute('aria-label',src.name+' · weitere Optionen');
    more.setAttribute('aria-expanded',String(openSourceMenuId===src.id));
    more.onclick=()=>{openSourceMenuId=openSourceMenuId===src.id?0:src.id;
      if(openSourceMenuId && openTriggerId){openTriggerId=0;setMicMonitor(false);}
      renderSources(state);};
    const trigger=el('button','source-trigger'+((src.espIds||[]).length||src.mic?.enabled?' active':''),'⚡');
    trigger.type='button';trigger.title=sourceTriggerSummary(src);
    trigger.setAttribute('aria-label',src.name+' Trigger-Einstellungen öffnen');
    trigger.setAttribute('aria-expanded',String(openTriggerId===src.id));
    trigger.onclick=()=>{openTriggerId=openTriggerId===src.id?0:src.id;openSourceMenuId=0;
      setMicMonitor(!!openTriggerId && !!state?.sources.find(x=>x.id===openTriggerId)?.mic?.available);
      renderSources(state)};
    card.append(grip,name,trigger,toggle,more);list.append(card);
    if(openSourceMenuId===src.id){
      const options=el('div','source-options');
      if(src.replaceVideo){
        const swap=el('button','source-replace','VIDEO AUSTAUSCHEN');swap.type='button';swap.disabled=uploading;
        swap.onclick=()=>{if(!uploading && confirm('Video austauschen? Position und Einstellungen bleiben erhalten.')){
          replaceUploadId=src.id;sourceFile.multiple=false;sourceFile.accept='video/*,.mkv,.avi,.mov,.m4v,.ogv,.mpg,.mpeg';sourceFile.click();
        }};options.append(swap);
      }
      const del=el('button','source-remove-option','QUELLE LÖSCHEN');del.type='button';
      del.title='Quelle aus der Szene entfernen (Datei behalten)';
      del.onclick=()=>removeSource(src);options.append(del);
      list.append(options);
    }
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
    if(['brightness','midtones','contrast'].includes(p.id)&&p.kind==='image'){slider.classList.add('brightness-centered');slider.setAttribute('aria-label',p.label+': 0 unverändert');}
    let lastSend=0,pendingChange=null;
    const reset=el('button','param-reset',p.label);
    reset.type='button';
    reset.title=p.label+' zurücksetzen';
    reset.setAttribute('aria-label',reset.title);
    title.firstElementChild.replaceWith(reset);
    reset.onclick=()=>{
      if(pendingChange)clearTimeout(pendingChange);
      window.lastControlsSig='';
      if(p.kind==='image'){
        const neutral=({lumaThreshold:.20,lumaSoftness:.06})[p.id]??0;
        slider.value=neutral;setValue(neutral);
        sendParam(p,s.selected,neutral);
      }else act({op:'resetParam',id:s.selected,name:p.id});
    };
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
let markerGroup=0,markerSelected=-1,markerPending=null;
const markerLabel=target=>target===-1?'STANDARD':target===1?'GLOBAL FN0':'MOPPER FN70';
function markerAction(s,action,index,marker){
  if(markerPending || !s.timeline?.markerRevision || state?.conversion?.busy)return;
  markerPending={group:s.selected,revision:s.timeline.markerRevision,until:performance.now()+2200};
  const data={op:'timelineMarker',id:s.selected,revision:s.timeline.markerRevision,action,index};
  if(marker)data.marker={id:marker.id,sec:marker.sec,local:marker.local,radio:marker.radio,target:marker.target};
  if(action==='add')markerSelected=s.timeline.markers.length;
  if(action==='del')markerSelected=-1;
  act(data);
}
function markerEditor(s,wrap,duration){
  const t=s.timeline,markers=t.markers||[];
  if(markerGroup!==s.selected){markerGroup=s.selected;markerSelected=-1;markerPending=null;}
  const toolbar=el('div','marker-toolbar'),add=el('button','','＋ ID');
  add.type='button';add.disabled=!t.markerRevision||markers.length>=128||!!markerPending;
  add.onclick=()=>markerAction(s,'add',-1,{id:1,sec:Math.max(0,Math.min(duration,currentTimelinePosition())),local:true,radio:false,target:-1});
  toolbar.append(el('span','','ID-SPUR · ANTIPPEN / ZIEHEN'),add);wrap.append(toolbar);
  const rail=el('div','marker-rail'),line=el('div','marker-rail-playhead');
  rail.append(line);
  const pct=sec=>Math.min(100,Math.max(0,sec/duration*100))+'%';
  markers.forEach((m,index)=>{
    const button=el('button','marker-head'+(index===markerSelected?' selected':''),String(m.id).padStart(2,'0'));
    button.type='button';button.dataset.markerIndex=String(index);button.style.left=pct(m.sec);
    button.title='ID '+m.id+' · '+fmtTime(m.sec)+' · '+markerLabel(m.target);
    button.setAttribute('aria-label',button.title);
    let drag=null;
    button.addEventListener('pointerdown',e=>{
      if(timelinePointer||markerPending)return;
      e.preventDefault();e.stopPropagation();markerSelected=index;
      drag={pointerId:e.pointerId,x:e.clientX,sec:m.sec,moved:false};timelinePointer=drag;focused=true;
      button.setPointerCapture(e.pointerId);
    });
    const move=e=>{
      if(!drag||drag.pointerId!==e.pointerId)return;
      if(Math.abs(e.clientX-drag.x)>4)drag.moved=true;
      if(!drag.moved)return;
      e.preventDefault();
      const bounds=rail.getBoundingClientRect();
      drag.sec=Math.max(0,Math.min(duration,(e.clientX-bounds.left)/Math.max(1,bounds.width)*duration));
      button.style.left=pct(drag.sec);
    };
    button.addEventListener('pointermove',move);
    const finish=e=>{
      if(!drag||drag.pointerId!==e.pointerId)return;
      if(e.type==='pointerup')move(e);
      const old=drag;drag=null;timelinePointer=null;focused=false;
      if(old.moved&&e.type==='pointerup')markerAction(s,'set',index,{...m,sec:old.sec});
      lastTimelineSig='';renderTimeline(state||s);
    };
    button.addEventListener('pointerup',finish);button.addEventListener('pointercancel',finish);button.addEventListener('lostpointercapture',finish);
    button.onclick=()=>{if(!markerPending&&markerSelected!==index){markerSelected=index;lastTimelineSig='';renderTimeline(state||s);}};
    rail.append(button);
  });
  rail.addEventListener('dblclick',e=>{
    if(e.target!==rail||markerPending||markers.length>=128)return;
    const rect=rail.getBoundingClientRect();
    markerAction(s,'add',-1,{id:1,sec:Math.max(0,Math.min(duration,(e.clientX-rect.left)/Math.max(1,rect.width)*duration)),local:true,radio:false,target:-1});
  });
  if(markerSelected>=0&&markerSelected<markers.length){
    const m=markers[markerSelected],form=el('div','marker-form');
    const edit=patch=>markerAction(s,'set',markerSelected,{...m,...patch});
    const id=el('select');id.setAttribute('aria-label','Trigger-ID');
    for(let i=1;i<=30;i++){const o=el('option','','ID '+i);o.value=String(i);id.append(o);}id.value=String(m.id);
    id.onchange=()=>edit({id:Number(id.value)});
    const local=el('button',m.local?'on':'','LOKAL'),radio=el('button',m.radio?'on':'','ESP-NOW');
    local.type=radio.type='button';local.onclick=()=>edit({local:!m.local});radio.onclick=()=>edit({radio:!m.radio});
    const target=el('select');target.setAttribute('aria-label','ESP-NOW Ziel');
    for(let i=-1;i<=1;i++){const o=el('option','',i===-1?'STD FN'+(t.markerDefaultFn??70):markerLabel(i));o.value=String(i);target.append(o);}
    target.value=String(m.target);target.onchange=()=>edit({target:Number(target.value)});
    const del=el('button','danger','LÖSCHEN');del.type='button';del.onclick=()=>markerAction(s,'del',markerSelected);
    form.append(id,local,radio,target,del,el('span','marker-sec',fmtTime(m.sec)));
    for(const control of [id,local,radio,target,del])control.disabled=!!markerPending||(control===target&&t.meshLegacy);
    wrap.append(form);
  }
  wrap.append(rail);
}
// Two handles on one rail. A coincident pair can be separated in either
// direction; one atomic command commits both endpoints, with no seek/restart.
function renderWaitRange(s,wrap,kind,lo,hi,limit){
  lo=Math.max(0,Math.min(limit,Number(lo)||0));hi=Math.max(lo,Math.min(limit,Number(hi)||0));
  const row=el('div','wait-range'),label=el('div','wait-label'),rail=el('div','wait-rail'),track=el('div','wait-track'),fill=el('div','wait-fill');
  const low=el('button','wait-grip wait-low'),high=el('button','wait-grip wait-high');
  for(const [b,name] of [[low,'Minimum'],[high,'Maximum']]){b.type='button';b.setAttribute('role','slider');b.setAttribute('aria-label',(kind==='before'?'Startverzögerung ':'Pause danach ')+name);b.setAttribute('aria-valuemin','0');b.setAttribute('aria-valuemax',String(limit));}
  const pct=v=>100*v/limit+'%';
  const paint=()=>{
    label.textContent=(kind==='before'?'STARTVERZÖGERUNG':'PAUSE DANACH')+' · '+lo.toFixed(1)+' – '+hi.toFixed(1)+' s';
    fill.style.left=low.style.left=pct(lo);high.style.left=pct(hi);fill.style.width=pct(hi-lo);
    low.setAttribute('aria-valuenow',String(lo));high.setAttribute('aria-valuenow',String(hi));
  };
  const commit=()=>act({op:'timelineWait',id:s.selected,kind,min:lo,max:hi});
  let drag=null;
  const fromX=e=>{const box=rail.getBoundingClientRect();return Math.round(10*limit*Math.max(0,Math.min(1,(e.clientX-box.left)/Math.max(1,box.width))))/10;};
  const apply=(which,v)=>{if(which==='lo')lo=Math.min(hi,v);else hi=Math.max(lo,v);paint();};
  rail.addEventListener('pointerdown',e=>{
    if(timelinePointer)return;e.preventDefault();e.stopPropagation();
    const v=fromX(e),which=lo===hi?(v<lo?'lo':v>hi?'hi':null):(Math.abs(v-lo)<Math.abs(v-hi)?'lo':'hi');
    drag={pointerId:e.pointerId,which,at:v};timelinePointer=drag;focused=true;rail.setPointerCapture(e.pointerId);
    if(which)apply(which,v);
  });
  rail.addEventListener('pointermove',e=>{
    if(drag?.pointerId!==e.pointerId)return;e.preventDefault();const v=fromX(e);
    if(!drag.which && v!==drag.at)drag.which=v<drag.at?'lo':'hi';
    if(drag.which)apply(drag.which,v);
  });
  const finish=e=>{
    if(drag?.pointerId!==e.pointerId)return;e.preventDefault();
    if(e.type==='pointerup'){const v=fromX(e);if(!drag.which&&v!==drag.at)drag.which=v<drag.at?'lo':'hi';if(drag.which)apply(drag.which,v);}
    drag=null;timelinePointer=null;void Promise.resolve(commit()).finally(()=>{focused=false;lastTimelineSig='';});
  };
  rail.addEventListener('pointerup',finish);rail.addEventListener('pointercancel',finish);rail.addEventListener('lostpointercapture',finish);
  for(const [b,which] of [[low,'lo'],[high,'hi']])b.addEventListener('keydown',e=>{
    if(!['ArrowLeft','ArrowDown','ArrowRight','ArrowUp','Home','End'].includes(e.key))return;e.preventDefault();e.stopPropagation();
    const v=which==='lo'?lo:hi,delta=(e.key==='ArrowLeft'||e.key==='ArrowDown'?-1:1)*(e.shiftKey?1:.1);
    apply(which,e.key==='Home'?0:e.key==='End'?limit:Math.max(0,Math.min(limit,Math.round((v+delta)*10)/10)));void commit();
  });
  track.append(fill);rail.append(track,low,high);row.append(label,rail);wrap.append(row);paint();
}
function renderTimeline(s){
  const t=s.timeline,wrap=$('#timeline-ranges'),sourceList=$('#timeline-source');
  if(!t){wrap.replaceChildren(el('p','muted','Keine Quelle ausgewählt.'));sourceList.replaceChildren();lastTimelineSources='';$('#timeline-pause').disabled=true;$('#timeline-pingpong').disabled=true;return;}
  const sourceIds=JSON.stringify(s.sources.map(x=>[x.id,x.name]));
  if(sourceIds!==lastTimelineSources){
    lastTimelineSources=sourceIds;sourceList.replaceChildren();
    s.sources.forEach(src=>{const o=el('option','',src.name);o.value=String(src.id);sourceList.append(o)});
  }
  sourceList.value=String(s.selected);
  $('#timeline-kind').textContent=t.canTrim?'VIDEO':t.canPause?'LIVE':'MEDIUM';
  const pause=$('#timeline-pause'),ping=$('#timeline-pingpong');
  pause.disabled=!t.canPause;pause.textContent=t.paused?'WEITER':'PAUSE';pause.classList.toggle('on',!!t.paused);
  ping.textContent='PINGPONG';ping.classList.toggle('on',!!t.pingpong);ping.disabled=!t.canTrim;
  wrap.replaceChildren();
  if(!(t.duration>0)){wrap.append(el('p','muted','Warte auf Mediendauer …'));return;}
  const duration=Math.max(.1,t.duration);markerEditor(s,wrap,duration);
  const rail=el('div','timeline-editor'),background=el('div','timeline-rail');
  const start=t.trimStart,end=t.trimEnd;
  const percent=x=>(Math.max(0,Math.min(duration,x))/duration*100).toFixed(4)+'%';
  const block=el('div','timeline-clip');block.style.left=percent(start);block.style.width=percent(end-start);
  background.append(block);
  if(!t.canTrim){
    rail.classList.add('live');rail.append(background);
    const play=el('div','timeline-playhead');play.style.left=percent(t.position);rail.append(play);wrap.append(rail);return;
  }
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
  renderWaitRange(s,wrap,'after',t.pauseMin,t.pauseMax,120);
  renderWaitRange(s,wrap,'before',t.delayMin,t.delayMax,5);
  // Keep playhead in sync with every poll, without rebuilding the active drag.
}
let timelineClock=null,timelineFrame=0;
function currentTimelinePosition(now=performance.now()){
  const c=timelineClock;
  if(!c||c.group!==state?.selected)return Number(state?.timeline?.position)||0;
  if(!c.running)return c.position;
  const dt=Math.max(0,Math.min(1100,now-c.at))/1000;
  const offset=c.correction*Math.max(0,1-(now-c.at)/180);
  return Math.max(c.start,Math.min(c.end,c.position+dt*c.rate+offset));
}
function paintTimelinePosition(){
  timelineFrame=0;
  const t=state?.timeline;
  if(!t||document.hidden||$('#timeline').classList.contains('hidden'))return;
  if(!timelinePointer){
    const time=currentTimelinePosition(),pos=(t.duration>0?Math.max(0,Math.min(100,time/t.duration*100)):0)+'%';
    for(const head of [$('.timeline-playhead'),$('.timeline-seek-grip'),$('.marker-rail-playhead')])if(head)head.style.left=pos;
    $('#time-current').textContent=fmtTime(time);
  }
  if(timelineClock?.running&&performance.now()-timelineClock.at<1100)timelineFrame=requestAnimationFrame(paintTimelinePosition);
}
function syncTimelineClock(t){
  if(!t){timelineClock=null;return;}
  const now=performance.now(),existing=timelineClock;
  const position=Number(t.position)||0,rate=Number(t.rate)||1,running=!!t.running;
  // Same published sample can be read twice. Do not rewind the interpolator.
  if(!existing||existing.group!==state.selected||existing.position!==position||existing.running!==running||existing.rate!==rate||existing.end!==t.trimEnd||existing.start!==t.trimStart){
    const prior=currentTimelinePosition(now);
    const diff=prior-position;
    const correction=existing&&existing.group===state.selected&&existing.running&&running&&existing.rate===rate&&Math.abs(diff)<.45?diff:0;
    timelineClock={group:state.selected,position,rate,running,at:now,correction,start:t.trimStart||0,end:t.trimEnd||t.duration||0};
  }
  $('#time-length').textContent=fmtTime(t.duration);
  for(const node of document.querySelectorAll('.marker-head'))node.classList.toggle('flash',!!t.markers?.[Number(node.dataset.markerIndex)]?.flash);
  if(!timelineFrame)paintTimelinePosition();
}
$('#timeline-source').addEventListener('change',e=>act({op:'select',id:Number(e.target.value)}));
$('#timeline-pause').onclick=()=>{if(state?.timeline?.canPause)act({op:'transport',id:state.selected,name:'pause',value:!state.timeline.paused})};
$('#timeline-pingpong').onclick=()=>{if(state?.timeline)act({op:'transport',id:state.selected,name:'pingpong',value:!state.timeline.pingpong})};
// 1.3.94: three independent touch controls. No latched velocities in MOPPER.
const motionRates={normal:1,fast:2};
let flashlight=false,hasLightOutput=false;
let padLast=0,sizeLast=0;
// 50 Hz over WebSocket; HTTP retains the proven 25 Hz fallback.
const motionPeriod=20;
function motionInterval(){
  const base=realtime?.ready?20:40, fps=Number(state?.fps)||0;
  // Avoid feeding multiple old movements into a struggling renderer.
  return fps>0?Math.max(base,Math.min(100,500/fps)):base;
}
let rotSentAt=-Infinity;
function motionDt(last){return Math.max(.02,Math.min(.10,(performance.now()-last)/1000));}
let padSpeed='normal',padPointer=null,padAxis={x:0,y:0},padTimer=null,padBusy=false;
let rotPointer=null,rotLast=0,rotAccum=0,rotTimer=null,rotBusy=false;
let sizePointer=null,sizeAxis=0,sizeTimer=null,sizeBusy=false;
function curve(v){const dead=.12;return Math.abs(v)<dead?0:Math.sign(v)*Math.pow((Math.abs(v)-dead)/(1-dead),1.5)}
function motionAllowed(){return !document.hidden && state?.selected && state?.transform?.available && !state?.transform?.locked}
function padAllowed(){return flashlight?(!document.hidden && hasLightOutput && connection.classList.contains('ok')):motionAllowed()}
function stopPad(){
  if(padTimer!==null){clearInterval(padTimer);padTimer=null;}
  padPointer=null;padAxis={x:0,y:0};padLast=0;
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
  sizePointer=null;sizeAxis=0;sizeLast=0;$('#size-knob').style.top='50%';
  $('#size-track').setAttribute('aria-valuenow','0');
}
function stopMotion(){stopPad();stopRotation();stopSize();focused=false;}
function motionTick(){
  if(!padAllowed()||padPointer===null||padBusy||performance.now()-padLast<motionInterval()-1)return;
  const dt=motionDt(padLast);padLast=performance.now();
  const vx=curve(padAxis.x),vy=curve(padAxis.y);
  if(!vx&&!vy)return;
  const speed=motionRates[padSpeed]??1;
  const rate=flashlight?[0,.30,.85][speed]:[0,.13,.42][speed];
  const limit=flashlight?.04:.03, step=Math.min(limit,rate*dt);
  padBusy=true;
  const command=flashlight?{op:'lightMove',a:vx*step,b:vy*step}:{op:'transform',id:state.selected,gesture:padGesture,mode:'move',a:vx*step,b:vy*step};
  api('POST','/api/action',command)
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
const mappingGesture=()=>(Math.random()*4294967294>>>0)+1;
let padGesture,rotGesture,sizeGesture;
const pad=$('#joystick');
pad.addEventListener('pointerdown',e=>{
  if(!padAllowed()||padPointer!==null)return;
  e.preventDefault();padPointer=e.pointerId;padGesture=mappingGesture();focused=true;pad.setPointerCapture(e.pointerId);
  padPosition(e);padLast=performance.now()-motionInterval();motionTick();padTimer=setInterval(motionTick,motionPeriod);
});
pad.addEventListener('pointermove',e=>{if(e.pointerId===padPointer){e.preventDefault();padPosition(e)}});
pad.addEventListener('pointerup',e=>{if(e.pointerId===padPointer){e.preventDefault();stopPad()}});
pad.addEventListener('pointercancel',e=>{if(e.pointerId===padPointer)stopPad()});
pad.addEventListener('lostpointercapture',e=>{if(e.pointerId===padPointer)stopPad()});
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
  if(!motionAllowed()||rotPointer===null||rotBusy||Math.abs(rotAccum)<.02||performance.now()-rotSentAt<motionInterval()-1)return;
  rotSentAt=performance.now();
  const delta=Math.max(-12,Math.min(12,rotAccum));rotAccum-=delta;
  const speed=motionRates[padSpeed]??1;
  const multiplier=[.25,1,1.6][speed];
  rotBusy=true;
  api('POST','/api/action',{op:'transform',id:state.selected,gesture:rotGesture,mode:'shape',a:delta*multiplier,b:0})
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
  if(flashlight||!motionAllowed()||rotPointer!==null)return;
  e.preventDefault();rotPointer=e.pointerId;rotGesture=mappingGesture();focused=true;ring.setPointerCapture(e.pointerId);
  rotLast=dialAngle(e);rotSentAt=-Infinity;dialVisual(rotLast);rotTimer=setInterval(rotationTick,motionPeriod);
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
  if(!padAllowed()||sizePointer===null||sizeBusy||performance.now()-sizeLast<motionInterval()-1)return;
  const dt=motionDt(sizeLast);sizeLast=performance.now();
  const v=curve(sizeAxis);if(!v)return;
  const speed=motionRates[padSpeed]??1,rate=flashlight?[0,.8,2.1][speed]:[0,.22,.65][speed];
  const step=v*Math.min(flashlight?.12:.03,rate*dt);
  sizeBusy=true;
  const command=flashlight?{op:'lightSize',a:step}:{op:'transform',id:state.selected,gesture:sizeGesture,mode:'shape',a:0,b:step};
  api('POST','/api/action',command)
    .catch(e=>{alertText(e.message);stopMotion()}).finally(()=>{sizeBusy=false});
}
const sizeTrack=$('#size-track');
// Firefox/Chrome may otherwise treat a swipe as page panning or pull-to-refresh.
// Only suppress native touch scroll while a size gesture is actually active.
document.addEventListener('touchmove',e=>{if(sizePointer!==null)e.preventDefault();},{passive:false});
sizeTrack.addEventListener('pointerdown',e=>{
  if(!padAllowed()||sizePointer!==null)return;
  e.preventDefault();sizePointer=e.pointerId;sizeGesture=mappingGesture();focused=true;sizeTrack.setPointerCapture(e.pointerId);
  sizePosition(e);sizeLast=performance.now()-motionInterval();sizeTick();sizeTimer=setInterval(sizeTick,motionPeriod);
});
sizeTrack.addEventListener('pointermove',e=>{if(e.pointerId===sizePointer){e.preventDefault();sizePosition(e)}});
sizeTrack.addEventListener('pointerup',e=>{if(e.pointerId===sizePointer){e.preventDefault();stopSize()}});
sizeTrack.addEventListener('pointercancel',e=>{if(e.pointerId===sizePointer)stopSize()});
window.addEventListener('blur',stopMotion);
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopMotion()});
document.querySelectorAll('.speed').forEach(btn=>btn.onclick=()=>{
  setPadSpeed(btn.dataset.speed);
});
function setPadSpeed(speed){padSpeed=speed;document.querySelectorAll('.speed').forEach(x=>x.classList.toggle('on',x.dataset.speed===speed));}
function setFlashlight(on){
  stopMotion();flashlight=on;
  if(on){setPadSpeed('fast');act({op:'lightCenter'});}else{setPadSpeed('normal');act({op:'lightOff'});}
  if(state)renderTransform(state);
}
$('#flashlight-mode').onclick=()=>setFlashlight(!flashlight);
let lastPadSourceSig='';
function renderTransform(s){
  const list=$('#transform-source'),srcSig=JSON.stringify(s.sources.map(v=>[v.id,v.name]));
  if(srcSig!==lastPadSourceSig){lastPadSourceSig=srcSig;list.replaceChildren();
    s.sources.forEach(x=>{const opt=el('option','',x.name);opt.value=String(x.id);list.append(opt)});
  }
  list.value=String(s.selected);
  const t=s.transform;
  paintMirrors(t);
  for(const key of ['mapping-still','timeline-still']){
    const still=$('#'+key),show=!!t?.stillAvailable;
    $('#'+key+'-row').classList.toggle('hidden',!show);
    still.disabled=!show||!!t?.stillOtherBusy||stillSending;
    still.classList.toggle('on',!!t?.stillActive);
    still.textContent=t?.stillActive?'WEITER ABSPIELEN':t?.stillBusy?'SUCHE · ABBRECHEN':'STANDBILD SUCHEN';
    still.setAttribute('aria-pressed',String(!!t?.stillActive));
    $('#'+key+'-status').textContent=t?.stillStatus||'';
  }
  hasLightOutput=(s.projectors||[]).length>0;
  $('#flashlight-mode').disabled=!hasLightOutput;
  $('#flashlight-mode').classList.toggle('on',flashlight);
  $('#flashlight-mode').setAttribute('aria-pressed',String(flashlight));
  $('#joystick-hint').textContent=flashlight?'Lichtpunkt bewegen · rechts Lichtgröße · blendet bei Stillstand aus.':'Innen verschieben · Ring drehen · rechts Größe. Alle Griffe springen zurück.';
  $('#joystick').classList.toggle('disabled',!padAllowed());
  $('#rotation-track').classList.toggle('disabled',flashlight||!t?.available||!!t?.locked);
  $('#size-track').classList.toggle('disabled',!padAllowed());
  $('#transform-info').textContent=!t?.available?'Keine bearbeitbare Quelle ausgewählt':t.locked?
    'QUELLE GESPERRT – bitte in MOPPER entsperren':
    `X ${(100*t.x).toFixed(1)}% · Y ${(100*t.y).toFixed(1)}% · Winkel ${t.angle.toFixed(1)}° · Breite ${(100*t.width).toFixed(1)}%`;
}
let stillSending=false;
$('#timeline-still').onclick=$('#mapping-still').onclick=async()=>{
  if(!state?.transform?.stillAvailable||stillSending)return;
  stillSending=true;$('#mapping-still').disabled=$('#timeline-still').disabled=true;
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
  lock.disabled=!p;reset.disabled=!p||!!p.locked||projectorResetSending||!!projectorPointer||projectorBusy||!!projectorPending;
  reset.textContent=projectorMode==='crop'?'AUSSCHNITT RESET':'WARP RESET';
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
let projectorBusy=false,projectorPending=null,projectorResetSending=false;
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
  if(projectorPointer || projectorResetSending || !state?.projectors?.length)return;
  const hit=e.target.closest('[data-kind]');if(!hit)return;
  const p=projectorData.find(x=>x.id===Number(hit.dataset.output));if(!p)return;
  if(projectorSelected!==p.id){projectorSelected=p.id;paintProjectors();return}
  if(p.locked)return;
  e.preventDefault();focused=true;
  projectorPointer={id:e.pointerId,gesture:mappingGesture(),output:p.id,kind:hit.dataset.kind,corner:Number(hit.dataset.corner||0),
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
    queueProjector({op:'projector',id:p.id,gesture:d.gesture,action:'crop',crop:p.crop});
  }else if(d.kind==='crop-corner'){
    let [u0,v0,u1,v1]=d.crop;
    if(d.corner===0||d.corner===3)u0=Math.min(u1-.015,Math.max(-1,u0+dx));
    else u1=Math.max(u0+.015,Math.min(2,u1+dx));
    if(d.corner===0||d.corner===1)v0=Math.min(v1-.015,Math.max(-1,v0+dy));
    else v1=Math.max(v0+.015,Math.min(2,v1+dy));
    p.crop=[u0,v0,u1,v1];
    queueProjector({op:'projector',id:p.id,gesture:d.gesture,action:'crop',crop:p.crop});
  }else if(d.kind==='warp-corner'){
    const x=d.warp[d.corner][0]+dx/(info.spanX/info.width);
    const y=d.warp[d.corner][1]+dy/(info.spanY/info.height);
    const w=d.warp.map(x=>[...x]);w[d.corner]=[Math.max(-.5,Math.min(1.5,x)),Math.max(-.5,Math.min(1.5,y))];
    if(!projectorConvex(w))return;
    p.warp=w;
    queueProjector({op:'projector',id:p.id,gesture:d.gesture,action:'warp',corner:d.corner,x:w[d.corner][0],y:w[d.corner][1]});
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
$('#projector-reset').onclick=async()=>{
  const p=projectorCurrent();if(!p||p.locked||projectorPointer||projectorBusy||projectorPending||projectorResetSending)return;
  // Both reset modes use the native output geometry; wait for its canonical
  // state instead of guessing the monitor arrangement on the phone.
  projectorResetSending=true;paintProjectors();
  try{await api('POST','/api/action',{op:'projector',id:p.id,action:projectorMode==='crop'?'resetCrop':'reset'});}
  catch(e){alertText(e.message)}
  finally{projectorResetSending=false;paintProjectors();}
};
$('#projector-lock').onclick=()=>{
  const p=projectorCurrent();if(!p)return;
  p.locked=!p.locked;paintProjectors();
  act({op:'projector',id:p.id,action:'lock',value:p.locked});
};

// 1.3.97: Global RUN/EDIT switch and file transfer to the MOPPER host.
let pendingMode=false,uploading=false;
const modeButton=$('#mode-toggle'), modeLabel=$('#mode-label');
// Mapping history and read-only device diagnostics.
const historyButtons=[$('#undo'),$('#redo')];
for(const button of historyButtons)button.onclick=()=>{
  if(button.disabled||projectorPointer||projectorBusy||projectorPending||padBusy||rotBusy||sizeBusy||
     padPointer!==null||rotPointer!==null||sizePointer!==null)return;
  historyButtons.forEach(b=>b.disabled=true);
  act({op:'history',action:button.id});
};
function eventAge(ms){
  const sec=Math.floor(ms/1000);
  return sec<1?'jetzt':sec<60?sec+' s':sec<3600?Math.floor(sec/60)+' min':
    sec<86400?Math.floor(sec/3600)+' h':Math.floor(sec/86400)+' d';
}
function eventLabel(e){
  return 'ID '+e.id+(e.fn>=0?' · FN'+e.fn:'');
}
function eventDetail(e){
  return e.kind==='rx'?'Wert '+e.value:({usb:'USB',queued:'Eingereiht',pending:'Wartet',error:'Fehler'})[e.kind];
}
function paintEsp(esp){
  const link=$('#esp-link');
  link.textContent=!esp?'Kein Gerätestatus':esp.ready?'USB bereit':esp.connected?'USB verbunden · warte auf Bridge':'USB getrennt';
  link.classList.toggle('ready',!!esp?.ready);
  $('#esp-protocol').textContent=!esp?'':esp.legacy?'LEGACY':'meshLINK';
  $('#esp-port').textContent=esp?.port||'';
  for(const key of ['rx','tx']){
    const e=key==='rx'?esp?.lastRx:esp?.lastTx;
    $('#esp-'+key).textContent=esp?.[key]??'—';
    const last=$('#esp-last-'+key);
    last.textContent=e?eventLabel(e)+'\n'+eventDetail(e)+' · '+eventAge(e.ageMs):'—';
    last.classList.toggle('danger',e?.kind==='error');
  }
  $('#esp-errors').textContent=esp?.errors?'Sendefehler · '+esp.errors:'';
  const events=$('#esp-events');
  if(!esp?.recent?.length){events.textContent=esp?'Noch keine Pakete':'Kein Gerätestatus';return;}
  events.replaceChildren(...esp.recent.map(e=>{
    const row=el('div','esp-event '+e.kind);
    row.append(el('b','',e.kind==='rx'?'RX':'TX'),el('span','',eventLabel(e)),
               el('span','',eventDetail(e)),el('small','',eventAge(e.ageMs)));
    return row;
  }));
}
function paintDiagnostics(s){
  for(const b of historyButtons)b.disabled=!s?.history?.[b.id]||!!s.conversion?.busy;
  paintEsp(s?.esp);
  const a=s?.advice,sig=JSON.stringify(a)||'-';
  if(sig===paintDiagnostics.signature)return;
  paintDiagnostics.signature=sig;
  const tab=$('.tab[data-tab="system"]'),warn=!!a?.warnings;
  tab.classList.toggle('warning',warn);
  $('#system-badge').hidden=!warn;
  tab.setAttribute('aria-label',warn?'System mit Leistungswarnungen':'System');
  const summary=$('#advice-summary'),list=$('#advice-list');
  summary.classList.toggle('danger',warn);
  const count=a?a.total-a.warnings:0;
  summary.textContent=!a?'Keine Leistungsdaten':!a.total?'Keine aktuellen Hinweise':[
    warn?a.warnings+(a.warnings===1?' Warnung':' Warnungen'):'',
    count?count+(count===1?' Empfehlung':' Empfehlungen'):''
  ].filter(Boolean).join(' · ');
  list.replaceChildren();
  for(const item of a?.items||[]){
    const row=el('div',item.warning?'advice warning':'advice');
    row.append(el('b','',item.warning?'WARNUNG':'EMPFEHLUNG'),el('strong','',item.name),
               el('div','',item.detail.replace('QUALITAET','QUALITÄT').replace('PRUEFEN','PRÜFEN')));
    list.append(row);
  }
  if(a && a.total>a.items.length)list.append(el('small','muted','Weitere Hinweise · '+(a.total-a.items.length)));
}
function paintMode(s){
  const editing=!!s.editMode;
  modeLabel.textContent=editing?'MODUS · EDIT':'RUN · STEALTH EDIT';
  modeLabel.classList.toggle('is-run',!editing);
  modeButton.textContent=editing?'▶ RUN STARTEN':'✎ EDIT';
  modeButton.classList.toggle('running',!editing);
  modeButton.disabled=pendingMode;
  const pause=$('#all-pause');pause.disabled=false;pause.textContent=s.allPaused?'RESUME ALL':'ALL PAUSE';pause.classList.toggle('running',!!s.allPaused);
  const link=$('#remote-stable');
  if(!hub.target && s.remoteHost && /^[a-zA-Z0-9-]+\.local:[0-9]+$/.test(s.remoteHost) && location.host!==s.remoteHost){link.href='http://'+s.remoteHost+'/#'+token;link.hidden=false;}else{link.hidden=true;link.removeAttribute('href');}
}
$('#all-pause').onclick=()=>{if(state)act({op:'allPause',enabled:!state.allPaused});};
modeButton.onclick=async()=>{
  if(!state||pendingMode)return;
  pendingMode=true;modeButton.disabled=true;
  try{await api('POST','/api/action',{op:'mode',value:state.editMode?'run':'edit'});}
  catch(e){alertText(e.message)}finally{pendingMode=false}
};
const sourceFile=$('#source-file'),uploadButton=$('#source-upload'),uploadProgress=$('#upload-progress');
let replaceUploadId=0;
const normalUploadAccept=sourceFile.accept;
uploadButton.onclick=()=>{if(!uploading){replaceUploadId=0;sourceFile.multiple=true;sourceFile.accept=normalUploadAccept;sourceFile.click()}};
sourceFile.addEventListener('cancel',()=>{replaceUploadId=0;sourceFile.multiple=true;sourceFile.accept=normalUploadAccept;});
sourceFile.addEventListener('change',async ()=>{
  const files=Array.from(sourceFile.files||[]);if(!files.length || uploading||state?.conversion?.busy)return;
  const replacementId=replaceUploadId;replaceUploadId=0;sourceFile.multiple=true;sourceFile.accept=normalUploadAccept;
  if(files.some(f=>f.size<1||f.size>2*1024*1024*1024)){alertText('Datei muss zwischen 1 Byte und 2 GB groß sein');sourceFile.value='';return;}
  uploading=true;uploadButton.disabled=true;
  let done=0;
  try{
    for(const file of files){
      const prefix=(done+1)+' / '+files.length+' · ';
      uploadProgress.textContent=prefix+'0 %';
      const result=await new Promise((resolve,reject)=>{
        const xhr=new XMLHttpRequest();xhr.open('POST',apiUrl('/api/upload'));
        for(const [k,v] of Object.entries(apiHeaders()))xhr.setRequestHeader(k,v);
        xhr.setRequestHeader('X-Filename',encodeURIComponent(file.name));
        xhr.setRequestHeader('Content-Type','application/octet-stream');
        xhr.timeout=30*60*1000;
        xhr.upload.onprogress=e=>{if(e.lengthComputable)uploadProgress.textContent=prefix+Math.round(e.loaded/e.total*100)+' %'};
        xhr.onerror=()=>reject(new Error('Verbindung unterbrochen'));
        xhr.ontimeout=()=>reject(new Error('Upload-Zeitüberschreitung'));
        xhr.onload=()=>{let data={};try{data=JSON.parse(xhr.responseText)}catch(_){}
          if(xhr.status!==200 || !data.ok)reject(new Error(data.error||'Upload fehlgeschlagen'));
          else resolve(data)};
        xhr.send(file);
      });
      uploadProgress.textContent=prefix+'IMPORT';
      // Acknowledgement is tied to this exact uploaded file. No next upload
      // until the native render loop has actually created this layer.
      const deadline=Date.now()+120000;
      let nextSend=0,message=null;
      while(Date.now()<deadline){
        if(Date.now()>=nextSend){
          await api('POST','/api/action',replacementId?{op:'replaceVideo',id:replacementId,filename:result.filename}:{op:'import',filename:result.filename});
          nextSend=Date.now()+3000; // idempotent retry for a lost local UDP packet
        }
        try{const snapshot=await api('GET','/api/state');message=snapshot.importResults?.[result.filename]||null;}catch(_){}
        if(message!==null)break;
        await new Promise(resolve=>setTimeout(resolve,400));
      }
      if(message!==(replacementId?'Video ausgetauscht':'Medium hinzugefuegt'))throw new Error(message||'Import nicht bestätigt. Datei liegt im Projektordner; bitte MOPPER prüfen.');
      done++;
    }
    uploadProgress.textContent=replacementId?'VIDEO AUSGETAUSCHT':done+' / '+files.length+' IMPORTIERT';
  }catch(e){uploadProgress.textContent=done+' / '+files.length+' · FEHLER';alertText(e.message)}
  finally{uploading=false;uploadButton.disabled=false;sourceFile.value=''}
});
const sectionResets=['timeline','transform','params'];
for(const section of sectionResets){
  $('#reset-'+section).onclick=()=>{
    if(!state?.selected || (section==='transform' && state.transform?.locked))return;
    act({op:'resetSection',id:state.selected,section});
  };
}
$('#sources-all-off').onclick=()=>{if(state?.sources.length)act({op:state.sources.some(x=>x.visible)?'allOff':'allOn'});};
const fullButton=$('#remote-full');
function paintFullscreen(){
  const active=(document.fullscreenElement||document.webkitFullscreenElement)===document.documentElement;
  const label=active?'Vollbild verlassen':'Vollbild einschalten';
  fullButton.title=label;
  fullButton.setAttribute('aria-label',label);
  fullButton.setAttribute('aria-pressed',String(active));
  $('#full-icon').setAttribute('d',active?
    'M4 9h5V4m6 0v5h5M4 15h5v5m6 0v-5h5':'M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5');
}
fullButton.onclick=async()=>{
  const root=document.documentElement;
  try{
    if((document.fullscreenElement||document.webkitFullscreenElement)===root){
      await (document.exitFullscreen||document.webkitExitFullscreen).call(document);
    }else{
      const enter=root.requestFullscreen||root.webkitRequestFullscreen;
      if(!enter)return alertText('Dieser Browser unterstützt kein Vollbild. Öffne die Remote über den Home-Bildschirm.');
      await enter.call(root);
    }
  }catch(_){alertText('Vollbild im Browser nicht verfügbar');}
  paintFullscreen();
};
for(const event of ['fullscreenchange','webkitfullscreenchange'])document.addEventListener(event,paintFullscreen);

let convertPendingUntil=0,chosenProfile=null,lastProfile=null;
const profileButtons=[...document.querySelectorAll('[data-profile]')];
const updateButton=$('#update-action');
let sendingUpdate=false;
function paintConversion(s){
  const c=s.conversion||{},busy=!!c.busy;
  if(busy||lastProfile!==c.profile){
    convertPendingUntil=0;
    chosenProfile=null;
    lastProfile=c.profile;
  }
  const waiting=performance.now()<convertPendingUntil;
  const locked=busy||waiting||uploading||['installing','restarting'].includes(s.update?.phase);
  const target=chosenProfile||c.profile;
  for(const button of profileButtons){
    button.disabled=locked||!s.sources.length||!s.update;
    button.setAttribute('aria-pressed',String(button.dataset.profile===target));
  }
  const apply=$('#convert-refresh');
  apply.disabled=locked||!s.sources.length||!target||(target==='ORIGINAL'&&c.profile===target);
  apply.textContent=target!==c.profile?'AUF '+target+' WECHSELN':'PROFIL ERNEUT ANWENDEN';
  $('#convert-status').textContent=busy?'Konvertiere '+(c.percent||0)+' % · '+(c.message||''):
    waiting?'Konvertierung startet …':'Aktiv · '+(c.profile||'—')+(c.message?' · '+c.message:'');
  if(!uploading)uploadButton.disabled=busy||waiting;
}
for(const button of profileButtons)button.onclick=()=>{
  chosenProfile=button.dataset.profile;
  paintConversion(state);
};
$('#convert-refresh').onclick=async()=>{
  if($('#convert-refresh').disabled)return;
  const profile=chosenProfile||state.conversion.profile;
  if(!confirm(profile+' auf alle Videoquellen anwenden? Die Wiedergabe pausiert während der Vorbereitung. MOPPER speichert die Session und lädt bei Bedarf eine neue.'))return;
  convertPendingUntil=performance.now()+3000;
  paintConversion(state);
  try{await api('POST','/api/action',{op:'convertRefresh',profile,confirmed:true});}
  catch(e){convertPendingUntil=0;alertText(e.message);}
};

function paintUpdate(s){
  const u=s.update||{};
  const messages={
    idle:'Signierte Beta',checking:'Suche nach neuer Version …',
    current:'Version '+u.version+' ist aktuell',available:'Version '+u.version+' verfügbar',
    installing:'Lade und prüfe Paket · '+u.version,installed:'Version '+u.version+' installiert',
    restarting:'MOPPER startet neu …',error:u.message
  };
  $('#update-status').textContent=messages[u.phase]||'Update am Rechner erforderlich';
  const notes=$('#update-notes');
  notes.hidden=!u.notes;
  if(notes.textContent!==(u.notes||''))notes.textContent=u.notes||'';
  updateButton.textContent=u.phase==='available'?'INSTALLIEREN':u.phase==='installed'?'MOPPER NEU STARTEN':'PRÜFEN';
  updateButton.disabled=!s.update||sendingUpdate||s.conversion?.busy||uploading||
    ['checking','installing','restarting'].includes(u.phase);
}
updateButton.onclick=async()=>{
  if(updateButton.disabled)return;
  const u=state.update;
  const action=u.phase==='available'?'install':u.phase==='installed'?'restart':'check';
  if(action==='install'&&!confirm('MOPPER '+u.version+' installieren? '+
    (u.mac?'Nach der Prüfung speichert MOPPER die Session und startet neu.':'Du entscheidest anschließend, wann MOPPER neu startet.')))return;
  if(action==='restart'&&!confirm('Aktuelle Session speichern und MOPPER mit Version '+u.version+' neu starten?'))return;
  sendingUpdate=true;
  paintUpdate(state);
  try{
    await api('POST','/api/action',{op:'update',action,version:u.version,confirmed:action!=='check'});
  }catch(e){alertText(e.message);}
  finally{sendingUpdate=false;}
};

// Remote keyboard capture: discrete application commands, never key-down state.
const keyboardButton=$('#keyboard-toggle'),keyboardHelp=$('#keyboard-help');
let keyboardEnabled=false,keyboardBusy=false,keyboardQueue=[],keyboardRepeatAt=-Infinity;
function keyboardAvailable(){return !!state?.keyboard&&!state?.conversion?.busy&&connection.classList.contains('ok')&&!document.hidden;}
function setKeyboardEnabled(on){
  keyboardEnabled=!!on&&keyboardAvailable();
  keyboardQueue=[];keyboardRepeatAt=-Infinity;
  keyboardButton.classList.toggle('on',keyboardEnabled);
  keyboardButton.setAttribute('aria-pressed',String(keyboardEnabled));
  keyboardButton.textContent=keyboardEnabled?'⌨ TASTATUR AN':'⌨ TASTATUR AUS';
  if(keyboardEnabled){keyboardButton.blur();$('#keyboard-feedback').textContent='Aktiv · Esc deaktiviert';}
  else $('#keyboard-feedback').textContent='';
}
function paintKeyboard(){
  keyboardButton.disabled=!keyboardAvailable();
  if(keyboardButton.disabled&&keyboardEnabled)setKeyboardEnabled(false);
}
keyboardButton.onclick=()=>setKeyboardEnabled(!keyboardEnabled);
window.addEventListener('blur',()=>setKeyboardEnabled(false));
window.addEventListener('offline',()=>setKeyboardEnabled(false));
document.addEventListener('visibilitychange',()=>{if(document.hidden)setKeyboardEnabled(false);paintKeyboard();});
const remoteKeyNames={ ' ':'space',Tab:'tab',ArrowLeft:'left',ArrowRight:'right',ArrowUp:'up',ArrowDown:'down',
  Enter:'return',PageUp:'pageup',PageDown:'pagedown','+':'plus','-':'minus','=':'equals',',':'comma','.':'period','[':'lbracket',']':'rbracket'};
const remoteKeyLetters=new Set('exvrkgzmt scbfnholp0123456789'.replace(/ /g,'').split(''));
const remoteKeyFunctions=new Set(['F3','F4','F5','F7','F8','F9','F10','F11']);
const repeatableKeys=new Set(['left','right','up','down','plus','minus','equals','comma','period','lbracket','rbracket','pageup','pagedown']);
function mapRemoteKey(e){
  if(e.altKey||e.metaKey||e.isComposing)return null;
  let k=remoteKeyNames[e.key]||null;
  if(!k&&remoteKeyFunctions.has(e.key))k=e.key.toLowerCase();
  if(!k&&remoteKeyLetters.has(e.key.toLowerCase()))k=e.key.toLowerCase();
  if(e.ctrlKey&&!(k==='z'||k==='s'&&!e.shiftKey))return null;
  if(k==='r'&&e.shiftKey)return null;
  return k;
}
async function drainKeyboard(){
  if(keyboardBusy)return;
  keyboardBusy=true;
  try{
    while(keyboardEnabled&&keyboardAvailable()&&keyboardQueue.length){
      const job=keyboardQueue.shift();
      if(performance.now()-job.at>400)continue;
      try{await api('POST','/api/action',job.action);}
      catch(e){setKeyboardEnabled(false);alertText(e.message);break;}
    }
  }finally{keyboardBusy=false;}
}
document.addEventListener('keydown',e=>{
  if(!keyboardEnabled||e.defaultPrevented)return;
  if(e.key==='Escape'){setKeyboardEnabled(false);return;} // browser/stream ESC retains its normal action
  if(!keyboardAvailable()){setKeyboardEnabled(false);return;}
  if(e.target?.closest?.('input,textarea,select,[contenteditable]:not([contenteditable="false"]),[role="textbox"],[role="slider"]'))return;
  // Enter on a focused UI button remains a normal activation.
  if(e.key==='Enter'&&e.target?.closest?.('button,a,summary'))return;
  const key=mapRemoteKey(e);
  if(!key)return;
  e.preventDefault();
  if(e.repeat&&!repeatableKeys.has(key))return;
  const now=performance.now();
  if(e.repeat&&(keyboardBusy||keyboardQueue.length||now-keyboardRepeatAt<45))return;
  keyboardRepeatAt=now;
  if(!e.ctrlKey&&['o','l','p','h'].includes(key)){
    if($('#preview-card').classList.contains('preview-full'))$('#preview-menu-exit').click();
    if(key==='h')keyboardHelp.open=!keyboardHelp.open;
    else document.querySelector('.tab[data-tab="'+({o:'projectors',l:'timeline',p:'plugin'}[key])+'"]')?.click();
    return;
  }
  // The selected projector is used for projector-specific keys only.
  const tab=document.querySelector('.tab.active')?.dataset.tab;
  const output=tab==='projectors'?Number(projectorSelected)||0:tab==='canvas'?Number($('#preview-target').value)||0:0;
  if(keyboardQueue.length<8){
    keyboardQueue.push({at:now,action:{op:'key',key,shift:!!e.shiftKey,ctrl:!!e.ctrlKey,output}});
    drainKeyboard();
  }
},true);
async function poll(){
  try{const s=await api('GET','/api/state');if(!s.sources)throw new Error(s.error||'Keine Daten');
    if(state?.version && s.version && state.version!==s.version){
      location.reload();
      return;
    }
    state=s;
    const fps=$('#global-fps'),rate=Math.round(Number(s.fps)||0);
    fps.textContent=s.conversion?.busy?'— FPS':rate+' FPS';fps.classList.toggle('low',rate>0&&rate<25);
    paintConversion(s);
    paintUpdate(s);
    if(markerPending && (markerPending.group!==s.selected||markerPending.revision!==s.timeline?.markerRevision||performance.now()>markerPending.until)){
      if(markerPending.group===s.selected&&markerPending.revision===s.timeline?.markerRevision)alertText('Marker nicht geändert · bitte erneut versuchen');
      markerPending=null;lastTimelineSig='';
    }
    connection.textContent=realtime?.ready?('● VERBUNDEN · WS'+(realtime.rtt!==null?' · '+realtime.rtt+' ms':'')):'● VERBUNDEN · HTTP';connection.classList.add('ok');paintKeyboard();
    $('#sources-all-off').disabled=!s.sources.length;
    $('#sources-all-off').textContent=s.sources.some(x=>x.visible)?'ALLE AUS':'ALLE AN';
    for(const section of sectionResets)$('#reset-'+section).disabled=!s.selected || (section==='transform' && (!s.transform?.available || s.transform.locked));
    paintMode(s);
    paintSystem(s);
    paintDiagnostics(s);
    if(!sourceDrag && sourceSig(s)!==lastSig){lastSig=sourceSig(s);renderSources(s);}
    if(openTriggerId)paintMicMeter(s.micLevel);
    if(!projectorPointer)renderProjectors(s);
    if(!focused && !markerPending){
      const t=s.timeline;
      const sig=JSON.stringify(t?{...t,position:0,running:false,rate:0,markers:t.markers?.map(({flash,...m})=>m)}:null)+'|'+s.selected+'|'+JSON.stringify(s.sources.map(v=>v.name));
      if(sig!==lastTimelineSig){lastTimelineSig=sig;renderTimeline(s)}
    }
    syncTimelineClock(s.timeline);
    if(padPointer===null&&rotPointer===null&&sizePointer===null)renderTransform(s);
    if(!focused && JSON.stringify(s.controls)!==window.lastControlsSig){window.lastControlsSig=JSON.stringify(s.controls);renderParams(s);}
  }catch(e){paintClock(null);paintShutdown(null);paintDiagnostics(null);$('#global-fps').textContent='— FPS';$('#convert-refresh').disabled=true;updateButton.disabled=true;for(const button of profileButtons)button.disabled=true;timelineClock=null;connection.textContent='● '+(e.message==='Failed to fetch'?'OFFLINE':e.message);
    connection.title='Keine Verbindung zum MOPPER-Rechner. WLAN/Hotspot und REMOTE in MOPPER prüfen.';
    $('#sources-all-off').disabled=true;$('#flashlight-mode').disabled=true;stopMotion();for(const section of sectionResets)$('#reset-'+section).disabled=true;
    connection.classList.remove('ok');paintKeyboard();$('#all-pause').disabled=true;modeButton.disabled=true;$('#system-reboot-button').disabled=true;$('#system-shutdown-button').disabled=true;$('#projector-test-pattern').disabled=true;$('#system-save').disabled=true;}
}
// Clock sync uses explicit HTTP requests, never automatic retries.
let clockBusy=false,clockState=null;
function phoneZone(){return Intl.DateTimeFormat().resolvedOptions().timeZone||''}
function paintClock(s){
  clockState=s;
  const now=new Date(),zone=phoneZone(),diff=Number(s?.systemEpochMs)-now.getTime();
  const secs=Math.round(Math.abs(diff)/1000);
  const label=$('#clock-diff');
  label.textContent=Number.isFinite(diff)?'· MOPPER '+(secs?(diff<0?'−':'+'):'')+
    [Math.floor(secs/3600),Math.floor(secs/60)%60,secs%60].map(n=>String(n).padStart(2,'0')).join(':'):'';
  label.classList.toggle('warning',Math.abs(diff)>=60000);
  $('#phone-clock').textContent='Browser · '+now.toLocaleString('de-DE')+' · '+zone;
  $('#clock-setup').textContent=s?.clockSetup?'Einmalig auf dem Linux-Rechner einrichten\n'+s.clockSetup:
    s&&s.clockReady==null?'Zeitabgleich benötigt MOPPER 1.4.86 oder neuer auf Linux.':'';
  const blocked=clockBusy||!s||!!s.conversion?.busy;
  $('#clock-single').disabled=blocked||!s?.clockReady;
  $('#clock-zone').disabled=blocked||!s?.clockReady||!zone;
  $('#clock-all').disabled=blocked||hub.clockTargets().length<2;
}
async function syncDevices(kind,all=false){
  if(clockBusy||!clockState)return;
  const targets=all?hub.clockTargets():[{name:$('#hub-device').selectedOptions[0]?.textContent||'MOPPER',
    path:apiUrl('/api/action'),headers:apiHeaders()}];
  const zone=phoneZone();
  if(!targets.length||!confirm((kind==='zone'?'Zeitzone auf '+zone+' setzen?':'Datum und Uhrzeit von diesem Gerät übernehmen?')+
      '\n'+targets.map(d=>d.name).join('\n')+'\nDas betrifft den ganzen Rechner und kann den Abschalttermin verschieben.'))return;
  clockBusy=true;
  const result=$('#clock-result');
  result.textContent='Abgleich läuft …';
  paintClock(clockState);
  try{
    const rows=await Promise.all(targets.map(async d=>{
      const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),8000);
      try{
        const res=await fetch(d.path,{method:'POST',headers:{...d.headers,'Content-Type':'application/json'},
          signal:controller.signal,body:JSON.stringify({op:'syncClock',kind,confirmed:true,value:kind==='zone'?zone:Date.now()})});
        const data=await res.json();
        return d.name+' · '+(res.ok&&data.ok?'übernommen':data.error||'nicht bestätigt');
      }catch{return d.name+' · keine Bestätigung';}
      finally{clearTimeout(timeout);}
    }));
    result.textContent=rows.join('\n');
  }finally{clockBusy=false;paintClock(clockState);}
}
$('#clock-single').onclick=()=>syncDevices('time');
$('#clock-zone').onclick=()=>syncDevices('zone');
$('#clock-all').onclick=()=>syncDevices('time',true);
// Local times arrive already formatted by the selected MOPPER, including via HUB.
// Never use the phone's date or timezone for the deadline.
const timerInput=$('#system-timer'),timerOutput=$('#system-timer-label');
const timerLabel=min=>min<=0?'AUS':`${Math.floor(min/60)} h ${String(min%60).padStart(2,'0')} min`;
const timerFeedback=$('#system-timer-feedback'),clockInput=$('#shutdown-at');
const timerApply=$('#timer-apply'),timerOff=$('#timer-off');
const durationMode=$('#mode-duration'),clockMode=$('#mode-clock');
let timerDragging=false,timerPending=null,timerState=null,timerMode='',clockEdited=false;
function selectTimerMode(mode){
  timerMode=mode;
  const clock=mode==='clock';
  clockMode.setAttribute('aria-pressed',String(clock));
  durationMode.setAttribute('aria-pressed',String(!clock));
  $('#timer-duration').hidden=clock;
  $('#timer-clock').hidden=!clock;
  timerFeedback.textContent=clock?'':'Beim Loslassen übernehmen';
}
function lockTimerControls(){
  const blocked=!timerState||!!timerPending||!!timerState.conversion?.busy||
    ['installing','restarting'].includes(timerState.update?.phase);
  durationMode.disabled=timerInput.disabled=blocked;
  clockMode.disabled=clockInput.disabled=blocked||!timerState.systemTime;
  timerApply.disabled=clockInput.disabled||!clockInput.value||!clockInput.validity.valid;
  timerOff.disabled=blocked||!(timerState.shutdownAt||timerState.shutdownMinutes);
}
durationMode.onclick=()=>selectTimerMode('duration');
clockMode.onclick=()=>selectTimerMode('clock');
clockInput.addEventListener('input',()=>{
  clockEdited=true;
  timerFeedback.textContent='Noch nicht übernommen';
  lockTimerControls();
});
async function setTimer(command){
  if(!timerState||timerPending)return;
  const pending={command,revision:timerState.shutdownRevision,at:performance.now()};
  timerPending=pending;
  lockTimerControls();
  timerFeedback.textContent='Wird übernommen …';
  try{await api('POST','/api/action',command);}
  catch(e){
    if(timerPending!==pending)return;
    timerPending=null;
    lockTimerControls();
    timerFeedback.textContent='Einstellung nicht bestätigt';
    alertText(e.message);
  }
}
timerApply.onclick=()=>{if(!timerApply.disabled)setTimer({op:'shutdownAt',time:clockInput.value})};
timerOff.onclick=()=>setTimer({op:'shutdownTimer',minutes:0});
timerInput.addEventListener('input',()=>{
  timerDragging=true;
  timerOutput.textContent=timerLabel(Number(timerInput.value));
  timerFeedback.textContent='Beim Loslassen übernehmen';
});
timerInput.addEventListener('change',()=>{
  timerDragging=false;
  setTimer({op:'shutdownTimer',minutes:Number(timerInput.value)});
});
function paintShutdown(s){
  const previous=timerState;
  timerState=s;
  $('#system-time').textContent=s?.systemTime||'—';
  $('#system-zone').textContent=s?.systemZone||'';
  const display=$('#system-countdown');
  if(!s){
    display.textContent='Keine Verbindung';
    timerDragging=false;
    timerPending=null;
    timerFeedback.textContent='';
    lockTimerControls();
    return;
  }
  const remaining=Math.max(0,Number(s.shutdownRemaining)||0);
  const countdown=[Math.floor(remaining/3600),Math.floor(remaining/60)%60,remaining%60]
    .map(v=>String(v).padStart(2,'0')).join(':');
  const finished=s.shutdownActive===false&&(s.shutdownAt||s.shutdownMinutes);
  display.textContent=finished?'Timer abgelaufen · für den nächsten Start gespeichert':s.shutdownAt?`Nächste Abschaltung · ${s.shutdownNext}\nNoch ${countdown}`:
    remaining?'AUS IN '+countdown:'Timer deaktiviert';
  if(!timerMode||(!clockEdited&&!timerDragging&&!timerPending&&previous?.shutdownAt!==s.shutdownAt))
    selectTimerMode(s.shutdownAt?'clock':'duration');
  if(timerPending){
    const {command,revision,at}=timerPending;
    const updated=revision==null||s.shutdownRevision!==revision;
    const match=command.op==='shutdownAt'?s.shutdownAt===command.time:
      !s.shutdownAt&&Number(s.shutdownMinutes)===command.minutes;
    if(updated&&s.shutdownSaveFailed){
      timerPending=null;
      timerFeedback.textContent='Speichern fehlgeschlagen · bisherige Einstellung bleibt aktiv';
    }else if(updated&&match){
      timerPending=null;
      clockEdited=false;
      timerFeedback.textContent=command.minutes===0?'Timer deaktiviert':'Übernommen';
    }else if(performance.now()-at>4500){
      timerPending=null;
      timerFeedback.textContent='Nicht bestätigt · Einstellung prüfen';
    }
  }
  if(!timerDragging&&!timerPending){
    timerInput.value=String(s.shutdownMinutes||0);
    timerOutput.textContent=timerLabel(Number(s.shutdownMinutes||0));
    if(!clockEdited&&document.activeElement!==clockInput&&clockInput.value!==(s.shutdownAt||''))
      clockInput.value=s.shutdownAt||'';
  }
  lockTimerControls();
}
$('#system-autostart').onclick=()=>{if(!state)return;const desired=!state.autostart;
  act({op:'autostart',enabled:desired});};
$('#system-save').onclick=async()=>{if(!state)return;
  try{await api('POST','/api/action',{op:'saveSession'});alertText('Speichern angefordert');}
  catch(e){alertText(e.message)}
};
let powerSending=false,powerPending=null;
async function requestPower(action){
  if(powerSending||!state||!connection.classList.contains('ok'))return;
  const label=action==='reboot'?'Rechner jetzt neu starten?':'Rechner jetzt herunterfahren?';
  if(!window.confirm(label+' Die Session wird vorher gespeichert. Die Remote-Verbindung wird getrennt.'))return;
  powerSending=true;
  powerPending={revision:Number(state.powerRevision)||0,at:Date.now()};
  const feedback=$('#system-power-feedback');
  const pending=powerPending;
  setTimeout(()=>{
    if(powerPending===pending){powerPending=null;powerSending=false;feedback.textContent='Keine abschließende Bestätigung · Verbindung oder Rechnerstatus prüfen.';}
  },12000);
  try{feedback.textContent='Systemaktion angefordert …';
      // Critical one-shot action uses authenticated HTTP, independent of the motion WS queue.
      const res=await fetch(apiUrl('/api/action'),{method:'POST',headers:{...apiHeaders(),'Content-Type':'application/json'},body:JSON.stringify({op:'systemPower',action,confirmed:true})});
      if(!res.ok)throw new Error('Systembefehl nicht angenommen (HTTP '+res.status+')');
      }
  catch(e){powerPending=null;powerSending=false;feedback.textContent=e.message;}
}
$('#system-reboot-button').onclick=()=>requestPower('reboot');
$('#system-shutdown-button').onclick=()=>requestPower('shutdown');
$('#projector-test-pattern').onclick=()=>{if(state)act({op:'testPattern',enabled:!state.testPattern});};
function paintSystem(s){
  $('#system-info').textContent=`MOPPER ${s.version} · ${s.outputs} Ausgänge · ${s.sources.length} Quellen · ${Math.round(s.fps||0)} FPS`;
  const sw=$('#system-autostart');sw.classList.toggle('on',!!s.autostart);
  sw.setAttribute('aria-checked',String(!!s.autostart));
  paintShutdown(s);
  paintClock(s);
  $('#system-save').disabled=false;
  const powerLocked=powerSending||['installing','restarting'].includes(s.update?.phase);
  $('#system-reboot-button').disabled=powerLocked;
  $('#system-shutdown-button').disabled=powerLocked;
  const powerFeedback=$('#system-power-feedback');
  if(powerPending){
    if(Number(s.powerRevision)>powerPending.revision && s.powerMessage){
      powerFeedback.textContent=s.powerMessage;
      if(!s.powerMessage.includes('wird vorbereitet')){powerPending=null;powerSending=false;}
    }else if(Date.now()-powerPending.at>10000){
      powerPending=null;powerSending=false;powerFeedback.textContent='Keine Bestätigung von MOPPER · Verbindung prüfen.';
    }
  }else if(s.powerMessage && Number(s.powerRevision)!==paintSystem.lastPowerRevision){
    powerFeedback.textContent=s.powerMessage;
  }
  paintSystem.lastPowerRevision=Number(s.powerRevision);
  const grid=$('#projector-test-pattern');
  grid.disabled=false;grid.classList.toggle('on',!!s.testPattern);
  grid.setAttribute('aria-pressed',String(!!s.testPattern));
  grid.textContent=s.testPattern?'TESTBILD AUS':'GRID / TESTBILD';
}
document.addEventListener('pointerdown',e=>{if(e.target.type==='range')focused=true});
document.addEventListener('pointerup',()=>{if(!timelinePointer&&padPointer===null&&rotPointer===null&&sizePointer===null&&!projectorPointer&&!sourceDrag)focused=false});
document.addEventListener('pointercancel',()=>{if(!timelinePointer&&padPointer===null&&rotPointer===null&&sizePointer===null&&!projectorPointer&&!sourceDrag)focused=false});
document.querySelectorAll('.tab').forEach(button=>button.onclick=()=>{
  if(flashlight && button.dataset.tab!=='transform')setFlashlight(false);
  stopMotion();
  if(openTriggerId)setMicMonitor(button.dataset.tab==='sources' && !!state?.sources.find(x=>x.id===openTriggerId)?.mic?.available);
  document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x===button));
  document.querySelectorAll('.page').forEach(x=>x.classList.toggle('hidden',x.id!==button.dataset.tab));
});
document.addEventListener('visibilitychange',()=>{if(openTriggerId)setMicMonitor(!document.hidden && document.querySelector('.tab.active')?.dataset.tab==='sources');});
hub.start();
if(!token)alertText(hub.target?'Instanz im HUB koppeln.':'Bitte QR-Code aus MOPPER scannen.');
else{if(!document.hidden)realtime?.start();(async function loop(){await poll();setTimeout(loop,(padPointer!==null||sizePointer!==null||rotPointer!==null)?1400:openTriggerId||!$('#timeline').classList.contains('hidden')?260:700)})()}

// Pause persistent sockets in background; reopen when the remote returns.
document.addEventListener('visibilitychange',()=>{if(document.hidden)realtime?.stop();else if(token)realtime?.start();});
window.addEventListener('pagehide',()=>realtime?.stop());
window.addEventListener('pageshow',()=>{if(token&&!document.hidden)realtime?.start();});
window.addEventListener('offline',()=>{stopMotion();realtime?.stop();});
window.addEventListener('online',()=>{if(token&&!document.hidden)realtime?.start();});

// One in-flight frame, no backlog; separate HTTP channel from WS controls.
(()=>{
 const quality=$('#preview-quality'),canvas=$('#preview-image'),status=$('#preview-status'),target=$('#preview-target'),card=$('#preview-card'),full=$('#preview-fullscreen');
 let timer=null,controller=null,generation=0,lastImage=0,layoutSig='',index=0,zoom=1,panX=0,panY=0;
 let frameLayout=null;
 function outputs(){return (state?.projectors||[]).map(p=>({...p,rect:(state.monitors||[]).find(m=>m.display===p.display)||{x:0,y:0,width:p.width,height:p.height}}));}
 function options(){const list=outputs();const sig=JSON.stringify(list.map(p=>[p.id,p.display,p.name,p.rect.x,p.rect.y,p.rect.width,p.rect.height]));if(sig!==layoutSig){layoutSig=sig;const prev=target.value;target.replaceChildren(new Option('ALLE MONITORE','0'),...list.map(p=>new Option('MONITOR '+p.display+' · '+p.name,String(p.id))));if(list.some(p=>String(p.id)===prev))target.value=prev;else target.value='0';return true;}return false;}
 function active(){return !document.hidden&&!$('#canvas').classList.contains('hidden')&&Number(quality.value)>0;}
 function reset(){cancelGesture();frameLayout=null;generation++;clearTimeout(timer);timer=null;if(controller)controller.abort();controller=null;canvas.hidden=true;lastImage=0;index=0;canvas.getContext('2d',{alpha:false}).clearRect(0,0,canvas.width,canvas.height);status.textContent=active()?'Warte auf Projektor …':'Vorschau ausgeschaltet';if(active())frame(generation);}
 async function frame(id){
  if(id!==generation||!active())return;
  if(options()){cancelGesture();frameLayout=null;index=0;canvas.hidden=true;lastImage=0;canvas.getContext('2d',{alpha:false}).clearRect(0,0,canvas.width,canvas.height);}
  const mode=Number(quality.value),start=performance.now(),selected=Number(target.value),list=outputs().filter(p=>!selected||p.id===selected);
  if(!list.length){status.textContent='Kein aktiver Projektor';timer=setTimeout(()=>frame(id),300);return;}
  const minX=Math.min(...list.map(p=>p.rect.x)),minY=Math.min(...list.map(p=>p.rect.y)),maxX=Math.max(...list.map(p=>p.rect.x+Math.max(1,p.rect.width))),maxY=Math.max(...list.map(p=>p.rect.y+Math.max(1,p.rect.height)));
  const scale=[0,320,480,720,480][mode]/Math.max(1,maxX-minX,maxY-minY),w=Math.max(1,Math.round((maxX-minX)*scale)),h=Math.max(1,Math.round((maxY-minY)*scale));
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
  frameLayout={list,minX,minY,scale};syncOrientation();
  const p=list[index++%list.length],x=Math.round((p.rect.x-minX)*scale),y=Math.round((p.rect.y-minY)*scale),tw=Math.max(1,Math.round(p.rect.width*scale)),th=Math.max(1,Math.round(p.rect.height*scale));
  controller=new AbortController();const currentController=controller;const timeout=setTimeout(()=>currentController.abort(),3000);
  try{
   const res=await fetch(apiUrl('/api/preview?mode='+mode+'&output='+p.id+'&target='+selected),{headers:apiHeaders(),signal:controller.signal,cache:'no-store'});
   if(res.status===200){const bitmap=await createImageBitmap(await res.blob());if(id!==generation){bitmap.close();return;}
    canvas.getContext('2d',{alpha:false}).drawImage(bitmap,x,y,tw,th);bitmap.close();canvas.hidden=false;lastImage=performance.now();status.textContent=w+' × '+h+' · LIVE · '+list.length+' AUSGANG/AUSGÄNGE';
   }else if(res.status!==204){throw new Error('Vorschau nicht verfügbar');}
   else {canvas.getContext('2d',{alpha:false}).clearRect(x,y,tw,th);if(!lastImage||performance.now()-lastImage>1500){canvas.hidden=true;status.textContent='Warte auf Bild · ggf. wegen niedriger Projektions-FPS pausiert';}}
  }catch(e){if(id===generation&&active()){canvas.getContext('2d',{alpha:false}).clearRect(x,y,tw,th);status.textContent='Vorschau wartet auf Verbindung';}}
  finally{clearTimeout(timeout);if(id===generation){controller=null;if(active()){const delay=[0,200,67,40,67][mode]/list.length;timer=setTimeout(()=>frame(id),Math.max(15,delay-(performance.now()-start)));}}}
 }
 // The same mode controls are available before and during fullscreen.
 let mode='view',gesture=null,busy=false,lastSend=0,tap=null,viewPrev=null;
 const fingers=new Map(),modeButtons=[...card.querySelectorAll('[data-preview-mode]')];
 const corner=$('#preview-corner'),menu=$('#preview-menu'),menuToggle=$('#preview-menu-toggle'),menuExit=$('#preview-menu-exit');
 const lampSize=$('#preview-lamp-size'),stage=$('#preview-stage'),orientationButton=$('#preview-orientation'),orientationLabel=$('#preview-orientation-label');
 let orientationOverride=null,orientationRequested=null,orientationSession=0;
 function streamOrientation(){
  const selected=Number(target.value),list=outputs().filter(p=>!selected||p.id===selected);
  if(!list.length)return canvas.height>canvas.width?'portrait':'landscape';
  const w=Math.max(...list.map(p=>p.rect.x+p.rect.width))-Math.min(...list.map(p=>p.rect.x));
  const h=Math.max(...list.map(p=>p.rect.y+p.rect.height))-Math.min(...list.map(p=>p.rect.y));
  // Square streams do not need a forced rotation.
  if(w===h){const r=card.getBoundingClientRect();return r.height>r.width?'portrait':'landscape';}
  return h>w?'portrait':'landscape';
 }
 function rotated(){return card.classList.contains('preview-rotated');}
 function syncOrientation(){
  if(!card.classList.contains('preview-full'))return;
  const desired=orientationOverride||streamOrientation(),r=card.getBoundingClientRect();
  const turn=r.width!==r.height&&((r.height>r.width)!==(desired==='portrait'));
  if(turn!==rotated()){
   cancelLampSize();cancelGesture();zoom=1;panX=panY=0;canvas.style.transform='';tap=null;
   card.classList.toggle('preview-rotated',turn);
  }
  orientationLabel.textContent=(orientationOverride?'':'AUTO · ')+(desired==='portrait'?'HOCH':'QUER');
  orientationButton.setAttribute('aria-pressed',String(desired==='portrait'));
  // Best effort native lock: CSS rotation is applied independently as fallback.
  const native=window.screen?.orientation;
  if(document.fullscreenElement===card&&native?.lock&&orientationRequested!==desired){
   orientationRequested=desired;const session=orientationSession;
   Promise.resolve().then(()=>native.lock(desired)).then(()=>{
    if(orientationSession!==session&&!card.classList.contains('preview-full'))native.unlock?.();
    else syncOrientation();
   }).catch(()=>{});
  }
 }
 orientationButton.onclick=()=>{orientationOverride=(orientationOverride||streamOrientation())==='portrait'?'landscape':'portrait';syncOrientation();};
 window.addEventListener('resize',syncOrientation);
 function horizontal(e){return rotated()?e.clientY:e.clientX;}

 let lampDrag=null;
 function cancelLampSize(){lampDrag=null;lampSize.classList.remove('sizing');}
 function showMenu(open,keepSize=false){if(!keepSize)cancelLampSize();menu.hidden=!open;menuToggle.setAttribute('aria-expanded',String(open));tap=null;}
 menuToggle.onclick=()=>{if(menu.hidden){cancelGesture();stopLight();}showMenu(menu.hidden);};
 menuExit.onclick=()=>leaveFull();
 corner.addEventListener('pointerdown',e=>e.stopPropagation());
 corner.addEventListener('pointerup',e=>e.stopPropagation());
 corner.addEventListener('dblclick',e=>e.stopPropagation());
 const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
 function cancelGesture(){gesture=null;fingers.clear();viewPrev=null;}
 function stopLight(){if(mode==='light')api('POST','/api/action',{op:'lightOff'}).catch(()=>{});}
 function setMode(next){cancelLampSize();stopLight();cancelGesture();mode=next;zoom=1;panX=panY=0;canvas.style.transform='';
  canvas.classList.toggle('preview-interactive',mode!=='view');
  for(const b of modeButtons){const on=b.dataset.previewMode===mode;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));}
  $('#preview-hint').textContent=({view:'Vollbild: Doppeltipp oder ESC zum Verlassen. Zwei Finger zoomen.',light:'Lichtpunkt folgt dem Finger. Vollbild verlassen: Doppeltipp oder ESC.',media:'Quelle anfassen; zwei Finger drehen und skalieren. Vollbild verlassen: Doppeltipp oder ESC.'})[mode];
 }
 for(const b of modeButtons)b.onclick=()=>{setMode(b.dataset.previewMode);showMenu(false);};
 // Relative logarithmic beam-radius adjustments use MOPPER's existing lightSize
 // action. Coalesce movement and allow only one outstanding preview command.
 function pumpLampSize(){
  const g=lampDrag;if(!g||busy)return;
  if(!active()||!connection.classList.contains('ok')||(g.released&&performance.now()>g.until)){cancelLampSize();return;}
  if(Math.abs(g.pending)<.001){if(g.released)cancelLampSize();return;}
  const step=clamp(g.pending,-.12,.12);g.pending-=step;busy=true;
  api('POST','/api/action',{op:'lightSize',a:step}).catch(e=>{if(lampDrag===g){cancelLampSize();alertText(e.message);}}).finally(()=>{
   busy=false;if(lampDrag===g&&g.released)pumpLampSize();
  });
 }
 function lampMove(e){
  const g=lampDrag;if(!g||g.released||g.id!==e.pointerId)return;
  const x=horizontal(e);if(!g.moved&&Math.abs(x-g.start)<5)return;
  g.moved=true;lampSize.classList.add('sizing');
  g.pending=clamp(g.pending+(x-g.last)*.009,-.48,.48);g.last=x;
  pumpLampSize();
 }
 lampSize.addEventListener('pointerdown',e=>{
  if(e.button!==0||menu.hidden||lampDrag&&!lampDrag.released)return;
  e.preventDefault();e.stopPropagation();
  if(mode!=='light')setMode('light');else cancelLampSize();
  lampDrag={id:e.pointerId,start:horizontal(e),last:horizontal(e),pending:0,moved:false,released:false,until:0};
  lampSize.setPointerCapture(e.pointerId);
 });
 lampSize.addEventListener('pointermove',e=>{if(lampDrag?.id===e.pointerId){e.preventDefault();e.stopPropagation();lampMove(e);}});
 lampSize.addEventListener('pointerup',e=>{
  const g=lampDrag;if(!g||g.id!==e.pointerId||g.released)return;
  e.preventDefault();e.stopPropagation();lampMove(e);
  g.released=true;g.until=performance.now()+220;lampSize.classList.remove('sizing');
  showMenu(false,true);pumpLampSize();
 });
 lampSize.addEventListener('pointercancel',e=>{if(lampDrag?.id===e.pointerId)cancelLampSize();});
 lampSize.addEventListener('lostpointercapture',e=>{if(lampDrag?.id===e.pointerId&&!lampDrag.released)cancelLampSize();});
 // Native pointer clicks are handled above; preserve keyboard activation.
 lampSize.onclick=e=>{if(menu.hidden||e?.detail>0)return;setMode('light');showMenu(false);};
 lampSize.addEventListener('keydown',e=>{
  if(!['ArrowLeft','ArrowRight'].includes(e.key)||menu.hidden)return;
  e.preventDefault();if(mode!=='light')setMode('light');
  if(!lampDrag)lampDrag={id:null,pending:0,released:true,until:performance.now()+220};
  lampDrag.pending=clamp(lampDrag.pending+(e.key==='ArrowRight'?.10:-.10),-.48,.48);
  lampDrag.until=performance.now()+220;pumpLampSize();
 });
 function exitFull(){orientationSession++;if(orientationRequested){try{window.screen?.orientation?.unlock?.();}catch(_){}}orientationRequested=null;orientationOverride=null;card.classList.remove('preview-rotated');showMenu(false);stopLight();cancelGesture();card.classList.remove('preview-full');document.body.classList.remove('preview-open');full.textContent='⛶';zoom=1;panX=panY=0;canvas.style.transform='';tap=null;}
 async function leaveFull(){if(document.fullscreenElement===card)await document.exitFullscreen().catch(()=>{});exitFull();}
 full.onclick=async()=>{if(card.classList.contains('preview-full'))return leaveFull();
  if(!Number(quality.value)){quality.value='2';reset();}
  orientationSession++;orientationOverride=null;orientationRequested=null;showMenu(false);card.classList.add('preview-full');syncOrientation();document.body.classList.add('preview-open');full.textContent='×';tap=null;
  if(!document.fullscreenElement&&card.requestFullscreen)try{await card.requestFullscreen();syncOrientation();}catch(_){}
 };
 document.addEventListener('fullscreenchange',()=>{if(!document.fullscreenElement)exitFull();else if(document.fullscreenElement===card)syncOrientation();});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&card.classList.contains('preview-full')){if(!menu.hidden){e.preventDefault();showMenu(false);menuToggle.focus();}else leaveFull();}});
 function transformPreview(){const r=stage.getBoundingClientRect(),w=rotated()?r.height:r.width,h=rotated()?r.width:r.height;panX=clamp(panX,-w*(zoom-1)/2,w*(zoom-1)/2);panY=clamp(panY,-h*(zoom-1)/2,h*(zoom-1)/2);canvas.style.transform=`translate(${panX}px,${panY}px) scale(${zoom})`;}
 // object-fit:contain can letterbox the canvas. Convert the actual image,
 // not its DOM box, to monitor-local normalized coordinates (including zoom).
 function imagePoint(p){
  if(!frameLayout||canvas.hidden)return null;
  const r=canvas.getBoundingClientRect(),turn=rotated(),w=turn?r.height:r.width,h=turn?r.width:r.height;
  const scale=Math.min(w/canvas.width,h/canvas.height);
  if(!(scale>0))return null;
  const x=turn?p.y-r.top:p.x-r.left,y=turn?r.left+r.width-p.x:p.y-r.top;
  return {x:(x-(w-canvas.width*scale)/2)/scale,y:(y-(h-canvas.height*scale)/2)/scale};
 }
 function monitorPoint(p,output=null){
  const q=imagePoint(p),l=frameLayout;if(!q||!l)return null;
  const rect=o=>({x:Math.round((o.rect.x-l.minX)*l.scale),y:Math.round((o.rect.y-l.minY)*l.scale),w:Math.max(1,Math.round(o.rect.width*l.scale)),h:Math.max(1,Math.round(o.rect.height*l.scale))});
  const item=output===null?l.list.find(o=>{const r=rect(o);return q.x>=r.x&&q.x<=r.x+r.w&&q.y>=r.y&&q.y<=r.y+r.h;}):l.list.find(o=>o.id===output);
  if(!item)return null;const r=rect(item);
  return {id:item.id,x:clamp((q.x-r.x)/r.w,-2,3),y:clamp((q.y-r.y)/r.h,-2,3)};
 }
 function snapshot(output){const pts=[...fingers.values()].slice(0,2).map(p=>monitorPoint(p,output));if(!pts.length||pts.some(p=>!p))return null;return pts;}
 function transmit(action,g,onDone){
  busy=true;lastSend=performance.now();
  api('POST','/api/action',action).then(()=>{if(gesture===g&&onDone)onDone();}).catch(e=>{if(gesture===g){cancelGesture();alertText(e.message);}}).finally(()=>{busy=false;});
 }
 function tick(force=false){
  if(lampDrag){pumpLampSize();if(lampDrag)return;}
  if(busy||!active()||!connection.classList.contains('ok')||(!force&&performance.now()-lastSend<25))return;
  const g=gesture;if(!g||mode==='view')return;
  if(mode==='light'){
   const p=[...fingers.values()][0];if(!p)return;
   const q=monitorPoint(p);if(q)transmit({op:'lightAt',id:q.id,a:q.x,b:q.y},g);return;
  }
  if(!g.started){transmit({op:'previewBegin',id:g.id,nonce:g.nonce,a:g.start.x,b:g.start.y},g,()=>{g.started=true;});return;}
  const now=g.final||snapshot(g.id);
  if(!now||g.final&&performance.now()-g.ended>200){if(g.final)gesture=null;return;}
  if(!g.prev||g.prev.length!==now.length){g.prev=now;if(g.final)gesture=null;return;}
  if(now.every((p,i)=>Math.abs(p.x-g.prev[i].x)+Math.abs(p.y-g.prev[i].y)<.00001)){if(g.final)gesture=null;return;}
  const pair=ps=>[ps[0].x,ps[0].y,(ps[1]||ps[0]).x,(ps[1]||ps[0]).y];
  const old=g.prev;g.prev=now;
  transmit({op:'previewGesture',id:g.id,nonce:g.nonce,count:now.length,points:[...pair(old),...pair(now)]},g,()=>{if(g.final&&g.final===now)gesture=null;});
 }
 function touchView(){
  const p=[...fingers.values()];
  if(p.length===2){const d=Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y);if(viewPrev?.count===2&&viewPrev.d>1){zoom=clamp(zoom*d/viewPrev.d,1,4);transformPreview();}viewPrev={count:2,d};}
  else if(p.length===1){if(viewPrev?.count===1&&zoom>1){const dx=p[0].x-viewPrev.x,dy=p[0].y-viewPrev.y;panX+=rotated()?dy:dx;panY+=rotated()?-dx:dy;transformPreview();}viewPrev={count:1,...p[0]};}
  else viewPrev=null;
 }
 canvas.addEventListener('pointerdown',e=>{
  if(!menu.hidden){e.preventDefault();showMenu(false);return;}
  if(e.button!==0||fingers.size>=2||mode==='view'&&!card.classList.contains('preview-full'))return;
  if(mode!=='view'&&(!active()||!connection.classList.contains('ok')))return;
  const p={x:e.clientX,y:e.clientY},q=monitorPoint(p);
  if(!fingers.size&&mode!=='view'&&!q&&!card.classList.contains('preview-full'))return;
  e.preventDefault();canvas.setPointerCapture(e.pointerId);
  fingers.set(e.pointerId,{...p,downX:p.x,downY:p.y,downAt:performance.now(),multi:fingers.size>0});
  if(fingers.size===2)for(const f of fingers.values())f.multi=true;
  if(mode==='view'){touchView();return;}
  if(fingers.size===1&&q){gesture=mode==='light'?{}:{id:q.id,nonce:(Math.random()*4294967294>>>0)+1,start:q,prev:[q],started:false};tick(true);}
  else if(mode==='media'&&gesture)gesture.prev=snapshot(gesture.id);
 });
 canvas.addEventListener('pointermove',e=>{
  const p=fingers.get(e.pointerId);if(!p)return;e.preventDefault();p.x=e.clientX;p.y=e.clientY;
  if(mode==='view')touchView();else tick();
 });
 function finish(e,cancel=false){
  const p=fingers.get(e.pointerId);if(!p)return;
  p.x=e.clientX;p.y=e.clientY;
  if(cancel){cancelGesture();stopLight();return;}
  const g=gesture;
  if(g&&mode==='media'&&fingers.size===1){g.final=snapshot(g.id);g.ended=performance.now();tick(true);}
  else if(g&&mode==='media')tick(true);
  fingers.delete(e.pointerId);
  if(mode==='media'&&g&&fingers.size)g.prev=snapshot(g.id);
  if(mode==='light'&&!fingers.size)gesture=null;
  if(mode==='view')touchView();
  if(card.classList.contains('preview-full')&&!p.multi&&performance.now()-p.downAt<350&&Math.hypot(p.x-p.downX,p.y-p.downY)<14){
   const t=performance.now();if(tap&&t-tap.t<380&&Math.hypot(p.x-tap.x,p.y-tap.y)<42){tap=null;leaveFull();}else tap={t,x:p.x,y:p.y};
  }else tap=null;
 }
 canvas.addEventListener('pointerup',e=>finish(e));
 canvas.addEventListener('pointercancel',e=>finish(e,true));
 canvas.addEventListener('lostpointercapture',e=>{if(fingers.has(e.pointerId))finish(e,true);});
 // Double tap the black background as well if a frame is temporarily absent.
 card.addEventListener('dblclick',e=>{if(card.classList.contains('preview-full')&&(e.target===card||e.target===stage))leaveFull();});
 card.addEventListener('pointerup',e=>{if((e.target!==card&&e.target!==stage)||!card.classList.contains('preview-full'))return;if(!menu.hidden){showMenu(false);return;}const t=performance.now();if(tap&&t-tap.t<380&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)<42)leaveFull();else tap={t,x:e.clientX,y:e.clientY};});
 window.addEventListener('blur',()=>{showMenu(false);cancelGesture();stopLight();});
 window.addEventListener('offline',()=>{cancelLampSize();cancelGesture();});
 document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelLampSize();cancelGesture();stopLight();}});
 setInterval(()=>tick(),33); // one outstanding request; coalesce positions, never replay.
 quality.addEventListener('change',reset);target.addEventListener('change',reset);document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>{stopLight();options();reset();}));document.addEventListener('visibilitychange',reset);window.addEventListener('pagehide',()=>{generation++;clearTimeout(timer);controller?.abort();});
})();

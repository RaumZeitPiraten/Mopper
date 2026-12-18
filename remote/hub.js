'use strict';
// Credentials never enter discovery, URLs between instances, or peer metadata.
globalThis.MopperHub=(()=>{
  const get=k=>{for(const which of ['localStorage','sessionStorage'])try{const v=window[which].getItem(k);if(v)return v;}catch(_){}return '';};
  const put=(k,v)=>{for(const which of ['localStorage','sessionStorage'])try{window[which].setItem(k,v);}catch(_){}};
  const validKey=k=>/^[a-f0-9]{40}$/.test(k||'');
  const validPin=k=>/^(?:[0-9]{4}|[0-9]{8})$/.test(k||''); // allow older 1.4.71 targets during update
  const validId=k=>/^[a-f0-9]{32}$/.test(k||'');
  const match=location.pathname.match(/^\/hub\/([a-f0-9]{32})\/$/);
  const target=match?match[1]:'';
  const fragment=location.hash.slice(1);
  const hubKey=!target&&validKey(fragment)?fragment:get('mapper_key');
  if(!target&&validKey(hubKey))put('mapper_key',hubKey);
  const token=target?get('mopper-hub-key-'+target):hubKey;
  if(location.hash)history.replaceState(null,'',location.pathname);
  const url=path=>target?'/hub/'+target+path:path;
  const headers=(auth=token)=>Object.assign({Authorization:'Bearer '+auth},target?{'X-Mopper-Hub-Key':hubKey}:{});
  let selfId='',devices=[],lastKnown={},hubFailed=false,rootAuthRejected=false;
  try{lastKnown=JSON.parse(get('mopper-hub-known')||'{}')||{};}catch(_){}
  const $=s=>document.querySelector(s);
  function message(t){$('#hub-feedback').textContent=t;}
  async function hubApi(path,body){
    const opts={headers:{Authorization:'Bearer '+hubKey},cache:'no-store'};
    if(body){opts.method='POST';opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body);}
    const res=await fetch(path,opts);
    if(!res.ok){let detail='';if(path==='/api/hub/pair')try{detail=(await res.json()).error||'';}catch(_){}const e=Error(detail||(res.status===403?'Kopplung fehlt oder Instanz offline':'Hub nicht erreichbar'));e.status=res.status;throw e;}
    return res.json();
  }
  function draw(){
    const select=$('#hub-device');
    const active=target||selfId;
    const all=new Map(devices.filter(d=>validId(d.id)).map(d=>[d.id,d]));
    for(const [id,d] of Object.entries(lastKnown))if(validId(id)&&!all.has(id))all.set(id,{...d,id,online:false,self:false});
    if(active&&!all.has(active))all.set(active,{id:active,name:'MOPPER',online:false});
    select.replaceChildren();
    for(const d of all.values()){
      const option=document.createElement('option');
      option.value=d.id;
      const paired=d.self?validKey(hubKey):validKey(get('mopper-hub-key-'+d.id));
      option.textContent=(d.online?'● ':'○ ')+d.name+(d.online&&Number.isFinite(d.fps)?' · '+Math.round(d.fps)+' FPS':'')+(paired?'':' · KOPPELN');
      select.appendChild(option);
    }
    if(!select.options.length){const o=document.createElement('option');o.textContent='MOPPER · keine Kopplung';select.appendChild(o);}
    select.value=active;select.disabled=!selfId;
    $('#hub-pair').hidden=(validKey(token)&&!rootAuthRejected)||(!!target&&(!validKey(hubKey)||rootAuthRejected));
    const entry=devices.find(d=>d.self);
    $('#hub-entry').textContent='HUB: '+(entry?entry.name+' · ':'')+location.host;
    $('#hub-home').hidden=!target;
    $('#hub-copy').disabled=!validKey(token)||rootAuthRejected;
    $('#hub-rename').disabled=!validKey(token)||rootAuthRejected;
  }
  async function refresh(){
    if(!validKey(hubKey)){message('QR-Code scannen oder den HUB-PIN aus dem MOPPER-QR-Fenster eingeben.');draw();return;}
    try{
      const data=await hubApi('/api/hub/devices');
      if(!validId(data.self)||!Array.isArray(data.devices))throw Error('Ungültige Geräteübersicht');
      selfId=data.self;devices=data.devices;rootAuthRejected=false;
      if(hubFailed){hubFailed=false;message('');}
      put('mopper-hub-key-'+selfId,hubKey);
      for(const d of devices)if(validId(d.id))lastKnown[d.id]={name:d.name};
      put('mopper-hub-known',JSON.stringify(lastKnown));
      draw();
    }catch(e){
      hubFailed=true;rootAuthRejected=e.status===403;
      devices=devices.map(d=>({...d,online:false}));draw();
      message(rootAuthRejected?(target?'Der Einstieg ist nicht gekoppelt. Zur Hub-Startseite zurückkehren.':'Kopplung fehlt. HUB-PIN aus dem QR-Fenster eingeben.'):e.message);
    }
  }
  function start(){
    $('#hub-home').onclick=()=>location.assign('/');
    $('#hub-device').addEventListener('change',()=>{
      const id=$('#hub-device').value;
      if(!validId(id))return;
      location.assign(id===selfId?'/':'/hub/'+id+'/');
    });
    $('#hub-copy').onclick=()=>{
      if(validKey(token))window.prompt('Privater Kopplungscode für diese Instanz (nur an eigene Geräte weitergeben):',token);
    };
    $('#hub-rename').onclick=async()=>{
      const current=devices.find(d=>d.id===(target||selfId));
      const name=window.prompt('MOPPER-Anzeigename',current?.name||'MOPPER');
      if(!name||name.trim().length>80)return;
      try{
        const res=await fetch(url('/api/hub/name'),{method:'POST',headers:{...headers(),'Content-Type':'application/json'},body:JSON.stringify({name})});
        if(!res.ok)throw Error('Name konnte nicht gespeichert werden');
        message('Name gespeichert');refresh();
      }catch(e){message(e.message);}
    };
    $('#hub-pair-form').addEventListener('submit',async e=>{
      e.preventDefault();
      const input=$('#hub-pair-key');let key=input.value.trim();
      // PIN avoids ever leaving the current Hub origin. QR links remain accepted.
      if(!validPin(key)&&!validKey(key)){try{key=new URL(key).hash.slice(1);}catch(_){}}
      if(!validKey(key)&&!validPin(key)){message('Bitte den 4-stelligen HUB-PIN oder QR-Link eingeben.');return;}
      try{
        if(target){
          const result=await hubApi('/api/hub/pair',validPin(key)?{id:target,pin:key}:{id:target,token:key});
          if(validPin(key))key=result.token;
          if(!validKey(key))throw Error('Kopplung fehlgeschlagen');
          put('mopper-hub-key-'+target,key);
        }else{
          if(validPin(key)){
            const info=await fetch('/api/hub/info',{cache:'no-store'}).then(r=>r.json());
            const res=await fetch('/api/hub/redeem',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:info.id,pin:key})});
            if(!res.ok)throw Error('PIN ungültig oder abgelaufen · ggf. 2 Sekunden warten');
            key=(await res.json()).token;
          }
          if(!validKey(key))throw Error('Kopplung fehlgeschlagen');
          const verified=await fetch('/api/hub/devices',{headers:{Authorization:'Bearer '+key},cache:'no-store'});
          if(!verified.ok)throw Error('Dieser Kopplungscode gehört zu einer anderen MOPPER-Instanz.');
          put('mapper_key',key);
        }
        input.value='';location.reload();
      }catch(e){message(e.message);}
    });
    if(!validKey(token)){
      $('#connection').textContent='NICHT GEKOPPELT';
      $('#mode-label').textContent='MODUS · NICHT GEKOPPELT';
      if(target)message('QR-Fenster an dieser Instanz öffnen und den HUB-PIN hier eingeben. Nicht den QR-Code scannen – dann bleibst du im selben Hub.');
    }
    draw();refresh();setInterval(()=>{if(!document.hidden)refresh();},3500);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
    window.addEventListener?.('hashchange',()=>{if(!target&&validKey(location.hash.slice(1)))location.reload();});
  }
  function clockTargets(){
    return devices.filter(d=>d.online&&validId(d.id)).flatMap(d=>{
      const key=d.self?hubKey:get('mopper-hub-key-'+d.id);
      if(!validKey(key))return [];
      return [{name:d.name,path:d.self?'/api/action':'/hub/'+d.id+'/api/action',
        headers:{Authorization:'Bearer '+key,...(d.self?{}:{'X-Mopper-Hub-Key':hubKey})}}];
    });
  }
  return {clockTargets,target,hubKey,token:validKey(token)?token:'',url,headers,start};
})();

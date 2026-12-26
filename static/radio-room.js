// A joined live radio can follow soft navigation within this tab. Never
// persist the conversation, retrieve its messages, or infer a new join.
(() => {
  "use strict";
  const prior=window.OrysaTravelRoom;
  delete window.OrysaTravelRoom;
  const radio=window.OrysaRadio, air=window.OrysaStations;
  if(!prior || !radio?.shared)return;
  const {path,account}=prior;
  const viewer=()=>document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const box=document.querySelector(".direct-chat .conversation[data-poll-user]");
  const valid=s=>s?.joined && s.id===prior.room.id && s.session===prior.room.session &&
    s.kind==="radio" && s.tuneVersion && air.isLive(s.station);
  if(!account || viewer()!==account || !/^\/messages\/[a-zA-Z0-9_]{3,30}\/together$/.test(path) ||
     !valid(prior.room) || document.hidden || !navigator.onLine){
    radio.stopSharing();
    return;
  }
  const chat=path.slice(0,-"/together".length);
  if(box && "/messages/"+box.dataset.pollUser===chat){
    const resume=new CustomEvent("orysa:resume-room",{detail:prior,cancelable:true});
    if(box.dispatchEvent(resume))radio.stopSharing();
    return;
  }

  // Elsewhere, use only the original pair's small authenticated snapshot.
  // Binding to a different chat on the displayed page is never permitted.
  let {room,listener,reports,nextBeat}=prior;
  let target=air.isLive(prior.target)?prior.target:"";
  let closed=false,busy=false,again=false,waking=false,poll=0,heartbeat=0,failures=0;
  const events=new AbortController();
  const on=(node,type,fn)=>node?.addEventListener(type,fn,{signal:events.signal});
  const now=()=>performance.now();
  const payload=action=>({action,id:room.id,session:room.session,version:room.version});
  async function request(data){
    const headers={Accept:"application/json","X-Requested-With":"fetch"};
    if(data){
      headers["Content-Type"]="application/json";
      headers["X-CSRF-Token"]=csrfToken();
    }
    const response=await fetch(path,{method:data?"POST":"GET",headers,body:JSON.stringify(data),
      redirect:"error",cache:"no-store",credentials:"same-origin",signal:AbortSignal.timeout(6000)});
    if(!response.ok)throw response;
    return (await response.json()).together;
  }
  function detach(){
    closed=true;
    events.abort();
    clearTimeout(poll);
    clearTimeout(heartbeat);
  }
  function finish(removed=false){
    if(closed)return;
    detach();
    if(!removed && nextBeat && viewer()===account)report(false);
    radio.stopSharing();
  }
  function denied(error){
    return [401,403,404,423].includes(error.status);
  }
  // Preserve the tab's token, heartbeat deadline and ordering of pending
  // start/stop reports across any number of successive navigations.
  function report(active){
    const data={...payload("listening"),station:room.station,listener,active};
    reports=reports.then(async()=>{
      if(viewer()!==account || active && (closed||!nextBeat||data.listener!==listener))return;
      try{await request(data);}
      catch(error){
        if(closed)return;
        if(denied(error))finish(true);
        else wake();
      }
    });
  }
  function scheduleBeat(){
    heartbeat=setTimeout(()=>{
      report(true);
      nextBeat=now()+10000;
      scheduleBeat();
    },Math.max(0,nextBeat-now()));
  }
  function status(){
    if(closed)return;
    if(!radio.shared || radio.liveState==="idle")return finish();
    const audible=!target && radio.liveState==="playing" && radio.station===room.station;
    if(audible===!!nextBeat)return;
    clearTimeout(heartbeat);
    nextBeat=audible?now()+10000:0;
    if(audible)scheduleBeat();
    report(audible);
  }
  // A wake-up or tap during a read needs at most one follow-up request.
  // Rapid swipes keep only their last target until the server confirms.
  function wake(){
    if(busy){again=true;return;}
    if(waking)return;
    waking=true;
    clearTimeout(poll);
    poll=setTimeout(sync,80);
  }
  async function sync(check=false){
    if(closed || busy)return;
    if(document.hidden || viewer()!==account)return finish();
    clearTimeout(poll);
    waking=false;
    busy=true;
    const station=check?"":target;
    try{
      const current=await request(station?{...payload("tune"),station}:undefined);
      if(closed)return;
      if(!valid(current))return finish(true);
      failures=0;
      if(current.version>=room.version){
        if(room.tuneVersion!==current.tuneVersion){
          clearTimeout(heartbeat);
          nextBeat=0;
          listener=newMessageId();
        }
        room=current;
        if(target===room.station)target="";
      }
    }catch(error){
      if(closed)return;
      if(denied(error) || !navigator.onLine || ++failures>=3)return finish(true);
      if(station){
        target="";
        again=true;
      }
    }finally{
      busy=false;
      if(!closed){
        const selected=target||room.station;
        if(radio.station!==selected)radio.tuneLive(selected,!!target);
        status();
        const delay=target?0:again?150:5000;
        again=false;
        if(!closed)poll=setTimeout(sync,delay);
      }
    }
  }
  on(window,"orysa:message",wake);
  on(document,"orysa:live-status",status);
  on(document,"orysa:tune-radio",({detail:dir})=>{
    if((dir!==1&&dir!==-1) || document.hidden)return;
    target=air.step(target||room.station,dir);
    radio.tuneLive(target,true);
    sync();
  });
  on(document,"orysa:radio-controls",()=>{
    if(window.OrysaNavigation)window.OrysaNavigation.visit(chat);
    else location.assign(chat);
  });
  for(const type of ["orysa:radio-dismiss","orysa:join-room","orysa:chat-locked","orysa:ring"]){
    on(document,type,()=>finish());
  }
  on(box,"chatdenied",()=>finish());
  on(document,"visibilitychange",()=>{if(document.hidden)finish();});
  on(document,"submit",e=>{if(e.target.matches('form[action="/logout"]'))finish();});
  on(window,"orysa:counts",({detail})=>{
    if(detail.viewer && account!=="/profile/"+detail.viewer)finish(true);
  });
  on(window,"offline",()=>finish());
  on(window,"pagehide",()=>finish());
  on(window,"orysa:depart",()=>{
    detach();
    window.OrysaTravelRoom={path,account,room,listener,reports,nextBeat,target};
  });
  if(nextBeat)scheduleBeat();
  radio.showSharedMini(true);
  status();
  sync(true);
})();

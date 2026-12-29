// One active, versioned clip. Only the existing room grants access.
(()=>{
  "use strict";
  const query=new URLSearchParams(location.search),peer=query.get("duo"),id=Number(query.get("pair"));
  const feed=document.querySelector(".watch-feed");
  if(!feed||!id||!/^[a-zA-Z0-9_]{3,30}$/.test(peer))return;
  const path="/messages/"+peer+"/together", t=(ua,en)=>document.documentElement.lang==="uk"?ua:en;
  const slides=[...feed.querySelectorAll(".slide:has(video)")];
  const key=s=>s.hasAttribute("data-studio-film")?s.id.slice(12):"post:"+s.id.slice(6);
  const bar=document.createElement("section");
  bar.className="duo-bar";
  document.body.classList.add("duo-active");
  document.body.append(bar);
  const add=(tag,cls,parent=bar)=>{
    const el=document.createElement(tag);el.className=cls;parent.append(el);return el;
  };
  function button(cls,label,icon,fn,parent){
    const el=add("button",cls,parent);
    el.type="button";el.title=label;el.setAttribute("aria-label",label);
    el.innerHTML=icon;el.onclick=fn;return el;
  }
  const glyph=d=>'<svg width="21" height="21" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" fill="none"><path d="'+d+'"/></svg>';
  const infinity=button("duo-ring",t("Керування переглядом","Watch controls"),'<span>∞</span>',()=>{
    if(cameras[1].srcObject)cameras[1].play().catch(()=>{});tools.hidden=!tools.hidden;infinity.setAttribute("aria-expanded",String(!tools.hidden));
  });
  const cameras=[0,1].map(i=>{
    const el=add("video",i?"duo-remote":"duo-self",infinity);
    el.muted=!i;el.autoplay=el.playsInline=true;el.hidden=true;return el;
  });
  const tools=add("div","duo-tools"),note=add("div","duo-note");
  note.setAttribute("role","status");
  let room,slide,video,stamp=0,closed=false,busy=false,scrolling=false,polling=false;
  let notice,settle,timer,launch,tap,failures=0,programmatic=false;
  const tell=msg=>{clearTimeout(notice);note.textContent=msg;notice=setTimeout(()=>note.textContent="",3200);};
  const playIcon=glyph("M6 4l14 8-14 8Z"),pauseIcon=glyph("M9 5v14M15 5v14");
  const play=button("duo-play",t("Відтворення","Playback"),playIcon,toggle,tools);
  const sound=button("duo-sound",t("Звук ролика","Clip sound"),glyph("M3 9h4l5-4v14l-5-4H3ZM16 9l6 6m0-6-6 6"),()=>{
    setSound(!soundOn);
    if(soundOn&&room?.playing)resume();
  },tools);
  let soundOn=false,voice=false;
  function setSound(on){
    soundOn=on;
    if(on)window.OrysaRadio?.pause();
    if(video){
      video.muted=!on;
      // Some mobile browsers only support hardware volume controls.
      try{video.volume=voice ? 0.22 : 1;}catch{}
    }
    sound.setAttribute("aria-pressed",String(soundOn));
    sound.innerHTML=glyph(soundOn?"M3 9h4l5-4v14l-5-4H3ZM16 8Q20 12 16 16M19 5Q26 12 19 19":"M3 9h4l5-4v14l-5-4H3ZM16 9l6 6m0-6-6 6");
  }
  function voiceFocus(active){
    if(active===voice)return;
    voice=active;
    if(active)window.OrysaRadio?.pause();
    // Do not restore loud playback when a call ends unexpectedly.
    setSound(false);
    if(active)tell(t("Голос увімкнено · звук відео за бажанням","Voice on · tap for clip audio"));
  }
  const radioFocus=()=>setSound(false);
  document.addEventListener("orysa:radio-play",radioFocus);
  const cam=button("duo-cam",t("Увімкнути камеру й мікрофон","Enable camera and microphone"),glyph("M3 5h13v14H3ZM16 10l6-4v12l-6-4"),connect,tools);
  const mic=button("duo-mic",t("Мікрофон","Microphone"),glyph("M9 6a3 3 0 1 1 6 0v6a3 3 0 0 1-6 0ZM5 11a7 7 0 0 0 14 0M12 18v3"),()=>{
    for(const track of stream?.getAudioTracks()||[]){
      track.enabled=!track.enabled;mic.setAttribute("aria-pressed",String(track.enabled));
    }
  },tools);
  mic.hidden=true;
  button("duo-exit",t("Вийти з перегляду","Leave shared feed"),glyph("M6 6l12 12M6 18L18 6"),async()=>{
    disconnect();await send("leave");exit();
  },tools);
  function exit(){
    if(closed)return;
    clean();feed.hidden=true;
    location.replace("/messages/"+peer);
  }
  const pos=()=>Math.round(Math.max(0,(video.currentTime-(room.trimStart||0))*1000/(room.speed||1)));
  function toggle(){
    if(!video||!room)return;
    if(room.playing&&video.paused&&!room.startsAt){resume();return;}
    send(room.playing?"pause":"play",{position:pos()});
  }
  function resume(){
    if(closed||document.hidden||!video||!room?.playing)return;
    video.play().catch(()=>{tools.hidden=false;tell(t("Торкніться ▶","Tap play"));});
  }
  function sync(){
    if(!video||!room||document.hidden||closed||scrolling)return;
    clearTimeout(launch);
    const delta=performance.now()-stamp;
    const wait=(room.startsAt||room.now)-room.now-delta;
    const speed=room.speed||1,start=room.trimStart||0;
    const span=Math.min(room.trimEnd||Infinity,video.duration)-start;
    video.playbackRate=speed;
    if(span>0 && Number.isFinite(span)){
      const at=start+((room.position+(room.playing?Math.max(0,-wait):0))*speed/1000)%span;
      if(Math.abs(video.currentTime-at)>(room.playing?.48:.08))video.currentTime=at;
    }
    if(!room.playing||wait>0){
      video.pause();
      if(room.playing)launch=setTimeout(sync,wait+10);
    }else if(video.paused)resume();
  }
  function apply(next,began){
    if(closed)return;
    if(!next||next.id!==id||!next.joined||!next.peerJoined||next.kind!=="clip")return exit();
    if(room&&next.version<room.version)return;
    const fresh=!room||next.clip!==room.clip;
    room=next;stamp=performance.now()-Math.min(450,(performance.now()-began)/2);
    if(fresh){
      video?.pause();
      slide=slides.find(s=>key(s)===room.clip);
      if(!slide){exit();return;}
      video=slide.querySelector("video");
      setSound(soundOn);
      video.playsInline=video.loop=true;
      video.controls=false;
      video.onloadedmetadata=()=>sync();
      video.ontimeupdate=()=>{
        if(room?.trimEnd&&video.currentTime>=room.trimEnd)video.currentTime=room.trimStart||0;
      };
      focus();
    }
    play.innerHTML=room.playing?pauseIcon:playIcon;
    play.setAttribute("aria-pressed",String(room.playing));
    sync();
  }
  function focus(){
    if(!slide)return;
    programmatic=true;
    slide.scrollIntoView({block:"start",behavior:"instant"});
    requestAnimationFrame(()=>requestAnimationFrame(()=>{programmatic=false;}));
  }
  async function send(action,extra={}){
    if(!room||busy||closed)return;
    busy=true;
    const began=performance.now();
    try{
      const data=await postJson(path,{action,id,version:room.version,session:room.session,...extra},AbortSignal.timeout(6000));
      apply(data.together,began);
    }catch{
      focus();tell(t("Оновлюємо перегляд","Refreshing playback"));
    }finally{busy=false;}
  }
  feed.addEventListener("scroll",()=>{
    if(closed||!room||programmatic)return;
    scrolling=true;clearTimeout(settle);
    settle=setTimeout(()=>{
      scrolling=false;
      const middle=feed.getBoundingClientRect().top+feed.clientHeight/2;
      const current=slides.find(s=>{const r=s.getBoundingClientRect();return r.top<=middle&&middle<r.bottom;});
      if(!current||current===slide||busy){focus();sync();return;}
      send("swipe",{clip:key(current)});
    },140);
  },{passive:true});
  feed.addEventListener("click",e=>{
    if(!slide?.contains(e.target)||e.target.closest("a,button,input,.slide-info,.slide-rail"))return;
    clearTimeout(tap);tap=setTimeout(toggle,310);
  });
  feed.addEventListener("dblclick",()=>clearTimeout(tap));
  for(const item of slides)item.addEventListener("watchdoubletap",()=>clearTimeout(tap));

  // Media is opt-in on each device. The remote description is never applied before consent.
  let pc,stream,token="",pending=null,generation=0,heartbeat,limit;
  const camera=(op,nonce,sdp)=>postJson(path,{action:"camera",id,session:room.session,op,token:nonce,sdp},AbortSignal.timeout(6500));
  function disconnect(notify=true){
    generation++;
    voiceFocus(false);
    clearInterval(heartbeat);clearTimeout(limit);
    if(token&&notify)camera("stop",token).catch(()=>{});
    token="";pending=null;
    pc?.close();pc=null;
    stream?.getTracks().forEach(tr=>tr.stop());stream=null;
    for(const el of cameras){el.srcObject=null;el.hidden=true;}
    cam.disabled=false;mic.hidden=true;cam.setAttribute("aria-pressed","false");
    cam.setAttribute("aria-label",cam.title=t("Увімкнути камеру й мікрофон","Enable camera and microphone"));
    infinity.classList.remove("with-camera");
  }
  async function connect(){
    if(pc||stream)return disconnect();
    if(!room||closed||document.hidden)return;
    const mine=++generation,offer=pending;
    cam.disabled=true;
    try{
      const media=await navigator.mediaDevices.getUserMedia({audio:true,video:{width:{ideal:360},height:{ideal:360},facingMode:"user"}});
      if(generation!==mine||closed||document.hidden){media.getTracks().forEach(tr=>tr.stop());return;}
      stream=media;
      voiceFocus(true);
      const wire=pc=window.orysaCallPeer();
      media.getTracks().forEach(tr=>wire.addTrack(tr,media));
      cameras[0].srcObject=media;cameras[0].hidden=false;
      infinity.classList.add("with-camera");
      wire.ontrack=e=>{
        if(wire!==pc||!e.streams.length)return;
        cameras[1].hidden=false;cameras[1].srcObject=e.streams[0];
        cameras[1].play().catch(()=>tell(t("Торкніться ∞ для звуку","Tap ∞ for sound")));
      };
      wire.onconnectionstatechange=()=>{
        if(pc!==wire)return;
        if(wire.connectionState==="connected")clearTimeout(limit);
        if(wire.connectionState==="failed"){disconnect();tell(t("Не вдалося з’єднати камери","Camera connection failed"));}
      };
      const nonce=offer?.token||Array.from(crypto.getRandomValues(new Uint8Array(12)),v=>v.toString(16).padStart(2,"0")).join("");
      if(offer)await wire.setRemoteDescription({type:"offer",sdp:offer.sdp});
      await wire.setLocalDescription(offer?await wire.createAnswer():await wire.createOffer());
      if(wire.iceGatheringState!=="complete")await new Promise(resolve=>{
        wire.onicegatheringstatechange=()=>{if(wire.iceGatheringState==="complete")resolve();};
        setTimeout(resolve,3500);
      });
      if(generation!==mine)return;
      await camera(offer?"answer":"offer",nonce,wire.localDescription.sdp);
      if(generation!==mine){camera("stop",nonce).catch(()=>{});return;}
      token=nonce;connectedAt=performance.now();pending=null;cam.disabled=false;mic.hidden=false;
      mic.setAttribute("aria-pressed","true");cam.setAttribute("aria-pressed","true");
      cam.setAttribute("aria-label",cam.title=t("Вимкнути камери й мікрофон","End camera call"));
      heartbeat=setInterval(()=>camera("ping",nonce).catch(()=>{if(token===nonce)disconnect();}),10000);
      if(wire.connectionState!=="connected")limit=setTimeout(()=>{if(token===nonce)disconnect();},30000);
    }catch{
      if(generation!==mine)return;
      disconnect();tell(t("Камера недоступна. Спробуйте ще раз","Camera unavailable. Try again"));
    }
  }
  async function poll(){
    clearTimeout(timer);
    if(closed||polling||document.hidden)return;
    polling=true;
    const began=performance.now();
    try{
      const response=await fetch(path+"?pair="+id,{cache:"no-store",signal:AbortSignal.timeout(5000)});
      if([401,403,404,423].includes(response.status))return exit();
      if(!response.ok)throw Error();
      const result=await response.json();
      if(closed||document.hidden)return;
      failures=0;
      if(!busy&&!scrolling)apply(result.together,began);
      const call=result.camera;
      if(token&&call?.token!==token&&began>connectedAt)disconnect(false);
      if(!pc&&!cam.disabled){
        if(call?.type==="offer"&&call.sdp){
          if(pending?.token!==call.token){tools.hidden=false;tell(t("Запрошення до відеодзвінка","Video call invitation"));}
          pending=call;
        }else pending=null;
      }else if(pc&&token&&call?.token===token&&call.type==="answer"&&call.sdp&&!pc.remoteDescription){
        await pc.setRemoteDescription({type:"answer",sdp:call.sdp});
      }
    }catch{if(++failures>=3)return exit();}
    finally{polling=false;if(!closed&&!document.hidden)timer=setTimeout(poll,850);}
  }
  let connectedAt=0;
  function clean(){
    document.removeEventListener("orysa:radio-play",radioFocus);
    closed=true;disconnect();video?.pause();
    [settle,timer,launch,tap,notice].forEach(clearTimeout);
  }
  document.addEventListener("visibilitychange",()=>{
    if(document.hidden){disconnect();video?.pause();clearTimeout(timer);}
    else poll();
  });
  document.addEventListener("orysa:chat-locked",exit);
  document.addEventListener("orysa:ring",()=>disconnect());
  window.addEventListener("pagehide",clean);
  window.addEventListener("pageshow",e=>{if(e.persisted)location.reload();});
  window.addEventListener("orysa:depart",clean,{once:true});
  poll();
})();

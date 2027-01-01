// One instance per arena for audio, one per mounted table for controls.
// No session identifiers, input streams or replays leave the device here.
(() => {
  "use strict";
  const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
  // Modal resonances (Hz), audible tail (ms), contact noise and pitch drop.
  // Generate each mono sample only on first use. Nothing streams from a CDN.
  const materials={
    cue:[565,1920,3570,108,.46,.15], ivory:[1880,2860,4170,84,.2,.04],
    cushion:[211,448,945,119,.53,.23], pocket:[134,364,720,180,.64,.35],
    puck:[730,1730,3190,100,.41,.03], rail:[478,1160,2440,111,.37,.08],
    paddle:[613,1400,2630,100,.28,.14], bounce:[899,1835,2420,89,.2,.13],
    leather:[98,203,480,197,.55,.56], glove:[145,320,650,142,.8,.29],
    post:[520,1124,2360,470,.13,.015], timber:[202,361,785,203,.42,.12],
    pulley:[580,890,1330,91,.24,.31], tile:[875,1410,2370,100,.34,.06],
    disc:[390,740,1180,127,.48,.17], pearl:[965,1618,2240,253,.11,.02],
    splash:[208,349,750,263,.86,.37], salvo:[92,172,376,304,.7,.41],
    motor:[124,244,486,223,.33,-.49], shutter:[932,1853,3772,74,.72,.25],
    card:[314,723,1286,116,.94,.14], pencil:[976,1840,2812,137,.97,.1],
    snap:[714,1040,1930,82,.36,.08], soft:[375,498,720,125,.18,.05],
    chime:[660,1320,1976,310,.035,0]
  };
  const contacts={
    pool:["cue","ivory"],tennis:["paddle","bounce"],hockey:["puck","rail"],
    tower:["pulley","timber"],penalty:["leather","glove"],sky:["salvo","splash"],
    duel:["pearl","tile"],four:["disc","tile"],puzzle:["tile","snap"],
    fleet:["salvo","splash"],race:["motor","cushion"],detective:["shutter","snap"],
    durak:["card","card"],deberts:["card","card"],sketch:["pencil","pencil"]
  };
  function audio(){
    const buffers=new Map(),playedAt=new Map();
    function sample(ctx,name){
      if(buffers.has(name))return buffers.get(name);
      const [lo,mid,hi,ms,noise,bend]=materials[name],rate=ctx.sampleRate;
      const clip=ctx.createBuffer(1,Math.ceil(rate*ms/1000),rate);
      const samples=clip.getChannelData(0);
      const sliding=name==="card"||name==="pencil",rumble=name==="splash"||name==="salvo";
      let seed=lo*1193+hi,slow=0,fast=0;
      for(let i=0;i<samples.length;i++){
        const time=i/rate,u=i/samples.length;
        seed=(Math.imul(seed,1664525)+1013904223)>>>0;
        const white=seed/2147483648-1;
        fast+=.56*(white-fast);slow+=.115*(white-slow);
        const strike=sliding?Math.sin(u*Math.PI)**2:Math.exp(-u*(rumble?5:22));
        const texture=(rumble?slow*2.7:fast-slow)*strike;
        const phase=2*Math.PI*time*(1-bend*u*.5);
        const modes=.6*Math.sin(lo*phase)+.29*Math.sin(mid*phase)*Math.exp(-u*3)
          +.19*Math.sin(hi*phase)*Math.exp(-u*7);
        const fade=Math.min(1,time*2200,(samples.length-i-1)/48);
        samples[i]=fade*((1-noise)*modes*Math.exp(-u*5.8)+noise*texture);
      }
      buffers.set(name,clip);return clip;
    }
    function sound(ctx,game,kind,intensity=.8,pan=0){
      const now=ctx.currentTime;
      const force=Number.isFinite(intensity)?Math.max(0,Math.min(1,intensity)):.8;
      if(!force||now-(playedAt.get(kind)??-1)<.027)return;
      playedAt.set(kind,now);
      const play=(name,level=1,delay=0,rate=1)=>{
        const src=ctx.createBufferSource(),gain=ctx.createGain();
        src.buffer=sample(ctx,name);
        src.playbackRate.value=rate*(.95+force*.06);
        gain.gain.value=level*(.12+.39*force);
        src.connect(gain);
        // Leave the centre channel intact for mono phones and older WebViews.
        if(Number.isFinite(pan)&&Math.abs(pan)>.025&&typeof ctx.createStereoPanner==="function"){
          const balance=ctx.createStereoPanner();
          balance.pan.value=clamp(pan,-1,1)*.72;
          gain.connect(balance).connect(ctx.destination);
        }else gain.connect(ctx.destination);
        src.start(now+delay);
      };
      const pair=contacts[game]||["snap","soft"];
      if(kind==="goal"||kind==="miss"){
        if(game==="pool"){play("pocket");play("ivory",.51,.048,.82);}
        if(game==="tower")play("timber");
        if(kind==="goal"){
          play("chime",.34,.035);play("chime",.29,.115,1.5);
        }else play("soft",.56,.025,.73);
      }else if(kind==="rail"||kind==="post"){
        play(kind==="rail"&&game==="pool"?"cushion":kind);
      }else{
        const name=kind==="preview"?"soft":pair[kind==="strike"?0:1];
        play(name,1,0,game==="deberts"?.86:1);
        if(name==="puck")play("rail",.26,.009,.64);
        if(name==="paddle")play("timber",.25,.005,1.36);
        if(name==="cue")play("timber",.24,.007,1.15);
        if(name==="card")play("snap",.33,.074);
        if(name==="timber")play("timber",.28,.061,.84);
        if(name==="shutter")play("shutter",.45,.051,.74);
      }
      if(kind==="strike"||kind==="goal"){
        if(typeof window!=="undefined" && window.orysaHaptic) window.orysaHaptic(kind);
        else if(typeof document!=="undefined" && !document.hidden &&
          document.documentElement.dataset.fluid!=="off" && !matchMedia("(prefers-reduced-motion: reduce)").matches)
          navigator.vibrate?.(kind==="goal"?20:9);
      }
    }
    return {play:sound,reset(){buffers.clear();playedAt.clear();}};
  }

  // Integrate the previous speed before switching. A slow-motion tap must
  // not rewind a shot or fire an old sound a second time.
  function clock(start,rate=1){
    let last=start,value=0;
    function elapsed(now){
      if(now>last){value+=(now-last)*rate;last=now;}
      return value;
    }
    return {elapsed,rate:()=>rate,
      set(now,next){elapsed(now);rate=next;},
      seek(now,position){last=now;value=position;}
    };
  }

  // Retain only the visible geometry of the last rally, never video pixels.
  // The record is bounded on 120 Hz displays and cleared across reconnects.
  function recording(){
    const frames=[];
    function clear(){frames.length=0;}
    function record(at,pose,force=false){
      if(!Number.isFinite(at))return;
      const prev=frames.at(-1);
      if(prev&&at<prev.at)return;
      if(prev&&at-prev.at<15&&!force)return;
      if(prev&&prev.at===at)frames.pop();
      const {ball,players,twist,flash,spin,scores,limit,reduced}=pose;
      frames.push({at,pose:{ball,players,twist,flash,spin,scores,limit,reduced,tail:[]}});
      while(frames.length>360||at-frames[0].at>5400)frames.shift();
    }
    function finish(at,ball,scores){
      const prior=frames.at(-1);
      if(!prior||at-prior.at>260)return clear();
      record(at,{...prior.pose,ball,scores,flash:null},true);
    }
    const duration=()=>frames.length?frames.at(-1).at-frames[0].at:0;
    function read(position){
      if(!frames.length)return null;
      let lo=0,hi=frames.length-1;
      const at=frames[0].at+clamp(position,0,duration());
      while(lo<hi){
        const mid=(lo+hi+1)>>1;
        if(frames[mid].at<=at)lo=mid;else hi=mid-1;
      }
      const a=frames[lo],b=frames[lo+1];
      if(!b)return {...a.pose,time:at};
      const f=(at-a.at)/(b.at-a.at);
      const blend=(v,w)=>v.map((x,i)=>x+(w[i]-x)*f);
      const u=a.pose,v=b.pose,delta=v.twist-u.twist;
      return {...u,time:at,ball:blend(u.ball,v.ball),
        twist:u.twist+Math.atan2(Math.sin(delta),Math.cos(delta))*f,
        players:u.players.map((p,i)=>blend(p,v.players[i]))};
    }
    return {clear,record,finish,read,duration};
  }

  function mount(stage,{game,t,bar}){
    const pool=game==="pool",tape=recording();
    let timer,observer,raf=0,closed=false,owner=null,onStop;
    const events=new AbortController();
    const listen=(el,type,handler,options={})=>el.addEventListener(type,handler,{...options,signal:events.signal});
    // The table, tip and strength slider share one active pointer. Don't let
    // a stray second thumb submit a shot while the first is still aiming.
    function guard(e){
      if(e.pointerType!=="touch")return;
      if(!e.isPrimary||(owner!==null&&owner!==e.pointerId)){
        e.preventDefault();e.stopImmediatePropagation();return;
      }
      if(e.type==="pointerdown")owner=e.pointerId;
      if(e.type==="pointerup"||e.type==="pointercancel")owner=null;
    }
    for(const type of ["pointerdown","pointermove","pointerup","pointercancel"])
      listen(stage,type,guard,{capture:true,passive:false});
    listen(stage,"click",e=>{
      if(e.pointerType==="touch"&&owner!==null&&e.pointerId!==owner){
        e.preventDefault();e.stopImmediatePropagation();
      }
    },{capture:true});
    const release=e=>{if(e.pointerId===owner)owner=null;};
    listen(window,"pointerup",release);
    listen(window,"pointercancel",release);
    listen(window,"blur",()=>{owner=null;});
    function element(parent,tag,cls,txt=""){
      const el=document.createElement(tag);
      el.className=cls;
      if(tag==="button")el.type="button";
      el.textContent=txt;parent.append(el);return el;
    }
    const speed=element(bar,"button","sport-rate");
    speed.hidden=true;
    const syncRate=()=>{
      const slow=timer?.rate()===.5;
      speed.textContent=slow?"½×":"1×";
      speed.setAttribute("aria-pressed",String(slow));
      speed.setAttribute("aria-label",slow?t("Звичайна швидкість","Normal speed"):t("Сповільнити вдвічі","Half speed"));
    };
    speed.onclick=()=>{
      if(!timer||closed)return;
      timer.set(performance.now(),timer.rate()===1?.5:1);
      syncRate();
    };
    function replaying(show){
      if(closed)return;
      speed.hidden=!show;
      if(show)syncRate();
      else {timer=null;onStop?.();onStop=null;}
    }
    function playClock(begin){timer=clock(begin);return timer;}
    // The solo turn scheduler is the only waiter. Release it even if
    // navigation removes the playing canvas before its last frame.
    function settled(){
      if(!timer||closed)return;
      return new Promise(resolve=>{onStop=resolve;});
    }

    function offerReplay(){
      if(closed||pool||tape.duration()<350||!stage.isConnected)return;
      const result=stage.querySelector(".sport-result");
      if(!result)return;
      const open=element(result,"button","sport-review",t("Повтор останнього очка","Replay last point"));
      const overlay=element(stage,"section","sport-film");
      overlay.hidden=true;
      const view=element(overlay,"div","live-sport rally-game");
      view.dataset.game=game;
      const host=element(view,"div","live-court rally-host");
      const rail=element(overlay,"div","sport-controls");
      const run=element(rail,"button","sport-pause");
      const seek=element(rail,"input","sport-timeline");
      seek.type="range";seek.min="0";seek.max=String(tape.duration());seek.step="1";
      seek.setAttribute("aria-label",t("Момент розіграшу","Rally position"));
      rail.append(speed);
      const exit=element(rail,"button","sport-close",t("Готово","Done"));
      let court,playing=false,position=0;
      function label(){
        run.textContent=playing?t("Пауза","Pause"):position>=tape.duration()?t("Ще раз","Again"):t("Далі","Play");
      }
      function draw(){
        if(!court||closed||overlay.hidden||!stage.isConnected)return;
        const frame=tape.read(position);
        if(frame)court.paint(frame);
        seek.value=String(position);
        seek.setAttribute("aria-valuetext",(position/1000).toFixed(1)+t(" с"," s"));
      }
      function size(){
        const w=view.clientWidth,h=view.clientHeight;
        if(!w||!h||closed||overlay.hidden)return;
        const wide=w>h*1.22;
        view.classList.toggle("live-wide",wide);
        host.style.width=(wide?h:w)+"px";host.style.height=(wide?w:h)+"px";
        if(court.size(wide?h:w,wide?w:h))draw();
      }
      function pause(){
        playing=false;cancelAnimationFrame(raf);raf=0;label();
      }
      function step(now){
        raf=0;
        if(!playing||closed||!stage.isConnected||overlay.hidden||document.hidden)return pause();
        position=Math.min(timer.elapsed(now),tape.duration());draw();
        if(position>=tape.duration())pause();
        else raf=requestAnimationFrame(step);
      }
      function resume(){
        if(position>=tape.duration())position=0;
        timer.seek(performance.now(),position);playing=true;label();
        if(!raf)raf=requestAnimationFrame(step);
      }
      open.onclick=()=>{
        if(closed)return;
        result.hidden=true;overlay.hidden=false;
        if(!court){
          court=window.OrysaRally.surface(host,game==="hockey",true,stage.dataset.skin);
          observer=new ResizeObserver(size);observer.observe(view);
        }
        position=0;timer=clock(performance.now(),.5);replaying(true);
        size();resume();run.focus({preventScroll:true});
      };
      run.onclick=()=>playing?pause():resume();
      seek.oninput=()=>{position=+seek.value;pause();draw();};
      exit.onclick=()=>{
        pause();replaying(false);overlay.hidden=true;result.hidden=false;
        open.focus({preventScroll:true});
      };
      listen(document,"visibilitychange",()=>{if(document.hidden)pause();});
    }
    function destroy(){
      if(closed)return;
      closed=true;events.abort();observer?.disconnect();cancelAnimationFrame(raf);
      speed.remove();tape.clear();timer=null;onStop?.();onStop=null;
    }
    return {clock:playClock,settled,replaying,offerReplay,record:tape.record,
      finish:tape.finish,clear:tape.clear,destroy};
  }
  // Cosmetic club wins are local to this account, device and sport.
  // Save each tier separately so two tabs cannot erase each other's wins.
  const club=(()=>{
    const levels=["rookie","club","master"], skins=["classic","aurora","solar"];
    const wins=new Set(), choices=new Map();
    const levelName=(level,t)=>({
      rookie:t("Новачок","Rookie"),club:t("Клуб","Club"),master:t("Майстер","Master")
    })[level];
    const skinName=(skin,t)=>({
      classic:t("Класика","Classic"),aurora:t("Сяйво","Aurora"),solar:t("Зеніт","Zenith")
    })[skin];
    function storage(game){
      const id=document.querySelector("[data-cat-user]")?.dataset.catUser;
      const prefix="orysa:club:1:"+id+":"+game+":";
      function read(key){
        try{if(id)return localStorage.getItem(prefix+key);}catch{}
        return null;
      }
      function save(key,value){
        try{if(id)localStorage.setItem(prefix+key,value);}catch{}
      }
      function won(level){
        return wins.has(prefix+level)||read(level)==="1";
      }
      const count=()=>levels.filter(won).length;
      const unlocked=skin=>skin==="classic"||skin==="aurora"&&count()>=1||skin==="solar"&&count()===3;
      function prefs(){
        let pref=choices.get(prefix);
        try{pref=JSON.parse(read("prefs"))||pref;}catch{}
        const level=levels.includes(pref?.level)?pref.level:"club";
        return {level,longSet:game==="tennis"&&pref?.longSet===true,
          skin:unlocked(pref?.skin)?pref.skin:"classic"};
      }
      function choose(patch){
        const next={...prefs(),...patch};
        choices.set(prefix,next);
        save("prefs",JSON.stringify(next));
      }
      function mark(level){
        wins.add(prefix+level);save(level,"1");
      }
      return {prefs,choose,unlocked,won,count,mark};
    }
    function icon(which){
      const paths={
        lock:'<rect x="5" y="10" width="14" height="11" rx="3"/><path d="M8 10V7a4 4 0 1 1 8 0v3m-4 4v3"/>',
        check:'<path d="m5 12 4.5 4.5L19 7"/>',
        cup:'<path d="M6 4h12v4c0 4-2.5 7-6 7s-6-3-6-7V4Zm0 2H2c0 4 2 6 5.2 6M18 6h4c0 4-2 6-5.2 6M12 15v4m-5 2h10m-7-2h4"/>'
      };
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+paths[which]+'</svg>';
    }
    function menu({body,game,el,t,canInvite}){
      const data=storage(game),options=data.prefs(),hockey=game==="hockey";
      const root=el(body,"section","club-menu");
      root.dataset.game=game;
      const header=el(root,"div","club-head");
      el(header,"span","club-cup").innerHTML=icon("cup");
      el(header,"strong","",t("Кубок клубу","Club cup"));
      const progress=el(header,"span","club-progress",data.count()+" / 3");
      progress.setAttribute("aria-label",t("Перемоги на різних рівнях","Levels won")+" "+progress.textContent);
      const hero=el(root,"div","club-hero");
      const scene=el(hero,"div","club-scene");
      const badge=el(hero,"span","club-tag");
      const group=(name,cls)=>{
        const row=el(root,"div","club-row "+cls);
        row.setAttribute("role","group");row.setAttribute("aria-label",name);
        return row;
      };
      const finishes=group(t("Оформлення столу","Court finish"),"club-skins");
      const reward=el(root,"div","club-reward");
      reward.setAttribute("aria-live","polite");
      // Render one still with the actual match meshes. No observer, clock or
      // idle animation survives closing the picker.
      function preview(skin){
        root.dataset.preview=skin;
        scene.replaceChildren();
        if(window.Orysa3D&&window.OrysaRally){
          const model=window.OrysaRally.surface(scene,hockey,true,skin);
          if(model.size(324,268))model.paint({players:[[-1.16,3.45,1,.22,1],[1.18,-3.8,-1,.12,-1]],
            ball:[.63,.89,hockey ? .176 : 1.12],twist:.45,spin:0,tail:[],scores:[0,0],time:0,reduced:true});
        }
        const usable=data.unlocked(skin);
        if(usable){options.skin=skin;data.choose({skin});}
        for(const item of finishes.children){
          item.setAttribute("aria-pressed",String(item.dataset.skin===options.skin));
          item.classList.toggle("club-peek",item.dataset.skin===skin&&!usable);
        }
        badge.textContent=(usable?skinName(skin,t):t("Перегляд","Preview"))+(hockey?t(" · до 5"," · to 5"):"");
        reward.textContent=!usable?
          (skin==="solar"?t("Виграй на 3 рівнях.","Win on all three levels."):
            t("Виграй матч.","Win your first match."))+" "+t("У грі — ","Playing on ")+skinName(options.skin,t)+".":
          data.count()===0?t("Перша перемога відкриє стіл «Сяйво».","Win a match to unlock Aurora."):
          data.count()<3?t("Переможи на всіх рівнях, щоб відкрити «Зеніт».","Win on every level to unlock Zenith."):
          t("Кубок твій. Усі столи відкриті.","Cup won. All courts are yours.");
      }
      for(const skin of skins){
        const button=el(finishes,"button","club-skin");
        button.dataset.skin=skin;
        el(button,"i","");el(button,"span","",skinName(skin,t));
        if(!data.unlocked(skin)){
          button.innerHTML+=icon("lock");
          button.setAttribute("aria-label",skinName(skin,t)+t(" · закрито, переглянути"," · locked, preview"));
        }
        button.onclick=()=>preview(skin);
      }
      preview(options.skin);
      el(root,"div","club-label",t("Суперник у соло","Solo opponent"));
      const rivals=group(t("Складність","Difficulty"),"club-rivals");
      const tip=el(root,"div","club-hint");
      const hints=hockey?[
        t("Бот реагує повільніше. Тренуй прямі удари.","A slower guard. Practise direct shots."),
        t("Бот захищає центр. Спробуй удар від борту.","The bot guards centre. Try a bank shot."),
        t("Бот читає рикошети. Змінюй темп атаки.","The bot reads banks. Vary your pace.")]:[
        t("Веди ракетку до позначки відскоку.","More room to practise. Move to the marker."),
        t("Змахуй убік, щоб закрутити м’яч.","Sweep sideways to add spin."),
        t("Бот читає обертання. Змінюй фланг.","The bot reads spin. Alternate sides.")];
      function selectLevel(level){
        options.level=level;
        for(const item of rivals.children)item.setAttribute("aria-pressed",String(item.dataset.level===level));
        tip.textContent=hints[levels.indexOf(level)];
      }
      for(const level of levels){
        const btn=el(rivals,"button","club-tier",levelName(level,t));
        btn.dataset.level=level;
        if(data.won(level)){
          btn.innerHTML+=icon("cup");
          btn.setAttribute("aria-label",levelName(level,t)+t(" · пройдено"," · won"));
        }
        btn.onclick=()=>selectLevel(level);
      }
      selectLevel(options.level);
      if(!hockey){
        const formats=group(t("Тривалість матчу","Match length"),"club-format");
        const fast=el(formats,"button","",t("Швидка · 5","Quick · 5"));
        const full=el(formats,"button","",t("Сет · 11","Set · 11"));
        const rules=el(root,"div","club-format-note");
        function format(longSet){
          options.longSet=longSet;
          fast.setAttribute("aria-pressed",String(!longSet));
          full.setAttribute("aria-pressed",String(longSet));
          rules.textContent=longSet?t("За 10–10 потрібна перевага у 2 очки.","At 10–10, win by two."):"";
          rules.hidden=!longSet;
        }
        fast.onclick=()=>format(false);full.onclick=()=>format(true);
        format(options.longSet);
      }
      if(canInvite)el(root,"div","club-format-note",t("З другом граємо до 5.","Play a friend to 5."));
      return ()=>{
        const {level,longSet}=options;
        data.choose({level,longSet});
        return {level,longSet};
      };
    }
    function finish(stage,game,frame,me,t){
      const group=stage.querySelector(".sport-result");
      if(!group||!frame.done||!levels.includes(frame.level))return;
      const data=storage(game);
      const before=data.count();
      if(frame.winner===me)data.mark(frame.level);
      const n=data.count(),fresh=n>before;
      const line=document.createElement("div");
      line.className="club-summary";
      line.innerHTML=icon("cup");
      line.append(levelName(frame.level,t)+" · "+n+" / 3");
      group.prepend(line);
      const note=document.createElement("div");
      note.className="club-next";
      const missing=levels.find(level=>!data.won(level));
      const next=missing?t("Далі — ","Next up · ")+levelName(missing,t):t("Кубок клубу здобуто","Club cup complete");
      if(fresh&&(n===1||n===3)){
        const skin=n===1?"aurora":"solar";
        const equip=document.createElement("button");
        equip.type="button";equip.className="club-equip";equip.dataset.skin=skin;
        equip.textContent=t("Обрати стіл «","Equip “")+skinName(skin,t)+t("»","”");
        equip.onclick=()=>{
          data.choose({skin});equip.disabled=true;
          equip.textContent=t("Обрано для наступної гри","Equipped for next match");
        };
        note.textContent=n===3?next:t("Новий стіл за першу перемогу","New court for your first win");
        group.append(note,equip);
      }else{
        note.textContent=next;group.append(note);
      }
    }
    return {levelName,menu,finish,equipped:game=>storage(game).prefs().skin};
  })();
  window.OrysaSports=Object.freeze({club,audio,clock,recording,mount});
})();

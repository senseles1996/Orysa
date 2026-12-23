// One view per private thread. The message and the expanded stage share one
// authenticated board revision. No persistent device state or second poller.
(() => {
  "use strict";
  const games=window.OrysaBoards;
  const box=document.querySelector(".direct-chat .conversation[data-poll-user]");
  if(!games||!box)return;
  const t=(uk,en)=>document.documentElement.lang==="uk"?uk:en;
  const peer=document.querySelector(".conversation-head .author-name")?.textContent.trim()||"@"+box.dataset.pollUser;
  const rules={
    pool:t("Прицілься, вибери силу й бий. Забий чотири з семи куль. Якщо в лузу падає біла, забиті кольорові кулі за цей удар дістануться супернику.","Aim, set the power and shoot. Pot four of seven balls. On a scratch, your opponent gets the colours pocketed on that shot."),
    hockey:t("Наведи шайбу пальцем. Обери прямий удар або рикошет і влуч у зелену зону. П’ять поділок тиску або невдалий прийом суперника дають гол. Гра до трьох.","Aim the puck. Pick a straight or bank shot and time it in the green zone. Five pressure marks or a missed return mean a goal. First to three."),
    tennis:t("Обери напрямок і обертання. Натисни або проведи вгору, коли позначка в зеленій зоні. Набери п’ять поділок тиску або змусь суперника помилитися на прийомі. Гра до трьох очок.","Set aim and spin. Tap or swipe up in the green zone. Earn five pressure marks or force a missed return to score. First to three points."),
    tower:t("По черзі опускайте поверхи з крана. Врахуй інерцію та баланс верхніх поверхів. Точний центр дає 3 очки, близько до центру — 2, стійкий край — 1. За обвал — 0. У кожного шість спроб.","Take turns releasing floors. Allow for inertia and the weight of the upper floors. Score 3 at centre, 2 nearby, 1 for a stable edge, 0 for collapse. Six drops each."),
    penalty:t("Торкнись воріт і підтвердь удар або стрибок. Обидва вибори приховані до розіграшу. По п’ять ударів, далі — до переваги після рівної кількості спроб.","Tap the goal to aim a shot or a dive. Choices stay secret until both commit. Five shots each, then sudden death after equal attempts.")
  };
  const icons={
    back:'M16 5l-7 7 7 7',expand:'M4 10V4h6m4 0h6v6M4 14v6h6m4 0h6v-6',
    mute:'M4 9h4l5-4v14l-5-4H4zM17 10l5 5m0-5l-5 5',
    sound:'M4 9h4l5-4v14l-5-4H4zM16 9a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12',
    help:'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M9.5 9a2.5 2.5 0 1 1 4 2c-1 .6-1.5 1-1.5 2m0 3v.1'
  };
  function add(root,tag,cls,text=""){
    const n=document.createElement(tag);
    n.className=cls;
    if(tag==="button")n.type="button";
    n.textContent=text;root.append(n);return n;
  }
  function glyph(b,key,title){
    b.setAttribute("aria-label",title);b.title=title;
    b.innerHTML='<svg width="22" height="22" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="'+icons[key]+'"/></svg>';
  }
  const modal=add(document.body,"dialog","arena-room");
  modal.setAttribute("aria-labelledby","arena-title");
  const head=add(modal,"div","arena-head");
  const back=add(head,"button","arena-icon arena-back");
  glyph(back,"back",t("Повернутися в чат","Back to chat"));
  const title=add(head,"h2","arena-title");
  title.id="arena-title";
  const audio=add(head,"button","arena-icon arena-audio");
  const help=add(head,"button","arena-icon arena-help");
  glyph(help,"help",t("Правила гри","How to play"));
  const bar=add(modal,"div","arena-strip");
  function player(name,src,cls){
    const person=add(bar,"div","arena-person "+cls);
    const circle=add(person,"span","arena-photo",Array.from(name)[0].toUpperCase());
    circle.setAttribute("aria-hidden","true");
    if(src){
      const photo=add(circle,"img","");
      photo.alt="";photo.onerror=()=>photo.remove();photo.src=src;
    }
    add(person,"b","",name);
    return person;
  }
  const self=player(t("Ти","You"),box.dataset.selfPhoto,"arena-me");
  const score=add(bar,"strong","arena-score");
  const other=player(peer,document.querySelector(".conversation-head .chat-portrait img")?.getAttribute("src"),"arena-peer");
  const status=add(bar,"span","arena-status");
  status.setAttribute("aria-live","polite");
  const again=add(bar,"button","arena-again",t("Реванш","Rematch"));
  const info=add(modal,"div","arena-instructions");
  const note=add(modal,"div","arena-error");
  note.setAttribute("role","alert");
  let current=null,queued=null,ctx=null,enabled=false;
  const mute=()=>{
    glyph(audio,enabled?"sound":"mute",enabled?t("Вимкнути звуки","Mute sounds"):t("Увімкнути звуки","Enable sounds"));
    audio.setAttribute("aria-pressed",String(enabled));
  };
  mute();
  function sound(kind){
    if(!ctx||!enabled||document.hidden||!modal.open||ctx.state!=="running")return;
    const target=ctx;
    const play=(a,b,d,start,vol,wave)=>{
      const osc=target.createOscillator(),gain=target.createGain(),time=target.currentTime+start;
      osc.type=wave;osc.frequency.setValueAtTime(a,time);osc.frequency.exponentialRampToValueAtTime(b,time+d);
      gain.gain.setValueAtTime(.0001,time);gain.gain.exponentialRampToValueAtTime(vol,time+.004);
      gain.gain.exponentialRampToValueAtTime(.0001,time+d);
      osc.connect(gain).connect(target.destination);osc.start(time);osc.stop(time+d+.01);
    };
    if(kind==="goal"){
      [493.88,622.25,739.99].forEach((f,i)=>play(f,f,.32,i*.074,.085,"sine"));
    }else if(kind==="miss")play(228,76,.32,0,.095,"triangle");
    else {
      const tone=kind==="strike"?410:214;
      play(tone,64,.12,0,.19,"sine");play(tone*5,tone,.055,0,.042,"triangle");
    }
    if(kind!=="bump"&&!matchMedia("(prefers-reduced-motion: reduce)").matches)navigator.vibrate?.(kind==="goal"?20:9);
  }
  audio.onclick=async()=>{
    try{
      if(enabled){enabled=false;mute();return;}
      const Audio=window.AudioContext||window.webkitAudioContext;
      if(!Audio)throw new Error();
      ctx??=new Audio();
      const device=ctx;
      await device.resume();
      if(ctx!==device||!modal.open)return;
      enabled=true;mute();sound("bump");
    }catch{note.textContent=t("Звук недоступний","Audio unavailable");}
  };
  function hints(show){
    info.hidden=!show;
    help.setAttribute("aria-expanded",String(show));
  }
  help.onclick=()=>hints(info.hidden);
  function leave(){
    const entry=current;
    current=null;
    if(entry){
      if(!entry.full && entry.panel.isConnected){
        entry.panel.insertBefore(entry.body,entry.panel.querySelector(".ob-note"));
        entry.body.hidden=entry.panel.classList.contains("ob-folded");
      }
      entry.stage.remove();
    }
    if(modal.open)modal.close();
    if(ctx){ctx.close().catch(()=>{});ctx=null;}
    enabled=false;mute();
    if(entry?.launch.isConnected)entry.launch.focus({preventScroll:true});
  }
  modal.oncancel=e=>{e.preventDefault();leave();};
  modal.onclose=()=>{if(!modal.open&&current)leave();};
  back.onclick=leave;
  again.onclick=()=>{
    const game=current?.s.game;
    leave();
    if(game)games.restart?.(game);
  };
  function show(entry){
    const {s,panel,body,label,ready,summary,move,full}=entry;
    if(!modal.isConnected||!panel.isConnected||(document.hidden&&!current))return;
    if(current?.s.id!==s.id && current)leave();
    const previous=current;
    previous?.stage.remove();
    current=entry;
    modal.dataset.game=s.game;modal.dataset.revision=String(s.revision);
    modal.dataset.mid=String(s.id);modal.dataset.status=s.status;
    title.textContent=label[0];
    title.title=label[0];
    help.hidden=audio.hidden=!full;
    hints(!!previous&&!info.hidden);info.textContent=rules[s.game]||"";
    note.textContent="";
    const b=s.board;
    const scores=b.scores||b.score;
    score.textContent=Array.isArray(scores)?scores[s.me]+" : "+scores[1-s.me]:
      s.game==="sketch"?b.lines.length+" / 24":
      s.game==="detective"?(b.trail.length+" / 3"):
      s.game==="durak"?b.hand.length+" : "+b.count:
      s.game==="fleet"?b.ownLeft+" : "+b.enemyLeft:"•";
    status.textContent=summary;
    self.classList.toggle("arena-lit",ready);
    other.classList.toggle("arena-lit",s.status==="active"&&!ready);
    again.hidden=s.status!=="complete";
    if(!modal.open){
      document.activeElement?.blur();
      modal.showModal();
      back.focus({preventScroll:true});
    }
    const stage=entry.stage=add(modal,"div",full?"arena-stage":"arena-classic ob-panel");
    stage.dataset.game=s.game;
    if(!full)stage.setAttribute("aria-label",label[0]);
    stage.dataset.status=s.status;
    if(full){
      stage.sound=kind=>{if(stage.isConnected)sound(kind);};
      games[s.game](stage,s,move,t);
    }else{
      // Opening a folded drawing must run its lazy first render as well.
      if(body.hidden)panel.querySelector(".ob-fold").click();
      stage.append(body);
    }
  }
  function bind(entry){
    const {s,panel,body,full}=entry;
    const launch=entry.launch=add(full?body:panel.querySelector(".ob-head"),"button",full?"ob-open arena-card":"ob-open arena-expand");
    if(full){
      const art=add(launch,"span","arena-thumb");
      art.dataset.activityArt=s.game;
      window.Orysa3D?.miniature(art,s.game);
      const middle=add(launch,"span","arena-copy");
      add(middle,"strong","",s.status==="complete"?t("Переглянути","View result"):t("Грати","Play"));
      add(middle,"small","",s.board.scores[s.me]+" : "+s.board.scores[1-s.me]+"  ·  "+entry.label[1]);
      glyph(add(launch,"span","arena-chev"),"expand",t("Розгорнути","Expand"));
    }else{
      glyph(launch,"expand",t("На весь екран","Full screen"));
      panel.querySelector(".ob-fold").after(launch);
    }
    launch.onclick=()=>show(entry);
    if(current?.s.id===s.id||queued===s.id){
      queued=null;
      if(!document.hidden||current?.s.id===s.id)show(entry);
    }
  }
  games.arena={rules,bind,
    expect(id){
      queued=id;
      const button=box.querySelector("#msg-"+id+" .ob-open");
      if(button){queued=null;button.click();}
    },
    error(id,message){if(current?.s.id===id)note.textContent=message;},
    close(id){
      if(queued===id)queued=null;
      if(current?.s.id===id)leave();
    },
    clear(){queued=null;leave();modal.remove();}
  };
})();

// One view per private thread. The message and the expanded stage share one
// authenticated board revision. Only local cosmetic progress is persisted.
(() => {
  "use strict";
  const games=window.OrysaBoards;
  const box=document.querySelector(".direct-chat .conversation[data-poll-user], [data-practice-hall]");
  if(!games||!box)return;
  const t=(uk,en)=>document.documentElement.lang==="uk"?uk:en;
  const peer=document.querySelector(".conversation-head .author-name")?.textContent.trim()||"@"+box.dataset.pollUser;
  // Local cosmetic trophies only. No wallet or server inventory mutations.
  const owner=document.querySelector("[data-cat-user]")?.dataset.catUser;
  const medals=new Map();
  const medalKey=game=>"orysa:arcade:medal:1:"+owner+":"+game;
  function best(game){
    let rank=medals.get(game)||0;
    try{
      const old=owner&&Number(localStorage.getItem(medalKey(game)));
      if(Number.isInteger(old)&&old>rank&&old<=3)rank=old;
    }catch{}
    return rank;
  }
  const ranks=["",t("Бронза","Bronze"),t("Срібло","Silver"),t("Золото","Gold")];
  // Each threshold describes a single finished game. Better results can
  // unlock multiple tiers at once, without accumulating replayed snapshots.
  function challenge(game,b={},me=0){
    const score=b.scores||b.score||[0,0], margin=score[me]-score[1-me];
    const win=b.winner===me;
    const lead=(silver,gold)=>[margin,[1,silver,gold],
      t("Переможи","Win"),t("Переможи з перевагою від ","Win by at least ")+silver,
      t("Переможи з перевагою від ","Win by at least ")+gold];
    switch(game){
      case "hockey":return lead(2,4);
      case "tennis":return lead(3,5);
      case "duel":return lead(30,100);
      case "four":return [win?1+Number(b.moves<=15)+Number(b.moves<=10):0,[1,2,3],
        t("Збери чотири в ряд","Connect four discs"),
        t("Переможи за 15 своїх ходів або менше","Win within 15 of your moves"),
        t("Переможи за 10 своїх ходів або менше","Win within 10 of your moves")];
      case "pool":{
        if(b.mode==="nine")return [win?Math.max(1,3-(b.fouls?.[me]||0)):0,[1,2,3],
          t("Переможи","Win"),t("Виграй із максимум одним фолом","Win with at most one foul"),t("Виграй без фолів","Win without fouls")];
        const spec=lead(2,4);
        if(b.mode==="eight")spec[0]=win?Math.max(1,margin):0;
        return spec;
      }
      case "penalty":return lead(2,3);
      case "race":return lead(3,6);
      case "deberts":return lead(20,50);
      case "tower":return [score[me],[12,24,33],...[12,24,33].map(n=>n+t(" очок за 12 спроб"," points in 12 drops"))];
      case "fleet":return [win?1+b.ownLeft:0,[1,3,5],t("Потопи флот","Sink the fleet"),
        t("Переможи з двома кораблями або більше","Win with at least two ships"),t("Збережи всі чотири кораблі","Win with all four ships")];
      case "durak":return [win?b.count:0,[1,3,5],t("Виграй партію","Win a hand"),
        t("Залиш супернику 3+ карти","Leave 3+ cards"),t("Залиш супернику 5+ карт","Leave 5+ cards")];
      case "detective":return [b.lives,[1,2,3],t("Розкрий справу","Solve the case"),
        t("Збережи два життя","Keep two lives"),t("Без помилок","Make no mistakes")];
      case "sky":return [win?score[me]:0,[1,100,200],t("Переможи","Win"),
        t("Переможи зі 100+ енергії","Win with 100+ energy"),t("Переможи з 200+ енергії","Win with 200+ energy")];
      case "puzzle":return [b.tiles?.length,[9,30,50],...[9,30,50].map(n=>t("Збери пазл із ","Solve a puzzle with ")+n+t("+ частин","+ pieces"))];
      case "sketch":{
        const zones=new Set();
        for(const [,line] of b.lines||[])for(let i=0;i<line.length;i+=2)
          zones.add((line[i]>>6)+4*(line[i+1]>>6));
        return [zones.size,[1,8,14],t("Заверши малюнок","Finish the drawing"),
          t("Заповни 8 із 16 зон","Draw in 8 of 16 zones"),t("Заповни 14 із 16 зон","Draw in 14 of 16 zones")];
      }
      case "catapult":return [b.cleared,[1,20,60],...[1,20,60].map(n=>t("Пройди рівнів · ","Levels cleared · ")+n)];
    }
  }
  function goal(game,mode){
    const spec=challenge(game,{mode});
    if(!spec)return "";
    const rank=best(game);
    return (rank?ranks[rank]+" · ":"")+(rank===3?t("Усі три рівні пройдено","All three tiers cleared"):
      ranks[rank+1]+" — "+spec[rank+2]);
  }
  function trophy(game,b,me){
    const spec=challenge(game,b,me);
    if(!spec)return;
    const rank=spec[1].filter(n=>spec[0]>=n).length;
    if(!rank||rank<=best(game))return;
    medals.set(game,rank);
    try{if(owner)localStorage.setItem(medalKey(game),String(rank));}catch{}
    games.refreshCollection?.();
    const color=["","#e69161","#c9e7ff","#ffcf59"][rank];
    const badge=add(modal,"div","arena-medal");
    badge.setAttribute("role","status");
    const canvas=add(badge,"canvas","");
    canvas.setAttribute("aria-hidden","true");
    add(badge,"strong","",ranks[rank]);
    badge.style.setProperty("--metal",color);
    modal.dataset.rank=rank;
    const view=window.Orysa3D?.scene(canvas,{width:3.1,elevation:62,yaw:0,pixelWidth:108,pixelHeight:108});
    if(view){
      view.cylinder(0,0,0,1.3,.27,color,{metal:.85,rough:.25});
      view.cylinder(0,.16,0,1.08,.12,"#182c47");
      for(let i=0;i<rank;i++)view.box((i-(rank-1)/2)*.53,.29,0,.39,.22,1.1,color,{round:.1,rz:0,ry:11});
      view.draw();
    }
    setTimeout(()=>badge.remove(),2700);
  }
  const rules={
    race:t("Шість секторів. Кожен маневр дає 2 очки, перемога над маневром суперника додає 2, а збіг із підказкою траси — ще 1.","Six sectors. Earn 2 for each move, 2 more for beating the rival’s move and 1 for matching the track."),
    detective:t("Зіставте підказки й оберіть одну відповідь. Щоб пройти етап, обоє мають вгадати. На три етапи є три життя.","Compare clues and agree on one answer. Both must be right. You share three lives across three stages."),
    sketch:t("Для кривої ввімкни «Точки». Постав вузли дотиками й підтвердь лінію. Короткий штрих можна намалювати одним змахом. Усього 24 лінії.","Turn on Points, tap to add nodes and confirm the curve as one stroke. Or draw a short stroke with a flick. You have 24 strokes."),
    fleet:t("Торкнись клітинки на полі суперника. Знайди й потопи всі чотири кораблі. Відстежуй промахи, щоб не стріляти двічі в одне місце.","Tap a square on the opposing grid. Sink all four ships. Use the miss markers to narrow your search."),
    durak:t("Відбивайся старшою картою тієї ж масті або козирем. Підкидай карти тих рангів, які вже є на столі. Позбудься всіх карт.","Defend with a higher card of the same suit or a trump. Add ranks already on the table. Empty your hand."),
    deberts:t("Зіграй дев’ять взяток. Ходи в масть, стеж за козирями й бережи сильні карти для дорогих взяток.","Play nine tricks. Follow suit, track the trumps and save strong cards for valuable tricks."),
    catapult:t("Торкнися цілі, уточни кут і силу та натисни «Політ». Торкнися поля в польоті для особливого прийому. Звільни світлячків з усіх ліхтарів.","Tap a target, adjust angle and power, then tap Fly. Tap in flight to use a skill. Free the fireflies from every lantern."),
    sky:t("Обери пілота й заряд. Торкнися цілі, уточни кут і силу та натисни «Залп». Команди стріляють одночасно. Врахуй вітер і приплив після п’ятого раунду.","Select a pilot and charge. Tap a target, adjust angle and power, then tap Fire. Both teams fire together. Watch the wind and rising tide after round five."),
    nine:t("Торкнися столу й шкали сили, потім натисни «Удар». Клубна дев’ятка. Спочатку влуч у кулю з найменшим номером. Можна забити 9 комбінацією. За промах, неправильний контакт або биток у лузі хід переходить, а забита 9 повертається.","Tap to aim and set power, then shoot. Club nine-ball. Hit the lowest number first. A legal combination on 9 wins. Missing, hitting the wrong ball or scratching passes the turn and respots a sunk 9."),
    eight:t("Торкнися столу й шкали сили, потім натисни «Удар». Клубна вісімка. Забий свою групу, потім окремим ударом чорну 8. Рання 8 або 8 разом із битком — поразка. Чужі кулі зараховуються супернику. Після фолу хід переходить.","Tap to aim and set power, then shoot. Club eight-ball. Clear your group, then pot the 8 on a separate shot. An early 8 or scratching on it loses. Opposing balls count for your rival. A scratch passes the turn."),
    free:t("Вільна піраміда за клубними правилами. Після розбою обери будь-яку кулю дотиком. Прицілься дотиком, обери силу й натисни «Удар». Після контакту зараховуються всі забиті кулі, включно з битком. Без контакту биток повертається на стіл, а хід отримує суперник. Перемога від 8 куль.","Free pyramid, club rules. After the break tap any ball. Tap to aim, set power and shoot. After contact, all potted balls count, including the cue ball. Without contact the cue ball is respotted if needed and the turn passes. First to 8 wins."),
    pyramid:t("Клубна піраміда. Для червоного битка вкажи напрямок і силу дотиками, потім натисни «Удар». Вузькі лузи, 15 білих куль. Виграє перший, хто заб’є 8. Якщо впаде биток, білі з цього удару отримує суперник.","Club pyramid. Tap to set aim and power for the red cue ball, then shoot. Narrow pockets, 15 whites, first to 8. On a scratch your opponent gets the whites potted on that shot."),
    pool:t("Торкнися столу для прицілу, шкали для сили, потім натисни «Удар». Забий чотири з семи куль. Якщо в лузу падає біла, забиті кольорові кулі за цей удар дістануться супернику.","Tap the table to aim, the scale to set power, then shoot. Pot four of seven balls. On a scratch, your opponent gets the colours pocketed on that shot."),
    hockey:t("Торкнися точки на своїй половині або веди біту пальцем. Змахом бий прямо або від борта. Гра до п’яти голів.","Tap a spot on your half or guide the mallet directly. Flick to shoot straight or bank off the wall. First to five goals."),
    tennis:t("Торкнися місця прийому або веди ракетку. Змах уперед додає сили, убік — обертання. Гра до п’яти очок.","Tap to intercept or guide the paddle. Flick forward for power or sideways for spin. First to five points."),
    tower:t("Стеж за опорою. Стрілками задай поштовх, дотиком скинь блок. Точний центр дає 3 очки, стійкий край — 1. У кожного 12 спроб.","Watch the support. Tap an arrow to set a nudge, then tap to drop. A centred drop earns 3 points, a stable edge earns 1. Each player has 12 drops."),
    puzzle:t("Торкнися однієї частини, потім іншої для обміну. Повторний дотик скасовує вибір. Правильні частини закріплюються.","Tap two pieces to swap. Tap a selected piece again to cancel. Correct pieces lock into place."),
    penalty:t("Торкнися воріт, вибери силу й закрутку та натисни «Удар!». Або змахни від м’яча. Воротар обирає точку й натискає «Стрибок!» або робить змах. По п’ять спроб, далі до переваги.","Tap a target, choose power and spin, then shoot. Or flick from the ball. The keeper can tap a target and dive or use a flick. Five kicks each, then sudden death."),
    oldhockey:t("Наведи шайбу пальцем. Обери прямий удар або рикошет і влуч у зелену зону. П’ять поділок тиску або невдалий прийом суперника дають гол. Гра до трьох.","Aim the puck. Pick a straight or bank shot and time it in the green zone. Five pressure marks or a missed return mean a goal. First to three."),
    oldtennis:t("Обери напрямок і обертання. Натисни або проведи вгору, коли позначка в зеленій зоні. Набери п’ять поділок тиску або змусь суперника помилитися на прийомі. Гра до трьох очок.","Set aim and spin. Tap or swipe up in the green zone. Earn five pressure marks or force a missed return to score. First to three points."),
    oldtower:t("По черзі опускайте поверхи з крана. Врахуй інерцію та баланс верхніх поверхів. Точний центр дає 3 очки, близько до центру — 2, стійкий край — 1. За обвал — 0. У кожного шість спроб.","Take turns releasing floors. Allow for inertia and the weight of the upper floors. Score 3 at centre, 2 nearby, 1 for a stable edge, 0 for collapse. Six drops each."),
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
  glyph(back,"back",box.hasAttribute("data-practice-hall")?t("До ігор","Back to games"):t("Повернутися в чат","Back to chat"));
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
  let current=null,queued=null,ctx=null,enabled=false,display=null;
  const coach=player(t("Бот","Bot"),"","arena-peer arena-coach");
  const individual=["sketch","tower","detective","puzzle","catapult"];
  const mute=()=>{
    glyph(audio,enabled?"sound":"mute",enabled?t("Вимкнути звуки","Mute sounds"):t("Увімкнути звуки","Enable sounds"));
    audio.setAttribute("aria-pressed",String(enabled));
  };
  mute();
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
  const buffers=new Map(),playedAt=new Map();
  function sample(name){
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
  function sound(kind,intensity=.8){
    if(!ctx||!enabled||document.hidden||!modal.open||ctx.state!=="running")return;
    const game=current?.s.game,now=ctx.currentTime;
    const force=Number.isFinite(intensity)?Math.max(0,Math.min(1,intensity)):.8;
    if(!force||now-(playedAt.get(kind)??-1)<.027)return;
    playedAt.set(kind,now);
    const play=(name,level=1,delay=0,rate=1)=>{
      const src=ctx.createBufferSource(),gain=ctx.createGain();
      src.buffer=sample(name);
      src.playbackRate.value=rate*(.95+force*.06);
      gain.gain.value=level*(.12+.39*force);
      src.connect(gain).connect(ctx.destination);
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
      if(name==="card")play("snap",.33,.074);
      if(name==="timber")play("timber",.28,.061,.84);
      if(name==="shutter")play("shutter",.45,.051,.74);
    }
    if((kind==="strike"||kind==="goal")&&!matchMedia("(prefers-reduced-motion: reduce)").matches)
      navigator.vibrate?.(kind==="goal"?20:9);
  }
  function quiet(){
    const old=ctx;
    ctx=null;enabled=false;mute();buffers.clear();playedAt.clear();
    old?.close().catch(()=>{});
  }
  audio.onclick=async()=>{
    if(enabled&&ctx?.state==="running"){quiet();return;}
    try{
      const Audio=window.AudioContext||window.webkitAudioContext;
      if(!Audio)throw new Error();
      const device=ctx??=new Audio();
      await device.resume();
      if(ctx!==device||!modal.open)return;
      enabled=true;mute();sound("preview",.45);
    }catch{quiet();note.textContent=t("Звук недоступний","Audio unavailable");}
  };
  function hints(show){
    info.hidden=!show;
    help.setAttribute("aria-expanded",String(show));
  }
  help.onclick=()=>hints(info.hidden);
  function leave(){
    const entry=current;
    current=null;
    modal.querySelectorAll(".arena-medal").forEach(node=>node.remove());
    delete modal.dataset.rank;
    if(entry){
      entry.live?.destroy();
      if(!entry.full && !entry.s.solo && entry.panel.isConnected){
        entry.panel.insertBefore(entry.body,entry.panel.querySelector(".ob-note"));
        entry.body.hidden=entry.panel.classList.contains("ob-folded");
      }
      entry.stage.remove();
    }
    display?.reset();
    delete modal.dataset.connection;
    if(modal.open)modal.close();
    quiet();
    if(entry?.launch?.isConnected)entry.launch.focus({preventScroll:true});
  }
  modal.oncancel=e=>{e.preventDefault();leave();};
  modal.onclose=()=>{if(!modal.open&&current)leave();};
  back.onclick=leave;
  // On touch screens a fast tap after a fling may not synthesize a click.
  // Consume only a tap ending inside Back to avoid activating the layer below.
  back.addEventListener("touchend",event=>{
    if(event.touches.length||event.changedTouches.length!==1||!event.cancelable)return;
    const touch=event.changedTouches[0];
    if(!back.contains(document.elementFromPoint(touch.clientX,touch.clientY)))return;
    event.preventDefault();leave();
  },{passive:false});
  again.onclick=()=>{
    const game=current?.s.game;
    leave();
    if(game)games.restart?.(game);
  };
  function show(entry){
    const {s,panel,body,label,ready,summary,move,full}=entry;
    if(!modal.isConnected||(!s.solo&&!panel.isConnected)||(document.hidden&&!current))return;
    const sameAcademy=current?.s.solo&&s.solo&&s.game==="pool"&&current.s.game==="pool"&&
      s.board.mode==="drill"&&current.s.board.mode==="drill";
    if(current&&current.s.id!==s.id&&!sameAcademy)leave();
    const previous=current;
    const b=s.board;
    const continuous=previous && (b.live&&previous.live&&s.status==="active"||
      s.game==="sky"&&s.status==="active"&&previous.s.revision<s.revision&&
        b.round===previous.s.board.round&&!b.pick&&!previous.s.board.pick||
      b.parallel&&previous.s.board.count===b.count&&previous.s.status===s.status);
    if(continuous){
      Object.assign(entry,{stage:previous.stage,live:previous.live});
    }else{
      previous?.live?.destroy();
      previous?.stage.remove();
    }
    current=entry;
    modal.dataset.game=s.game;modal.dataset.revision=String(s.revision);
    modal.dataset.mid=String(s.id);modal.dataset.status=s.status;
    const drill=s.solo&&s.game==="pool"&&b.mode==="drill"?b.drill:null;
    const variant=s.game==="pool"&&["eight","nine","pyramid","free"].includes(b.mode)?b.mode:null;
    title.textContent=variant==="free"?t("Вільна піраміда","Free pyramid"):variant==="nine"?t("Пул · 9","9-ball"):variant==="eight"?t("Пул · 8","8-ball"):variant==="pyramid"?t("Піраміда","Pyramid"):label[0];
    if(drill)title.textContent=t("Академія","Academy");
    title.title=title.textContent;
    modal.dataset.solo=String(!!s.solo);
    help.hidden=!rules[s.game];audio.hidden=false;
    hints(!!previous&&!info.hidden);
    const old=(["hockey","tennis"].includes(s.game)&&!b.live)||(s.game==="tower"&&!b.quick);
    const mission=s.solo?goal(s.game,b.mode):"";
    info.textContent=(rules[variant||(old?"old":"")+s.game]||"")+(mission?" "+mission:"");
    if(drill){
      info.textContent=t(...drill.objective)+" "+t("Торкнися столу, обери силу й натисни «Удар». Позначена луза дає одну зірку, зупинка битка у великому колі — дві, у меншому — три.","Tap the table, set power and tap Shoot. Pot into the marked pocket for one star. Stop the cue ball in the outer ring for two or the inner ring for three.");
      delete modal.dataset.rank;
    }else if(s.solo){
      modal.dataset.rank=best(s.game);
      if(previous&&previous.s.status==="active"&&s.status==="complete")trophy(s.game,b,s.me);
    }
    if(s.game==="pool")info.textContent+=" "+t("Натисни на биток біля кнопок прицілу, щоб вибрати точку удару.","Tap the ball beside the aim controls to set tip position.");
    note.textContent="";
    const single=s.solo&&individual.includes(s.game);
    coach.hidden=!s.solo||single;other.hidden=!!s.solo;
    const scores=b.scores||b.score;
    score.textContent=Array.isArray(scores)?scores[s.me]+" : "+scores[1-s.me]:
      s.game==="sketch"?b.lines.length+" / 24":
      s.game==="detective"?(b.trail.length+" / 3"):
      s.game==="durak"?b.hand.length+" : "+b.count:
      s.game==="fleet"?b.ownLeft+" : "+b.enemyLeft:"•";
    if(single&&b.scores)score.textContent=b.scores[0]+" / "+(s.game==="tower"?36:b.tiles.length);
    status.textContent=summary;
    if(drill){
      coach.hidden=true;
      score.textContent=drill.level+" / 30";
      status.textContent=t(...drill.title);
    }
    self.classList.toggle("arena-lit",ready);
    other.classList.toggle("arena-lit",s.status==="active"&&!ready);
    coach.classList.toggle("arena-lit",!!s.bot);
    again.hidden=s.status!=="complete"||!!drill;
    if(drill&&s.status==="complete")entry.unlocked=games.poolClub.record(drill);
    if(!modal.open){
      document.activeElement?.blur();
      modal.showModal();
      back.focus({preventScroll:true});
    }
    if(!display)display=games.play.layout({modal,head,title,add,t});
    if(!previous)display.start(s);
    // Only acknowledge a new server revision, never a reopened old result.
    if(previous&&!full&&previous.s.revision<s.revision){
      const oldBoard=previous.s.board;
      let cue="strike";
      if(s.game==="fleet"&&b.last){
        const [player,index]=b.last;
        const mark=(player===s.me?b.target:b.mine)[index];
        cue=mark==="o"?"bump":player===s.me?"strike":"miss";
      }else if(s.game==="detective"){
        cue=b.lives<oldBoard.lives?"miss":b.trail.length>oldBoard.trail.length?"goal":"bump";
      }else if(s.game==="race"){
        cue=b.lap===oldBoard.lap?"bump":b.last?.gain[s.me]>b.last?.gain[1-s.me]?"goal":"strike";
      }else if(s.game==="puzzle"){
        cue=b.tiles.some((v,i)=>v===i&&oldBoard.tiles[i]!==i)?"bump":"strike";
      }
      if(s.status==="complete"){
        const lost=s.game==="detective"?!b.lives:s.game==="race"?b.scores[s.me]<b.scores[1-s.me]:
          b.winner!=null&&b.winner!==s.me;
        cue=lost?"miss":"goal";
      }
      sound(cue);
    }
    if(continuous)return;
    const stage=entry.stage=add(modal,"div",full?"arena-stage":"arena-classic ob-panel");
    stage.dataset.game=s.game;
    if(!full)stage.setAttribute("aria-label",label[0]);
    stage.dataset.status=s.status;
    if(full){
      // During the kick keep the previous score on screen. Scoring is
      // already authoritative. This changes only when the result is revealed.
      if(s.game==="penalty"&&b.last){
        const finalScore=score.textContent,finalStatus=status.textContent;
        const prior=b.scores.slice();
        if(b.last.result==="goal")prior[b.last.shooter]--;
        let masked=false;
        stage.setFlight=on=>{
          if(current?.stage!==stage||on===masked)return;
          masked=on;
          score.textContent=on?prior[s.me]+" : "+prior[1-s.me]:finalScore;
          status.textContent=on?t("М’яч у польоті","Ball in flight"):finalStatus;
          again.hidden=on||s.status!=="complete";
          for(const badge of modal.querySelectorAll(".arena-medal"))badge.hidden=on;
        };
      }
      if(drill){
        stage.startDrill=entry.startDrill;
        stage.attempt=entry.attempt;
        stage.unlocked=entry.unlocked;
      }
      stage.award=board=>{
        if(s.solo&&current?.stage===stage&&stage.isConnected)trophy(s.game,board,s.me);
      };
      stage.audio=()=>enabled&&ctx?.state==="running"&&!document.hidden&&modal.open&&stage.isConnected?ctx:null;
      stage.sound=(kind,force)=>{if(stage.isConnected)sound(kind,force);};
      if(b.live&&s.status==="active"){
        entry.live=games.play.connect({stage,s,t,modal,score,status,again,box,self,other:s.solo?coach:other});
      }else if(b.live){
        modal.dataset.connection="complete";
        games.play.result(stage,score.textContent,summary);
      }else games[s.game](stage,s,data=>{
        // A rival's drop updates the card without resetting our moving crane.
        if(current?.stage===stage)return current.move(data);
      },t);
    }else{
      // Opening a folded drawing must run its lazy first render as well.
      if(!s.solo&&body.hidden)panel.querySelector(".ob-fold").click();
      stage.append(body);
      if(s.solo)games[s.game](body,s,move,t);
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
      add(middle,"small","",s.board.scores[s.me]+" : "+s.board.scores[1-s.me]+"  ·  "+(s.game==="pool"&&s.board.mode==="free"?t("Вільна піраміда","Free pyramid"):s.game==="pool"&&s.board.mode==="nine"?t("Пул · 9","9-ball"):s.game==="pool"&&s.board.mode==="eight"?t("Пул · 8","8-ball"):s.game==="pool"&&s.board.mode==="pyramid"?t("Піраміда","Pyramid"):entry.label[1]));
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
  games.arena={rules,bind,goal,best,
    isOpen(id){return modal.open&&current?.s.id===id;},
    practice(entry){entry.body=document.createElement("div");entry.body.className="ob-body";show(entry);},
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

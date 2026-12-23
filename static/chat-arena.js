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
    sketch:t("Веди пальцем, щоб малювати. Відпусти, щоб завершити лінію. Спробуй закінчити малюнок за 24 лінії.","Drag to draw and lift to finish a stroke. Complete the picture in 24 strokes."),
    fleet:t("Торкнись клітинки на полі суперника. Знайди й потопи всі чотири кораблі. Відстежуй промахи, щоб не стріляти двічі в одне місце.","Tap a square on the opposing grid. Sink all four ships. Use the miss markers to narrow your search."),
    durak:t("Відбивайся старшою картою тієї ж масті або козирем. Підкидай карти тих рангів, які вже є на столі. Позбудься всіх карт.","Defend with a higher card of the same suit or a trump. Add ranks already on the table. Empty your hand."),
    deberts:t("Зіграй дев’ять взяток. Ходи в масть, стеж за козирями й бережи сильні карти для дорогих взяток.","Play nine tricks. Follow suit, track the trumps and save strong cards for valuable tricks."),
    catapult:t("Потягни палець назад і відпусти, щоб запустити котика. Торкнися в польоті для особливого прийому. Розбий усі ліхтарі й звільни світлячків.","Drag back and release to launch a cat. Tap in flight for a special move. Break all lanterns to free the fireflies."),
    sky:t("Обери свого пілота й заряд. Проведи пальцем по небу в напрямку пострілу, далі — сильніше. Відпусти для залпу. Команди стріляють одночасно. Вітер зносить заряди, а після п’ятого раунду вода підіймається. Виграє команда з більшим запасом енергії.","Pick your pilot and charge. Swipe across the sky towards the target, further for more power. Release to fire. Both teams launch together. Watch the wind and rising tide after round five. Most remaining energy wins."),
    nine:t("Клубна дев’ятка. Спочатку влуч у кулю з найменшим номером. Можна забити 9 комбінацією. За промах, неправильний контакт або биток у лузі хід переходить, а забита 9 повертається.","Club nine-ball. Hit the lowest number first. A legal combination on 9 wins. Missing, hitting the wrong ball or scratching passes the turn and respots a sunk 9."),
    eight:t("Клубна вісімка. Забий свою групу, потім окремим ударом чорну 8. Рання 8 або 8 разом із битком — поразка. Чужі кулі зараховуються супернику. Після фолу хід переходить.","Club eight-ball. Clear your group, then pot the 8 on a separate shot. An early 8 or scratching on it loses. Opposing balls count for your rival. A scratch passes the turn."),
    free:t("Вільна піраміда за клубними правилами. Після розбою обери будь-яку кулю дотиком. Відтягни її й відпусти. Після контакту зараховуються всі забиті кулі, включно з битком. Без контакту биток повертається на стіл, а хід отримує суперник. Перемога від 8 куль.","Free pyramid, club rules. After the break tap any ball, pull back and release. After contact, all potted balls count, including the cue ball. Without contact the cue ball is respotted if needed and the turn passes. First to 8 wins."),
    pyramid:t("Клубна піраміда. Відтягни червоний биток і відпусти. Вузькі лузи, 15 білих куль. Виграє перший, хто заб’є 8. Якщо впаде биток, білі з цього удару отримує суперник.","Club pyramid. Pull back the red cue ball and release. Narrow pockets, 15 whites, first to 8. On a scratch your opponent gets the whites potted on that shot."),
    pool:t("Відтягни пальцем білу кулю й відпусти. Поверни палець до кулі, щоб скасувати удар. Забий чотири з семи куль. Якщо в лузу падає біла, забиті кольорові кулі за цей удар дістануться супернику.","Pull the cue ball back and release. Return to the ball to cancel. Pot four of seven balls. On a scratch, your opponent gets the colours pocketed on that shot."),
    hockey:t("Тримай біту пальцем на своїй половині столу. Відбивай шайбу в русі або бий від борта. Перші п’ять голів приносять перемогу.","Drag your striker on your half. Strike through the puck or bank it off the wall. First to five goals."),
    tennis:t("Веди ракетку пальцем за м’ячем. Рух уперед додає сили, убік — обертання. Гра до п’яти очок.","Move the racket under the ball. Push forward for speed or brush sideways for spin. First to five points."),
    tower:t("Торкнись поля для скидання. Зсунь палець перед відпусканням, щоб підштовхнути блок убік. За точний центр отримуєш 3 очки, за стійкий край — 1. Кожен будує свою вежу, маєш 12 спроб.","Tap to drop or slide sideways before release to nudge the floor. A centred drop earns 3 points, a stable edge earns 1. Build your own tower in 12 drops."),
    puzzle:t("Перетягни дві частини, щоб поміняти їх місцями, або торкнися однієї, а потім другої. Правильні частини закріплюються.","Drag to swap two pieces or tap them in sequence. Correct pieces lock into place."),
    penalty:t("Проведи від м’яча до воріт. Довжина та швидкість задають силу, дуга — закрутку. Або прицілься й натисни «Удар!». Швидкий свайп — стрибок воротаря. Повільний рух — прицілювання. По п’ять спроб, потім до переваги.","Swipe from the ball to shoot. Speed and distance set power, a curved stroke adds spin. Or tap to aim and shoot. Flick to dive or drag slowly to aim. Five kicks each, then sudden death."),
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
      // Material, resonant frequency and decay for each playing surface.
      const [hit,wall,decay]=({
        hockey:[620,355,.09], tennis:[855,530,.065], pool:[1120,690,.056],
        tower:[185,124,.19], penalty:[158,465,.16], sky:[122,91,.24],
        puzzle:[660,880,.08], fleet:[112,235,.21], race:[142,215,.16],
        durak:[410,312,.045], deberts:[490,370,.05], sketch:[710,570,.045],
        detective:[590,380,.11]
      })[current?.s.game]||[410,214,.12];
      const tone=kind==="strike"?hit:wall;
      play(tone,64,decay,0,.19,"sine");play(tone*5,tone,.055,0,.042,"triangle");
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
    if(ctx){ctx.close().catch(()=>{});ctx=null;}
    enabled=false;mute();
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
      info.textContent=t(...drill.objective)+" "+t("Відтягни биток і відпусти. Позначена луза дає одну зірку, зупинка битка у великому колі — дві, у меншому — три.","Pull back the cue ball and release. Pot into the marked pocket for one star. Stop the cue ball in the outer ring for two or the inner ring for three.");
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
      if(drill){
        stage.startDrill=entry.startDrill;
        stage.attempt=entry.attempt;
        stage.unlocked=entry.unlocked;
      }
      stage.award=board=>{
        if(s.solo&&current?.stage===stage&&stage.isConnected)trophy(s.game,board,s.me);
      };
      stage.audio=()=>enabled&&ctx?.state==="running"&&!document.hidden&&modal.open&&stage.isConnected?ctx:null;
      stage.sound=kind=>{if(stage.isConnected)sound(kind);};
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

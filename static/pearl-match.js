// One chat match owns one short-lived scene. The server replays the shots,
// not the local score. This mode never enters the daily rewards flow.
export function playMatch(options){return scene(options,false);}

// The replay endpoint supplies only the prefix through the chosen shot.
// Rebuild the prefix silently, then play its final shot without a save hook.
export function playReplay({state,t,asset,close}){
  if(!Number.isInteger(state.index)||state.index<0||state.index>5||
     state.index+1!==state.shots?.length||!Array.isArray(state.shots.at(-1))){
    throw new TypeError('Invalid shot replay');
  }
  return scene({state,t,asset,close},true);
}

async function scene({state,t,asset,save,close},replay){
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const life=new AbortController();
  const {signal}=life;
  const dialog=document.createElement('dialog');
  dialog.className='pearl-match';
  dialog.dir='ltr';
  dialog.toggleAttribute('data-replay',replay);
  dialog.setAttribute('aria-label',replay?t('Повтор пострілу','Shot replay'):t('Дуель · Перлинний рикошет','Duel · Pearl Ricochet'));
  const add=(parent,tag,cls,label='')=>{
    const el=document.createElement(tag);
    el.className=cls;
    if(tag==='button')el.type='button';
    if(label)el.textContent=label;
    parent.append(el);
    return el;
  };
  const stage=add(dialog,'div','pearl-stage night');
  stage.dataset.game='bay';
  stage.style.setProperty('--pearl-art','url("'+asset('/static/miso-journey.webp')+'")');
  const sky=add(stage,'canvas','pearl-sky');
  sky.setAttribute('aria-hidden','true');
  const field=add(stage,'canvas','pearl-field');
  field.tabIndex=0;
  field.setAttribute('aria-keyshortcuts',replay?'Enter Space P':'ArrowLeft ArrowRight ArrowUp ArrowDown Enter Space P');
  const pet=add(stage,'div','pearl-cat');
  pet.setAttribute('aria-hidden','true');
  const bar=add(stage,'div','pearl-bar');
  function icon(cls,title,d){
    const button=add(bar,'button',cls);
    button.setAttribute('aria-label',title);
    button.innerHTML='<svg width="22" height="22" viewBox="0 0 24 24" stroke="currentColor" stroke-linecap="round" stroke-width="2.4" fill="none" aria-hidden="true"><path d="'+d+'"/></svg>';
    return button;
  }
  const backText=replay?t('До результатів','Back to results'):t('До чату','Back to chat');
  const back=icon('pearl-back',backText,'M14 5l-7 7 7 7');
  const rival=add(bar,'div','pearl-rival');
  add(rival,'small','',replay?t('Повтор','Replay'):t('Дуель','Duel'));
  add(rival,'strong','',replay&&state.mine?t('Ти','You'):state.peer).dir='auto';
  const tally=add(bar,'div','pearl-tally');
  add(tally,'small','',t('Очки','Score'));
  const score=add(tally,'strong','pearl-score','0');
  const sound=replay?null:add(bar,'button','pearl-sound');
  let audio;
  const pause=icon('pearl-pause',t('Пауза й правила','Pause and rules'),'M8 5v14M16 5v14');
  const ammo=add(stage,'div','pearl-ammo');
  const marbles=Array.from({length:replay?0:6},()=>add(ammo,'i',''));
  const shotsLabel=add(ammo,'span','');
  const action=add(stage,'button','pearl-action');
  action.hidden=true;
  action.onclick=()=>{if(phase==='run'&&!replay&&pointer===null)game.keyDown({key:'Enter'});};
  const hint=add(stage,'div','pearl-hint');
  hint.setAttribute('role','status');
  const screen=add(stage,'div','pearl-screen');
  screen.hidden=true;
  const card=add(screen,'div','pearl-panel');
  const eyebrow=add(card,'small','');
  const heading=add(card,'h2','');
  const summary=add(card,'div','pearl-summary');
  const details=add(card,'p','');
  const primary=add(card,'button','pearl-primary');
  const leave=add(card,'button','pearl-leave',backText);
  heading.id='pearl-heading';
  summary.id='pearl-summary';
  details.id='pearl-details';
  primary.setAttribute('aria-describedby','pearl-heading pearl-summary pearl-details');

  let companion,game,raf=0,stamp=0,pointer=null,lastScore=0;
  let noticeUntil=0,savingTimer=0,pending=null,phase='',blurred=false;
  let priorScore=0;
  const backup='orysa:pearl:pending:v1:'+state.viewer+':'+state.id;
  function remember(value){
    pending=value;
    try{
      if(value)sessionStorage.setItem(backup,JSON.stringify(value));
      else sessionStorage.removeItem(backup);
    }catch{/* Storage can be disabled. Manual retry remains available. */}
  }
  function recover(){
    try{
      const saved=JSON.parse(sessionStorage.getItem(backup));
      if(saved&&saved.index===state.shots.length&&Array.isArray(saved.shot)&&
          [1,3].includes(saved.shot.length)&&saved.shot.every(Number.isSafeInteger)){
        pending=saved;
        return;
      }
    }catch{}
    remember(null);
  }
  const me=t('Ти','You');
  const basicHint=matchMedia('(pointer:fine)').matches?
    t('Приціл — стрілки · Постріл і поштовх — Enter','Aim with arrows · Enter to shoot or nudge'):
    t('Торкнись цілі й натисни «Постріл»','Tap a target, then Shoot');
  function announce(message,duration=2.2){
    hint.textContent=message;
    noticeUntil=performance.now()+duration*1000;
  }
  const world={
    rank:1,t,mode:'run',reduced:reduced.matches,
    effect(name){if(phase==='run')audio?.effect(name);},
    sky:sky.getContext('2d'),ctx:field.getContext('2d'),announce,
    duel:replay?{
      reef:state.reef,shots:state.shots.slice(0,-1),replay:state.shots.at(-1)
    }:{
      reef:state.reef,shots:state.shots,
      // A shot counts once launched. Even a reload before it lands
      // restores the same angle and any nudge already applied.
      onAim(shot){remember({shot,index:state.shots.length});},
      onShot(shot){remember({shot,index:state.shots.length});submit();}
    },
    place(x,y,speed,jump,hit,progress,look){
      pet.style.transform='translate3d('+(x-this.size/2)+'px,'+(y-this.size*.757)+'px,0)';
      const facing=Math.abs(speed)>.1?speed:look;
      if(facing)pet.style.setProperty('--face',facing>0?'-1':'1');
      companion.player.pose({speed,jump,hit,progress,look,riding:false,paused:!screen.hidden||phase==='pause'});
    },
    status(value,_lives,label,_progress,_combo,left){
      if(phase==='run'&&value>lastScore){
        companion.player.celebrate();
        audio?.chime([[523,659,784,988,1047][Math.max(0,_combo-1)%5]]);
      }
      lastScore=value;
      if(replay){
        // The remaining-ball bonus belongs to the round, not this shot.
        score.textContent='+'+Math.min(state.gain,Math.max(0,value-priorScore));
        return;
      }
      score.textContent=String(value);
      shotsLabel.textContent=label;
      marbles.forEach((el,i)=>el.toggleAttribute('data-spent',i>=left));
    }
  };
  function layout(){
    if(!game||signal.aborted||!stage.clientHeight||!stage.clientWidth)return;
    const w=stage.clientWidth,h=stage.clientHeight,density=Math.min(1.7,devicePixelRatio||1);
    for(const canvas of [sky,field]){
      canvas.width=Math.round(w*density);canvas.height=Math.round(h*density);
      canvas.getContext('2d').setTransform(density,0,0,density,0,0);
    }
    world.size=pet.clientWidth;
    game.layout(w,h,parseFloat(getComputedStyle(bar).top)||0);
  }
  const sizing=new ResizeObserver(()=>{if(game&&!signal.aborted){if(pointer!==null)release();layout();game.paint();}});
  function release(){
    if(pointer!==null&&field.hasPointerCapture(pointer))field.releasePointerCapture(pointer);
    pointer=null;
    game?.cancel();
  }
  function dispose(){
    life.abort();
    release();clearTimeout(savingTimer);cancelAnimationFrame(raf);
    sizing.disconnect();
    audio?.disposeAudio();
    companion?.dispose();
    dialog.close();
    dialog.remove();
  }
  function exit(){
    if(signal.aborted)return;
    if(pending&&(phase==='run'||phase==='pause'))submit();
    dispose();
    close();
  }
  function setPhase(next){
    phase=dialog.dataset.phase=next;
    screen.hidden=next==='run'||next==='sync';
    bar.inert=!screen.hidden;
    field.inert=!screen.hidden;
    pause.disabled=next==='sync';
    action.hidden=!!replay||next!=='run';
    if(next!=='run')release();
    if(!screen.hidden){
      cancelAnimationFrame(raf);raf=0;
      game.paint();
    }
  }
  function panel(next,title,text,action,label){
    setPhase(next);
    eyebrow.textContent=game.title;
    heading.textContent=title;
    summary.replaceChildren();
    details.textContent=text;
    primary.textContent=label||backText;
    primary.onclick=action||exit;
    leave.hidden=!action;
    primary.focus({preventScroll:true});
  }
  function tick(now){
    raf=0;
    if(signal.aborted||!screen.hidden)return;
    let delta=Math.min(.09,(now-stamp)/1000);
    stamp=now;
    while(delta>0){
      game.step(Math.min(delta,.016));delta-=.016;
    }
    game.paint();
    if(!action.hidden)game.updateAction(action);
    if(phase==='run'&&noticeUntil&&now>=noticeUntil){
      hint.textContent=basicHint;noticeUntil=0;
    }
    if(screen.hidden&&!signal.aborted)raf=requestAnimationFrame(tick);
  }
  function resume(){
    blurred=false;
    setPhase('run');
    game.resumeDuel();
    game.updateAction(action);
    game.paint();
    field.focus({preventScroll:true});
    if(!raf){stamp=performance.now();raf=requestAnimationFrame(tick);}
  }
  function pauseMatch(){
    if(phase!=='run')return;
    if(replay)return pause.onclick();
    panel('pause',t('Пауза','Paused'),game.instructions+' '+game.tip,resume,t('Продовжити','Resume'));
  }
  function playHighlight(){
    const input=world.duel.replay;
    const nudge=input[1];
    const tag=t('Постріл ','Shot ')+(state.index+1);
    shotsLabel.textContent=tag;
    const timeline=add(ammo,'div','pearl-track');
    const fill=add(timeline,'b','');
    if(nudge){
      const mark=add(timeline,'u','');
      mark.style.left=(100*nudge/game.replayFrame().length)+'%';
    }
    const rate=add(stage,'button','pearl-speed');
    const press=t('Натисни для паузи','Tap to pause');
    field.setAttribute('role','button');
    let pace=1,elapsed=0,launched=false,hold=0;
    function speed(){
      rate.textContent=pace===1?'1×':'0.5×';
      rate.setAttribute('aria-label',pace===1?t('Уповільнити вдвічі','Half speed'):t('Звичайна швидкість','Normal speed'));
    }
    speed();
    rate.onclick=()=>{pace=pace===1 ? .5 : 1;speed();};
    function paused(on){
      phase=dialog.dataset.phase=on?'pause':'run';
      const label=on?t('Продовжити','Resume'):t('Пауза','Pause');
      pause.setAttribute('aria-label',label);
      field.setAttribute('aria-label',on?label:press);
      pause.querySelector('path').setAttribute('d',on?'M7 5l11 7-11 7Z':'M8 5v14M16 5v14');
      hint.textContent=on?t('Торкнися для продовження','Tap to resume'):
        nudge?t('Рожеве кільце позначає поштовх','The pink ring marks the nudge'):t('Найкращий постріл','Best shot');
      noticeUntil=0;
      game.paint();
      cancelAnimationFrame(raf);
      stamp=performance.now();
      if(!on)raf=requestAnimationFrame(watch);
    }
    field.onclick=pause.onclick=()=>paused(phase==='run');
    field.onpointerdown=field.onpointermove=field.onpointerup=null;
    field.onkeydown=e=>{
      if(e.repeat||!['Enter',' ','p','P'].includes(e.key))return;
      e.preventDefault();field.click();
    };
    function watch(now){
      if(signal.aborted||phase!=='run')return;
      const delta=Math.min(.09,Math.max(0,now-stamp)/1000);
      stamp=now;elapsed+=delta;
      if(!launched&&elapsed>=.75){
        game.launchReplay();
        launched=true;
      }
      game.step(delta*pace);
      game.paint();
      const {tick,length,done}=game.replayFrame();
      fill.style.transform='scaleX('+(tick/length)+')';
      if(noticeUntil&&now>=noticeUntil){hint.textContent=press;noticeUntil=0;}
      if(done)hold+=delta;
      if(hold<1){raf=requestAnimationFrame(watch);return;}
      rate.hidden=true;
      panel('done','+'+state.gain,tag+'  ·  '+t('Перлин ','Pearls ')+state.hits+
        (nudge?t('  ·  З поштовхом','  ·  Nudged'):''),
        restart,t('Переглянути ще раз','Watch again'));
      eyebrow.textContent=t('Найкращий постріл','Best shot');
    }
    function restart(){
      elapsed=hold=0;launched=false;
      rate.hidden=false;
      fill.style.transform='scaleX(0)';
      if(phase==='done')game.reset();
      priorScore=game.duelState().score;
      score.textContent='+0';
      setPhase('run');paused(document.hidden);
      field.focus({preventScroll:true});
    }
    restart();
  }
  function result(){
    const final=state.status==='complete'&&Number.isFinite(state.other?.score);
    const diff=final?state.mine.score-state.other.score:0;
    const title=!final?t('Спробу завершено','Round finished'):
      diff>0?t('Перемога!','Victory!'):diff<0?t('Перемога суперника','Opponent wins'):t('Нічия','Draw');
    panel('done',title,final?t('Можна запропонувати реванш у чаті.','Offer a rematch in chat.'):
      t('Рахунок збережено. Коли суперник завершить гру, обидва результати з’являться в чаті.',
        'Score saved. Both scores will appear in chat once your opponent finishes.'));
    for(const [name,row] of [[me,state.mine],[state.peer,final?state.other:null]]){
      const item=add(summary,'div','');
      add(item,'span','',name).dir='auto';
      add(item,'strong','',row?String(row.score):'…');
      add(item,'small','',row?t('Перлин · ','Pearls · ')+row.pearls:t('Чекаємо','Waiting'));
    }
  }
  function stopped(){
    remember(null);
    panel('closed',t('Дуель недоступна','Duel unavailable'),
      t('Перевір стан запрошення в чаті.','Check the invitation in chat.'));
  }
  async function submit(){
    if(phase==='sync'||!pending||signal.aborted)return;
    const {shot,index}=pending;
    setPhase('sync');
    savingTimer=setTimeout(()=>{hint.textContent=t('Зберігаємо постріл…','Saving shot…');noticeUntil=1;},550);
    let next;
    try{
      next=await save(shot,index);
    }catch(error){
      if(signal.aborted)return;
      if([400,401,403,404,409,410,422].includes(error?.status))return stopped();
      panel('retry',t('Збереження не підтверджено','Save not confirmed'),
        t('Повтори збереження цього ж пострілу. Друга кулька не витратиться.',
          'Retry the same shot. It won’t cost another ball.'),submit,t('Повторити','Retry'));
      return;
    }finally{clearTimeout(savingTimer);}
    if(signal.aborted){
      // A voluntary exit can race with a successful save. Never clear
      // a newer shot saved by a subsequently opened game.
      try{
        if(next?.shots?.length>index&&JSON.parse(sessionStorage.getItem(backup))?.index===index)remember(null);
      }catch{}
      return;
    }
    if(!next||!['active','complete'].includes(next.status))return stopped();
    const local=game.duelState();
    const matches=next.shots.length===index+1&&JSON.stringify(next.shots)===JSON.stringify([...state.shots,shot])&&
      ['score','used','pearls','done'].every(k=>local[k]===next.mine[k]);
    state=next;
    remember(null);
    if(!matches){
      world.duel.shots=state.shots;
      game.reset();
      announce(t('Прогрес оновлено','Progress updated'));
    }
    if(state.mine.done)return result();
    resumeAfterSync();
  }
  function resumeAfterSync(){
    if(blurred||document.hidden){setPhase('run');pauseMatch();}
    else resume();
  }
  function inputPoint(event){
    const r=field.getBoundingClientRect();
    return {x:(event.clientX-r.left)/r.width,y:(event.clientY-r.top)/r.height};
  }
  field.onpointerdown=e=>{
    if(phase!=='run'||!e.isPrimary||e.button!==0||pointer!==null)return;
    field.setPointerCapture(e.pointerId);
    pointer=e.pointerId;game.down(inputPoint(e));
  };
  field.onpointermove=e=>{if(pointer===e.pointerId)game.move(inputPoint(e));};
  field.onpointerup=e=>{if(pointer===e.pointerId){pointer=null;game.up(inputPoint(e));}};
  field.onlostpointercapture=field.onpointercancel=e=>{if(pointer===e.pointerId)release();};
  field.onkeydown=e=>{
    if(phase!=='run'||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Enter',' ','p','P'].includes(e.key))return;
    e.preventDefault();
    if(e.key.toLowerCase()==='p')pauseMatch();else game.keyDown(e);
  };
  dialog.oncancel=e=>{e.preventDefault();if(phase==='run')pauseMatch();else exit();};
  back.onclick=leave.onclick=exit;
  pause.onclick=pauseMatch;
  function suspend(){blurred=true;pauseMatch();}
  window.addEventListener('blur',suspend,{signal});
  window.addEventListener('pagehide',suspend,{signal});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)suspend();},{signal});
  window.addEventListener('pearl:unavailable',()=>{if(!replay)remember(null);exit();},{signal});
  dialog.addEventListener('close',exit,{signal});
  try{
    const [{create},{mountMiso},soundModule]=await Promise.all([
      import(asset('/static/pet-bay.js')),import(asset('/static/miso-3d.js')),
      sound?import(asset('/static/pet-games.js')).catch(()=>null):null
    ]);
    if(signal.aborted)return;
    if(soundModule?.petSound)audio=soundModule.petSound(sound,t);else sound?.remove();
    document.body.append(dialog);
    dialog.showModal();
    const spare=()=>document.createElement('button');
    companion=mountMiso({room:pet,home:stage,hero:stage,dialog,portrait:spare(),
      nap:spare(),tip:spare(),reply:spare(),url:asset,t});
    const colors={natural:0,moon:2,lantern:9,aurora:3,amber:1,silver:2,chestnut:4,opal:5,lagoon:6,ember:7,nebula:8};
    const look=Object.hasOwn(colors,state.look)?state.look:'natural';
    companion.coat(colors[look],look);
    companion.player.mount(pet);
    game=create(world);
    field.setAttribute('aria-label',game.controls);
    sizing.observe(stage);sizing.observe(pet);
    layout();game.reset();game.paint();
    if(replay)return playHighlight();
    recover();
    if(!['active','complete'].includes(state.status))return stopped();
    if(state.mine.done){remember(null);result();return;}
    if(pending){submit();return;}
    game.start(false);
    resume();
  }catch(error){dispose();throw error;}
}

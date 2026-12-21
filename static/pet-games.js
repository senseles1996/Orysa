// Each pet supplies its own renderer, scale and ground anchor. mount(null)
// returns it to care. Game rules only see normalized movement, never a rig.
// create(world) supplies the game controls, scene and fixed-step simulation.
export function playGame({dialog,node,t,account,pet,create,reward,exit,mission,level:rank=1}){
  const stage=node('section','night',dialog);
  const sky=node('canvas','night-sky',stage);
  const field=node('canvas','night-field',stage);
  field.tabIndex=0;
  const player=node('div','pet-player',stage);
  player.style.width=pet.width;
  player.style.aspectRatio=String(pet.aspect);
  player.dataset.pet=pet.id;
  const hud=node('div','night-hud',stage);
  const back=node('button','night-back',hud,'‹');
  back.setAttribute('aria-label',t('До улюбленця','Back to pet'));
  const left=node('div','',hud);
  const hearts=node('strong','night-hearts',left);
  const level=node('small','',left);
  const tally=node('div','night-tally',hud);
  const points=node('strong','',tally);
  const streak=node('small','',tally);
  const pause=node('button','night-pause',hud,'Ⅱ');
  pause.setAttribute('aria-label',t('Пауза','Pause'));
  const meter=node('div','night-line',stage);
  const fill=node('div','',meter);
  const hint=node('div','night-hint',stage);
  const card=node('div','night-card',stage);
  const medal=node('div','night-medal',card);
  medal.setAttribute('aria-hidden','true');
  medal.innerHTML='<svg viewBox="0 0 96 96"><path fill="#d48236" d="M48 1 87 24V72L48 95 9 72V24Z"/><path fill="#ffd978" d="M48 1 87 24V67L48 90 9 67V24Z"/><path fill="#fff5be" d="M48 1 87 24 48 46 9 24Z"/><circle cx="48" cy="45" r="32" fill="#8d4d3b"/><circle cx="48" cy="47" r="30" fill="#502f63"/><path fill="#ffcf6a" d="m48 20 7 18 18 7-18 7-7 20-7-20-18-7 18-7Z"/><path fill="#fff9e3" d="M48 20 48 45 23 45 41 38ZM48 45 73 45 55 52 48 72Z"/></svg>';
  medal.hidden=true;
  const eyebrow=node('small','',card);
  const title=node('h2','',card);
  const text=node('p','',card);
  const next=node('button','night-next',card);
  const prizes=node('button','night-prizes',card,t('Переглянути призи','View prizes'));
  prizes.hidden=true;
  const go=node('button','night-go',card);
  const target=node('span','night-target',stage);
  next.hidden=target.hidden=true;
  let reached=false,complete=false,pending=false;
  function progress(n){
    if(!mission||complete)return;
    target.hidden=false;
    target.textContent=mission.short+'  '+n+' / '+mission.goal;
  }
  let mode='',closed=false,raf=0,last=0,pointer=null;
  let score=0,life=3,best=0,earned=false,remaining=0,game,key;
  const world={
    t,rank,ctx:field.getContext('2d'),sky:sky.getContext('2d'),
    reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,
    get mode(){return mode;},
    place(x,y,speed=0,jump=0,hit=0,progress=0,look=0){
      const dx=x-world.size/2,dy=y-world.size*pet.anchor;
      player.style.transform='translate3d('+dx+'px,'+dy+'px,0)';
      const facing=Math.abs(speed)>.1?speed:look;
      if(facing)player.style.setProperty('--face',facing>0?'-1':'1');
      const riding=game.id==='express'&&mode==='run';
      pet.pose({speed,jump,hit,progress,look,riding,paused:mode!=='run'});
    },
    status(value,lives,label,progress,combo=0){
      score=value;life=lives;
      hearts.textContent='♥'.repeat(life)+'♡'.repeat(3-life);
      level.textContent=label;
      points.textContent=score;
      streak.textContent=combo>=2?t('Серія ×','Combo ×')+combo:t('Рекорд ','Best ')+Math.max(best,score);
      fill.style.width=(progress*100)+'%';
    },
    announce(message,duration=2.2){
      hint.textContent=message;remaining=duration;
    },
    collect(count,minimum){
      if(earned)return;
      progress(count);
      if(count<(mission&&!complete?mission.goal:minimum))return;
      earned=true;
      if(mission&&!complete)reached=true;
      else reward();
    },
    save(){
      if(score<=best)return;
      best=score;
      try{if(account)localStorage.setItem(key,String(best));}catch{}
    }
  };
  function layout(paint=true){
    if(!stage.clientWidth||closed)return;
    const w=stage.clientWidth,h=stage.clientHeight,ratio=Math.min(1.6,devicePixelRatio);
    for(const canvas of [sky,field]){
      canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
      canvas.getContext('2d').setTransform(ratio,0,0,ratio,0,0);
    }
    world.size=player.clientWidth;
    game.layout(w,h,Math.max(0,parseFloat(getComputedStyle(hud).paddingTop)-9));
    if(paint)game.paint();
  }
  function stop(state){
    cancelAnimationFrame(raf);
    mode=stage.dataset.state=state;
    pointer=null;
    medal.hidden=prizes.hidden=true;
    game.cancel();
    world.save();
    pause.hidden=true;card.hidden=false;next.hidden=true;
    const ready=state==='ready',over=state==='end';
    eyebrow.textContent=ready?pet.name.toUpperCase()+'  ✦  '+game.kicker:game.stage();
    title.textContent=ready?game.title:over?score+t(' очок',' points'):t('Пауза','Paused');
    text.textContent=over?game.summary()+t(' · Рекорд ',' · Best ')+best:game.instructions;
    go.textContent=ready?t('Почати гру','Start game'):over?t('Зіграти ще','Play again'):t('Продовжити','Resume');
    hint.textContent=ready?game.tip:'';
    if(ready){
      eyebrow.textContent=mission?mission.heading:t('ВІЛЬНА ГРА','FREE PLAY')+'  ·  '+pet.name;
      if(mission)hint.textContent=mission.goalText+'  ·  +'+mission.xp+' XP';
    }
    go.focus({preventScroll:true});
    game.paint();
  }
  async function finish(){
    if(pending||closed)return;
    pending=true;
    stop('milestone');
    target.hidden=true;
    go.hidden=true;
    title.textContent=t('Етап пройдено','Stage cleared');
    text.textContent=t('Зберігаємо результат…','Saving your progress…');
    const result=await mission.commit();
    pending=false;
    if(closed)return;
    if(!result){
      text.textContent=t('Не вдалося зберегти результат. Перевір з’єднання.','Could not save your result. Check your connection.');
      next.textContent=t('Повторити збереження','Retry saving');
      next.onclick=finish;
    }else{
      complete=true;
      medal.hidden=!result.awarded;
      prizes.hidden=!result.prizes;
      prizes.textContent=result.prizeLabel||t('Переглянути призи','View prizes');
      prizes.onclick=()=>{exit();result.prizes?.();};
      eyebrow.textContent=result.caption;
      title.textContent=result.title;
      text.textContent=result.text;
      next.textContent=result.button;
      next.onclick=()=>{exit();result.proceed?.();};
      go.hidden=false;
      go.textContent=t('Грати далі тут','Keep playing here');
    }
    next.hidden=false;
    next.focus({preventScroll:true});
  }
  function run(){
    if(pending||closed||mode==='run')return;
    next.hidden=true;
    const restart=mode==='end',resume=mode==='pause'||mode==='milestone';
    mode=stage.dataset.state='run';
    card.hidden=true;pause.hidden=false;
    field.focus({preventScroll:true});
    hint.textContent='';
    if(restart){earned=false;game.reset();}
    if(!resume&&!complete)progress(0);
    game.start(resume);
    last=performance.now();raf=requestAnimationFrame(tick);
  }
  function tick(now){
    if(mode!=='run'||closed)return;
    if(now-last<15){raf=requestAnimationFrame(tick);return;}
    let dt=Math.min(.09,(now-last)/1000);last=now;
    if(remaining>0&&(remaining-=dt)<=0)hint.textContent='';
    while(dt>0&&life&&!reached){game.step(Math.min(dt,.016));dt-=.016;}
    game.paint();
    if(reached){reached=false;finish();}
    else if(!life)stop('end');
    else raf=requestAnimationFrame(tick);
  }
  function position(e){
    const box=field.getBoundingClientRect();
    return {x:(e.clientX-box.left)/box.width,y:(e.clientY-box.top)/box.height};
  }
  field.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0||mode!=='run'||pointer!==null)return;
    field.setPointerCapture(e.pointerId);
    pointer=e.pointerId;game.down(position(e));
  };
  field.onpointermove=e=>{if(e.pointerId===pointer)game.move(position(e));};
  field.onpointerup=e=>{
    if(e.pointerId!==pointer)return;
    pointer=null;game.up(position(e));
  };
  field.onpointercancel=field.onlostpointercapture=e=>{
    if(e.pointerId===pointer){pointer=null;game.cancel();}
  };
  field.onkeydown=e=>{
    if(mode!=='run')return;
    if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown',' ','Enter','p','P'].includes(e.key))e.preventDefault();
    if(e.key.toLowerCase()==='p')suspend();else game.keyDown(e);
  };
  field.onkeyup=e=>game.keyUp(e);
  function suspend(){if(mode==='run')stop('pause');}
  function cancel(e){e.preventDefault();if(mode==='run')suspend();else exit();}
  function close(){
    if(closed)return;
    closed=true;cancelAnimationFrame(raf);observer.disconnect();
    if(key)world.save();
    document.removeEventListener('visibilitychange',suspend);
    window.removeEventListener('blur',suspend);
    dialog.removeEventListener('cancel',cancel);
    dialog.classList.remove('hunting');
    stage.remove();
    pet.mount(null);
  }
  const observer=new ResizeObserver(layout);
  try{
    game=create(world);
    stage.dataset.game=game.id;
    stage.setAttribute('aria-label',game.title);
    field.setAttribute('aria-label',game.controls);
    key='orysa:game:v1:'+(game.recordId||game.id)+':'+encodeURIComponent(pet.id)+':'+account;
    try{
      const legacy=pet.legacyKeys?.[game.id];
      if(account)best=Number(localStorage.getItem(key)??(legacy&&localStorage.getItem(legacy+account)))||0;
    }catch{}
    document.addEventListener('visibilitychange',suspend);
    window.addEventListener('blur',suspend);
    dialog.addEventListener('cancel',cancel);
    pause.onclick=suspend;go.onclick=run;back.onclick=exit;
    dialog.classList.add('hunting');
    dialog.scrollTop=0;
    pet.mount(player);
    layout(false);game.reset();stop('ready');
    observer.observe(stage);
    return close;
  }catch(error){close();throw error;}
}

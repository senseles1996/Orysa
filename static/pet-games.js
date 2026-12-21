// Each pet supplies its own renderer, scale and ground anchor. mount(null)
// returns it to care. Game rules only see normalized movement, never a rig.
// create(world) supplies the game controls, scene and fixed-step simulation.
export function playGame({dialog,node,t,account,pet,create,reward,exit}){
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
  const eyebrow=node('small','',card);
  const title=node('h2','',card);
  const text=node('p','',card);
  const go=node('button','night-go',card);
  let mode='',closed=false,raf=0,last=0,pointer=null;
  let score=0,life=3,best=0,earned=false,remaining=0,game,key;
  const world={
    t,ctx:field.getContext('2d'),sky:sky.getContext('2d'),
    reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,
    get mode(){return mode;},
    place(x,y,speed=0,jump=0,hit=0,progress=0,look=0){
      const dx=x-world.size/2,dy=y-world.size*pet.anchor;
      player.style.transform='translate3d('+dx+'px,'+dy+'px,0)';
      const facing=Math.abs(speed)>.1?speed:look;
      if(facing)player.style.setProperty('--face',facing>0?'-1':'1');
      pet.pose({speed,jump,hit,progress,look,paused:mode!=='run'});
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
    reward(){
      if(!earned){earned=true;reward();}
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
    game.layout(w,h);
    if(paint)game.paint();
  }
  function stop(state){
    cancelAnimationFrame(raf);
    mode=stage.dataset.state=state;
    pointer=null;
    game.cancel();
    world.save();
    pause.hidden=true;card.hidden=false;
    const ready=state==='ready',over=state==='end';
    eyebrow.textContent=ready?pet.name.toUpperCase()+'  ✦  '+game.kicker:game.stage();
    title.textContent=ready?game.title:over?score+t(' очок',' points'):t('Пауза','Paused');
    text.textContent=over?game.summary()+t(' · Рекорд ',' · Best ')+best:game.instructions;
    go.textContent=ready?t('Почати гру','Start game'):over?t('Зіграти ще','Play again'):t('Продовжити','Resume');
    hint.textContent=ready?game.tip:'';
    go.focus({preventScroll:true});
    game.paint();
  }
  function run(){
    const restart=mode==='end',resume=mode==='pause';
    mode=stage.dataset.state='run';
    card.hidden=true;pause.hidden=false;
    field.focus({preventScroll:true});
    hint.textContent='';
    if(restart){earned=false;game.reset();}
    game.start(resume);
    last=performance.now();raf=requestAnimationFrame(tick);
  }
  function tick(now){
    if(mode!=='run'||closed)return;
    if(now-last<15){raf=requestAnimationFrame(tick);return;}
    let dt=Math.min(.09,(now-last)/1000);last=now;
    if(remaining>0&&(remaining-=dt)<=0)hint.textContent='';
    while(dt>0&&life){game.step(Math.min(dt,.016));dt-=.016;}
    game.paint();
    if(!life)stop('end');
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
    key='orysa:game:v1:'+game.id+':'+encodeURIComponent(pet.id)+':'+account;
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

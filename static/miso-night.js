// Miso · firefly meadow. The landscape is painted once per size / season.
// Only the small sprites move. The actual cat uses the room's renderer.
const TAU=Math.PI*2;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const seasons=[
  ['#101332','#493781','#e69bb0','#76ffee','#211a45'],
  ['#091d3d','#156581','#83dbd4','#b0f6ac','#0b3049'],
  ['#201536','#95466b','#ffb374','#fc94db','#381939'],
  ['#090f2f','#354d98','#b4abff','#67d5ff','#151d50']
];
function disk(c,x,y,r,color) {
  c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,TAU);c.fill();
}
function halo(c,x,y,r,color){
  const g=c.createRadialGradient(x,y,0,x,y,r);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  disk(c,x,y,r,g);
}
function paintSky(c,w,h,season){
  const [top,mid,dawn,glow,near]=seasons[season];
  let seed=421;
  const rand=()=>((seed=(seed*16807)%2147483647)/2147483647);
  const sky=c.createLinearGradient(0,0,0,h);
  [top,mid,dawn,mid,near].forEach((color,i)=>sky.addColorStop([0,.39,.56,.67,1][i],color));
  c.fillStyle=sky;c.fillRect(0,0,w,h);
  const mx=w*.74,my=h*.19,m=Math.min(w,h)*.072;
  halo(c,mx,my,m*4,'#ffdfaa55');
  for(let i=0;i<130;i++)disk(c,rand()*w,rand()*h*.48,rand()*1.15,'#fffeeca0');
  for(let j=0;j<2;j++){
    for(let i=0;i<Math.ceil(w);i++){
      const t=i/w,x=t*w,y=h*(.38+.042*Math.sin(t*9+j*3)+.09*Math.cos(t*4+j*3));
      const veil=c.createLinearGradient(0,y-h*(.21+.04*Math.sin(t*12)+.06*rand()),0,y);
      veil.addColorStop(0,glow+'00');veil.addColorStop(.9,glow+(j?'20':'38'));veil.addColorStop(1,glow+'00');
      c.fillStyle=veil;c.fillRect(x,0,1.08,y);
    }
  }
  disk(c,mx,my,m,'#fff1d0');halo(c,mx,my,m*1.6,'#fff7d955');
  for(let i=0;i<15;i++)disk(c,mx+m*(rand()-.5),my+m*(rand()-.5),m*rand()*.21,'#ce938421');
  function fir(x,y,size,color){
    c.fillStyle=color;c.fillRect(x-size*.009,y-size*.83,size*.018,size*.83);
    for(let j=0;j<7;j++){
      const a=y-size*(1-j*.11),b=size*(.037+j*.022);
      const end=a+size*(.17+j*.013);
      c.beginPath();c.moveTo(x,a);
      c.quadraticCurveTo(x+b*.33,end-size*.06,x+b,end);
      c.lineTo(x,end-size*.04);
      c.lineTo(x-b,end);
      c.quadraticCurveTo(x-b*.33,end-size*.06,x,a);
      c.fill();
    }
  }
  const lake=h*.59;
  for(let layer=0;layer<3;layer++){
    c.fillStyle=near+['4d','87','bf'][layer];
    c.beginPath();c.moveTo(0,lake);
    for(let i=0;i<=80;i++){
      const t=i/80;
      c.lineTo(w*t,h*(.44+.045*layer+.06*Math.sin(t*6+layer)+.024*Math.cos(t*19+layer)+rand()*.02));
    }
    c.lineTo(w,lake);c.fill();
  }
  for(let i=0;i<210;i++){
    const x=rand()*w;
    fir(x,lake,h*(rand()*.1+.04)*Math.abs(x/w-.61)*2,near);
  }
  for(let i=0;i<320;i++){
    const x=rand()*w,y=lake+rand()*h*.25;
    c.fillStyle=Math.abs(x-mx)<rand()*m*1.5?'#ffe6b790':'#bcd8ff30';
    c.fillRect(x,y,rand()*w*.06,rand()*1.5);
  }
  for(let i=0;i<24;i++){
    const t=rand()*.26;
    fir((i%2?t:1-t)*w,.83*h,h*(1-t*3)*(.2+rand()*.41),near);
  }
  const ground=c.createLinearGradient(0,.78*h,0,h);
  ground.addColorStop(0,mid);ground.addColorStop(.44,near);ground.addColorStop(1,top);
  c.fillStyle=ground;c.beginPath();c.moveTo(0,.82*h);
  c.quadraticCurveTo(w*.6,.74*h,w,.82*h);c.lineTo(w,h);c.lineTo(0,h);c.fill();
  for(let i=0;i<800;i++){
    const x=rand()*w,y=h*(.805+rand()*.205),l=rand()*h*.042;
    c.strokeStyle=rand()<.5?top+'85':glow+'33';c.beginPath();c.moveTo(x,y);
    c.quadraticCurveTo(x,y-l*.6,x+rand()*9-4,y-l);c.stroke();
    if(i%15===0)disk(c,x,y-l,rand()*1.8,'#fff3bfbc');
  }
}
function insect(c,x,y,kind,time,reduced) {
  const color=kind==='thorn'?'#ff4976':kind==='frost'?'#63fff9':'#ffe17a';
  c.save();c.translate(x,y);
  halo(c,0,0,34,color+'77');
  if(kind==='thorn'){
    c.rotate(reduced?0:time*.9);c.beginPath();
    for(let i=0;i<16;i++){
      const r=i%2?10:18;
      c.lineTo(Math.cos(i*TAU/16)*r,Math.sin(i*TAU/16)*r);
    }
    c.closePath();c.fillStyle='#611439';c.fill();c.strokeStyle='#ff7c91';c.lineWidth=2;c.stroke();
    disk(c,0,0,4,'#ff6b8e');
  }else{
    const flap=reduced?1:.72+.28*Math.cos(19*time);
    c.rotate(.19*Math.sin(x));
    for(const side of [-1,1]){
      c.fillStyle=kind==='frost'?'#96fff5db':'#fff9cbdb';
      c.beginPath();c.ellipse(side*8*flap,-6,5*flap,10,.85*side,0,TAU);c.fill();
    }
    disk(c,0,2,7,color);disk(c,0,1,4,'#fffef0');
    if(kind==='frost'){c.strokeStyle=color;c.beginPath();c.arc(0,0,21,0,TAU);c.stroke();}
  }
  c.restore();
}

export function meadow({dialog,node,model,t,account,reward,exit}){
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const stage=node('section','night',dialog);
  stage.setAttribute('aria-label',t('Полювання на світлячків','Firefly chase'));
  const sky=node('canvas','night-sky',stage);
  const field=node('canvas','night-field',stage);
  field.tabIndex=0;
  field.setAttribute('aria-label',t('Стрілки — рух, пробіл — стрибок, P — пауза','Arrows to move, Space to jump, P to pause'));
  const ctx=field.getContext('2d');
  const cat=node('div','night-cat',stage);
  const hud=node('div','night-hud',stage);
  const back=node('button','night-back',hud,'‹');
  back.setAttribute('aria-label',t('До Місо','Back to Miso'));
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
  const key='orysa:meadow:v1:'+account;
  let best=0;
  try{if(account)best=Number(localStorage.getItem(key))||0;}catch{}
  const names=[t('Лілова затока','Lilac bay'),t('Смарагдовий ліс','Emerald woods'),
    t('Персиковий захід','Peach sunset'),t('Срібна ніч','Silver night')];
  let w,h,catWidth,ground,ratio,mode='',raf=0,last=0,drag=null;
  let x=.5,target=.5,v=0,air=0,jump=0,hit=0,shield=0,magnet=0,miss=0;
  let score=0,combo=0,caught=0,life=3,time=0,next=0,serial=0,notice=0;
  let wave=1,recorded=false,closed=false;
  const objects=[],particles=[],keys=new Set();
  function skyPaint(){
    paintSky(sky.getContext('2d'),w,h,(wave-1)%4);
  }
  function layout(){
    if(!stage.clientWidth||closed)return;
    w=stage.clientWidth;h=stage.clientHeight;ratio=Math.min(1.6,devicePixelRatio);
    for(const canvas of [sky,field]){
      canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
      canvas.getContext('2d').setTransform(ratio,0,0,ratio,0,0);
    }
    catWidth=cat.clientWidth;
    ground=h*.88;
    skyPaint();paint();
  }
  function update(){
    hearts.textContent='♥'.repeat(life)+'♡'.repeat(3-life);
    level.textContent=t('Хвиля ','Wave ')+wave;
    points.textContent=score;
    streak.textContent=combo>=2?t('Серія ×','Combo ×')+combo:t('Рекорд ','Best ')+Math.max(best,score);
    fill.style.width=((caught%8)/8*100)+'%';
  }
  function announce(message){
    hint.textContent=message;notice=time+2.2;
  }
  function save(){
    if(score>best){
      best=score;
      try{if(account)localStorage.setItem(key,String(best));}catch{}
    }
  }
  function stop(state){
    cancelAnimationFrame(raf);
    mode=stage.dataset.state=state;
    drag=null;keys.clear();
    model.hunt(cat);
    model.stride(0,0,0,true);
    save();update();
    pause.hidden=true;card.hidden=false;
    const ready=state==='ready',over=state==='end';
    eyebrow.textContent=ready?t('МІСО  ✦  НІЧНА ПРИГОДА','MISO  ✦  NIGHT ADVENTURE'):
      names[(wave-1)%4]+' · '+t('Хвиля ','Wave ')+wave;
    title.textContent=ready?t('Світлячки','Fireflies'):over?score+t(' очок',' points'):t('Пауза','Paused');
    text.textContent=over?t('Спіймано ','Caught ')+caught+t(' · Рекорд ',' · Best ')+best:
      t('Веди пальцем за золотими вогниками. Змахни вгору, щоб стрибнути. Блакитні притягують світло, червоні колючки забирають серце.','Drag to catch golden lights. Swipe up to jump. Blue lights attract others. Red thorns cost a heart.');
    go.textContent=ready?t('Почати гру','Start game'):over?t('Зіграти ще','Play again'):t('Продовжити','Resume');
    hint.textContent=ready?t('Три пропуски поспіль забирають серце','Three misses in a row cost one heart'):'';
    go.focus({preventScroll:true});
    paint();
  }
  function run(){
    if(mode==='end'){
      life=3;wave=1;x=target=.5;
      v=air=jump=hit=shield=magnet=miss=score=combo=caught=time=next=serial=0;
      recorded=false;objects.length=particles.length=0;skyPaint();
    }
    if(mode!=='pause')announce(t('Стрибок подвоює очки','Jump for double points'));else hint.textContent='';
    mode=stage.dataset.state='run';
    card.hidden=true;pause.hidden=false;
    field.focus({preventScroll:true});
    model.stride(0,jump,0,false,1-air/.69);
    update();last=performance.now();raf=requestAnimationFrame(tick);
  }
  function spawn(){
    serial++;
    const kind=serial%9===0?'frost':serial>4&&serial%(wave>=4?4:5)===0?'thorn':'gold';
    const start=serial===1?.5:.15+Math.random()*.70;
    objects.push({kind,start,x:start,y:0,phase:Math.random()*TAU,
      speed:Math.min(.69,.325+.029*(wave-1)+Math.random()*.038),
      drift:serial===1?0:.065+Math.min(.09,wave*.01)});
    next=time+Math.max(.57,1.27-wave*.079);
  }
  function burst(px,py,color,message){
    if(!reduced)for(let i=0;i<12;i++){
      const a=TAU*i/12;
      particles.push({px,py,vx:Math.cos(a)*67,vy:Math.sin(a)*65,life:.45,color});
    }
    particles.push({px,py,vx:0,vy:-63,life:.64,color,message});
  }
  function damage(){
    combo=miss=0;
    if(shield<=0){life--;shield=1.25;burst(x*w,ground-catWidth*.65,'#ff95a1','−1 ♥');}
  }
  function collect(obj,y){
    if(obj.kind==='thorn'){damage();return;}
    if(obj.kind==='frost'){magnet=5;announce(t('Магніт · 5 с','Magnet · 5 s'));}
    miss=0;combo++;caught++;hit=.34;
    const gain=(air>0?20:10)*Math.min(5,1+Math.floor(combo/4));
    score+=gain;
    burst(obj.x*w,y,'#fff3b1','+'+gain);
    if(!recorded&&caught>=5){recorded=true;reward();}
    if(caught%8===0){
      wave++;save();skyPaint();
      if(life<3)life++;
      announce(names[(wave-1)%4]+' · '+t('Хвиля ','Wave ')+wave);
    }
  }
  function step(dt){
    time+=dt;
    if(time>notice&&hint.textContent)hint.textContent='';
    if(time>=next)spawn();
    const dir=Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft'));
    if(dir)target=clamp(target+dir*dt*1.2,.08,.92);
    const edge=catWidth*.37/w;
    target=clamp(target,edge,1-edge);
    const dx=target-x;
    v+=(clamp(dx*12,-1.7,1.7)-v)*(1-Math.exp(-dt*22));
    x=clamp(x+v*dt,edge,1-edge);
    if(air>0)air=Math.max(0,air-dt);
    jump=4*(air/.69)*(1-air/.69);
    hit=Math.max(0,hit-dt);magnet=Math.max(0,magnet-dt);shield=Math.max(0,shield-dt);
    const center=ground-catWidth*.31-jump*h*.22;
    for(let i=objects.length-1;i>=0;i--){
      const o=objects[i];
      o.y+=o.speed*dt;
      o.x=clamp(o.start+o.drift*Math.sin(o.y*8+o.phase),.09,.91);
      if(magnet&&o.kind!=='thorn')o.x+=(x-o.x)*clamp((o.y-.34)*2.5,0,1);
      const py=o.y*ground;
      const touch=Math.abs(o.x-x)*w<catWidth*(o.kind==='thorn'?.19:.29)+6&&Math.abs(center-py)<catWidth*.24;
      if(touch||o.y>1.02){
        objects.splice(i,1);
        if(touch)collect(o,py);
        else if(o.kind!=='thorn'){
          combo=0;
          if(++miss>=3)damage();
          else announce(t('Пропущено ','Missed ')+miss+'/3');
        }
        update();
        if(!life)break;
      }
    }
    for(let i=particles.length-1;i>=0;i--){
      const p=particles[i];p.life-=dt;p.px+=p.vx*dt;p.py+=p.vy*dt;
      if(p.life<=0)particles.splice(i,1);
    }
  }
  function paint(){
    ctx.clearRect(0,0,w,h);
    const t=reduced?0:time;
    for(let i=1;i<45;i++){
      const px=(i*.618%1)*w+Math.sin(i+t)*9,py=(i*.3243%1)*h+Math.cos(i+t*.7)*7;
      ctx.globalAlpha=.54+.4*Math.sin(i+t*2);
      disk(ctx,px,py,1+i%3*.34,'#fff6a5');
    }
    ctx.globalAlpha=1;
    if(mode==='ready'){
      insect(ctx,w*.20,h*.172,'gold',t,reduced);
      insect(ctx,w*.82,h*.69,'frost',t,reduced);
    }
    for(const o of objects){
      if(!reduced)for(let j=1;j<6;j++)disk(ctx,o.x*w+Math.sin(j+o.phase)*4,o.y*ground-j*5,2.6-j*.36,o.kind==='thorn'?'#ff779066':'#fff6b38c');
      insect(ctx,o.x*w,o.y*ground,o.kind,t,reduced);
    }
    const side=mode!=='run'&&w>h&&h<=540;
    const cx=side?w*.75:x*w,cy=ground-h*.22*jump;
    ctx.fillStyle='#0a10299a';ctx.beginPath();
    ctx.ellipse(cx,ground,catWidth*.37*(1-jump*.36),6,0,0,TAU);ctx.fill();
    if(magnet||shield){
      ctx.strokeStyle=magnet?'#84fffe':'#ff97b2';ctx.lineWidth=2;ctx.beginPath();
      ctx.arc(cx,cy-catWidth*.34,catWidth*.44,0,TAU);ctx.stroke();
    }
    cat.style.transform='translate3d('+(cx-catWidth/2)+'px,'+(cy-catWidth*.757)+'px,0)';
    if(Math.abs(v)>.1)cat.style.setProperty("--face",v>0?'-1':'1');
    for(const p of particles){
      ctx.globalAlpha=Math.min(1,p.life*4);
      if(p.message){
        ctx.fillStyle=p.color;ctx.textAlign='center';ctx.font='bold 19px system-ui';
        ctx.fillText(p.message,p.px,p.py-24);
      }else disk(ctx,p.px,p.py,2,p.color);
    }
    ctx.globalAlpha=1;
  }
  function tick(now){
    if(mode!=='run'||closed)return;
    if(now-last<15){raf=requestAnimationFrame(tick);return;}
    let dt=Math.min(.09,(now-last)/1000);last=now;
    while(dt>0&&life){step(Math.min(dt,.016));dt-=.016;}
    model.stride(v,jump,hit/.34,false,1-air/.69);
    paint();
    if(life<=0)stop('end');
    else raf=requestAnimationFrame(tick);
  }
  function leap(){if(air===0)air=.69;}
  function move(e){
    if(!drag||drag.id!==e.pointerId||mode!=='run')return;
    target=(e.clientX-field.getBoundingClientRect().left)/w;
    if(drag.y-e.clientY>28){leap();drag.y= -Infinity;}
  }
  field.onpointerdown=e=>{
    if(!e.isPrimary||mode!=='run')return;
    field.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,y:e.clientY};move(e);
  };
  field.onpointermove=move;
  field.onlostpointercapture=()=>{drag=null;};
  field.onkeydown=e=>{
    if(mode!=='run')return;
    if(['ArrowLeft','ArrowRight','ArrowUp',' ','p','P'].includes(e.key))e.preventDefault();
    if(e.key===' '||e.key==='ArrowUp')leap();
    else if(e.key.toLowerCase()==='p')stop('pause');
    else keys.add(e.key);
  };
  field.onkeyup=e=>keys.delete(e.key);
  function suspend(){if(mode==='run')stop('pause');}
  function cancel(e){e.preventDefault();if(mode==='run')suspend();else exit();}
  function close(){
    if(closed)return;
    closed=true;cancelAnimationFrame(raf);observer.disconnect();save();
    document.removeEventListener('visibilitychange',suspend);
    window.removeEventListener('blur',suspend);
    dialog.removeEventListener('cancel',cancel);
    dialog.classList.remove('hunting');
    model.hunt(null);stage.remove();
  }
  const observer=new ResizeObserver(layout);
  observer.observe(stage);
  document.addEventListener('visibilitychange',suspend);
  window.addEventListener('blur',suspend);
  dialog.addEventListener('cancel',cancel);
  pause.onclick=suspend;go.onclick=run;back.onclick=exit;
  dialog.classList.add('hunting');
  dialog.scrollTop=0;
  layout();stop('ready');
  return close;
}

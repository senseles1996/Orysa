// Firefly meadow. The landscape is painted once per size / season.
// Only the small sprites move. The pet stays in its own renderer.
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

export function create(world){
  const {ctx,t,reduced,announce}=world;
  const names=[t('Лілова затока','Lilac bay'),t('Смарагдовий ліс','Emerald woods'),
    t('Персиковий захід','Peach sunset'),t('Срібна ніч','Silver night')];
  let w,h,size,ground,dragY;
  let x=.5,target=.5,v=0,air=0,jump=0,hit=0,shield=0,magnet=0,miss=0;
  let score=0,combo=0,caught=0,life=3,time=0,next=0,serial=0;
  let wave=1;
  const objects=[],particles=[],keys=new Set();
  function skyPaint(){
    paintSky(world.sky,w,h,(wave-1)%4);
  }
  function layout(width,height){
    w=width;h=height;size=world.size;ground=h*.88;
    skyPaint();
  }
  function update(){
    world.status(score,life,t('Хвиля ','Wave ')+wave,(caught%8)/8,combo);
  }
  function reset(){
    life=3;wave=1;x=target=.5;
    v=air=jump=hit=shield=magnet=miss=score=combo=caught=time=next=serial=0;
    objects.length=particles.length=0;skyPaint();update();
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
    if(shield<=0){life--;shield=1.25;burst(x*w,ground-size*.65,'#ff95a1','−1 ♥');}
  }
  function collect(obj,y){
    if(obj.kind==='thorn'){damage();return;}
    if(obj.kind==='frost'){magnet=world.rank>=5?7:5;announce(t('Магніт · ','Magnet · ')+magnet+t(' с',' s'));}
    miss=0;combo++;caught++;hit=.34;
    const gain=(air>0?20:10)*Math.min(5,1+Math.floor(combo/4));
    score+=gain;
    burst(obj.x*w,y,'#fff3b1','+'+gain);
    world.collect(caught,5);
    if(caught%8===0){
      world.save();wave++;skyPaint();
      if(life<3)life++;
      announce(names[(wave-1)%4]+' · '+t('Хвиля ','Wave ')+wave);
    }
  }
  function step(dt){
    time+=dt;
    if(time>=next)spawn();
    const dir=Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft'));
    if(dir)target=clamp(target+dir*dt*1.2,.08,.92);
    const edge=size*.37/w;
    target=clamp(target,edge,1-edge);
    const dx=target-x;
    v+=(clamp(dx*12,-1.7,1.7)-v)*(1-Math.exp(-dt*22));
    x=clamp(x+v*dt,edge,1-edge);
    if(air>0)air=Math.max(0,air-dt);
    jump=4*(air/.69)*(1-air/.69);
    hit=Math.max(0,hit-dt);magnet=Math.max(0,magnet-dt);shield=Math.max(0,shield-dt);
    const center=ground-size*.31-jump*h*.22;
    for(let i=objects.length-1;i>=0;i--){
      const o=objects[i];
      o.y+=o.speed*dt;
      o.x=clamp(o.start+o.drift*Math.sin(o.y*8+o.phase),.09,.91);
      if(magnet&&o.kind!=='thorn')o.x+=(x-o.x)*clamp((o.y-.34)*2.5,0,1);
      const py=o.y*ground;
      const touch=Math.abs(o.x-x)*w<size*(o.kind==='thorn'?.19:.29)+6&&Math.abs(center-py)<size*.24;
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
    if(world.mode==='ready'){
      insect(ctx,w*.20,h*.172,'gold',t,reduced);
      insect(ctx,w*.82,h*.69,'frost',t,reduced);
    }
    for(const o of objects){
      if(!reduced)for(let j=1;j<6;j++)disk(ctx,o.x*w+Math.sin(j+o.phase)*4,o.y*ground-j*5,2.6-j*.36,o.kind==='thorn'?'#ff779066':'#fff6b38c');
      insect(ctx,o.x*w,o.y*ground,o.kind,t,reduced);
    }
    const side=world.mode!=='run'&&w>h&&h<=540;
    const cx=side?w*.75:x*w,cy=ground-h*.22*jump;
    ctx.fillStyle='#0a10299a';ctx.beginPath();
    ctx.ellipse(cx,ground,size*.37*(1-jump*.36),6,0,0,TAU);ctx.fill();
    if(magnet||shield){
      ctx.strokeStyle=magnet?'#84fffe':'#ff97b2';ctx.lineWidth=2;ctx.beginPath();
      ctx.arc(cx,cy-size*.34,size*.44,0,TAU);ctx.stroke();
    }
    world.place(cx,cy,v,jump,hit/.34,1-air/.69);
    for(const p of particles){
      ctx.globalAlpha=Math.min(1,p.life*4);
      if(p.message){
        ctx.fillStyle=p.color;ctx.textAlign='center';ctx.font='bold 19px system-ui';
        ctx.fillText(p.message,p.px,p.py-24);
      }else disk(ctx,p.px,p.py,2,p.color);
    }
    ctx.globalAlpha=1;
  }
  function leap(){if(air===0)air=.69;}
  return {
    id:'meadow',title:t('Світлячки','Fireflies'),kicker:t('НІЧНА ПРИГОДА','NIGHT ADVENTURE'),
    controls:t('Стрілки — рух, пробіл — стрибок, P — пауза','Arrows to move, Space to jump, P to pause'),
    instructions:t('Веди пальцем за золотими вогниками. Змахни вгору, щоб стрибнути. Блакитні притягують світло, червоні колючки забирають серце.','Drag to catch golden lights. Swipe up to jump. Blue lights attract others. Red thorns cost a heart.'),
    tip:t('Три пропуски поспіль забирають серце','Three misses in a row cost one heart'),
    stage:()=>names[(wave-1)%4]+' · '+t('Хвиля ','Wave ')+wave,
    summary:()=>t('Спіймано ','Caught ')+caught,
    layout,reset,paint,step,
    start(resume){if(!resume)announce(t('Стрибок подвоює очки','Jump for double points'));},
    cancel(){keys.clear();},
    down(p){target=p.x;dragY=p.y;},
    move(p){
      target=p.x;
      if((dragY-p.y)*h>28){leap();dragY=-Infinity;}
    },
    up(){},
    keyDown(e){
      if(e.key===' '||e.key==='ArrowUp')leap();
      else keys.add(e.key);
    },
    keyUp(e){keys.delete(e.key);}
  };
}

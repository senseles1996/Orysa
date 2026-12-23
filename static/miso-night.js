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
function oval(c,x,y,rx,ry,color,angle=0){
  c.beginPath();c.ellipse(x,y,rx,ry,angle,0,TAU);c.fillStyle=color;c.fill();
}
function star(c,x,y,r,color){
  c.beginPath();
  for(let i=0;i<8;i++){
    const a=i*TAU/8,d=i%2?r*.23:r;
    c.lineTo(x+d*Math.cos(a),y+d*1.28*Math.sin(a));
  }
  c.fillStyle=color;c.fill();
}
// Build a leafy arch on each bank. Its lights and the reflected moon stay
// still even as the player changes direction and the foreground moves.
function grove(c,w,h,season,rand){
  const [top,mid,dawn,glow,near]=seasons[season];
  const u=Math.min(w,h)/390;
  for(const side of [-1,1]){
    c.save();c.translate(side<0?w:0,0);c.scale(side*u,u);
    const floor=.83*h/u;
    const path=new Path2D();
    path.moveTo(-10,floor);path.lineTo(-10,52);
    path.bezierCurveTo(18,177,77,108,154,61);
    path.bezierCurveTo(90,133,41,127,18,184);
    path.bezierCurveTo(6,255,24,floor-81,38,floor);
    c.fillStyle=top;c.fill(path);
    for(let i=0;i<20;i++){
      const x=rand()*134,y=61+(136-x)*.52+rand()*20;
      for(let j=0;j<15;j++){
        const r=rand()*23,a=rand()*TAU;
        oval(c,x+r*Math.cos(a),y+r*.7*Math.sin(a),9,4,rand()<.33?mid+'bd':near,a+.25);
      }
    }
    for(let i=0;i<11;i++){
      const x=18+rand()*103,y=82+(104-x)*.53;
      const n=2+Math.floor(12*rand()*(1-x/140));
      for(let j=0;j<n;j++){
        const tx=x+2*Math.sin(j*.7),ty=y+7*j;
        c.fillStyle=near;c.fillRect(tx,ty,1,9);
        oval(c,tx+(j%2?-3:3),ty,3,7,j%3?near:mid,j%2?-.8:.8);
      }
    }
    for(const [x,y] of [[39,side===1?191:166],[79,side===1?150:129]]){
      c.fillStyle='#eab8796b';c.fillRect(x,115,1,y-115);
      halo(c,x,y,22,'#ffc1775b');oval(c,x,y,4,7,'#ffc074');oval(c,x,y,2,5,'#fff7c1');
      c.fillStyle='#9d624b';c.fillRect(x-3,y-7,6,2);c.fillRect(x-2,y+6,4,2);
    }
    for(let i=0;i<48;i++){
      const x=rand()*88,y=floor+rand()*21-13;
      const length=4+rand()*31*(1-x/102);
      const a=rand()*1.7-.85;
      oval(c,x,y-length*.5,length*.21,length,rand()<.33?top:near,a);
      if(i%3===0)oval(c,x+4,y-length*.5,length*.08,length*.6,glow+'35',a);
    }
    // Clumps of tiny bellflowers border the path.
    for(let i=0;i<14;i++){
      const x=8+rand()*79,y=floor+rand()*26-5,r=2+rand()*3;
      const color=i%2?dawn:glow;
      c.fillStyle='#8aafa9';c.fillRect(x,y,.8,14);
      halo(c,x,y,r*4,color+'66');
      oval(c,x-r*.55,y,r*.42,r,color,-.5);
      oval(c,x+r*.55,y,r*.42,r,color,.5);
      oval(c,x,y+1,r*.45,r,'#fff7db');
    }
    c.restore();
  }
}
function paintSky(c,w,h,season){
  const [top,mid,dawn,glow,near]=seasons[season];
  let seed=421;
  const rand=()=>((seed=(seed*16807)%2147483647)/2147483647);
  const sky=c.createLinearGradient(0,0,0,h);
  [top,mid,dawn,mid,near].forEach((color,i)=>sky.addColorStop([0,.39,.56,.67,1][i],color));
  c.fillStyle=sky;c.fillRect(0,0,w,h);
  const mx=w*.66,my=h*.235,m=Math.min(w,h)*.079;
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
  const water=c.createLinearGradient(0,lake,0,h*.81);
  water.addColorStop(0,dawn+'db');water.addColorStop(.24,mid);water.addColorStop(1,near);
  c.fillStyle=water;c.fillRect(0,lake,w,.23*h);
  for(let i=0;i<320;i++){
    const x=rand()*w,y=lake+rand()*h*.22;
    c.fillStyle=Math.abs(x-mx)<rand()*m*1.5?'#ffe6b790':'#bcd8ff30';
    c.fillRect(x,y,rand()*w*.06,rand()*1.5);
  }
  for(let i=0;i<82;i++){
    const f=rand(),y=lake+f*h*.20,x=mx+(rand()-.5)*m*(.9+2*f);
    oval(c,x,y,1+rand()*m*.56,.4+rand()*.62,'#fff3b3b3');
  }
  for(let i=0;i<24;i++){
    const t=rand()*.26;
    fir((i%2?t:1-t)*w,.83*h,h*(1-t*3)*(.2+rand()*.41),near);
  }
  const ground=c.createLinearGradient(0,.78*h,0,h);
  ground.addColorStop(0,mid);ground.addColorStop(.44,near);ground.addColorStop(1,top);
  c.fillStyle=ground;c.beginPath();c.moveTo(0,.82*h);
  c.quadraticCurveTo(w*.6,.74*h,w,.82*h);c.lineTo(w,h);c.lineTo(0,h);c.fill();
  for(let i=0;i<520;i++){
    const x=rand()*w,y=h*(.805+rand()*.205),l=rand()*h*.042;
    c.strokeStyle=rand()<.5?top+'85':glow+'33';c.beginPath();c.moveTo(x,y);
    c.quadraticCurveTo(x,y-l*.6,x+rand()*9-4,y-l);c.stroke();
    if(i%15===0)disk(c,x,y-l,rand()*1.8,'#fff3bfbc');
  }
  grove(c,w,h,season,rand);
  const fade=c.createLinearGradient(0,h*.86,0,h);
  fade.addColorStop(0,top+'00');fade.addColorStop(1,top+'ee');
  c.fillStyle=fade;c.fillRect(0,.86*h,w,.14*h);
}
const hues={gold:'#ffcf50',thorn:'#ff6589',frost:'#65fff4',bloom:'#ff9fe3'};
function butterfly(c,x,y,scale,phase,lit=true){
  c.save();c.translate(x,y);c.scale(scale,scale);
  if(lit)halo(c,0,0,45,'#fcaeffa8');
  const flap=.78+.22*Math.cos(phase);
  for(const side of [-1,1]){
    c.save();c.scale(side*flap,1);
    const wing=c.createLinearGradient(0,-18,0,15);
    wing.addColorStop(0,'#fff6db');wing.addColorStop(.45,'#ffb2eb');wing.addColorStop(1,'#c76aff');
    oval(c,10,-7,7.5,15,lit?wing:'#706389',.82);
    oval(c,8,7,6.5,9,lit?wing:'#706389',-.8);
    if(lit){
      oval(c,14,-9,2,5,'#b94ac0bb',.86);
      disk(c,10,8,2.7,'#fffadb');
    }
    c.restore();
  }
  oval(c,0,0,2.4,9,lit?'#fff2be':'#b0a4c2');
  c.restore();
}
function insect(c,x,y,kind,time,reduced){
  const color=hues[kind];
  c.save();c.translate(x,y);
  halo(c,0,0,39,color+'99');
  if(kind==='thorn'){
    c.rotate(reduced?0:time*.6);c.beginPath();
    for(let i=0;i<16;i++){
      const r=i%2?11:20;
      c.lineTo(Math.cos(i*TAU/16)*r,Math.sin(i*TAU/16)*r);
    }
    c.closePath();c.fillStyle='#571339';c.fill();c.strokeStyle='#ff8399';c.lineWidth=2;c.stroke();
    disk(c,0,0,6,'#ff4276');disk(c,-2,-2,2.5,'#ffcbcc');
  }else{
    const flap=reduced?1:.75+.25*Math.cos(19*time);
    c.rotate(.14*Math.sin(time*3));
    for(const side of [-1,1]){
      oval(c,side*9*flap,-5,6*flap,12,kind==='frost'?'#a4fff8ed':'#fff8d1ed',side*.91);
      oval(c,side*9*flap,2,4*flap,8,'#ffffffaa',side*1.42);
    }
    oval(c,0,-2,5,7,'#4d3755');
    disk(c,0,5,9,color);disk(c,0,4,5,'#fffce0');star(c,-3,1,3,'#fff');
    if(kind==='frost'){
      c.beginPath();c.arc(0,0,22,0,TAU);c.lineWidth=1.6;c.strokeStyle=color;c.stroke();
      for(let i=0;i<3;i++)star(c,22*Math.cos(time+i*TAU/3),22*Math.sin(time+i*TAU/3),3,'#eeffff');
    }
  }
  c.restore();
}
const JUMP=.69,HEIGHT=.222;
export function create(world){
  const {ctx,t,reduced,announce}=world;
  const bloomTime=world.rank>=11?10:7;
  const names=[t('Лілова затока','Lilac bay'),t('Смарагдовий ліс','Emerald woods'),
    t('Персиковий захід','Peach sunset'),t('Срібна ніч','Silver night')];
  let w,h,size,ground,startTouch=null,skyTop;
  let x,target,v,air,jump,hit,shield,magnet,miss,look;
  let score,combo,caught,life,time,next,serial,wave=1;
  let bloom,flowers,bouquets,visitor,previous;
  const objects=[],particles=[],keys=new Set();
  const edge=()=>size*.45/w;
  const body=()=>ground-size*.31;
  const high=()=>body()-HEIGHT*h;
  function skyPaint(){
    paintSky(world.sky,w,h,(wave-1)%4);
  }
  function layout(width,height,safe=0){
    w=width;h=height;size=world.size;ground=h*.854;
    skyTop=67+safe;
    x=clamp(x??.5,edge(),1-edge());
    skyPaint();
  }
  function update(){
    world.status(score,life,t('Хвиля ','Wave ')+wave,(caught%8)/8,combo);
  }
  function reset(){
    life=3;wave=1;x=target=previous=.5;look=-1;
    v=air=jump=hit=shield=magnet=miss=score=combo=caught=time=next=serial=0;
    bloom=flowers=bouquets=0;visitor=null;
    keys.clear();objects.length=particles.length=0;skyPaint();update();
  }
  function spawn(){
    serial++;
    const kind=serial%9===0?'frost':serial>4&&serial%(wave>=4?4:5)===0?'thorn':'gold';
    // Each arc has a fixed intercept at the cat's chest height. Thorns
    // target the last catch, so stopping in place is a visible risk.
    const gap=Math.max(.66,1.24-.07*wave);
    let landing=serial===1?.5:kind==='thorn'?previous:.15+Math.random()*.7;
    if(kind!=='thorn'&&objects.at(-1)?.kind==='thorn'&&Math.abs(landing-previous)<.28){
      landing=previous>.5?.16:.84;
    }
    const duration=Math.max(1.24,2.14-wave*.082);
    objects.push({kind,landing,age:0,duration,drift:serial===1?0:.12+Math.min(.09,wave*.015),
      phase:Math.random()*TAU});
    previous=landing;
    if(!visitor&&!bloom&&serial%3===2&&kind==='gold'){
      // Keep the optional high catch clear of the main flight paths.
      // Prefer a short detour from the next landing, even on small phones.
      const cross=clamp((high()-skyTop)/(body()-skyTop),0,1);
      const targets=objects.map(o=>pathX(o,cross));
      let best=Infinity;
      for(let i=0;i<=24;i++){
        const candidate=.20+i*.025;
        const clearance=Math.min(...targets.map(px=>Math.abs(px-w*candidate)));
        const cost=Math.max(0,58-clearance)*3+w*Math.abs(candidate-landing);
        if(cost<best){
          best=cost;visitor={x:candidate,until:time+duration+.08};
        }
      }
      if(serial===2)announce(t('Торкнись метелика для стрибка','Tap a butterfly to jump'),2);
    }
    next+=gap;
  }
  function burst(px,py,color,message){
    if(!reduced)for(let i=0;i<12;i++){
      const a=TAU*i/12;
      particles.push({px,py,vx:Math.cos(a)*67,vy:Math.sin(a)*65,life:.45,color});
    }
    particles.push({px:clamp(px,33,w-33),py,vx:0,vy:-63,life:.64,color,message});
  }
  function damage(){
    combo=miss=0;
    if(shield<=0){life--;shield=1.25;burst(x*w,ground-size*.65,'#ff95a1','−1 ♥');}
  }
  function collectButterfly(){
    burst(visitor.x*w,high(),'#ffd3fe','+40');
    visitor=null;score+=40;hit=.34;world.effect?.('butterfly');
    if(++flowers===3){
      flowers=0;bouquets++;bloom=bloomTime;
      for(const o of objects)if(o.kind==='thorn')o.kind='bloom';
      announce(t('Цвітіння · подвійні очки!','Bloom · double points!'));
    }else announce(t('Метелики ','Butterflies ')+flowers+'/3   ·   '+t('Ще ','')+(3-flowers)+t(' до цвітіння',' to bloom'));
    update();
  }
  function collect(obj,px,py){
    if(obj.kind==='thorn'){damage();return;}
    if(obj.kind==='frost'){
      magnet=world.rank>=5?7:5;world.effect?.('frost');
      announce(t('Магніт · ','Magnet · ')+magnet+t(' с',' s'));
    }
    miss=0;combo++;caught++;hit=.34;
    const gain=(air>0?20:10)*(bloom?2:1)*Math.min(5,1+Math.floor(combo/4));
    score+=gain;
    burst(px,py,bloom?'#ffc2f8':'#fff3b1','+'+gain);
    world.collect(caught,5);
    if(caught%8===0){
      world.save();wave++;skyPaint();
      if(life<3)life++;
      announce(names[(wave-1)%4]+' · '+t('Хвиля ','Wave ')+wave);
    }
  }
  function pathX(o,f){
    const amp=o.drift*(reduced?.35:1)*clamp(1.45*(1-f),0,1);
    let px=clamp(o.landing+amp*Math.sin(f*6.2+o.phase),.085,.915);
    if(magnet&&o.kind!=='thorn')px+=(x-px)*clamp((f-.4)*1.92,0,1);
    return px*w;
  }
  const pathY=f=>skyTop+(body()-skyTop)*f;
  function step(dt){
    time+=dt;
    if(time>=next)spawn();
    const dir=Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft'));
    if(dir)target+=dir*dt*1.45;
    target=clamp(target,edge(),1-edge());
    const dx=target-x;
    v+=(clamp(dx*12,-1.7,1.7)-v)*(1-Math.exp(-dt*22));
    x=clamp(x+v*dt,edge(),1-edge());
    const airborne=air>0;
    air=Math.max(0,air-dt);
    if(airborne&&!air)world.effect?.('land');
    jump=4*(air/JUMP)*(1-air/JUMP);
    hit=Math.max(0,hit-dt);magnet=Math.max(0,magnet-dt);shield=Math.max(0,shield-dt);
    bloom=Math.max(0,bloom-dt);
    const center=body()-jump*h*HEIGHT;
    if(visitor){
      if(time>=visitor.until)visitor=null;
      else if(jump>.63&&Math.abs(visitor.x-x)*w<size*.26+10)collectButterfly();
    }
    for(let i=objects.length-1;i>=0;i--){
      const o=objects[i];
      if(bloom&&o.kind==='thorn')o.kind='bloom';
      o.age+=dt;
      const f=o.age/o.duration,px=pathX(o,f),py=pathY(f);
      const touch=Math.abs(px-x*w)<size*(o.kind==='thorn'?.19:.29)+6&&Math.abs(center-py)<size*.24;
      if(touch||py>ground+8){
        objects.splice(i,1);
        if(touch)collect(o,px,py);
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
      const p=particles[i];p.life-=dt;
      if(!p.message)p.vy+=dt*230;
      p.px+=p.vx*dt;p.py+=p.vy*dt;
      if(p.life<=0)particles.splice(i,1);
    }
    const focus=objects[0];
    if(focus){
      const offset=pathX(focus,focus.age/focus.duration)-x*w;
      if(Math.abs(offset)>w*.035)look=Math.sign(offset);
    }
  }
  function flight(o,clock){
    const f=o.age/o.duration,px=pathX(o,f),py=pathY(f);
    // Dotted guide and collisions use the same arc, including magnet pull.
    ctx.beginPath();ctx.moveTo(px,py);
    for(let j=1;j<=20;j++){
      const future=Math.min(1,f+j*.05);
      if(future<=f)break;
      ctx.lineTo(pathX(o,future),pathY(future));
      if(future===1)break;
    }
    ctx.lineWidth=1.3;ctx.strokeStyle=hues[o.kind]+'40';ctx.stroke();
    for(let j=1;j<=20;j++){
      const future=f+j*.05;
      if(future>1)break;
      disk(ctx,pathX(o,future),pathY(future),j%3===0?2.3:1.25,hues[o.kind]+'de');
    }
    if(!reduced)for(let j=1;j<7;j++){
      const then=f-j*.014;
      if(then>0)disk(ctx,pathX(o,then),pathY(then),3.3-j*.42,hues[o.kind]+'b8');
    }
    insect(ctx,px,py,o.kind,clock,reduced);
  }
  function progress(clock){
    const small=h<540,px=small?60:w/2,py=small?skyTop+16:h*.896;
    ctx.save();ctx.translate(px,py);
    ctx.beginPath();ctx.roundRect(-44,-12,88,24,12);ctx.fillStyle='#160e36c7';ctx.fill();
    if(bloom){
      ctx.fillStyle='#ffd7fa';ctx.font='750 13px system-ui';ctx.textAlign='center';
      ctx.fillText('×2   ·   '+Math.ceil(bloom)+t(' с',' s'),0,3);
      ctx.fillStyle='#ffaeed';ctx.fillRect(-32,7,64*bloom/bloomTime,2);
    }else{
      for(let j=0;j<3;j++)butterfly(ctx,24*(j-1),0,.43,flowers>j?clock*5:0,flowers>j);
    }
    ctx.restore();
  }
  function paint(){
    ctx.clearRect(0,0,w,h);
    const running=world.mode==='run',clock=reduced?0:time;
    for(let i=1;i<44;i++){
      const px=(i*.618%1)*w+Math.sin(i+clock)*9,py=(i*.3243%1)*h+Math.cos(i+clock*.7)*7;
      ctx.globalAlpha=.54+.4*Math.sin(i+clock*2);
      if(i%5===0)star(ctx,px,py,3,'#fff6ca');
      else disk(ctx,px,py,1+i%3*.34,'#fff6a5');
    }
    ctx.globalAlpha=1;
    if(world.mode==='ready'){
      insect(ctx,w*.20,h*.172,'gold',clock,reduced);
      butterfly(ctx,w*.82,h*.69,1,0);
    }
    if(bloom){
      const light=ctx.createLinearGradient(0,0,0,h);
      light.addColorStop(0,'#ec7bdf35');light.addColorStop(.5,'#eb8bef00');light.addColorStop(1,'#fd80d441');
      ctx.fillStyle=light;ctx.fillRect(0,0,w,h);
      for(let i=0;i<26;i++){
        const px=(i*.418%1)*w+Math.sin(clock+i)*16,py=((i*.137+clock*.19)%1)*h;
        oval(ctx,px,py,2.6,6,'#ffc2f5b5',clock*2+i);
      }
    }
    if(visitor){
      const px=visitor.x*w,py=high()+Math.sin(clock*4)*5;
      butterfly(ctx,px,py,1.15,clock*12);
      ctx.beginPath();ctx.moveTo(px-7,py+32);ctx.lineTo(px,py+25);ctx.lineTo(px+7,py+32);
      ctx.lineWidth=2.6;ctx.lineCap='round';ctx.strokeStyle='#fff5fd';ctx.stroke();
    }
    for(const o of objects)flight(o,clock);
    if(running&&Math.abs(target-x)*w>8){
      const tx=target*w;
      oval(ctx,tx,ground,15,5,'#211b40a0');
      ctx.lineWidth=1.8;ctx.strokeStyle='#ffedb2';ctx.stroke();
      disk(ctx,tx,ground,2,'#fff7d4');
    }
    const side=!running&&w>h&&h<=540;
    const cx=side?w*.75:x*w,cy=ground-h*HEIGHT*jump;
    oval(ctx,cx,ground,size*.37*(1-jump*.36),7,'#0a10299a');
    if(hit||bloom)halo(ctx,cx,cy-size*.31,size*.5,bloom?'#ff80ffac':'#ffeb9e99');
    if(magnet||shield){
      const r=size*.42;
      const col=magnet?'#84fffe':'#ff97b2';
      ctx.strokeStyle=col;ctx.lineWidth=2;ctx.beginPath();
      ctx.arc(cx,cy-size*.34,r,-Math.PI/2,TAU*(magnet?magnet/(world.rank>=5?7:5):shield/1.25)-Math.PI/2);ctx.stroke();
    }
    world.place(cx,cy,v,jump,hit/.34,1-air/JUMP,look);
    for(const p of particles){
      ctx.globalAlpha=Math.min(1,p.life*4);
      if(p.message){
        ctx.fillStyle=p.color;ctx.textAlign='center';ctx.font='bold 19px system-ui';
        ctx.strokeStyle='#2d173eab';ctx.lineWidth=3;
        ctx.strokeText(p.message,p.px,p.py-24);ctx.fillText(p.message,p.px,p.py-24);
      }else star(ctx,p.px,p.py,3,p.color);
    }
    ctx.globalAlpha=1;
    if(running)progress(clock);
  }
  function leap(){
    if(air)return;
    air=JUMP;world.effect?.('jump');
  }
  function move(p){
    if(!startTouch)return;
    const dx=(p.x-startTouch.x)*w,dy=(p.y-startTouch.y)*h;
    if(Math.hypot(dx,dy)>7)startTouch.moved=true;
    // Direct steering follows a finger immediately. A tap still chooses
    // a light's future landing point, rather than its current screen X.
    if(startTouch.moved)target=p.x;
    if(dy< -28&&!startTouch.jumped){startTouch.jumped=true;leap();}
  }
  return {
    id:'meadow',title:t('Світлячки','Fireflies'),kicker:t('НІЧНА ПРИГОДА','NIGHT ADVENTURE'),
    controls:t('Торкнись цілі або керуй стрілками. Пробіл — стрибок, P — пауза','Tap a target or use the arrows. Space to jump, P to pause'),
    instructions:t('Торкнись вогника, щоб перехопити його, або метелика, щоб стрибнути. Блакитні вмикають магніт. Уникай колючок. Три метелики дадуть '+bloomTime+' с подвійних очок без колючок.',
      'Tap a light to intercept it, or a butterfly to jump. Blue lights activate a magnet. Avoid thorns. Catch three for '+bloomTime+' seconds of double points without thorns.'),
    tip:t('Три пропуски поспіль забирають серце','Three misses in a row cost one heart'),
    stage:()=>names[(wave-1)%4]+' · '+t('Хвиля ','Wave ')+wave,
    summary:()=>t('Спіймано ','Caught ')+caught+(bouquets?t(' · Цвітіння ×',' · Blooms ×')+bouquets:''),
    layout,reset,paint,step,
    start(resume){if(!resume)announce(t('Стрибок подвоює очки','Jump for double points'));},
    cancel(){keys.clear();startTouch=null;},
    down(p){startTouch={x:p.x,y:p.y};},move,
    up(p){
      if(!startTouch||!p)return;
      const from=startTouch;
      move(p);startTouch=null;
      target=p.x;
      if(from.moved)return;
      const px=p.x*w,py=p.y*h;
      if(visitor&&Math.hypot(visitor.x*w-px,high()-py)<=34){
        target=visitor.x;
        leap();
        return;
      }
      // Tapping a moving light sends the pet to its projected landing.
      // Plain ground taps still steer freely, including away from thorns.
      let nearest=31;
      for(const o of objects){
        if(o.kind==='thorn')continue;
        const f=o.age/o.duration;
        const distance=Math.hypot(pathX(o,f)-px,pathY(f)-py);
        if(distance<nearest){nearest=distance;target=o.landing;}
      }
    },
    keyDown(e){
      if(e.key===' '||e.key==='ArrowUp')leap();
      else keys.add(e.key);
    },
    keyUp(e){keys.delete(e.key);}
  };
}

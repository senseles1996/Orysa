// Aiming, launch and landing use the same normalized coordinates even when
// the viewport rotates in midair. Only the scenery depends on pixel size.
const TAU=Math.PI*2;
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const mix=(a,b,u)=>a+(b-a)*u;
const ease=u=>u*u*(3-2*u);
const skies=[
  ['#353369','#cc748b','#ffbc8a','#fff0bc','#a87190','#c66368'],
  ['#263461','#3886ac','#92ddcf','#fff4b8','#638aba','#4b629e'],
  ['#262151','#7a54a9','#f39fbc','#ffdfc6','#734d9c','#af497f'],
  ['#10243e','#296080','#70beba','#cef6d7','#46658a','#34867e']
];
function ellipse(c,x,y,a,b,color){
  c.beginPath();c.ellipse(x,y,a,b,0,0,TAU);c.fillStyle=color;c.fill();
}
function shape(c,color,points){
  c.beginPath();c.moveTo(...points[0]);
  for(let i=1;i<points.length;i++)c.lineTo(...points[i]);
  c.closePath();c.fillStyle=color;c.fill();
}
function glow(c,x,y,r,color){
  const g=c.createRadialGradient(x,y,0,x,y,r);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  ellipse(c,x,y,r,r,g);
}
function star(c,x,y,r){
  glow(c,x,y,2.4*r,'#ffeb87b8');
  c.beginPath();
  for(let i=0;i<10;i++){
    const a=i*TAU/10-Math.PI/2,d=i%2?r*.50:r;
    c.lineTo(x+d*Math.cos(a),y+d*Math.sin(a));
  }
  c.closePath();c.fillStyle='#ffce47';c.fill();c.lineWidth=1.7;c.strokeStyle='#fffbd5';c.stroke();
}
function paintSky(c,w,h,index){
  const [top,mid,light,haze,far,stone]=skies[index];
  const g=c.createLinearGradient(0,0,0,h);
  [top,mid,light,haze,far].forEach((color,i)=>g.addColorStop([0,.32,.55,.76,1][i],color));
  c.fillStyle=g;c.fillRect(0,0,w,h);
  let seed=539;
  const rand=()=>((seed=seed*16807%2147483647)/2147483647);
  for(let i=0;i<85;i++){
    const x=rand()*w,y=rand()*h*.47;
    ellipse(c,x,y,rand()*1.3+.2,.9,'#fff5d998');
  }
  const u=Math.min(w,h),sx=w*.24,sy=h*.29,r=u*.103;
  glow(c,sx,sy,r*2.3,'#fff7c780');
  c.save();c.translate(sx,sy);c.rotate(-.31);
  c.strokeStyle='#fff5ca88';c.lineWidth=r*.087;
  c.beginPath();c.ellipse(0,0,r*1.78,r*.39,0,0,TAU);c.stroke();
  const planet=c.createLinearGradient(0,-r,0,r);
  planet.addColorStop(0,'#fffad9');planet.addColorStop(1,light);
  ellipse(c,0,0,r,r,planet);
  c.beginPath();c.ellipse(0,0,r*1.78,r*.39,0,0,Math.PI);c.stroke();
  c.restore();
  // Distant rock arches and the cloud sea are cached on the sky canvas.
  for(let j=0;j<3;j++){
    const y=h*(.60+j*.13);
    for(let i=0;i<22;i++){
      const x=w*rand(),z=u*(.04+rand()*.12),height=u*(.04+rand()*.32);
      const shade=far+['44','66','99'][j];
      c.fillStyle=shade;c.beginPath();c.moveTo(x-z,y);
      c.bezierCurveTo(x-z*.24,y-height*.31,x-z*.54,y-height,x,y-height);
      c.bezierCurveTo(x+z*.36,y-height,x+z*.25,y-height*.26,x+z,y);
      c.fill();
    }
    const cloud=c.createLinearGradient(0,y-u*.12,0,y+u*.10);
    cloud.addColorStop(0,haze);cloud.addColorStop(1,j===2?far:light);
    for(let i=0;i<64;i++){
      const x=rand()*w,z=u*(.06+.19*rand());
      ellipse(c,x,y+u*(rand()-.5)*.06,z,z*.39,cloud);
    }
    c.fillStyle=cloud;c.fillRect(0,y,w,h-y);
  }
  for(let i=0;i<8;i++){
    const x=w*(i%2?.85+rand()*.14:rand()*.15),y=h*(.37+rand()*.55),z=u*(.014+rand()*.045);
    shape(c,stone+'85',[[x-z,y],[x+z,y],[x+z*.19,y+z*1.7],[x-z*.6,y+z]]);
    ellipse(c,x,y,z,z*.18,haze+'ca');
  }
  const base=c.createLinearGradient(0,h*.84,0,h);
  base.addColorStop(0,top+'00');base.addColorStop(1,top+'de');
  c.fillStyle=base;c.fillRect(0,h*.84,w,h*.16);
}
function island(c,x,y,r,active,clock){
  c.save();c.translate(x,y);c.scale(r/78,r/78);
  // Broken basalt facets, mineral seams, moss, hanging roots and flowers.
  shape(c,'#443565',[[-78,1],[-52,41],[-19,46],[4,66],[21,42],[49,36],[78,0]]);
  shape(c,'#885078',[[-74,3],[-48,42],[-33,18],[-14,51],[-5,6]]);
  shape(c,'#c48177',[[-71,2],[-49,34],[-55,10],[-28,18],[-7,3]]);
  shape(c,'#603e6b',[[-8,9],[3,64],[27,15],[50,33],[60,9]]);
  shape(c,'#a66985',[[14,26],[22,41],[26,16],[56,9]]);
  for(let i=0;i<6;i++){
    const a=-58+i*23,b=18+10*Math.sin(i*34);
    c.strokeStyle='#29696c';c.lineWidth=2;
    c.beginPath();c.moveTo(a,3);c.quadraticCurveTo(a-6,b*.72,a+2*Math.sin(clock+i),b);c.stroke();
    ellipse(c,a-2,b-2,2.8,5,'#52ac79');
  }
  ellipse(c,0,3,78,15,'#256166');
  ellipse(c,0,0,78,14,'#59b780');
  ellipse(c,0,-3,74,10,active?'#cdf391':'#a3d789');
  ellipse(c,0,-4,63,7,active?'#fff4ab':'#b8e992');
  for(let i=0;i<6;i++){
    const x=(i%2?1:-1)*(50+Math.floor(i/2)*8);
    const a=i*7,b=-6-Math.cos(a)*5;
    shape(c,'#267563',[[x-6,-2],[x-9,b-8],[x,b],[x+6,b-5],[x+4,0]]);
    ellipse(c,x,b-5,3.4,3.4,i%3?'#fff1cd':'#ff927d');
    ellipse(c,x,b-5,1.5,1.5,'#e68d4f');
  }
  if(active){
    c.beginPath();c.ellipse(0,-1,80,15,0,0,TAU);c.lineWidth=2.5;c.strokeStyle='#fff9bd';c.stroke();
    star(c,0,-36+Math.sin(clock*3)*3,14);
  }
  c.restore();
}
export function create(world){
  const {t,ctx:c,reduced}=world;
  const names=[t('Медовий світанок','Honey dawn'),t('Блакитні скелі','Azure cliffs'),
    t('Трояндовий обрій','Rose horizon'),t('Смарагдові хмари','Jade clouds')];
  let w,h,size,base,rise,arc,clock=0,landed=0,score=0,life=3,combo=0;
  let rescue=false;
  let current,goal,from,to,progress=0,duration=0,phase='aim',held=false;
  let power=.55,aim=.72,impact=0,scroll=0,flash=0,drift=0;
  // A crystal offers an optional high or low route between two landings.
  const crystalPower=()=>landed%2?.16:.91;
  const throughCrystal=(x,strength)=>landed>=2&&Math.abs(x-goal.x)<.12&&Math.abs(strength-crystalPower())<.2;
  const region=()=>Math.floor(landed/6);
  const label=()=>t('Острів ','Island ')+(landed+1);
  function update(){
    world.status(score,life,label(),landed%6/6,combo);
  }
  function layout(width,height){
    w=width;h=height;size=world.size;
    base=h*.83;
    const space=Math.max(.13*h,base-size*.68-62);
    rise=Math.min(.245*h,space*.68);
    arc=Math.min(.17*h,space*.40);
    paintSky(world.sky,w,h,region()%4);
  }
  function platform(n){
    if(n===0)return {x:.28,r:.195,swing:0,rate:0};
    const right=n%2===1;
    const center=n<3?.28:.255+Math.random()*.105;
    return {x:right?1-center:center,r:Math.max(.103,.183-.004*n),
      swing:n<3?0:Math.min(.072,.034+.003*n),rate:.92+Math.min(1.64,n*.075)};
  }
  function xAt(p){return clamp(p.x+p.swing*Math.sin(clock*p.rate),.225,.775);}
  const radius=p=>Math.min(p.r*w,size*.46);
  function reset(){
    rescue=world.rank>=7;
    landed=score=combo=clock=impact=flash=drift=scroll=0;life=3;
    current=platform(0);goal=platform(1);phase='aim';held=false;
    aim=goal.x;power=.55;progress=0;
    paintSky(world.sky,w,h,0);update();
  }
  function aimAt(p){
    aim=clamp(p.x,.19,.81);
    power=clamp((.85-p.y)*1.68,.06,1);
  }
  function launch(){
    if(phase!=='aim')return;
    held=false;phase='flight';progress=0;
    from=xAt(current);to=aim;duration=.48+power*.43;
  }
  function land(){
    const error=Math.abs(to-xAt(goal))*w/radius(goal);
    if(error>1){
      phase='miss';combo=0;progress=0;
      if(rescue){
        rescue=false;update();
        world.announce(t('Страховка зберегла серце','Rescue saved a heart'));return;
      }
      life--;update();
      world.announce(t('Повз острів · спробуй ще','Missed · try again'),1.15);
      return;
    }
    const perfect=error<=.31;
    combo=perfect?combo+1:0;
    const crystal=throughCrystal(to,power);
    const gain=(perfect?20+5*Math.min(6,combo-1):10)+(crystal?15:0);
    landed++;score+=gain;
    const heal=combo>0&&combo%3===0&&life<3;
    if(heal)life++;
    world.collect(landed,5);
    if(landed%6===0)paintSky(world.sky,w,h,region()%4);
    const note=landed%6===0?names[region()%4]:crystal?t('Кристал','Crystal'):perfect?t('Точно в зірку','On the star'):t('Вдалий стрибок','Nice landing');
    if(landed===2)world.announce(t('Веди дугу крізь кристал за +15','Aim through the crystal for +15'),4);
    else world.announce(note+'  +'+gain+(heal?'  +1 ♥':''),1.5);
    phase='settle';scroll=0;impact=to;flash=1;
    update();world.save();
  }
  function step(dt){
    clock+=dt;drift+=dt;flash=Math.max(0,flash-dt*1.75);
    if(phase==='flight'){
      progress=Math.min(1,progress+dt/duration);
      if(progress===1)land();
    }else if(phase==='settle'){
      scroll=Math.min(1,scroll+dt/(reduced?.19:.46));
      if(scroll>=1){
        current={...goal,x:xAt(goal),swing:0};goal=platform(landed+1);
        aim=goal.x;phase='aim';scroll=0;progress=0;
      }
    }else if(phase==='miss'){
      progress=Math.min(1,progress+dt/.42);
      if(progress>=1){phase='aim';progress=0;aim=goal.x;}
    }
  }
  // Constant downward acceleration with a fixed altitude gain on each hop.
  const pathY=(u,strength=power)=>base-rise*u-4*u*(1-u)*arc*(.5+strength*.76);
  function paint(){
    c.clearRect(0,0,w,h);
    const time=reduced?0:drift;
    const offset=rise*ease(scroll);
    const x0=xAt(current),x1=xAt(goal),y1=base-rise+offset;
    const hero=world.mode!=='run';
    for(let i=1;i<32;i++){
      const px=w*((i*.3721+.008*time)%1),py=h*((i*.6175)%1);
      ellipse(c,px,py,1.35+Math.sin(time*2+i)*.65,1.6,'#fffbd2b3');
    }
    if(hero){
      const x=w*(w>h&&h<=540?.755:.5);
      island(c,x,base,size*.4,false,time);
      world.place(x,base);
      return;
    }
    island(c,x0*w,base+offset,radius(current),false,time);
    island(c,x1*w,y1,radius(goal),phase!=='settle',time);
    let x=x0,y=base,speed=0,jump=0;
    if(landed>=2&&(phase==='aim'||(phase==='flight'&&(progress<.5||!throughCrystal(to,power))))){
      const gx=(x0+goal.x)*w*.5,gy=pathY(.5,crystalPower());
      const lit=(held||phase==='flight')&&throughCrystal(aim,power);
      glow(c,gx,gy,lit?35:23,lit?'#fcffffef':'#69ffffae');
      shape(c,'#276797',[[gx,gy-13],[gx+10,gy-1],[gx,gy+14],[gx-10,gy-1]]);
      shape(c,lit?'#ffffff':'#7bfff8',[[gx,gy-11],[gx+8,gy-1],[gx-8,gy-1]]);
      shape(c,'#41ddd9',[[gx,gy+11],[gx-8,gy],[gx+1,gy]]);
    }
    if(phase==='aim'){
      if(held){
        for(let i=1;i<17;i++){
          const f=i/17;
          ellipse(c,mix(x0,aim,f)*w,pathY(f),3,3,'#423565ba');
          ellipse(c,mix(x0,aim,f)*w,pathY(f),1.9,1.9,'#fff8ca');
        }
        c.strokeStyle='#4a3056';c.lineWidth=5;
        c.beginPath();c.arc(aim*w,y1,10,0,TAU);c.stroke();
        c.strokeStyle='#fff6cb';c.lineWidth=2.5;c.stroke();
      }
    }else if(phase==='flight'){
      x=mix(from,to,progress);y=pathY(progress);
      speed=(to-from)/duration;jump=4*progress*(1-progress);
      if(!reduced)for(let i=1;i<10;i++){
        const u=Math.max(0,progress-i*.024);
        ellipse(c,mix(from,to,u)*w,pathY(u)-7,5-i*.43,5-i*.43,'#fffac6ca');
      }
    }else if(phase==='settle'){
      x=mix(impact,x1,ease(scroll));y=y1;
      if(!reduced)for(let i=0;i<11;i++){
        const a=i/11*TAU,d=35+65*(1-flash);
        ellipse(c,x*w+Math.cos(a)*d,y-18+Math.sin(a)*d*.68,3*flash,3*flash,'#fffba8');
      }
    }else{
      x=to;y=y1+progress*progress*h*.56;
    }
    ellipse(c,x*w,y+1,size*.25*(1-jump*.42),3,'#27204244');
    world.place(x*w,y,speed,jump,flash,progress,Math.sign(x1-x0));
  }
  return {
    id:'islands',title:t('Зоряні острови','Star Islands'),kicker:t('НАД ХМАРАМИ','ABOVE THE CLOUDS'),
    instructions:t('Притисни палець, щоб побачити дугу. Веди вбік для прицілу, вище — для сильнішого стрибка. Відпусти, щоб стрибнути. Цілься в зірку!','Hold to see the arc. Slide sideways to aim and up for a higher jump. Release to leap. Aim for the star!'),
    controls:t('Стрілки — приціл і сила, пробіл — стрибок, P — пауза','Arrows to aim and adjust power, Space to leap, P to pause'),
    tip:t('Три точні стрибки поспіль повертають серце','Three perfect jumps restore a heart'),
    stage:()=>names[region()%4]+' · '+label(),summary:()=>t('Вдалих стрибків · ','Landings · ')+landed,
    layout,reset,paint,step,
    start(resume){if(!resume)world.announce(t('Прицілься в острів із зіркою','Aim for the island with the star'),4);},
    cancel(){held=false;},
    down(p){if(phase==='aim'){held=true;aimAt(p);}},
    move(p){if(held)aimAt(p);},
    up(p){if(held){aimAt(p);launch();}},
    keyDown(e){
      if(phase!=='aim')return;
      if(e.key.startsWith('Arrow'))held=true;
      if(e.key==='ArrowRight'||e.key==='ArrowLeft')aim=clamp(aim+(e.key==='ArrowLeft'?-.022:.022),.19,.81);
      if(e.key==='ArrowUp'||e.key==='ArrowDown')power=clamp(power+(e.key==='ArrowUp'?.08:-.08),.06,1);
      if(!e.repeat&&(e.key===' '||e.key==='Enter'))launch();
    },
    keyUp(){}
  };
}

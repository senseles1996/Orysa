// Pearl Ricochet keeps the route identifier "bay". Simulation coordinates and
// the fixed clock are independent of CSS pixels, refresh rate and orientation.
const W=360,H=414,R=9,DT=1/120,TAU=2*Math.PI,START=32;
const clamp=(x,min,max)=>Math.max(min,Math.min(max,x));
const reefs=[
  {pearls:[[180,132],[65,240],[295,240]],
   pins:[[74,95],[286,95],[126,184],[234,184],[180,252],[98,318],[262,318]]},
  {pearls:[[103,118],[257,118],[180,226],[75,320]],
   pins:[[47,155],[180,134],[313,155],[118,212],[242,212],[160,307],[280,298]],
   springs:[[67,244],[293,244]]},
  {pearls:[[52,165],[306,172],[130,267],[236,315],[180,111]],
   pins:[[114,99],[257,106],[111,205],[275,227],[52,306],[309,331]],
   springs:[[185,185,25],[197,276]]},
  {pearls:[[180,176],[109,233],[251,233],[61,327],[299,327]],
   pins:[[66,101],[294,101],[124,141],[236,141],[42,216],[318,216],[180,330]],
   springs:[[180,98,42],[180,261,30]]},
  {pearls:[[85,115],[275,115],[41,229],[319,229],[141,310],[219,310]],
   pins:[[180,104],[88,191],[272,191],[180,250],[65,319],[295,319]],
   springs:[[157,177,27],[225,211,22]]},
  {pearls:[[180,118],[64,193],[290,175],[152,255],[258,311],[61,323]],
   pins:[[111,155],[247,145],[45,253],[225,216],[134,339],[305,260]],
   portals:[[51,98],[194,312]],springs:[[175,186,22]]},
  {pearls:[[59,95],[188,166],[306,100],[66,273],[165,300],[302,328]],
   pins:[[111,118],[256,112],[93,209],[255,230],[75,335],[212,346]],
   portals:[[163,88],[294,267]],springs:[[149,230,19],[223,287]]},
  {pearls:[[82,132],[280,132],[180,219],[80,303],[280,303],[180,352]],
   pins:[[42,83],[315,84],[135,275],[225,275],[104,212],[256,212]],
   portals:[[44,200],[315,200]],springs:[[180,116,46],[180,307,20]]}
];
const reefAt=i=>i<reefs.length?i:1+(i-1)%(reefs.length-1);
function board(index){
  const layout=reefs[reefAt(index)];
  const reverse=index>=reefs.length&&Math.floor((index-1)/(reefs.length-1))%2;
  const objects=[];
  for(const [type,r,points] of [['pearl',16,layout.pearls],['pin',13,layout.pins],['spring',19,layout.springs||[]],['portal',17,layout.portals||[]]]){
    for(const [x,y,swing=0] of points){
      objects.push({type,r,y,x:reverse?W-x:x,swing,phase:objects.length,hit:false});
    }
  }
  return objects;
}
// Keep the duel input stream small. Quantize trig results before any
// contacts so the server can repeat the shot with its own math library.
const precise=n=>Math.floor(n*1e6+.5)/1e6;
const duelLimit=1200;
function launch(angle,synced=false){
  const vx=455*Math.sin(angle),vy=455*Math.cos(angle);
  return {x:W/2,y:START,vx:synced?precise(vx):vx,vy:synced?precise(vy):vy,
    age:0,banks:0,hits:0,kick:1,synced};
}
const center=(o,time)=>o.swing?o.x+o.swing*Math.sin(time*1.8+o.phase):o.x;
// Both the guide and the live ball integrate the same contacts. Radial
// separation followed by a normal impulse preserves tangential velocity.
function advance(ball,objects,now,onHit){
  const b=ball;
  b.age+=DT;
  b.vy+=585*DT;
  b.x+=b.vx*DT;b.y+=b.vy*DT;
  if(b.x<R||b.x>W-R){
    b.x=b.x<R?2*R-b.x:2*(W-R)-b.x;
    b.vx*=-.93;b.banks++;
  }
  if(b.y<R){b.y=2*R-b.y;b.vy=Math.abs(b.vy)*.8;}
  for(const o of objects){
    if(o.hit)continue;
    const ox=center(o,now);
    const dx=b.x-(b.synced?precise(ox):ox),dy=b.y-o.y,rr=R+o.r;
    if(dx*dx+dy*dy>rr*rr)continue;
    if(o.type==='portal'){
      const exit=objects.find(p=>p.type==='portal'&&p!==o);
      o.hit=exit.hit=true;
      b.x=exit.x;b.y=exit.y;
      b.banks++;
      onHit(o);onHit(exit);
      break;
    }
    if(o.type==='pearl'){
      o.hit=true;b.hits++;
      onHit(o);continue;
    }
    const d=(b.synced?Math.sqrt(dx*dx+dy*dy):Math.hypot(dx,dy))||1,nx=dx/d,ny=dy/d;
    b.x+=nx*(rr-d+.04);b.y+=ny*(rr-d+.04);
    const vx=o.swing*1.8*Math.cos(now*1.8+o.phase);
    const approach=(b.vx-(b.synced?precise(vx):vx))*nx+b.vy*ny;
    if(approach>=0)continue;
    const spring=o.type==='spring';
    const impulse=spring?Math.max(345-approach,-approach*2.03):-approach*1.77;
    b.vx+=nx*impulse;b.vy+=ny*impulse;
    const speed=b.synced?Math.sqrt(b.vx*b.vx+b.vy*b.vy):Math.hypot(b.vx,b.vy);
    const limit=Math.max(1,speed/720);
    b.vx/=limit;b.vy/=limit;
    b.banks++;
    o.hit=true;
    onHit(o);
  }
  return b.y>=H-R;
}
function oval(c,x,y,rx,ry,fill,angle=0){
  c.beginPath();c.ellipse(x,y,rx,ry,angle,0,TAU);c.fillStyle=fill;c.fill();
}
function line(c,color,width,...p){
  c.strokeStyle=color;c.lineWidth=width;c.beginPath();
  c.moveTo(p[0],p[1]);for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);c.stroke();
}
function grad(c,y,h,...colors){
  const g=c.createLinearGradient(0,y,0,y+h);
  colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;
}
function glow(c,x,y,size,color){
  const g=c.createRadialGradient(x,y,0,x,y,size);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  oval(c,x,y,size,size,g);
}
function box(c,x,y,w,h,r,fill){
  c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
}
function pearl(c,x,y,r){
  const g=c.createRadialGradient(x-r*.35,y-r*.48,0,x,y,r);
  ['#fff','#fffdd9','#ffe2cc','#d69ac6','#9065a4','#ffeab6'].forEach((v,i)=>g.addColorStop(i/5,v));
  oval(c,x,y,r,r,g);oval(c,x-r*.27,y-r*.38,r*.24,r*.2,'#fff');
}

// Match-only mesh atlas. Each tile has its own shallow depth buffer during
// baking. After that only its image lives for the duration of this match.
function matchPieces(){
  const scene=globalThis.Orysa3D?.scene;
  if(!scene)return;
  const metal={metal:.82,rough:.15}, glass={metal:.22,rough:.11};
  const gold='#ffb84e', brass='#aa5a39', navy='#0c2149', light='#ffefaa';
  function tile(draw,pixelWidth=80,pixelHeight=pixelWidth,width=2.5){
    const image=document.createElement('canvas');
    const view=scene(image,{pixelWidth,pixelHeight,width,density:1,elevation:90,shadows:false});
    if(!view)return;
    draw(view);
    if(view.draw())return image;
  }
  const launch=tile(w=>{
    w.cylinder(0,-.3,0,1,.48,brass,metal);
    w.cylinder(0,0,0,.96,.21,light,metal);
    w.cylinder(0,.13,0,.87,.19,navy,metal);
    for(let i=0;i<12;i++){
      const a=i*TAU/12;
      w.box(.75*Math.sin(a),.23,.75*Math.cos(a),.047,.07,i%3?.12:.2,gold,{ry:i*30});
    }
    w.cylinder(0,.23,0,.58,.16,'#548db4',metal);
    w.cylinder(0,.33,0,.49,.11,'#081831');
  },100);
  const rail=tile(w=>{
    w.box(0,0,0,.59,.22,3.25,'#25476d',{...metal,round:.03});
    w.box(.142,.119,0,.08,.05,3.22,'#b2fff4');
    w.box(-.18,.115,0,.05,.05,3.24,'#50a0ba');
    w.box(0,.14,0,.67,.14,.34,gold,{...metal,round:.024});
    w.sphere(0,.23,0,.10,'#bff7ff',glass);
  },32,104,1);
  const pin=tile(w=>{
    w.cylinder(0,-.21,0,1,.24,'#84ffed',metal);
    w.cylinder(0,-.02,0,.9,.22,navy,metal);
    w.sphere(0,.08,0,.72,'#10c9e0',glass);
    w.sphere(-.20,.755,-.25,.108,'#edffff');
    for(const side of [-1,1])w.box(side*.78,.13,0,.17,.1,.12,light,metal);
  },64);
  const spring=tile(w=>{
    w.cylinder(0,-.12,0,1,.19,'#ffcaee',metal);
    w.sphere(0,0,0,.94,'#db66ff',glass);
    for(let j=0;j<6;j++){
      const a=TAU*j/6;
      w.sphere(.80*Math.sin(a),.48,.80*Math.cos(a),.098,'#fff3ff');
    }
    w.box(0,.945,0,.53,.09,.53,'#ffe4a8',{...metal,ry:45});
    w.box(0,1.01,0,.34,.09,.34,'#862dbe',{...metal,ry:45});
  });
  const jewel=tile(w=>{
    w.cylinder(0,-.26,0,1,.35,brass,metal);
    w.cylinder(0,-.05,0,.946,.15,light,metal);
    w.cylinder(0,.07,0,.853,.08,'#84464c',metal);
    w.sphere(0,.12,0,.79,'#ffdeb2',glass);
    w.sphere(-.24,.826,-.30,.12,'#fff5d7');
    for(let i=0;i<6;i++){
      const a=i*TAU/6;
      w.sphere(.802*Math.sin(a),.25,.802*Math.cos(a),.125,gold,metal);
    }
  });
  const balls=[['#ff4ead','#ffe0fa'],['#26e6dc','#dbffff']].map(([color,trim])=>tile(w=>{
    w.cylinder(0,-.02,0,1,.08,trim,metal);
    w.sphere(0,.1,0,.907,color,glass);
    w.sphere(-.28,.92,-.33,.148,'#ffffff');
  },48));
  if([launch,rail,pin,spring,jewel,...balls].every(Boolean))return {launch,rail,pin,spring,jewel,balls};
}
export function create(world){
  const {t,sky,ctx:c,reduced,duel}=world;
  if(duel&&![0,1,4].includes(duel.reef))throw new RangeError('Unknown duel reef');
  const replay=duel?.replay;
  let models=matchPieces();
  // A standalone pet room does not load the arcade renderer at startup.
  // Keep the playable fallback until the same local mesh atlas is ready.
  if(!models&&!duel&&world.ctx&&/^https?:/.test(import.meta.url)){
    const url=new URL('chat-table.js',import.meta.url);
    url.search=new URL(import.meta.url).search;
    import(url.href).then(()=>{models=matchPieces();}).catch(()=>{});
  }
  let path;
  let w,h,wide,scale,left,top,depth=0,time=0,remainder=0,points,life,ammo,streak,total,objects,remaining;
  let angle,ball,pending,delay,petJump,trail,sparks,misses,combo,stars;
  let gesture=null,charged=false,retract=false,extended=false;
  const shoot=t('Постріл','Shoot'),nudgeLabel=t('Поштовх','Nudge');
  const canNudge=()=>ball?.kick>0&&ball.age>=.08;
  let duelTicks=0,shotTick=0,shot,locked=false,restoring=false,settled=null;
  // Pauses, rendering, thinking time and the network cannot move a duel's
  // shell or jellyfish. Their only clock is the cumulative flight ticks.
  const clock=(ahead=0)=>duel?(duelTicks+ahead)*DT:time+ahead*DT;
  const tide=()=>1.35+Math.min(depth,6)*.11;
  const names=[t('Лагуна','Lagoon'),t('Риф','Reef'),t('Медузи','Jellies'),t('Грот','Grotto'),t('Глибини','Deep sea'),
    t('Вир','Vortex'),t('Течія','Current'),t('Атол','Atoll')];
  const stage=()=>names[reefAt(depth)]+(duel?'':' · '+(depth+1));
  const halfShell=!duel&&world.rank>=7?57:43;
  const shellX=()=>{
    const x=W/2+(W/2-halfShell-5)*Math.sin(clock()*tide());
    return duel?precise(x):x;
  };
  function backdrop(){
    const c=sky;
    c.fillStyle=grad(c,0,h,'#072247',['#11a4b3','#586bbf','#087799'][depth%3],'#155083','#071539');
    c.fillRect(0,0,w,h);
    glow(c,w*.42,0,h*.67,'#7fffff8a');
    // Refracted light and the silhouettes of successive rocky shelves.
    for(let i=0;i<64;i++){
      const x=w*((i*.373)%1),y=h*(.05+.07*((i*.618)%1));
      oval(c,x,y,6+(i%7)*4,.6+(i%3)*.5,'#b4ffff1e',.06*Math.sin(i));
    }
    for(let k=0;k<3;k++){
      c.beginPath();c.moveTo(0,h);
      for(let i=0;i<=100;i++){
        const f=i/100;
        c.lineTo(f*w,h*(.74+.11*k-.57*Math.pow(Math.abs(f-.5)*2,4)/(k+2)+.038*Math.sin(i*.2+k)+.014*Math.sin(i*.82)));
      }
      c.lineTo(w,h);c.fillStyle=['#062e5430','#08254848','#091b3a6a'][k];c.fill();
    }
    for(let i=0;i<13;i++){
      c.beginPath();c.moveTo(w*(i/10-.1),0);c.lineTo(w*(i/10-.06),0);
      c.lineTo(w*(i/7-.52),h);c.fillStyle='#c3ffff0b';c.fill();
    }
    for(let i=0;i<42;i++){
      const u=w*((.373*i)%1),v=h*((.618*i)%1);
      oval(c,u,v,1.5,1.5,'#afffffb8');
      if(i%4===0)glow(c,u,v,9,'#a7fff78a');
    }
  }
  function layout(width,height,safe=0){
    w=width;h=height;wide=w>h*1.06;
    const cap=(wide?76:108)+safe,bottom=wide?44:world.size*.69+55;
    scale=Math.max(.3,Math.min((w*(wide?.58:1)-26)/W,(h-cap-bottom)/(H+19),1.51));
    left=(wide?w*.34:w/2)-W*scale/2;
    top=cap+Math.max(0,(h-cap-bottom-(H+19)*scale)/2);
    backdrop();
  }
  function report(){
    if(restoring)return;
    world.status(points,life,t('Кульок ','Shots ')+ammo,1-remaining/objects.filter(o=>o.type==='pearl').length,streak,ammo);
  }
  function dive(){
    objects=board(depth);
    if(depth===5)world.announce(t('Бірюзові вири переносять кульку між собою','Twin vortices teleport the ball'),3.8);
    remaining=objects.filter(o=>o.type==='pearl').length;
    ammo=duel?6:remaining+(depth<2?3:depth<5?2:1);
    gesture=null;pending=combo=false;misses=delay=angle=0;ball=null;trail=[];sparks=[];
    report();backdrop();
  }
  function reset(){
    stars=depth=total=points=streak=time=petJump=remainder=0;
    if(duel){
      depth=duel.reef;restoring=true;locked=false;duelTicks=0;
      settled={score:0,pearls:0,used:0,done:false};
    }
    life=3;charged=false;dive();
    if(!duel)return;
    // Restore only acknowledged actions. Never call onShot during a replay.
    try{
      for(const input of duel.shots){
        if(locked)throw new RangeError('Shot after duel completion');
        angle=input[0]/1000;
        fire();
        while(ball){
          if(input[1]===shotTick)nudge(input[2]);
          fly();
        }
        if(input.length!==shot.length)throw new RangeError('Invalid duel nudge');
      }
    }finally{restoring=false;}
    petJump=angle=0;trail=[];sparks=[];
    if(replay){
      if(locked)throw new RangeError('Shot after duel completion');
      angle=replay[0]/1000;
      shotTick=0;
      // A dry run gives the timeline its exact length. The live simulation
      // still handles every contact, score, shell catch and pet reaction.
      const copy=objects.map(o=>({...o})),b=launch(angle,true);
      path=[[b.x,b.y]];
      for(let tick=0;tick<duelLimit;tick++){
        if(tick===replay[1])redirect(b,replay[2]);
        const end=advance(b,copy,clock(tick+1),()=>{});
        path.push([b.x,b.y]);
        if(end)break;
      }
    }
    report();
  }
  const heading=a=>duel?Math.round(a*1000)/1000:a;
  const aimX=x=>duel?clamp(Math.round(x),0,W):x;
  function aim(p){
    const x=(w*p.x-left)/scale-W/2,y=(h*p.y-top)/scale-START;
    const reach=Math.hypot(x,y);
    extended ||= reach>54;
    retract=extended&&reach<31;
    angle=heading(clamp(Math.atan2(x,Math.max(25,y)),-1.32,1.32));
  }
  function fire(){
    if(ball||delay||locked||!life)return;
    if(duel){
      shot=[Math.round(angle*1000)];shotTick=0;remainder=0;
      if(!restoring&&!replay)duel.onAim?.(shot.slice());
    }
    ammo--;ball=launch(angle,!!duel);
    if(!restoring&&!replay)world.effect?.('fire');
    if(charged){ball.kick=2;charged=false;}
    trail=[];report();
    if(!restoring&&!replay&&!total)world.announce(t('Торкнись ліворуч чи праворуч від кульки','Tap left or right of the ball to nudge'),1.6);
  }
  function redirect(b,x){
    const a=clamp((x-b.x)/100,-1,1);
    b.vx=320*a;b.vy=-365+100*Math.abs(a);b.kick--;
  }
  function nudge(x){
    if(!canNudge())return;
    if(duel){
      x=aimX(x);shot.push(shotTick,x);
      if(!restoring&&!replay)duel.onAim?.(shot.slice());
    }
    redirect(ball,x);
    if(!restoring&&!replay)world.effect?.('push');
    burst(ball.x,ball.y,'#84ffff','');
    petJump=.42;
  }
  function burst(x,y,color,text){
    sparks.push({x,y,color,text,life:.58});
  }
  function hit(o){
    const x=center(o,clock());
    if(!restoring&&!replay&&o.type!=='pearl')world.effect?.(o.type==='pin'?'bank':o.type);
    if(o.type==='portal'){burst(x,o.y,'#67ffdf','');return;}
    if(o.type==='spring'){
      burst(x,o.y,'#fbbcff','');return;
    }
    const target=o.type==='pearl';
    const gain=target?50*ball.hits+Math.min(ball.banks,5)*10:5;
    points+=gain;
    if(target){
      total++;remaining--;petJump=.42;
      streak=ball.hits;
      if(!duel)world.collect(total,5);
      if(!restoring&&streak>1)world.announce(t('Серія ×','Combo ×')+streak+'  ·  +'+gain,1.5);
      else if(!restoring&&ball.banks)world.announce(t('Рикошет! +','Bank shot! +')+gain,1.3);
    }
    burst(x,o.y,target?'#fff1a3':'#8bffef','+'+gain);
    report();if(!duel)world.save();
  }
  function finishDuelShot(caught){
    if(caught){
      points+=30;petJump=.42;
      burst(ball.x,H-10,'#a7ffef','+30');
      if(!restoring)world.announce(t('Мушля · +30','Shell · +30'),1.2);
    }
    if(!remaining)points+=ammo*50;
    ball=null;streak=0;
    settled={score:points,pearls:total,used:6-ammo,done:!remaining||!ammo};
    locked=!restoring||settled.done;
    report();
    if(!restoring&&!replay)duel.onShot(shot);
  }
  function finishShot(){
    if(!ball.hits)misses++;
    if(ball.hits>=2)combo=true;
    gesture=null;
    const caught=Math.abs(ball.x-shellX())<=halfShell;
    // A jelly only gives one impulse per shot.
    for(const o of objects)if(o.type==='spring')o.hit=false;
    if(duel)return finishDuelShot(caught);
    if(caught){
      ammo++;petJump=.42;
      burst(ball.x,H-10,'#a7ffef','+1');
      charged=world.rank>=13;
      world.announce(charged?t('Улов! Наступна кулька має два поштовхи','Caught! Two nudges next shot'):
        t('Мушля повернула кульку!','Shell catch! Shot refunded'),1.6);
    }
    ball=null;delay=.32;streak=0;
    if(!remaining){
      pending=true;delay=.88;
      const earned=1+Number(combo)+Number(!misses);
      const bonus=ammo*20+50*(earned-1);
      stars+=earned;points+=bonus;
      world.announce('★'.repeat(earned)+'☆'.repeat(3-earned)+'   '+stage()+'   +'+bonus,2);
    }else if(!ammo){
      if(--life){ammo=3;world.announce(t('Ще 3 кульки · −1 ♥','3 more shots · −1 ♥'),1.5);}
    }
    report();world.save();
  }
  function fly(){
    if(duel){duelTicks++;shotTick++;}
    const banks=ball.banks;
    if(advance(ball,objects,clock(),hit)||(duel&&shotTick>=duelLimit))finishShot();
    else if(!restoring&&ball.banks!==banks&&(ball.x<R+7||ball.x>W-R-7)){
      if(!replay)world.effect?.('bank');
      burst(ball.x<W/2?0:W,ball.y,'#97ffec','');
    }
  }
  function step(dt){
    // Contact duration never changes the simulation clock or spends a nudge.
    remainder+=dt;
    // At a tick boundary, summing e.g. 144 frame slices can fall just
    // below DT. Keep the shell and moving bumpers on the same tick.
    while(remainder+1e-10>=DT&&life){
      time+=DT;remainder-=DT;
      petJump=Math.max(0,petJump-DT);
      for(const s of sparks)s.life-=DT;
      while(sparks.length&&sparks[0].life<=0)sparks.shift();
      if(delay){
        delay=Math.max(0,delay-DT);
        if(!delay&&pending){depth++;dive();}
      }else if(ball){
        if(replay&&replay[1]===shotTick){
          nudge(replay[2]);
          world.announce(t('Поштовх','Nudge'),1);
        }
        trail.push([ball.x,ball.y]);if(trail.length>14)trail.shift();
        fly();
      }
    }
  }
  // Retain the visible section of the path when paused or rotated. Show
  // exactly where the impulse changed the course, even in reduced motion.
  function trace(){
    const pivot=replay[1];
    const end=Math.min(shotTick,path.length-1);
    c.save();
    c.setLineDash([2,5]);c.lineWidth=2;
    c.beginPath();c.moveTo(...path[0]);c.strokeStyle='#acfffbcd';
    for(let i=1;i<=end;i++){
      c.lineTo(...path[i]);
      if(i===pivot){
        c.stroke();c.beginPath();c.moveTo(...path[i]);c.strokeStyle='#ffbafa';
      }
    }
    c.stroke();
    if(pivot<end){
      const [x,y]=path[pivot];
      c.setLineDash([]);
      oval(c,x,y,7,7,'#eb98f4');c.strokeStyle='#fff';c.stroke();
      oval(c,x,y,3,3,'#58326f');
    }
    c.restore();
  }
  function guide(){
    if(gesture&&retract){
      oval(c,W/2,START,29,29,'#ff8aa522');
      c.strokeStyle='#ff97b0';c.lineWidth=3;c.stroke();
      return;
    }
    const copy=objects.map(o=>({...o})),b=ball?{...ball}:launch(angle,!!duel);
    if(ball)redirect(b,aimX(gesture.x));
    const startBanks=b.banks;
    let first;
    for(let i=1;i<=112;i++){
      const banks=b.banks;
      const done=advance(b,copy,clock(i),o=>{if(o.type==='pearl'&&!first)first=o;});
      if(banks!==b.banks){
        // Mark each predicted contact, even when it falls between dots.
        oval(c,b.x,b.y,7,7,'#0e3548c9');c.strokeStyle='#90ffe6';c.lineWidth=1.7;c.stroke();
        oval(c,b.x,b.y,2.8,2.8,'#efffff');
      }
      if(i%5===0){
        const r=3.25*(1-i/200);
        oval(c,b.x,b.y,r,r,b.banks?'#81fff7':'#fff7cb');
      }
      if(done||b.banks-startBanks>2||first)break;
    }
    if(first){
      oval(c,first.x,first.y,26,26,'#fff4b412');c.strokeStyle='#fffdda';c.lineWidth=1.4;c.stroke();
    }
  }
  function target(o){
    const x=center(o,clock()),y=o.y,r=o.r;
    c.save();c.translate(x,y);
    if(o.type==='pearl'){
      const pulse=reduced?0:Math.sin(time*3+o.phase)*2;
      glow(c,0,0,47+pulse,'#ffbd4da3');
      c.rotate(reduced?0:time*.4+o.phase);
      for(let j=0;j<4;j++){
        c.rotate(TAU/4);
        c.beginPath();c.arc(0,0,21,.12,1.3);
        c.strokeStyle='#ffcf72';c.lineWidth=2.4;c.stroke();
        oval(c,20,0,3,1.75,'#fff7c5');
      }
      c.rotate(reduced?0:-time*.4-o.phase);
      oval(c,0,0,21,21,'#e3a24355');
      c.lineWidth=.8;c.strokeStyle='#ffdb81';c.stroke();
      if(models)c.drawImage(models.jewel,-r*1.25,-r*1.25,r*2.5,r*2.5);
      else pearl(c,0,0,r);
      c.rotate(reduced?.5:time*.6+o.phase);
      for(const side of [-1,1]){
        oval(c,side*21,0,2.5,2.5,'#ffffec');
        line(c,'#ffffe2',1.4,side*21,-5,side*21,5);
      }
    }else if(o.type==='portal'){
      glow(c,0,0,34,'#19ffcfbb');
      oval(c,0,0,17,17,'#012049');
      c.rotate(reduced?0:time*2.8);
      for(let j=0;j<4;j++){
        c.rotate(Math.PI/2);
        c.beginPath();c.moveTo(0,-19);c.quadraticCurveTo(20,-8,4,3);
        c.strokeStyle=j%2?'#50ffc4':'#c2ffff';c.lineWidth=2.8;c.stroke();
      }
    }else if(o.type==='spring'){
      const lift=reduced?0:Math.sin(time*5+o.phase)*4;
      glow(c,0,0,36,'#df78ffad');
      for(let i=-1;i<=1;i++){
        c.beginPath();c.moveTo(i*10,6);c.quadraticCurveTo(i*9+lift,17,i*10-lift,24);
        c.lineWidth=3;c.strokeStyle='#ffb4ee';c.stroke();
      }
      if(models){
        c.rotate(reduced?0:clock()*.9+o.phase);
        c.drawImage(models.spring,-r*1.25,-r*1.25,r*2.5,r*2.5);
      }else{
        oval(c,0,-2,r,r-2,grad(c,-19,34,'#fff7ff','#fa96ea','#9b35c6'));
        oval(c,-6,-11,6,3,'#fff8ffbd',-.47);
        for(const side of [-1,1])oval(c,side*6,1,2.4,3.2,'#521a77');
      }
    }else if(models){
      oval(c,0,3,r+1,r+1,'#0318388a');
      c.drawImage(models.pin,-r*1.25,-r*1.25,r*2.5,r*2.5);
    }else{
      oval(c,0,3,r+1,r+1,'#0318388a');
      oval(c,0,0,r,r,grad(c,-r,2*r,'#bdfff8','#15b9ce','#066499'));
      c.lineWidth=1.5;c.strokeStyle='#9cffff';c.stroke();
      oval(c,0,0,9,9,'#0d658677');
      c.beginPath();c.arc(0,0,10,.48,2.5);
      c.lineWidth=1;c.strokeStyle='#cdf9ff95';c.stroke();
      oval(c,-4,-7,5,2.3,'#e6ffff',-.44);
      oval(c,4,6,3,1.7,'#5df6dd',-.4);
    }
    c.restore();
  }
  function catcher(){
    c.save();c.translate(shellX(),H);c.scale(halfShell/43,1);
    glow(c,0,0,46,'#7bffe987');
    for(let i=-3;i<=3;i++){
      const x=i*9.4;
      oval(c,x,8-Math.abs(i),14,14,grad(c,-10,32,'#fff8db','#ffb981','#c27790'),i*.27);
    }
    for(let i=-3;i<=3;i++){
      line(c,'#fff5c494',1.6,i*11,1,0,20);
    }
    oval(c,0,0,43,7,'#5d3657');
    c.strokeStyle='#ffeeb2';c.lineWidth=3;c.stroke();
    oval(c,0,-1,36,4,'#69ffdf88');pearl(c,0,16,5);c.restore();
  }
  function paint(){
    c.clearRect(0,0,w,h);c.lineJoin=c.lineCap='round';
    for(let i=0;i<26;i++){
      const u=w*((i*.618)%1)+Math.sin(i+(reduced?0:time*.72))*5,v=h-((h*i*.371+(reduced?0:time*(10+i%6*3)))%h);
      c.strokeStyle='#b7fffe52';c.lineWidth=1;oval(c,u,v,2+i%5,2+i%5,'#bffff611');c.stroke();
    }
    // Silhouettes stay behind the playfield and out of the aiming guide.
    for(let i=0;i<8;i++){
      const x=((reduced?0:time*17)+(i*.087+.17)*(w+124))%(w+124)-62;
      const y=h*.146+Math.sin(i*14+(reduced?0:time*.98))*10;
      const r=6+4*Math.cos(i*3.7);
      oval(c,x,y,r,r*.38,'#06496960');
      line(c,'#06496960',r*.3,x-r*1.33,y-r*.4,x-r*.95,y,x-r*1.33,y+r*.4);
    }
    const run=world.mode==='run',unit=world.size;
    const foot=wide?h*.804:Math.min(h-45,top+(H+18)*scale+unit*.68);
    const px=wide?w*.805:run?clamp(left+shellX()*scale,unit*.48,w-unit*.48):w/2;
    if(run){
      c.save();c.translate(left,top);c.scale(scale,scale);
      box(c,0,0,W,H,21,grad(c,0,H,'#092c5070','#0e3567b0','#021437a8'));
      c.lineWidth=1;c.strokeStyle='#b8fffe45';c.stroke();
      for(const x of [0,W]){
        if(models){
          c.save();c.translate(x,0);if(x)c.scale(-1,1);
          for(let i=0;i<7;i++)c.drawImage(models.rail,-10,24+i*52,16,52);
          c.restore();
          continue;
        }
        line(c,'#82fcfa44',5,x,23,x,H-26);
        line(c,'#9bfff9',1.5,x,30,x,H-34);
        for(let i=0;i<7;i++)oval(c,x,49+i*52,2,4,'#c0ffff');
      }
      if(replay&&shotTick)trace();
      for(const o of objects){
        if(!o.hit)target(o);
        else if(o.type==='spring'||o.type==='portal'){c.globalAlpha=.2;target(o);c.globalAlpha=1;}
      }
      // Preview a nudge against the live ball, using a clone of the
      // collision state. Preview time never alters the replay clock.
      if((!ball&&!delay&&!locked)||(ball&&gesture?.shot===ball&&canNudge()))guide();
      c.save();c.translate(W/2,START);c.rotate(-angle);
      if(models)c.drawImage(models.launch,-26.25,-26.25,52.5,52.5);
      else{oval(c,0,0,21,21,'#133551');c.strokeStyle='#ffe6a5';c.lineWidth=2.5;c.stroke();}
      c.beginPath();c.moveTo(-15,9);c.lineTo(0,31);c.lineTo(15,9);
      c.fillStyle='#ffd88e';c.fill();c.restore();
      catcher();
      if(!reduced&&ball)for(let i=0;i<trail.length;i++){
        c.globalAlpha=i/24;
        oval(c,...trail[i],2+i*.4,2+i*.4,ball.kick?'#bafff8':'#ffc7ff');
      }
      c.globalAlpha=1;
      if(ball||(!delay&&!locked)){
        const {x,y,kick}=ball||{x:W/2,y:START,kick:1};
        if(!replay&&canNudge()){
          // The outer arc is a readiness signal, not a charge timer.
          c.beginPath();c.arc(x,y,R+10,-Math.PI*.83,-Math.PI*.17);
          c.strokeStyle='#e1fffa';c.lineWidth=2.7;c.stroke();
          line(c,'#e1fffa',2.4,x-4,y-R-8,x,y-R-12,x+4,y-R-8);
        }
        if(kick===2||charged){
          oval(c,x,y,R+6,R+6,'#ffe58333');c.strokeStyle='#ffe583';c.lineWidth=2;c.stroke();
        }
        glow(c,x,y,26,kick?'#92fffcce':'#ff97f4e3');
        if(models){
          c.save();c.translate(x,y);
          if(!reduced&&ball)c.rotate((ball.x-W/2)/R);
          c.drawImage(models.balls[kick?1:0],-R*1.25,-R*1.25,R*2.5,R*2.5);
          c.restore();
        }else{
          oval(c,x,y,R,R,kick?'#65fff1':'#ff84d5');c.strokeStyle='#fff';c.lineWidth=2.2;c.stroke();
          oval(c,x-3,y-3,3,3,'white');
        }
      }
      c.textAlign='center';c.font='800 18px system-ui';
      for(const s of sparks){
        const f=1-s.life/.58;
        c.globalAlpha=Math.min(1,2-f*2);
        if(!reduced)for(let j=0;j<10;j++){
          const d=(20+j%3*9)*Math.sqrt(f),a=j*TAU/10;
          oval(c,s.x+Math.cos(a)*d,s.y+Math.sin(a)*d+f*f*13,2,2,s.color);
        }
        c.fillStyle=s.color;c.fillText(s.text,s.x,s.y-14-(reduced?0:f*32));
      }
      c.restore();
      if(!duel&&(wide||top>153)){
        // Show progress without obscuring the moving ball or daily target.
        const u=wide?w*.805:w/2,v=wide?h*.405:top-22;
        const names=[t('Риф','Clear'),t('Серія','Combo'),t('Без промахів','Perfect')];
        const dx=wide?Math.min(85,w*.105):Math.min(100,w*.29);
        c.font='650 '+Math.min(wide?11:12,w*.034)+'px system-ui';c.textAlign='center';
        for(let j=0;j<3;j++){
          const on=[!remaining,combo||ball?.hits>=2,!misses&&!remaining][j];
          c.fillStyle=on?'#ffebad':'#d6edef';
          c.fillText((on?'★ ':'☆ ')+names[j],u+(j-1)*dx,v,dx-6);
        }
      }
      const label=stage()+'   ·   '+t('Перлин ','Pearls ')+remaining;
      c.font='650 '+Math.min(15,w*.036)+'px system-ui';c.textAlign='center';
      const u=wide?px:left+W*scale-9,v=wide?h*.315:top+21;
      c.fillStyle='#e1ffff';
      if(wide)c.fillText(label,u,v,w*.32);
      else if(!replay){
        c.textAlign='left';c.fillText(stage(),left+11,v,W*scale*.36);
        c.textAlign='right';c.fillText(t('Перлин ','Pearls ')+remaining,u,v,W*scale*.36);
      }
    }
    // The pet rides the shell's wake on a nacre disc.
    const pad=unit*.415;
    oval(c,px,foot+4,pad,unit*.066,grad(c,foot,unit*.09,'#50649d','#133360','#59b9d1'));
    oval(c,px,foot,pad,unit*.061,grad(c,foot-unit*.07,unit*.13,'#89ffea','#4988a9','#224172'));
    c.strokeStyle='#a7fff4';c.lineWidth=1.2;c.stroke();
    oval(c,px,foot,unit*.35,unit*.05,'#042342a3');
    const jump=run&&!reduced?Math.sin(petJump/.42*Math.PI):0;
    const speed=wide||!run||reduced||(duel&&!ball)?0:Math.cos(clock()*tide())*.56;
    world.place(px,foot-jump*unit*.05,speed,jump,0,0,ball?ball.x/W-.5:Math.sin(angle));
  }
  function cancel(){
    if(gesture&&!gesture.shot)angle=gesture.before;
    gesture=null;retract=extended=false;
  }
  function updateAction(button){
    const label=ball?nudgeLabel+(ball.kick>1?' ×2':''):shoot;
    const disabled=!!(locked||delay||!life||ball&&!canNudge());
    if(button.textContent!==label)button.textContent=label;
    if(button.disabled!==disabled)button.disabled=disabled;
  }
  return {
    id:'bay',recordId:'ricochet',title:t('Перлинний рикошет','Pearl Ricochet'),kicker:t('РИФ','REEF'),
    controls:t('Торкнись, щоб прицілитися. Стрілки уточнюють напрямок, Enter для пострілу й поштовху.',
      'Tap to aim. Arrows adjust the angle, Enter shoots or nudges.'),
    instructions:t('Торкнись цілі й натисни «Постріл» або зроби короткий змах. У польоті торкнись поля для поштовху. ',
      'Tap a target, then Shoot, or flick to launch. Tap the field in flight to nudge. ')+
      (duel?t('Збери всі перлини за шість пострілів.','Collect all the pearls in six shots.'):
       t('Мушля внизу повертає спійману кульку.','Catch the ball in the shell to recover your shot.')),
    tip:duel?t('Мушля +30 · кожна збережена кулька +50','Shell +30 · each spare shot +50'):
      t('Зірки за збір усіх перлин, серію та гру без промахів','Stars for clearing a reef, a combo and no misses'),
    layout,reset,paint,step,stage,cancel,
    replayFrame:replay?()=>({tick:shotTick,length:path.length-1,done:locked}):null,
    launchReplay:replay?fire:null,
    duelState:()=>({...settled}),
    resumeDuel(){if(duel&&!settled.done)locked=false;},
    summary:()=>t('Перлин · ','Pearls · ')+total+(duel?'':'  ·  ★ '+stars),
    start(resume){if(!resume)world.announce(t('Торкнись цілі й натисни «Постріл»','Tap a target, then Shoot'),4);},
    updateAction,
    down(p){
      if(replay||delay||locked||gesture||ball&&!canNudge())return;
      gesture={start:p,before:angle,shot:ball,x:(w*p.x-left)/scale};
      if(!ball){extended=retract=false;aim(p);}
    },
    move(p){
      if(!gesture)return;
      if(gesture.shot)gesture.x=(w*p.x-left)/scale;
      else aim(p);
    },
    up(p){
      if(!gesture)return;
      if(gesture.shot){
        if(gesture.shot===ball)nudge((w*p.x-left)/scale);
        gesture=null;
        return;
      }
      const from=gesture.start;
      const flick=Math.hypot((p.x-from.x)*w,(p.y-from.y)*h)>=22;
      aim(flick?p:from);
      if(retract)return cancel();
      gesture=null;
      if(flick)fire();
      // A tap leaves the updated guide in place without using ammunition.
    },
    keyDown(e){
      if(replay||delay||gesture||locked)return;
      if(e.key==='Enter'||e.key===' '){
        if(!e.repeat){if(ball)nudge(ball.x+Math.sin(angle)*130);else fire();}
        return;
      }
      const dx=Number(e.key==='ArrowRight')-Number(e.key==='ArrowLeft');
      const dy=Number(e.key==='ArrowDown')-Number(e.key==='ArrowUp');
      angle=heading(clamp(angle+dx*.045+dy*.012,-1.32,1.32));
    },keyUp(){}
  };
}

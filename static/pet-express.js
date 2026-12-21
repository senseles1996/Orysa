// The track uses time-to-contact, independent of the camera, aspect and pixel ratio.
// Every row has a clear lane at most one switch from the previous clear lane.
const palettes=[
  ['#100f34','#42277f','#f46791','#ffcf83','#59fff4','#ff58db'],
  ['#091730','#114176','#39bacb','#ccffcd','#a4ff79','#69caff'],
  ['#201340','#6c2172','#ed6c58','#ffdf9f','#ff96dd','#ffb94b']
];
const tau=Math.PI*2;
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
function poly(c,color,...points){
  c.fillStyle=color;c.beginPath();c.moveTo(points[0],points[1]);
  for(let i=2;i<points.length;i+=2)c.lineTo(points[i],points[i+1]);
  c.closePath();c.fill();
}
function oval(c,color,x,y,a,b){
  c.fillStyle=color;c.beginPath();c.ellipse(x,y,a,b,0,0,tau);c.fill();
}
function rect(c,color,x,y,w,h){c.fillStyle=color;c.fillRect(x,y,w,h);}
function fade(c,y,h,colors){
  const g=c.createLinearGradient(0,y,0,y+h);
  colors.forEach((s,i)=>g.addColorStop(i/(colors.length-1),s));
  return g;
}
function halo(c,x,y,r,color){
  const g=c.createRadialGradient(x,y,0,x,y,r);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  rect(c,g,x-r,y-r,2*r,2*r);
}
export function create(world){
  const {sky,ctx:c,t,rank,reduced}=world;
  const names=[t('Затока','Bay'),t('Полярна ніч','Polar Night'),t('Світанок','Dawn')];
  let w,h,cx,top,floor,gap,palette,zone=0;
  let time,scroll,lane,aim,air,hurt,shield,boost,score,combo,fish,life,serial,next,safe,drag;
  const rows=[],spark=[];
  const project=z=>.085+.915*Math.pow(Math.max(z,0),1.7);
  function city(){
    const [night,dusk,mist,light,a,b]=palette=palettes[zone%3];
    // Seed the scenery so turning a phone never rerolls a run.
    let seed=123+zone;
    const rand=()=>((seed=seed*16807%2147483647)/2147483647);
    const r=Math.min(.15*w,.107*h),sun=top-1.03*r;
    rect(sky,fade(sky,0,top,[night,dusk,mist,light]),0,0,w,h);
    for(let i=0;i<118;i++){
      const x=w*rand(),y=top*rand();
      rect(sky,'#ffedd5a8',x,y,1.4,1.4);
      if(i%13===0)halo(sky,x,y,6,'#fffacf97');
    }
    halo(sky,cx,sun,r*2.7,light+'af');
    sky.save();sky.beginPath();sky.arc(cx,sun,r,0,tau);sky.clip();
    const disk=fade(sky,sun-r,2*r,['#fffae4',light,mist]);
    rect(sky,disk,cx-r,sun-r,2*r,r);
    for(let i=0;i<9;i++)rect(sky,disk,cx-r,sun+i*r/9,2*r,r/9*(.95-i*.062));
    sky.restore();
    for(let i=0;i<18;i++){
      const x=w*rand(),y=top*(.43+.52*rand());
      poly(sky,'#ffe7bf29',x-r,y,x+r*.9,y,x+r*.48,y-r*.056);
    }
    rect(sky,fade(sky,top,h-top,[mist,dusk,night,'#09071b']),0,top,w,h-top);
    for(let i=0;i<300;i++){
      const y=rand(),x=rand()*w;
      rect(sky,Math.abs(x-cx)<r?light+'72':a+'35',x,top+y*y*(h-top),rand()*gap*.21,1);
    }
    for(let layer=0;layer<3;layer++){
      for(let x=-r*.5;x<w;){
        const d=r*(.18+rand()*.43),edge=Math.min(1,Math.abs(x+d/2-cx)/(gap*1.3));
        const height=(.18+rand()*1.8+layer*.55)*edge*r,base=top+layer*.06*r,y=base-height;
        const color=[dusk+'8a','#281f56','#141337'][layer],neon=rand()<.5?a:b;
        if(edge>.42||!layer){
          rect(sky,color,x,y,d,height);
          if(layer)rect(sky,'#100e2f91',x+d*.68,y,d*.32,height);
          if(rand()>.44){
            rect(sky,color,x+d*.3,y-d*.28,d*.4,d*.34);
            rect(sky,color,x+d*.5,y-d,1,d);
            oval(sky,neon,x+d*.5,y-d,1.2,1.2);
          }
          if(layer){
            for(let j=5;j<height-2;j+=5)for(let k=3;k<d-2;k+=5)
              if(rand()>.65)rect(sky,rand()<.4?'#ffe69d9a':neon+'74',x+k,y+j,2,2);
            rect(sky,neon,x+1,y,1.6,height*.54);
            rect(sky,neon+'66',x,y,d,1);
            rect(sky,neon+'38',x,base,1,height*.62);
          }
        }
        x+=d+rand()*3;
      }
    }
    const road=fade(sky,top,h-top,['#6c528d','#292052','#0c122e']);
    const xAt=(i,k)=>cx+i*gap*k;
    const end=(h-top)/(floor-top);
    function rail(i,width,color){
      poly(sky,color,cx,top,xAt(i-width,end),h,xAt(i+width,end),h);
    }
    rail(0,1.56,road);
    for(const sign of [-1,1]){
      const color=sign===1?b:a;
      rail(1.48*sign,.08,color+'40');rail(1.53*sign,.017,color);
      rail(1.39*sign,.006,color);rail(.5*sign,.009,'#c7cbff88');
      rail(.5*sign,.034,color+'13');
    }
    halo(sky,cx,top,gap*.64,light+'ec');
  }
  function track(){
    const [,,,,a,b]=palette;
    for(let i=0;i<17;i++){
      const k=project((i+scroll%1)/14),x=gap*1.5*k,y=top+(floor-top)*k;
      rect(c,'#e7eaff40',cx-x,y,x*2,Math.max(.6,k*1.4));
      for(const sign of [-1,1]){
        const color=sign<0?a:b,xx=cx+sign*x;
        rect(c,color,cx+x*sign*.33-1,y,2*k,-7*k);
        if((i+Math.floor(scroll))%3===0){
          rect(c,'#191332',xx-4*k,y,8*k,-gap*.72*k);
          rect(c,color,xx-2*k,y,4*k,-gap*.66*k);
          halo(c,xx,y-gap*.65*k,15*k,color+'c8');
          rect(c,'white',xx-2*k,y-gap*.68*k,4*k,6*k);
        }
      }
    }
  }
  function token(type,x,y,s){
    c.save();c.translate(x,y);c.scale(s,s);
    if(type==='fish'||type==='shield'){
      const gold=type==='fish';
      oval(c,gold?'#ffb44d62':'#67fffa60',0,0,.78,.15);
      c.translate(0,-.88+(reduced?0:.07*Math.sin(time*5+x)));
      halo(c,0,0,1.62,gold?'#ffb339ed':'#7bffffdf');
      if(gold){
        c.scale(Math.sin(x*.03)>0?-1:1,1);
        poly(c,'#ffbd42',-.25,-.3,.33,-.77,.26,-.12,.88,-.49,.77,0,.88,.49,.24,.15,.29,.68,-.3,.32);
        oval(c,fade(c,-.53,1,['#ffffd6','#ffdd56','#ff8122']),-.15,0,.68,.52);
        oval(c,'#583052',-.48,-.08,.095,.11);
        poly(c,'#fff9ae',-.08,-.08,.34,-.26,.26,.16,.02,.23);
        oval(c,'white',-.18,-.29,.19,.058);
      }else{
        poly(c,'#caffff',-.64,-.52,0,-.79,.64,-.52,.56,.24,0,.82,-.56,.24);
        poly(c,'#2089d1',-.47,-.4,0,-.6,.47,-.4,.39,.18,0,.6,-.39,.18);
        poly(c,'#75fff9',0,-.6,.47,-.4,.39,.18,0,.6);
      }
    }else{
      const tall=type==='train',roof=tall?-3.75:-1.13;
      oval(c,'#140e30c4',0,0,1.57,.23);
      poly(c,'#ff765a',-1.38,0,-1.38,roof+.24,-1.11,roof,1.11,roof,1.38,roof+.24,1.38,0);
      rect(c,'#351339',-1.28,roof+.24,2.56,-roof-.29);
      if(tall){
        rect(c,'#100f2c',-1.15,-3.35,2.3,1.85);
        rect(c,'#943765',-1.15,-3.35,2.3,.22);
        for(const sign of [-1,1])poly(c,'#ff725f',-sign*.56,-2.9,-sign*.38,-3.02,sign*.56,-2.02,sign*.38,-1.88);
      }
      for(let i=-1;i<2;i++){
        const m=i*.77;
        poly(c,'#ffcd74',m-.32,-.4,m,-.83,m+.32,-.4,m+.32,-.12,m,-.48,m-.32,-.12);
      }
      for(const sign of [-1,1]){
        halo(c,sign*1.12,roof+.16,.58,'#ff4945');
        oval(c,'#fff4bf',sign*1.12,roof+.16,.12,.11);
      }
    }
    c.restore();
  }
  function burst(x,color){
    if(reduced)return;
    for(let i=0;i<13;i++)spark.push({x,y:floor-20,dx:Math.cos(i*2.4)*gap*1.4,dy:-Math.random()*gap*2,color,ttl:.45});
  }
  function board(x,y,jump,run){
    const a=boost?'#fff394':palette[4],b=palette[5],size=world.size*.33;
    oval(c,'#0b062a8f',x,floor+8,size*.97,size*.19);
    if(run){
      for(const sign of [-1,1]){
        const xx=x+sign*size*.54;
        poly(c,a+'77',xx-8,y,xx+8,y,xx+sign*10,h+20);
        rect(c,a,xx-1,y,2,(h-y)*.48);
      }
    }
    halo(c,x,y,size*1.16,a+'ab');
    oval(c,b,x,y+3,size,size*.23);
    oval(c,a,x,y,size,size*.22);
    oval(c,'#151d45',x,y,size*.92,size*.18);
    rect(c,'#fff9cd',x-size*.37,y+size*.16,size*.74,3);
    if(shield||hurt>.45){
      const mid=y-size*.83;
      oval(c,'#87ffff21',x,mid,size*1.07,size*1.07);
      c.lineWidth=2;c.strokeStyle=hurt?'#ff7d8a':a;c.stroke();
    }
    world.place(x,y,0,jump,hurt,0,run?clamp((aim-lane)*2,-1,1):0);
  }
  function paint(){
    c.clearRect(0,0,w,h);
    track();
    for(let i=rows.length-1;i>=0;i--){
      const row=rows[i],z=1-(row.at-time)/row.travel;
      if(z<0)continue;
      const k=project(z);
      for(const item of row.items)if(item.type){
        token(item.type,cx+item.lane*gap*k,top+(floor-top)*k,gap*.277*k);
      }
    }
    const run=world.mode==='run',jump=run?Math.sin(air*Math.PI):0;
    const x=run?cx+lane*gap:(w>h&&h<=540?.76*w:cx);
    board(x,floor-jump*gap*.93,jump,run);
    for(const p of spark)rect(c,p.color,p.x,p.y,4*p.ttl/.45,7);
    if(run&&hurt>.64)rect(c,'#ff346020',0,0,w,h);
  }
  function report(){
    world.status(score,life,names[zone%3]+' · '+(zone+1),(fish%15)/15,combo);
  }
  function spawn(){
    const n=serial++,difficulty=Math.min(1,n/65);
    if(n>=3&&n%3!==1){
      safe=safe===0?(Math.random()<.5?-1:1):0;
    }
    const items=[{lane:safe,type:'fish'}];
    const sides=[-1,0,1].filter(x=>x!==safe);
    if(Math.random()<.5)sides.reverse();
    if(n>=3){
      items.push({lane:sides[0],type:n>10&&n%3===0?'train':'barrier'});
      if(n%7===4)items.push({lane:sides[1],type:'shield'});
      else if(n>8&&n%3!==2)items.push({lane:sides[1],type:'barrier'});
    }
    rows.push({at:next,travel:2.75-difficulty*.7,items});
    next+=.88-.34*difficulty;
  }
  function contact(row){
    row.passed=true;
    for(const item of row.items){
      const close=Math.abs(item.lane-lane)<.51;
      if(item.type==='fish'){
        if(close||boost>0){
          fish++;combo++;
          score+=(10+Math.min(10,combo-1)*2)*(boost?2:1);
          burst(cx+lane*gap,'#ffeb87');
          item.type=null;
          if(combo%8===0){
            boost=3.2;world.announce(t('Турбо! Магніт і подвійні очки','Turbo! Magnet and double points'));
          }
          if(fish%15===0){zone++;city();world.save();}
          world.collect(fish,8);
        }else combo=0;
      }else if(close&&item.type==='shield'){
        shield=true;item.type=null;world.announce(t('Щит активний','Shield active'),1.45);
      }else if(close&&!hurt){
        if(item.type==='barrier'&&air>.09&&air<.91){
          score+=25;burst(cx+lane*gap,'#67fffe');
        }else{
          if(shield){shield=false;world.announce(t('Щит захистив тебе','Shield saved you'),1.3);}
          else{life--;combo=0;boost=0;}
          hurt=.88;burst(cx+lane*gap,'#ff7867');
        }
        item.type=null;
      }
    }
    report();
  }
  function step(dt){
    time+=dt;scroll+=dt*(2.3+Math.min(1.4,time*.025));
    lane+=clamp(aim-lane,-dt*6.6,dt*6.6);
    air=Math.max(0,air-dt/.71);hurt=Math.max(0,hurt-dt);boost=Math.max(0,boost-dt);
    while(next<time+2.76)spawn();
    for(const row of rows)if(!row.passed&&row.at<=time)contact(row);
    while(rows[0]?.at<time-.55)rows.shift();
    for(let i=spark.length-1;i>=0;i--){
      const p=spark[i];p.x+=p.dx*dt;p.y+=p.dy*dt;p.dy+=dt*gap*6;
      if((p.ttl-=dt)<=0)spark.splice(i,1);
    }
  }
  function reset(){
    time=scroll=lane=aim=safe=air=hurt=score=combo=fish=serial=boost=0;
    life=3;shield=rank>=3;next=1.55;rows.length=spark.length=0;
    if(zone){zone=0;city();}
    while(next<2.76)spawn();
    report();
  }
  function hop(){if(!air)air=1;}
  function shift(direction){aim=clamp(aim+direction,-1,1);}
  function move(p){
    if(!drag)return;
    const x=(p.x-drag.x)*w,y=(p.y-drag.y)*h;
    if(Math.max(Math.abs(x),Math.abs(y))<21)return;
    if(-y>Math.abs(x))hop();
    else if(Math.abs(x)>Math.abs(y))shift(Math.sign(x));
    drag=null;
  }
  return {
    id:'express',title:t('Неоновий експрес','Neon Express'),kicker:t('НІЧНЕ МІСТО','NIGHT CITY'),
    controls:t('Торкнись колії або керуй стрілками. Вгору — стрибок.','Tap a lane or use the arrows. Up to jump.'),
    instructions:t('Торкайся потрібної колії, щоб ловити золотих рибок. Проведи вгору, щоб перестрибнути бар’єр. Потяги з хрестом об’їжджай.',
      'Tap a lane to catch golden fish. Swipe up to jump a barrier. Switch lanes to avoid trains marked ×.'),
    tip:t('8 рибок поспіль вмикають турбо','8 fish in a row unlock turbo'),
    stage:()=>names[zone%3],summary:()=>t('Золотих рибок · ','Golden fish · ')+fish,
    layout(width,height){
      w=width;h=height;cx=w*.5;top=h*.376;floor=h*.835;gap=Math.min(w*.304,h*.46);
      city();
    },
    reset,paint,step,
    start(resume){if(!resume)world.announce(t('8 рибок поспіль → турбо','8 fish in a row → turbo'),3);},
    down(p){drag=p;},move,
    up(p){move(p);if(drag)aim=clamp(Math.round((p.x*w-cx)/gap),-1,1);drag=null;},
    cancel(){drag=null;},
    keyDown(e){
      if(e.repeat)return;
      if(e.key==='ArrowLeft')shift(-1);
      if(e.key==='ArrowRight')shift(1);
      if(['ArrowUp',' ','Enter'].includes(e.key))hop();
    },
    keyUp(){}
  };
}

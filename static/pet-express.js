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
  let slide,origin,airBuffer,rings,forced,seed,landing=0;
  const rand=()=>((seed=seed*16807%2147483647)/2147483647);
  let time,scroll,lane,aim,air,hurt,shield,boost,score,combo,fish,life,serial,next,safe,drag;
  const rows=[],spark=[],points=[];
  const height=()=>4*air*(1-air);
  const ringHeight=.87;
  const arc=(x,y,r,start,end,color,width)=>{
    c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.arc(x,y,r,start,end);c.stroke();
  };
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
    // A distant ridge, lit cloud edges and their mirror image on the inlet.
    for(let i=0;i<4;i++){
      const y=top-r*(.18+.15*i);
      for(let sign of [-1,1]){
        for(let j=0;j<6;j++){
          const x=cx+sign*(r*(.7+i*.33)+rand()*w*.33);
          poly(sky,(i%2?mist:dusk)+'2a',x-r*1.4,top,x-r*.5,y+r*.18,x-r*.16,y-r*rand()*.4,x+r*.54,y+r*.12,x+r*1.2,top);
        }
      }
    }
    for(let i=0;i<24;i++){
      const x=rand()*w,y=top*(.24+rand()*.37),d=r*(.36+rand());
      oval(sky,light+'10',x,y,d,.048*d);
      oval(sky,light+'12',x+d*.1,y-d*.033,d*.6,d*.078);
      rect(sky,'#fff6cd35',x-d*.67,y+.024*d,1.45*d,.8);
    }
    for(let i=0;i<18;i++){
      const x=w*rand(),y=top*(.43+.52*rand());
      poly(sky,'#ffe7bf29',x-r,y,x+r*.9,y,x+r*.48,y-r*.056);
    }
    rect(sky,fade(sky,top,h-top,[mist,dusk,night,'#09071b']),0,top,w,h-top);
    poly(sky,light+'26',cx-r*.56,top,cx+r*.56,top,cx+r*1.6,floor,cx-r*1.6,floor);
    for(let i=0;i<550;i++){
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
            const shimmer=fade(sky,base,height*1.42+1,[color.slice(0,7)+'cb',color.slice(0,7)+'00']);
            rect(sky,shimmer,x,base,d,height*1.42);
            for(let j=3;j<height*1.1;j+=2.4){
              const q=1-j/(height*1.1);
              const rx=x+Math.sin(j*.64)*j*.055,ry=base+j;
              rect(sky,neon+'48',rx,ry,rand()*q*d*.65,1);
              if(rand()<.32)rect(sky,light+'56',rx+d*.61,ry,q*d*.38,1);
            }
          }
        }
        x+=d+rand()*3;
      }
    }
    // Supports and curved suspension cables recede towards the pylons.
    for(const sign of [-1,1]){
      const x=cx+sign*w*.31,y=top+r*.54;
      const tower=fade(sky,top-r*1.4,r*2.2,['#302244','#171437']);
      rect(sky,tower,x-r*.066,top-r*1.32,r*.132,r*1.9);
      rect(sky,light,x-r*.05,top-r*1.36,r*.1,1.8);
      halo(sky,x,top-r*1.34,r*.24,light+'a4');
      poly(sky,tower,cx,top,x*1.42-cx*.42,y+r*.29,x*1.42-cx*.42,y+r*.36,cx,top+1);
      for(const [u,v] of [[cx,top],[x*1.42-cx*.42,y+r*.29]]){
        sky.strokeStyle='#271338';sky.lineWidth=1.2;sky.beginPath();
        sky.moveTo(x,top-r*1.24);
        sky.quadraticCurveTo((u+x)*.5,v-r*.12,u,v);sky.stroke();
        for(let i=1;i<=12;i++){
          const f=i/12,X=x+(u-x)*f,Y=top+(Math.abs(X-cx)/Math.abs(x-cx))*r*.58;
          const roof=(top-r*1.24)*(1-f)**2+2*(1-f)*f*(v-r*.12)+f*f*v;
          rect(sky,'#19163595',X,roof,1,Y-roof);
          oval(sky,light,X,Y,1,1);
        }
      }
    }
    const road=fade(sky,top,h-top,['#a96391','#2e234f','#0c122e']);
    const xAt=(i,k)=>cx+i*gap*k;
    const end=(h-top)/(floor-top);
    function rail(i,width,color){
      poly(sky,color,cx,top,xAt(i-width,end),h,xAt(i+width,end),h);
    }
    rail(0,1.56,road);
    for(let track=-1;track<=1;track++){
      rail(track,.32,'#19173e60');
      for(const side of [-1,1]){
        rail(track+side*.31,.018,'#cadcff22');
        rail(track+side*.298,.007,'#ffe9f84a');
      }
    }
    for(const sign of [-1,1]){
      const color=sign===1?b:a;
      rail(1.48*sign,.08,color+'40');rail(1.53*sign,.017,color);
      rail(1.39*sign,.006,color);rail(.5*sign,.009,'#c7cbff88');
      rail(.5*sign,.034,color+'13');
    }
    halo(sky,cx,top,gap*.64,light+'ec');
  }
  function track(){
    const [,,,light,a,b]=palette;
    if(!reduced){
      for(let i=0;i<7;i++){
        const r=Math.min(h*.012,w*.018)*(1-i*.065);
        const x=((time*w*.028+w*i*.038)%(w+r*4))-r*2;
        const y=top*.43+Math.sin(i*9+time*.62)*r+r*i*.54;
        const flap=Math.sin(time*4+i*2)*.6*r;
        poly(c,'#170e36ab',x-r,y-flap,x,y,x+r,y-flap,x,y+r*.31);
      }
    }
    // Pulses run down the guide rails, pointing at the actual lane centers.
    const wave=.5+.5*Math.sin(time*4);
    const pos=cx+aim*gap;
    poly(c,boost?'#ffdf7f2a':'#7ae5ff15',cx,top,pos-gap*.44,floor,pos+gap*.44,floor);
    for(const side of [-1,1]){
      const x=pos+side*gap*.46;
      poly(c,boost?light+'95':a+'8c',x,floor-3,x+side*gap*.045,floor-3,x+side*(6+wave*2),floor+7);
    }
    for(let i=0;i<17;i++){
      const k=project((i+scroll%1)/14),x=gap*1.5*k,y=top+(floor-top)*k;
      rect(c,'#e7eaff40',cx-x,y,x*2,Math.max(.6,k*1.4));
      for(const sign of [-1,1]){
        const color=sign<0?a:b,xx=cx+sign*x;
        rect(c,color,cx+x*sign*.33-1,y,2*k,-7*k);
        if((i-Math.floor(scroll))%3===0){
          rect(c,'#191332',xx-4*k,y,8*k,-gap*.72*k);
          rect(c,color,xx-2*k,y,4*k,-gap*.66*k);
          halo(c,xx,y-gap*.65*k,15*k,color+'c8');
          rect(c,'white',xx-2*k,y-gap*.68*k,4*k,6*k);
        }
      }
    }
  }
  function hoop(x,y,s){
    const r=s*1.36;
    c.save();c.translate(x,y-s*ringHeight/.277);
    halo(c,0,0,r*1.7,'#ff965764');
    arc(0,0,r,0,tau,'#65264ebd',s*.37);
    arc(0,0,r,0,tau,'#ff8e49',s*.27);
    arc(0,0,r,0,tau,'#ffefb1',s*.12);
    const start=reduced?0:time*1.85;
    for(let j=0;j<4;j++){
      const k=start+j*tau/4;
      arc(0,0,r,k,k+.54,'#ffffff',s*.18);
      const x=Math.cos(k)*r,y=Math.sin(k)*r;
      halo(c,x,y,r*.4,'#fff6cbec');
    }
    c.restore();
    token('fish',x,y-s*(ringHeight/.277-.88),s*.88);
  }
  function token(type,x,y,s){
    c.save();c.translate(x,y);c.scale(s,s);
    if(type==='fish'||type==='shield'){
      const gold=type==='fish';
      oval(c,gold?'#ffb44d62':'#67fffa60',0,0,.78,.15);
      c.translate(0,-.88+(reduced?0:.07*Math.sin(time*5+x)));
      halo(c,0,0,1.62,gold?'#ffb339ed':'#7bffffdf');
      if(gold){
        c.scale(x>cx?-1:1,1);
        poly(c,'#ffbd42',-.25,-.3,.33,-.77,.26,-.12,.88,-.49,.77,0,.88,.49,.24,.15,.29,.68,-.3,.32);
        oval(c,fade(c,-.53,1,['#ffffd6','#ffdd56','#ff8122']),-.15,0,.68,.52);
        oval(c,'#583052',-.48,-.08,.095,.11);
        poly(c,'#fff9ae',-.08,-.08,.34,-.26,.26,.16,.02,.23);
        oval(c,'white',-.18,-.29,.19,.058);
        oval(c,'white',-.5,-.11,.031,.033);
        arc(-.54,-.04,.45,-.95,.96,'#fff9ad',.05);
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
        rect(c,fade(c,-3.35,2.15,['#52264e','#1d1446','#311a33']),-1.15,-3.35,2.3,1.85);
        rect(c,'#ffcf98',-.45,-3.58,.9,.1);
        for(const sign of [-1,1]){
          rect(c,'#ff925c',sign*.94-.14,-1.28,.28,.18);
          halo(c,sign*.94,-1.16,.92,'#ff6a55df');
          poly(c,'#ffae632e',sign*.81,-1.12,sign*1.07,-1.12,sign*1.56,.68,sign*.62,.68);
        }
        for(const sign of [-1,1])poly(c,'#ff725f',-sign*.56,-2.9,-sign*.38,-3.02,sign*.56,-2.02,sign*.38,-1.88);
      }
      if(!tall)for(let i=-1;i<2;i++){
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
    const a=boost?'#fff394':palette[4],b=boost?'#ffab53':palette[5],size=world.size*.33;
    oval(c,'#0b062a8f',x,floor+8,size*(.97-jump*.2),size*(.19-jump*.04));
    const turn=run?clamp((aim-lane)*2,-1,1):0;
    if(run){
      const tail=turn*size*.7;
      for(const sign of [-1,1]){
        const xx=x+sign*size*.56;
        const end=xx+sign*size*.24-tail;
        poly(c,fade(c,y,h-y,[a+'aa',b+'0a']),xx-9,y,xx+9,y,end+12,h,end-12,h);
        poly(c,a+'a0',xx-2,y,xx+2,y,end,h);
        if(boost&&!reduced)for(let i=0;i<6;i++){
          const f=(i*.177+time*2.7)%1;
          rect(c,'#fff1ad',xx+(end-xx)*f+Math.sin(i*65)*7,y+(h-y)*f,2,10*f);
        }
      }
    }
    c.save();c.translate(x,y);c.rotate(turn*.065);
    halo(c,0,0,size*1.16,a+'8a');
    c.scale(size,size);
    // Swept fins and two bright thrusters make the board's lean legible.
    for(const sign of [-1,1]){
      poly(c,b,sign*.56,-.14,sign*1.07,-.15,sign*.86,.12,sign*.52,.23);
      poly(c,'#362473',sign*.52,-.11,sign*1.01,-.11,sign*.66,.1);
    }
    oval(c,'#151232',0,.05,.91,.224);
    oval(c,a,0,0,.92,.215);
    oval(c,'#241e42',0,-.014,.86,.171);
    oval(c,'#090e22',0,-.01,.64,.12);
    rect(c,b,-.32,.225,.64,.04);
    for(const sign of [-1,1]){
      halo(c,sign*.55,.18,.25,a+'ce');
      oval(c,'#fffed8',sign*.55,.18,.142,.04);
    }
    if(shield||hurt>.45){
      const mid=-.85;
      oval(c,shield?'#87ffff1e':'#ff8c7826',0,mid,1.06,1.06);
      arc(0,mid,1.06,0,tau,(hurt?'#ff7d8a':a)+'8a',.025);
      for(let j=0;j<3;j++){
        const start=j*tau/3+(reduced?0:time*.6);
        arc(0,mid,1.06,start,start+.62,hurt?'#ff897f':'#d3fffa',.046);
      }
    }
    c.restore();
    world.place(x,y,0,jump,hurt,air?1-air:0,turn);
  }
  function paint(){
    c.clearRect(0,0,w,h);
    track();
    for(let i=rows.length-1;i>=0;i--){
      const row=rows[i],z=1-(row.at-time)/row.travel;
      if(z<0)continue;
      const k=project(z);
      for(const item of row.items)if(item.type){
        const x=cx+item.lane*gap*k,y=top+(floor-top)*k,s=gap*.277*k;
        if(item.type==='hoop'){
          hoop(x,y,s);token('barrier',x,y,s);
        }else token(item.type,x,y,s);
      }
    }
    const run=world.mode==='run',jump=run?height():0;
    const x=run?cx+lane*gap:(w>h&&h<=540?.76*w:cx);
    if(run&&Math.abs(aim-lane)>.08){
      const dest=cx+aim*gap;
      rect(c,'#133047b0',dest-gap*.25,floor-2,gap*.5,6);
      rect(c,'#9ffff2',dest-gap*.24,floor,gap*.48,2);
    }
    // Keep the shadow on the rails. The board suspension dips once on
    // landing and settles before the next lane change.
    const age=.24-landing;
    const compression=run&&!reduced&&landing?
      gap*.078*Math.sin(age*26)*Math.exp(-age*12):0;
    board(x,floor-jump*gap*ringHeight+compression,jump,run);
    for(const p of points){
      const value='+'+p.gain;
      c.save();c.textAlign='center';c.font='800 '+Math.min(20,gap*.16)+'px system-ui';
      c.globalAlpha=clamp(p.ttl*3,0,1);
      c.fillStyle='#291348';c.fillText(value,p.x,p.y+2);
      c.fillStyle=p.color;c.fillText(value,p.x,p.y);c.restore();
    }
    if(boost){
      const d=boost/3.2;
      c.fillStyle='#ffde8a';c.textAlign='center';c.font='800 13px system-ui';
      c.fillText('×2',x,floor+gap*.3);rect(c,'#ffdd8f',x-30*d,floor+gap*.33,60*d,3);
    }
    for(const p of spark)rect(c,p.color,p.x,p.y,4*p.ttl/.45,7);
    if(run&&hurt>.64)rect(c,'#ff346020',0,0,w,h);
  }
  function report(){
    world.status(score,life,names[zone%3]+' · '+(zone+1),(fish%15)/15,combo);
  }
  function spawn(){
    const n=serial++,difficulty=Math.min(1,n/65);
    if(forced!==null){
      safe=forced;forced=null;
    }else if(n>=3&&n%3!==1){
      safe=safe===0?(rand()<.5?-1:1):0;
    }
    const items=[{lane:safe,type:'fish'}];
    const sides=[-1,0,1].filter(x=>x!==safe);
    if(rand()<.5)sides.reverse();
    if(n>=3){
      // The hoop is a riskier alternative to a normal fish. It lines up with
      // the *next* safe lane, so a player can land without an instant dodge.
      if(n%6===4){
        forced=safe===0?sides[0]:0;
        items.push({lane:forced,type:'hoop'});
      }else{
        items.push({lane:sides[0],type:n>9&&n%3===0?'train':'barrier'});
        if(n%7===6)items.push({lane:sides[1],type:'shield'});
        else if(n>8&&n%3!==2)items.push({lane:sides[1],type:'barrier'});
      }
    }
    rows.push({at:next,travel:2.75-difficulty*.7,items});
    next+=.88-.34*difficulty;
  }
  function award(gain,color){
    score+=gain;
    const x=cx+lane*gap;
    burst(x,color);
    if(!reduced)points.push({gain,color,x,y:floor-(height()*ringHeight+.24)*gap,ttl:.58});
  }
  function contact(row){
    row.passed=true;
    const target=row.items.find(item=>Math.abs(item.lane-lane)<.5);
    const ring=target?.type==='hoop'&&height()>.63;
    const hit=target&&['barrier','hoop','train'].includes(target.type);
    if(hit&&!hurt&&!ring){
      if(target.type!=='train'&&height()>.31){
        award(25,'#93ffed');
      }else{
        if(shield){shield=false;world.announce(t('Щит захистив тебе','Shield saved you'),1.3);}
        else{life--;combo=0;boost=0;}
        hurt=.88;burst(cx+lane*gap,'#ff7867');
      }
      target.type=null;
    }else if(target?.type==='shield'){
      shield=true;world.effect?.('shield');target.type=null;world.announce(t('Щит активний','Shield active'),1.45);
    }
    // Even when the magnet is active, each row counts only once for the route.
    if(life&&(target?.type==='fish'||boost>0||ring)){
      fish++;combo++;
      let bonus=0;
      if(ring){
        rings++;world.effect?.('ring');
        const perfect=height()>.94&&Math.abs(target.lane-lane)<.18;
        bonus=perfect?80:45;
        if(rank>=9)shield=true;
        const title=perfect?t('Точно в центр!','Bullseye!'):t('Кільце!','Hoop!');
        world.announce(title+' +'+bonus+(rank>=9?t('  ·  Щит','  ·  Shield'):''),1.35);
        target.type=null;
      }
      award((10+Math.min(10,combo-1)*2)*(boost?2:1)+bonus,'#ffeb87');
      row.items[0].type=null;
      if(combo%8===0){
        boost=3.2;world.announce(t('Турбо! Магніт і подвійні очки','Turbo! Magnet and double points'));
      }
      if(fish%15===0){zone++;city();world.save();}
      world.collect(fish,8);
    }else combo=0;
    report();
  }
  function step(dt){
    time+=dt;scroll+=dt*(2.3+Math.min(1.4,time*.025));
    slide=Math.min(1,slide+dt/(.095+.086*Math.abs(aim-origin)));
    lane=origin+(aim-origin)*slide*slide*(3-2*slide);
    const airborne=air>0;
    landing=Math.max(0,landing-dt);
    air=Math.max(0,air-dt/.71);
    if(airborne&&!air){landing=.24;world.effect?.('land');}
    hurt=Math.max(0,hurt-dt);boost=Math.max(0,boost-dt);
    if(airBuffer>0){
      if(!air)hop();
      airBuffer=Math.max(0,airBuffer-dt);
    }
    while(next<time+2.76)spawn();
    if(time-dt<3.52&&time>=3.52)world.announce(t('Стрибни крізь кільце за бонус','Jump through the hoop for a bonus'),2.15);
    for(const row of rows)if(!row.passed&&row.at<=time)contact(row);
    while(rows[0]?.at<time-.55)rows.shift();
    for(let i=points.length-1;i>=0;i--){
      const p=points[i];p.y-=dt*gap*.39;
      if((p.ttl-=dt)<=0)points.splice(i,1);
    }
    for(let i=spark.length-1;i>=0;i--){
      const p=spark[i];p.x+=p.dx*dt;p.y+=p.dy*dt;p.dy+=dt*gap*6;
      if((p.ttl-=dt)<=0)spark.splice(i,1);
    }
  }
  function reset(){
    time=scroll=lane=aim=safe=air=hurt=score=combo=fish=serial=boost=0;
    life=3;shield=rank>=3;next=1.55;rows.length=spark.length=points.length=0;
    seed=1+Math.floor(Math.random()*2147483645);
    origin=slide=airBuffer=rings=landing=0;drag=forced=null;
    if(zone){zone=0;city();}
    while(next<2.76)spawn();
    report();
  }
  function hop(){
    if(!air){air=1;airBuffer=landing=0;world.effect?.('jump');}
    else if(air<.18)airBuffer=.13;
  }
  function steer(x){
    const dest=clamp(x,-1,1);
    if(dest===aim)return;
    origin=lane;aim=dest;slide=0;world.effect?.('drift');
  }
  function shift(direction){steer(aim+direction);}
  function move(p){
    if(!drag)return;
    const x=(p.x-drag.x)*w,y=(p.y-drag.y)*h;
    // Each axis commits once at threshold. Lifting after an obstacle
    // must not start a second hop or move the rider another lane.
    if(Math.abs(x)>=21&&!drag.turned){
      drag.turned=true;shift(Math.sign(x));
    }
    if(y<=-21&&!drag.jumped){drag.jumped=true;hop();}
    if(Math.abs(y)>=21)drag.moved=true;
  }
  function commit(p){
    if(!drag)return;
    move(p);
    if(!drag.turned&&!drag.moved){
      // Match the perspective of the visible lane at this depth.
      const depth=clamp((p.y*h-top)/(floor-top),.28,1);
      steer(Math.round((p.x*w-cx)/(gap*depth)));
    }
    drag=null;
  }
  return {
    id:'express',title:t('Неоновий експрес','Neon Express'),kicker:t('НІЧНЕ МІСТО','NIGHT CITY'),
    controls:t('Торкнись колії або керуй стрілками. Вгору — стрибок.','Tap a lane or use the arrows. Up to jump.'),
    instructions:t('Торкнись колії з рибкою. Натисни «Стрибок» або змахни вгору біля бар’єра чи кільця. Об’їжджай потяги з хрестом.',
      'Tap the lane with a fish. Tap Jump or flick up at a barrier or hoop. Dodge trains marked ×.'),
    tip:t('8 рибок поспіль вмикають турбо','8 fish in a row unlock turbo'),
    stage:()=>names[zone%3],summary:()=>t('Рибок · ','Fish · ')+fish+t(' · Кілець · ',' · Hoops · ')+rings,
    layout(width,height){
      w=width;h=height;cx=w*.5;top=h*(w>h?.363:.374);floor=h*.835;gap=Math.min(w*.3,h*(w>h?.3:.39));
      city();
    },
    reset,paint,step,
    start(resume){if(!resume)world.announce(t('8 рибок поспіль → турбо','8 fish in a row → turbo'),3);},
    down(p){drag={x:p.x,y:p.y};},move,up:commit,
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

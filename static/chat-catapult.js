// Miso in Flight. All units are world pixels and seconds. The timeline only
// advances in flight. The map, previews and bot-free tests share one engine.
(() => {
  "use strict";
  const W=720, floor=380, sx=145, sy=264, g=510, maxSpeed=574, dt=1/120;
  const pi=Math.PI, tau=pi*2, clamp=(v,a,b)=>Math.max(a,Math.min(v,b));
  // Left to right islands. a bare, b plinth, c arch, d rooftop, e two-storey,
  // f sky lantern, h spire, i double, j sideways nest, k vault, m twin spire.
  // A capital puts the island on rock. Digits add a stone reef. * is a flare.
  const routes=[
    ["a","b","c","d","ba","jB","ci","ea","di","icd"],
    ["f","df","Aa","d*e","bh","ej","faB","Ai","chj","ef*i"],
    ["bB","eD","1fc","dbE","i*d","fJ","hi","a1h","efF","ek*i"],
    ["a2d","fm","Kc","2hB","d*ki","1jD","c2i","df*h","Be1a","imh"],
    ["h2f","Di","c*H","edk","ib*h","K2a","FI","1m*k","i1hD","mi*i"],
    ["E2h","kiJ","h*fM","m1i","d3kA","Ie*h","hmH","K*I1i","mi2E","m*m*m"]
  ];
  const count=routes.flat().length;
  const materials={
    wood:{mass:1.5,limit:193,bounce:.21},
    ice:{mass:1,limit:119,bounce:.36},
    copper:{mass:2.3,limit:283,bounce:.14},
    rock:{mass:0,bounce:.65},
    bud:{mass:0,bounce:.97},
    lamp:{mass:.9,limit:108,bounce:.31},
    flare:{mass:.92,limit:93,bounce:.38},
    cat:{mass:3.8,bounce:.43}
  };
  function course(level,emit=()=>{}){
    const world=Math.floor(level/10),track=routes[world][level%10];
    const wind=world<2?0:(level%2?1:-1)*(26+(level*17)%65);
    // A reachable optional high arc, sampled before the leftmost obstruction.
    // The player has to fly through it, not just tap it. This refunds one shot.
    const sec=.37+level%5*.022,angle=1.19+(level%3)*.045;
    const bonus=level<3?null:{x:sx+530*Math.cos(angle)*sec+wind*sec*(sec+dt)/2,
      y:sy-530*Math.sin(angle)*sec+g*sec*(sec+dt)/2,taken:false};
    const all=[],flares=[];
    let cat=null,clock=0,shots=0,waiting=0,targets=0,initial=0,limit=0;
    function body(type,x,y,r,half=0,angle=0){
      const mat=materials[type],m=mat.mass;
      const p={type,x,y,r,half,angle,vx:0,vy:0,spin:0,inv:m?1/m:0,
        inertia:m?1/(m*(half*half/3+r*r*.5)):0,bounce:mat.bounce,life:mat.limit,
        dx:half*Math.cos(angle),dy:half*Math.sin(angle),gone:false};
      if(type==="lamp")targets++;
      all.push(p);return p;
    }
    let serial=0;
    function wake(p){
      if(p.sleeping)for(const item of p.sleeping.group)item.sleeping=null;
    }
    function build(x,code){
      if(code==="*"){body("flare",x,floor-19,19);return;}
      if(!isNaN(+code)){
        body(code==="2"?"bud":"rock",x,floor-62*+code/2,17,31*+code-17,pi/2);return;
      }
      let y=floor;
      if(code===code.toUpperCase()){
        const rise=level%2?66:96;
        body("rock",x,y-rise/2,29,rise/2-29,pi/2);
        body("rock",x,y-rise+10,10,43);
        y-=rise;code=code.toLowerCase();
      }
      const mat=()=>["wood","ice","wood",world>=3?"copper":"wood","ice"][(++serial+level)%5];
      const lamp=(offset=0)=>body("lamp",x+offset,y-17,17);
      function arch(inside=false){
        const post=mat();
        for(const side of [-1,1])body(post,x+side*35,y-35,10,25,pi/2);
        if(inside)lamp();
        y-=70;
        body(mat(),x,y-10,10,36);y-=20;
      }
      if(code==="f"){
        const p=lamp();
        p.y-=115+level%4*28;p.tether=true;
      }else if(code==="a")lamp();
      else if(code==="b"){
        body(mat(),x,y-19,19,22);y-=38;lamp();
      }else if(code==="j"){
        body(mat(),x-32,y-45,12,33,pi/2);lamp(9);
      }else if(code==="k"){
        arch(true);arch();
        body("flare",x,y-19,19);
      }else{
        arch("ceim".includes(code));
        if("ehm".includes(code))arch();
        if("dhim".includes(code))lamp();
      }
    }
    // Narrow interstitial props do not consume the width of a whole island.
    const sizes=Array.from(track,c=>"*123".includes(c)?50:112);
    let x=track.length===1?460+level%4*29:694-sizes.reduce((a,b)=>a+b,0);
    const gap=track.length===1?0:Math.min(62,(x-256)/(track.length-1));
    x-=gap*(track.length-1);
    Array.from(track).forEach((code,i)=>{
      const first=all.length;
      build(x+sizes[i]/2,code);x+=sizes[i]+gap;
      // Sleep an intact island as a single unit until it takes a hit.
      const group=all.slice(first).filter(p=>p.inv);
      for(const p of group)p.sleeping={group};
    });
    initial=targets;
    limit=initial+(world<2?3:world<5?2:1);
    function breakBody(p){
      if(p.gone)return;
      p.gone=true;
      if(p.type==="lamp")targets--;
      if(p.type==="flare")flares.push(p);
      emit("break",p);
    }
    function hurt(p,speed){
      if(!p.life||speed<49)return;
      p.impact=speed;p.life-=speed;
      if(p.life<=0)breakBody(p);
    }
    function blast(x,y,radius){
      emit("pulse",{x,y,radius});
      for(const p of all){
        if(!p.inv||p.gone||p===cat)continue;
        const dx=p.x-x,dy=p.y-y,d=Math.hypot(dx,dy)||1;
        if(d>=radius+p.r)continue;
        wake(p);
        const kick=410*(1-d/(radius+p.r));
        p.vx+=kick*dx/d;p.vy+=kick*(dy/d-.68);p.tether=false;
        p.spin+=kick*Math.sign(dx)*.01;
        hurt(p,kick+55);
      }
    }
    // Capsule contacts. Testing endpoints against the opposite spine produces
    // two supports on parallel beams. Resolve each with restitution, tangential
    // friction and angular inertia around the respective centre of mass.
    function contact(a,b,u,v,x,y){
      const dx=u-x,dy=v-y,rr=a.r+b.r,d2=dx*dx+dy*dy;
      if(d2>=rr*rr||!d2)return;
      wake(a);wake(b);
      const d=Math.sqrt(d2),nx=dx/d,ny=dy/d;
      const ax=u-a.x-nx*a.r,ay=v-a.y-ny*a.r;
      const bx=x-b.x+nx*b.r,by=y-b.y+ny*b.r;
      const scale=a.inv+b.inv;
      const lift=Math.max(0,rr-d-.035)*.74/scale;
      a.x+=nx*lift*a.inv;a.y+=ny*lift*a.inv;
      b.x-=nx*lift*b.inv;b.y-=ny*lift*b.inv;
      const vx=a.vx-b.vx-ay*a.spin+by*b.spin,vy=a.vy-b.vy+ax*a.spin-bx*b.spin;
      const speed=-(vx*nx+vy*ny);
      if(speed<=0)return;
      const na=ax*ny-ay*nx,nb=bx*ny-by*nx,ta=ax*nx+ay*ny,tb=bx*nx+by*ny;
      const e=speed<35?0:Math.max(a.bounce,b.bounce);
      const kick=speed*(1+e)/(scale+na*na*a.inertia+nb*nb*b.inertia);
      const drag=clamp((vx*ny-vy*nx)/(scale+ta*ta*a.inertia+tb*tb*b.inertia),-.48*kick,.48*kick);
      const ix=nx*kick-ny*drag,iy=ny*kick+nx*drag;
      a.vx+=ix*a.inv;a.vy+=iy*a.inv;a.spin+=(na*kick+ta*drag)*a.inertia;
      b.vx-=ix*b.inv;b.vy-=iy*b.inv;b.spin-=(nb*kick+tb*drag)*b.inertia;
      if(speed>49){
        hurt(a,speed);hurt(b,speed);
        if(a===cat||b===cat)emit("bounce",{x,y,speed,type:(a===cat?b:a).type});
      }
    }
    function endpoint(a,b,end){
      const u=a.x+end*a.dx,v=a.y+end*a.dy;
      const k=b.half?clamp(((u-b.x)*b.dx+(v-b.y)*b.dy)/(b.half*b.half),-1,1):0;
      contact(a,b,u,v,b.x+k*b.dx,b.y+k*b.dy);
    }
    const ground={x:0,y:floor,r:0,inv:0,inertia:0,vx:0,vy:0,spin:0,bounce:.2};
    function collisions(){
      for(let i=0;i<all.length;i++){
        const a=all[i];
        if(a.gone)continue;
        if(a.inv&&!a.sleeping&&a.y+Math.abs(a.dy)+a.r>floor){
          for(let end=-1;end<=1;end+=2){
            const x=a.x+a.dx*end,y=a.y+a.dy*end;
            if(y+a.r>floor)contact(a,ground,x,y,x,floor);
            if(!a.half)break;
          }
        }
        for(let j=i+1;j<all.length&&!a.gone;j++){
          const b=all[j];
          if(b.gone||((!a.inv||a.sleeping)&&(!b.inv||b.sleeping)))continue;
          const pad=a.r+b.r;
          if(Math.abs(a.x-b.x)>pad+Math.abs(a.dx)+Math.abs(b.dx)||
            Math.abs(a.y-b.y)>pad+Math.abs(a.dy)+Math.abs(b.dy))continue;
          endpoint(a,b,1);
          if(a.half&&b.half){endpoint(a,b,-1);endpoint(b,a,1);endpoint(b,a,-1);}
          else if(a.half)endpoint(b,a,1);
        }
      }
    }
    function step(){
      if(!cat)return;
      clock+=dt;
      let moving=false;
      for(const p of all){
        if(!p.inv||p.gone||p.sleeping)continue;
        if(p.tether){
          if(Math.hypot(p.vx,p.vy)<12){p.vx=p.vy=0;continue;}
          p.tether=false;
        }
        p.vy+=dt*g;
        if(p===cat&&p.y<floor-p.r-1)p.vx+=wind*dt;
        p.x+=dt*p.vx;p.y+=dt*p.vy;
        p.angle+=dt*p.spin;p.spin=clamp(p.spin*.994,-20,20);
        p.dx=p.half*Math.cos(p.angle);p.dy=p.half*Math.sin(p.angle);
        if(p.x<-35||p.x>W+35){
          if(p===cat)p.gone=true;
          else breakBody(p);
        }
        if(p.y>floor-p.r-1)p.vx*=.97;
        if(!p.gone&&Math.abs(p.vx)+Math.abs(p.vy)>32)moving=true;
      }
      if(bonus&&!bonus.taken&&!cat.gone&&targets&&Math.hypot(cat.x-bonus.x,cat.y-bonus.y)<39){
        bonus.taken=true;limit++;emit("bonus",bonus);
      }
      for(let i=0;i<4;i++)collisions();
      while(flares.length){
        const p=flares.pop();
        blast(p.x,p.y,142);
      }
      waiting=moving&&targets?0:waiting+dt;
      if(waiting>.33||clock>4){
        cat.gone=true;cat=null;
        for(let i=all.length-1;i>=0;i--)if(all[i].gone)all.splice(i,1);
        emit("rest",{});
      }
    }
    // Trace the centre against the same capsules as the contact solver.
    // Stop at first contact. Subsequent destruction depends on the chosen skill.
    function preview(vx,vy){
      const dots=[];
      let x=sx,y=sy;
      for(let tick=1;tick<=230;tick++){
        if(y<floor-22)vx+=wind*dt;
        vy+=g*dt;
        x+=vx*dt;y+=vy*dt;
        if(x>W||x<0)break;
        const hit=y>=floor-21||all.some(p=>{
          const u=x-p.x,v=y-p.y,r=p.r+21;
          if(p.gone||Math.abs(u)>r+Math.abs(p.dx)||Math.abs(v)>r+Math.abs(p.dy))return false;
          const k=p.half?clamp((u*p.dx+v*p.dy)/(p.half*p.half),-1,1):0;
          return (u-k*p.dx)**2+(v-k*p.dy)**2<=r*r;
        });
        if(hit||tick%7===0)dots.push({x,y,hit});
        if(hit)break;
      }
      return dots;
    }
    function launch(vx,vy,kind){
      if(cat||shots>=limit||!targets)return;
      shots++;clock=waiting=0;
      cat=body("cat",sx,sy,21);cat.vx=vx;cat.vy=vy;
      cat.kind=kind;cat.spent=false;
      emit("launch",cat);
    }
    function skill(){
      if(!cat||cat.spent||cat.gone||!targets)return;
      cat.spent=true;
      if(cat.kind===0)blast(cat.x,cat.y,104);
      if(cat.kind===1){cat.vx=670;cat.vy=-25;cat.inv*=.45;}
      if(cat.kind===2){cat.vx*=.21;cat.vy=710;cat.inv*=.33;}
      emit("skill",cat);
    }
    return {all,preview,step,launch,skill,wind,bonus,initial,get limit(){return limit;},
      get cat(){return cat;},get remaining(){return targets;},get shots(){return shots;},
      get stars(){
        if(targets)return 0;
        const spent=shots-(bonus?.taken?1:0);
        if(spent<=initial&&(!bonus||bonus.taken))return 3;
        return spent<=initial+1?2:1;
      }};
  }
  if(typeof window==="undefined"){module.exports={course,count};return;}

  const games=window.OrysaBoards;
  if(!games?.arena)return;
  const themes=[
    ["Долина світлячків","Firefly valley","#2f337a","#e58383","#ffc383","#763e79","#39295b","#262143","#ffcd8c"],
    ["Коралові рифи","Coral reefs","#1b3465","#21a6ac","#ffdfb0","#347789","#11546b","#0c2f4c","#ffc896"],
    ["Вітряні сади","Wind gardens","#5e2f8c","#c365ad","#ffe595","#793b8f","#552f74","#2f2354","#ffd1ac"],
    ["Мідні шпилі","Copper spires","#562761","#e8584d","#ffb857","#994052","#582742","#321a35","#ffe499"],
    ["Полярні скелі","Polar cliffs","#202964","#329ebb","#8be5c8","#4973a2","#263d6b","#162747","#afffe6"],
    ["Зоряні брами","Stargates","#171340","#6248ae","#ef92c9","#673e95","#3c2b72","#1e1843","#f1bcff"]
  ];
  const fur=[
    ["#ffdf91","#ee803b","#ad4025","#1f999d"],
    ["#f2e8ff","#ae99ef","#5d5599","#eb5381"],
    ["#a5d7e5","#5383a2","#234466","#f59240"]
  ];
  const colours={
    wood:["#ffdfa2","#e69a56","#9d5237","#613346"],
    copper:["#ffc997","#c56760","#92364d","#51233d"],
    ice:["#f1ffff","#7ae4f3","#4e9acc","#29496d"],
    rock:["#bea8dc","#8775a5","#62517b","#3a335e"],
    bud:["#d4fdcd","#75efbb","#24af9f","#285d76"]
  };
  function ellipse(c,x,y,w,h,fill){
    c.fillStyle=fill;c.beginPath();c.ellipse(x,y,w,h,0,0,tau);c.fill();
  }
  function line(c,colour,width,...points){
    c.lineWidth=width;c.strokeStyle=colour;c.beginPath();c.moveTo(points[0],points[1]);
    for(let i=2;i<points.length;i+=2)c.lineTo(points[i],points[i+1]);
    c.stroke();
  }
  function path(c,fill,svg){
    c.fillStyle=fill;c.fill(new Path2D(svg));
  }
  function ramp(c,y,h,...colours){
    const gradient=c.createLinearGradient(0,y,0,y+h);
    colours.forEach((colour,i)=>gradient.addColorStop(i/(colours.length-1),colour));
    return gradient;
  }
  function halo(c,x,y,r,colour){
    const glow=c.createRadialGradient(x,y,0,x,y,r);
    glow.addColorStop(0,colour);glow.addColorStop(1,colour.slice(0,7)+"00");
    ellipse(c,x,y,r,r,glow);
  }
  // Cache fur, scarves, ears and whiskers as tiny sprites at runtime. Reuse
  // them in the crew selector, in flight and in the elastic pouch.
  function portrait(index,blink=false){
    const frame=document.createElement("canvas");
    frame.width=frame.height=184;
    const c=frame.getContext("2d");
    c.translate(92,92);c.scale(2.8,2.8);c.lineCap="round";
    const [light,base,dark,scarf]=fur[index];
    path(c,scarf,"M-9 10 Q-22 13 -32 7 L-29 14 L-32 19 Q-22 21 -11 16Z");
    ellipse(c,0,13,17,11,scarf);
    for(const side of [1,-1]){
      c.save();c.scale(side,1);
      path(c,dark,"M4 -13 Q15 -26 20 -25 Q23 -21 21 -1Z");
      path(c,light,"M4 -12 Q14 -23 19 -24 Q22 -20 20 -1Z");
      path(c,"#ed9088","M9 -12 L17 -20 Q19 -17 18 -7Z");
      c.restore();
    }
    const f=c.createRadialGradient(-5,-9,1,-1,0,24);
    f.addColorStop(0,light);f.addColorStop(.77,base);f.addColorStop(1,dark);
    ellipse(c,0,.4,22.8,18.6,dark);ellipse(c,0,0,22,18,f);
    for(const x of [-6,0,6])path(c,base,"M"+(x-2)+" -16 q2 -1 4 0 l-2 "+(x?5:8)+"Z");
    path(c,"#fff1d7","M0 17C-13 17 -23 12 -20 6 Q-6 7 0 1 Q6 7 20 6C23 12 13 17 0 17");
    for(const side of [1,-1]){
      c.save();c.scale(side,1);
      line(c,dark,1.5,20,-2,17,-1);line(c,dark,1.5,20,1,17,2);
      ellipse(c,14,6,4,2,"#ff9992");
      line(c,"#fff9df",.85,16,7,25,5);line(c,"#fff9df",.85,16,9,24,11);
      if(blink)line(c,"#32293c",2,5,1,8,-1,12,1);
      else{
        ellipse(c,9,.3,4.4,5.5,"#2a2239");ellipse(c,8,-1,1.8,1.9,"#ffffff");
        ellipse(c,10,3,1.4,.9,"#86e6de");
      }
      ellipse(c,10,19,6,4.5,"#fff0d3");c.restore();
    }
    path(c,"#9f5463","M-3 4 Q0 2 3 4 L0 7Z");
    line(c,"#612b49",1.15,-4,8,-2,9,0,7,2,9,4,8);
    ellipse(c,0,20,3.5,3.5,"#ffd864");ellipse(c,-1,19,1,1,"#ffffff");
    return frame;
  }
  function lantern(c,p,time){
    const flare=p.type==="flare";
    c.save();c.translate(p.x,p.y);c.rotate(p.angle);
    const glow=flare?"#ff5b68":"#ffca4c";
    halo(c,0,0,49,glow+"b0");
    ellipse(c,0,0,18,18,"#672c49");
    ellipse(c,0,0,16,16,ramp(c,-16,32,"#fff7ac",glow,flare?"#d7255b":"#f48837"));
    if(flare){
      path(c,"#fffad6","M0 -13L3 -5L11 -8L7 -1L13 4L5 5L4 13L-2 7L-10 10L-7 2L-13 -3L-4 -4Z");
    }else{
      line(c,"#653450",5,-8,-15,8,-15);line(c,"#f9b151",2,-7,-16,7,-16);
      line(c,"#653450",4,-7,15,7,15);line(c,"#ffe38c",2,-6,15,6,15);
      c.translate(0,Math.sin(time*3+p.x)*1.4);
      for(const side of [-1,1]){
        ellipse(c,side*6,-3,4.5,5.8,"#ffffee");ellipse(c,side*6,3,3.5,3.5,"#fff8c4");
      }
      ellipse(c,0,2,4,5.5,"#64344f");ellipse(c,0,4,3,3,"#f7ff7e");
      ellipse(c,0,-3,4.3,4.3,"#49284d");
      ellipse(c,-1.4,-3,1,1,"white");ellipse(c,1.4,-3,1,1,"white");
    }
    if(p.tether){
      line(c,"#fff5bb",1.6,-3,-16,-8,-30,8,-30,3,-16);
      ellipse(c,0,-37,13,12,"#f79bb7");ellipse(c,-3,-42,5,2.5,"#ffe3cf");
    }
    c.restore();
  }
  // Bake each rigid capsule once at its physical aspect ratio. The beam
  // endpoints are hemispheres, matching the two supports in course().
  const capsules=new Map();
  function material(p){
    const scene=window.Orysa3D?.scene;
    if(!scene)return null;
    const key=p.type+":"+p.half+":"+p.r;
    if(!capsules.has(key)){
      const atlas=document.createElement("canvas");
      const span=p.half/p.r;
      const view=scene(atlas,{width:2*span+2,density:1,pixelWidth:4*(p.half+p.r),pixelHeight:p.r*4,
        elevation:14,yaw:0,shadows:false});
      if(!view)return null;
      const [,base]=colours[p.type],finish={
        metal:p.type==="copper"?.86:p.type==="ice"?.33:.05,
        rough:p.type==="wood"||p.type==="rock"?.76:.18
      };
      view.cylinder(0,0,0,1,2*span,base,{...finish,rz:90});
      for(const end of [-span,span])view.sphere(end,0,0,1,base,finish);
      capsules.set(key,view.draw()?atlas:null);
    }
    return capsules.get(key);
  }
  function beam(c,p){
    const [light,base,dark,edge]=colours[p.type];
    const width=p.half+p.r,r=p.r;
    c.save();c.translate(p.x,p.y);c.rotate(p.angle);
    line(c,edge,r*2+3,-p.half,1,p.half,1);
    const shape=material(p);
    if(shape)c.drawImage(shape,-width,-r,width*2,r*2);
    else line(c,ramp(c,-r,r*2,light,base,dark),r*2,-p.half,0,p.half,0);
    line(c,light,2,-p.half,-r*.72,p.half,-r*.72);
    if(p.type==="ice"){
      for(let i=-p.half;i<=p.half;i+=24)line(c,"#f2ffff92",4,i+6,-r*.58,i-5,r*.56);
    }else if(p.type==="wood"){
      line(c,dark,1.3,-p.half,0,0,-2,p.half,1);
      line(c,dark,1,-p.half,5,2,3,p.half,4);
    }else{
      for(let i=-p.half+6;i<p.half;i+=17)line(c,dark,2,i,-r*.34,i+6,r*.32);
    }
    for(const x of [-p.half,p.half]){
      ellipse(c,x,0,3.5,3.5,dark);ellipse(c,x,-1,2.3,2.3,light);
    }
    if(p.life<materials[p.type].limit*.65)line(c,edge,2,-8,-r,3,-3,-2,1,9,r);
    c.restore();
  }
  function backdrop(c,world,top,bottom){
    const [,,sky,mist,rim,far,hill,night,sun]=themes[world];
    const h=floor-top,moon=top+h*.27;
    c.fillStyle=ramp(c,top,h,sky,mist,rim);c.fillRect(0,top,W,h);
    halo(c,530,moon,216,sun+"ab");ellipse(c,530,moon,70,70,sun);
    if(world>1)ellipse(c,555,moon-14,64,64,sky+"93");
    for(let i=0;i<100;i++){
      const x=(i*311)%W,y=top+Math.pow(i*.171%1,1.7)*h*.8;
      ellipse(c,x,y,.8+i%4*.25,.8+i%4*.25,"#fff7ec9e");
      if(i%7===2){line(c,"#fff6bbcd",1.7,x,y-5,x,y+5);line(c,"#fff6bbcd",1.7,x-4,y,x+4,y);}
    }
    for(let i=0;i<8;i++){
      const x=(i*223+95)%W,y=top+h*(.15+i*.07),w=99+i%4*12;
      c.fillStyle="#ffe7d729";c.beginPath();c.moveTo(x-w,y);
      c.quadraticCurveTo(x-w*.65,y-1,x-w*.36,y-12);
      c.bezierCurveTo(x-w*.17,y-63,x+w*.18,y-59,x+w*.26,y-24);
      c.quadraticCurveTo(x+w*.47,y-33,x+w*.56,y-10);c.lineTo(x+w,y);c.fill();
    }
    for(let n=0;n<3;n++){
      c.fillStyle=[far,hill,night][n];c.globalAlpha=.48+n*.23;
      c.beginPath();c.moveTo(-5,floor+2);
      for(let x=-72;x<=W+100;x+=72){
        const y=floor-h*(.21-n*.06+Math.cos(x*.016+world+n)*.05);
        if(world===1||world===2)c.quadraticCurveTo(x,y-45,x+36,y+8);
        else {c.lineTo(x,y+25);c.lineTo(x+35,y-(world+1)*7);}
      }
      c.lineTo(W,floor);c.fill();c.globalAlpha=1;
    }
    c.fillStyle=ramp(c,floor,bottom-floor,night,hill,night);
    c.fillRect(0,floor,W,bottom-floor);
    for(let x=0;x<W;x+=22){
      ellipse(c,x,floor+13,18,18,night);
      ellipse(c,x,floor+7,16,9,hill);
      ellipse(c,x,floor+3,15,5,mist);
      line(c,sun,2,x-8,floor+1,x+9,floor+1);
    }
    for(let i=0;i<54;i++){
      const x=i*277%W,y=floor+18+(bottom-floor-18)*((i*.127)%1);
      halo(c,x,y,17,sun+"28");ellipse(c,x,y,1.8,1.8,sun+"9f");
    }
    // The extra sky on a portrait screen carries distant floating villages.
    if(h>630){
      for(const [x,y,scale] of [[88,top+h*.54,.67],[536,top+h*.47,1],[311,top+h*.58,.42]]){
        c.save();c.translate(x,y);c.scale(scale,scale);c.globalAlpha=.60;
        path(c,far,"M-64 0 L-46 35 L-35 25 L-13 60 L3 32 L17 53 L53 12 L67 0Z");
        ellipse(c,0,-1,66,11,hill);ellipse(c,0,-5,66,9,far);
        for(const [i,j] of [[-34,28],[-12,52],[19,34],[40,19]]){
          c.fillStyle=hill;c.fillRect(i-10,-j,20,j-6);
          path(c,night,"M"+(i-15)+" "+(-j)+" l15 -16 l15 16Z");
          line(c,sun,4,i-3,-j+5,i-3,-j+10);
        }
        c.restore();
      }
    }
    // Suspended ropes and brass bells frame the forest.
    for(const side of [1,-1]){
      c.save();if(side<0){c.translate(W,0);c.scale(-1,1);}
      c.translate(0,top);
      c.strokeStyle=night;c.lineWidth=4;c.beginPath();c.moveTo(-5,54);
      c.quadraticCurveTo(136,139,266,-40);c.stroke();
      for(const [x,y] of [[25,69],[70,78],[115,76],[156,56],[196,24]]){
        line(c,night,2,x,y-4,x,y+22);halo(c,x,y+27,24,sun+"83");
        ellipse(c,x,y+26,8,11,sun);line(c,hill,4,x-4,y+16,x+4,y+16);
      }
      c.restore();
    }
  }

  function add(root,tag,cls,label=""){
    const el=document.createElement(tag);el.className=cls;el.textContent=label;
    if(tag==="button")el.type="button";
    root.append(el);return el;
  }
  games.flightArt=host=>{
    const art=add(host,"canvas","");
    art.width=380;art.height=210;art.setAttribute("aria-hidden","true");
    const c=art.getContext("2d");
    c.lineCap="round";c.save();c.scale(380/W,380/W);backdrop(c,0,0,400);c.restore();
    c.save();c.translate(265,83);c.rotate(-.23);
    halo(c,0,0,131,"#ffe8a7b0");
    for(const y of [-22,0,22])line(c,"#fff8d3a0",4,-137-Math.cos(y)*25,y,-50,y);
    c.drawImage(portrait(0),-91,-91,182,182);c.restore();
    lantern(c,{x:88,y:86,angle:-.12,type:"lamp"},1);
  };
  function soundBank(stage){
    let last=-1;
    function note(ctx,a,b,seconds,delay=0,type="sine",v=.075){
      const start=ctx.currentTime+delay, end=start+seconds;
      const voice=ctx.createOscillator(),volume=ctx.createGain();
      voice.type=type;voice.frequency.setValueAtTime(a,start);voice.frequency.exponentialRampToValueAtTime(b,end);
      volume.gain.setValueAtTime(.0001,start);volume.gain.exponentialRampToValueAtTime(v,start+.006);
      volume.gain.exponentialRampToValueAtTime(.0001,end);
      voice.connect(volume).connect(ctx.destination);voice.start(start);voice.stop(end+.02);
    }
    return (event,p)=>{
      const ctx=stage.audio?.();if(!ctx)return;
      if(event==="bonus"){
        [659,830,988].forEach((f,i)=>note(ctx,f,f*1.3,.27,i*.047));
      }else if(event==="launch"){
        note(ctx,169,85,.13,0,"triangle",.15);note(ctx,330,820,.27,.025);
      }else if(event==="skill"){
        note(ctx,420,120,.32,0,"triangle",.095);note(ctx,1180,88,.22,.025);
      }else if(event==="break"&&p.type==="lamp"){
        note(ctx,987,992,.29);note(ctx,1318,1321,.37,.065);
      }else if(event==="pick"){
        note(ctx,390,610,.095);note(ctx,612,478,.17,.06);
      }else if(event==="won"){
        [523,659,784,1046,1318].forEach((f,i)=>note(ctx,f,f*1.004,.44,.092*i));
      }else if(event==="break"||event==="bounce"){
        if(ctx.currentTime-last<.052)return;
        last=ctx.currentTime;
        if(p.type==="ice")note(ctx,1710,1204,.13,.025);
        if(p.type==="copper")note(ctx,619,480,.24,.016);
        const velocity=clamp((p.speed||p.impact||150)/520,0,1);
        note(ctx,(event==="bounce"?132:207)+velocity*107,45,.12+.06*velocity,0,"triangle",.046+.086*velocity);
      }
    };
  }
  games.catapult=(stage,s,move,t)=>{
    const user=document.querySelector("[data-cat-user]")?.dataset.catUser;
    const key=user?"orysa:game:v1:catapult:"+user:null;
    const saved=Array(count).fill(0);
    function read(){
      try{
        const stars=key&&JSON.parse(localStorage.getItem(key));
        if(Array.isArray(stars))saved.forEach((value,i)=>{
          if(Number.isInteger(stars[i])&&stars[i]>value&&stars[i]<=3)saved[i]=stars[i];
        });
      }catch{/* The current play session also works without local storage. */}
    }
    read();
    const unlocked=()=>saved.indexOf(0)<0?count-1:saved.indexOf(0);
    const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
    const catNames=[t("Місо","Miso"),t("Луна","Luna"),t("Іскра","Iskra")];
    const powers=[t("Хвиля","Pulse"),t("Ривок","Dash"),t("Пікірування","Dive")];
    const moveHints=[t("Торкнися біля цілі, щоб здійняти хвилю.","Tap near a target to send out a pulse."),
      t("Торкнися, щоб рвонути вперед.","Tap to dash straight ahead."),
      t("Торкнися над ціллю, щоб пірнути вниз.","Tap above a target to dive.")];
    const portraits=fur.map((_,i)=>[portrait(i),portrait(i,true)]);
    const sound=soundBank(stage);
    const root=add(stage,"div","mflight");
    const toolbar=add(root,"div","mflight-tools");
    const map=add(toolbar,"button","mflight-map");
    map.title=t("Карта рівнів","Level map");
    const levelNum=add(map,"b",""),zone=add(map,"span","");
    const tally=add(toolbar,"div","mflight-tally");
    tally.setAttribute("role","status");
    const reset=add(toolbar,"button","mflight-reset","↻");
    reset.setAttribute("aria-label",t("Почати рівень спочатку","Restart level"));
    const field=add(root,"div","mflight-field"),canvas=add(field,"canvas","mflight-canvas");
    const canvasHint=t("Торкнися цілі й натисни «Політ». Торкнися поля у польоті для прийому. Клавіші зі стрілками змінюють напрямок та силу, пробіл запускає котика.",
      "Tap a target, then Fly. Tap the field in flight for a special move. Arrow keys adjust angle and strength, space launches the cat.");
    canvas.setAttribute("aria-label",canvasHint);canvas.tabIndex=0;
    canvas.setAttribute("aria-keyshortcuts","ArrowUp ArrowDown ArrowLeft ArrowRight Space Enter");
    const air=add(field,"span","mflight-air");
    const quest=add(field,"div","mflight-quest");
    const task=add(quest,"b","");
    const bonusHint=add(quest,"span","");
    const lower=add(root,"div","mflight-controls");
    const hint=add(lower,"div","mflight-hint");
    // The scales are tap targets. The side buttons cover every angle and
    // launch speed in the campaign fixtures, even on a narrow screen.
    const trim=add(lower,"div","mflight-trim");
    function dial(name,title,lo,hi,format){
      const row=add(trim,"div","mflight-dial");
      const minus=add(row,"button","mflight-less","−");
      const scale=add(row,"button","mflight-"+name);
      const plus=add(row,"button","mflight-more","+");
      minus.setAttribute("aria-label",title+" −");
      plus.setAttribute("aria-label",title+" +");
      let current;
      function set(next){
        if(drag||game.cat||!panel.hidden)return;
        const a=aim||lastAim;
        const value=clamp(next,lo,hi);
        setVector(name==="angle"?value/100:a?.angle??.39,name==="speed"?value:a?.speed??409);
        status();
      }
      minus.onclick=()=>set(current-1);
      plus.onclick=()=>set(current+1);
      scale.onclick=e=>{
        const r=scale.getBoundingClientRect();
        if(!e.detail||!r.width)return;
        set(Math.round(lo+(hi-lo)*(e.clientX-r.left)/r.width));
      };
      return (value,disabled)=>{
        current=Math.round(value);
        const label=title+" "+format(value);
        if(scale.textContent!==label){
          scale.textContent=label;
          scale.style.setProperty("--fill",100*(value-lo)/(hi-lo)+"%");
        }
        scale.disabled=disabled;
        minus.disabled=disabled||current<=lo;
        plus.disabled=disabled||current>=hi;
      };
    }
    const angleDial=dial("angle",t("Кут","Angle"),-23,142,v=>(v*1.8/pi).toFixed(1)+"°");
    const speedDial=dial("speed",t("Сила","Power"),68,maxSpeed,v=>(v*100/maxSpeed).toFixed(1)+"%");
    const fly=add(trim,"button","mflight-fly",t("Політ","Fly"));
    fly.onclick=()=>{if(!drag)shoot();};
    const crew=add(lower,"div","mflight-crew");
    const choices=catNames.map((name,i)=>{
      const el=add(crew,"button","mflight-choice");
      const image=add(el,"canvas","");image.width=image.height=100;image.setAttribute("aria-hidden","true");
      image.getContext("2d").drawImage(portraits[i][0],0,0,100,100);
      add(el,"b","",name);add(el,"small","",powers[i]);
      el.setAttribute("aria-label",name+" · "+powers[i]);
      el.onclick=()=>{
        if(!panel.hidden)return;
        if(game.cat){if(kind===i)activate();return;}
        kind=i;sound("pick",{});status();paint();
      };
      return el;
    });
    const panel=add(root,"div","mflight-popup");
    panel.hidden=true;panel.setAttribute("role","region");
    const card=add(panel,"div","mflight-card");
    const c=canvas.getContext("2d"), layer=document.createElement("canvas");
    const sprites=[],history=[];
    let trailTick=0,launchTime=0;
    let level=unlocked(),game,kind=0,aim=null,drag=null,lastAim=null;
    let width,height,density,scale,top,bottom,world=0,time=0,next=0,dirty=true,frame=0,last=0,acc=0;
    function changeHint(msg){if(hint.textContent!==msg)hint.textContent=msg;}
    function setVector(angle,speed){
      aim={speed,angle,vx:speed*Math.cos(angle),vy:-speed*Math.sin(angle)};
      dirty=true;
    }
    function showPower(){
      const a=aim||lastAim;
      angleDial((a?.angle??.39)*100,!!game.cat);
      speedDial(a?.speed??409,!!game.cat);
      fly.disabled=!!game.cat||!aim||aim.speed<68||!!drag;
    }
    function status(){
      const left=game.limit-game.shots;
      quest.hidden=!!(game.cat||aim||drag);
      if(!quest.hidden){
        task.textContent=t("Звільни світлячків","Free the fireflies");
        bonusHint.textContent=game.bonus?(game.bonus.taken?t("★  Додатковий політ отримано","★  Extra flight earned"):
          t("Злови зірку в небі для додаткового польоту","Catch the star in the sky for an extra flight")):
          t("Торкнися в польоті для прийому","Tap during flight for a special move");
      }
      stage.dataset.shots=game.shots;stage.dataset.targets=game.remaining;
      stage.dataset.phase=!panel.hidden?"menu":game.cat?"flight":drag||aim?"aim":"ready";
      const score=(game.initial-game.remaining)+" / "+game.initial+"   ·   "+t("Спроб ","Shots ")+left;
      if(tally.textContent!==score)tally.textContent=score;
      const inAir=game.cat&&!game.cat.spent&&!game.cat.gone;
      choices.forEach((el,i)=>{
        el.disabled=!!game.cat&&(!inAir||kind!==i);
        el.setAttribute("aria-pressed",String(i===kind));
        el.classList.toggle("mflight-ready",!!inAir&&kind===i);
      });
      showPower();
      if(game.cat)changeHint(inAir?moveHints[kind]:t("Котик у польоті…","In flight…"));
      else if(aim)changeHint(t("Уточни дугу або торкнися рогатки для скасування","Fine-tune the arc or tap the sling to cancel"));
      else changeHint(t("Ціль і «Політ» або змах назад","Tap a target and Fly, or flick back"));
    }
    function burst(type,p){
      if(type==="rest"){
        status();
        if(!game.remaining||game.shots===game.limit)finish();
        return;
      }
      sound(type,p);
      if(type==="bounce"&&!reduced&&p.speed>90){
        const life=.12+.1*clamp(p.speed/460,0,1);
        sprites.push({x:p.x,y:p.y,t:0,life,ring:14+Math.min(26,p.speed/18)});
      }
      if(type==="bonus"){
        status();sprites.push({x:p.x,y:p.y,extra:true,t:0,life:.85});
      }
      if(type==="pulse"||type==="skill"||type==="bonus")sprites.push({x:p.x,y:p.y,ring:p.radius||51,t:0,life:.36});
      if(type==="break"){
        if(p.type==="lamp")status();
        for(let i=0;i<(reduced?4:12)&&sprites.length<145;i++){
          const a=i*2.4;
          const energy=clamp((p.impact||180)/260,.5,1.4);
          sprites.push({x:p.x,y:p.y,vx:.36*p.vx+Math.cos(a)*(50+i*13)*energy,
            vy:.36*p.vy+(Math.sin(a)*153-89)*energy,t:0,rotation:a,spin:p.spin+Math.sin(a)*11,
            life:.45+i*.02,size:2+i%5,colour:colours[p.type]?.[i%3]||"#fff68a",firefly:p.type==="lamp"});
        }
      }
    }
    function clearTouch(restore=false){
      const id=drag?.id;
      aim=restore?(drag?drag.old:aim):null;
      drag=null;
      if(id!==undefined&&canvas.hasPointerCapture(id))canvas.releasePointerCapture(id);
    }
    function showPanel(heading){
      clearTouch();card.replaceChildren();panel.hidden=false;
      stage.dataset.phase="menu";
      const title=add(card,"h3","",heading);
      title.tabIndex=-1;title.focus({preventScroll:true});
      toolbar.inert=field.inert=lower.inert=true;
    }
    function hidePanel(){
      panel.hidden=true;card.replaceChildren();toolbar.inert=field.inert=lower.inert=false;
      status();dirty=true;last=0;
    }
    function start(index){
      clearTouch();level=index;world=Math.floor(level/10);
      stage.dataset.level=level+1;
      zone.textContent=t(...themes[world]);
      levelNum.textContent=(level+1)+" / "+count+" ⌄";
      map.setAttribute("aria-label",map.title+" · "+(level+1)+" · "+zone.textContent);
      game=course(level,burst);kind=0;lastAim=null;
      history.length=sprites.length=0;
      air.hidden=!game.wind;
      air.textContent=t("Вітер ","Wind ")+(game.wind>0?"→ ":"← ")+Math.abs(game.wind);
      root.style.setProperty("--mf-accent",themes[world][8]);
      acc=0;hidePanel();size();
    }
    function levels(){
      read();
      const wasDone=!game.cat&&(!!game.stars||game.shots>=game.limit);
      showPanel(t("Карта рівнів","Level map")+" · ★ "+saved.reduce((a,b)=>a+b,0));
      const back=add(card,"button","mflight-primary",wasDone?t("Ще раз","Replay"):t("До гри","Resume"));
      back.onclick=()=>{if(wasDone)start(level);else hidePanel();canvas.focus({preventScroll:true});};
      let current;
      themes.forEach((theme,w)=>{
        add(card,"h4","",t(...theme));
        const group=add(card,"div","mflight-grid");
        for(let i=w*10;i<w*10+10;i++){
          const el=add(group,"button","mflight-level",String(i+1));
          if(i===level){current=el;el.setAttribute("aria-current","true");}
          el.disabled=i>unlocked();
          add(el,"span","",el.disabled?"—":("★".repeat(saved[i])||"·"));
          el.onclick=()=>{start(i);canvas.focus({preventScroll:true});};
        }
      });
      add(card,"p","",t("Зірки зберігаються в цьому браузері, якщо це дозволено.","Stars stay in this browser when storage is allowed."));
      card.scrollTop=Math.max(0,current.offsetTop-card.clientHeight/2);
    }
    function finish(){
      const stars=game.stars;
      if(stars){
        read();saved[level]=Math.max(stars,saved[level]);
        try{if(key)localStorage.setItem(key,JSON.stringify(saved));}catch{/* In memory until close. */}
        stage.award?.({cleared:saved.filter(Boolean).length});
        sound("won",{});
      }else stage.sound?.("miss");
      showPanel(stars?level===count-1?t("Усі 60 рівнів пройдено!","All 60 levels complete!"):
        t("Світлячки на волі!","Fireflies freed!"):t("Спробуй ще раз","Try again"));
      if(stars)add(card,"strong","mflight-stars","★".repeat(stars)+"☆".repeat(3-stars));
      add(card,"p","",stars?t("Спроб використано ","Shots used ")+game.shots+
        (stars===3?"":game.bonus?t(" · Для ★★★ злови зірку. Спроб до "," · For ★★★ catch a star in at most ")+(game.initial+1)+t("."," shots."):
          t(" · Для ★★★ влуч із першої спроби."," · For ★★★ clear it in one shot.")):
        t("Вибери котика. Торкнися під час польоту, щоб виконати прийом.","Choose a cat and tap in flight to use its skill."));
      const more=!!stars&&level<count-1;
      const go=add(card,"button","mflight-primary",more?t("Далі  ›","Next  ›"):t("Ще раз","Replay"));
      go.onclick=()=>{start(level+(more?1:0));canvas.focus({preventScroll:true});};
      go.focus({preventScroll:true});
      if(more)add(card,"button","mflight-replay",t("Повторити","Replay")).onclick=()=>start(level);
      add(card,"button","mflight-replay",map.title).onclick=levels;
    }
    map.onclick=levels;reset.onclick=()=>start(level);
    function size(){
      width=field.clientWidth;height=field.clientHeight;
      width=Math.min(width,Math.round(height*W/396));
      canvas.style.width=width+'px';
      if(!width||!height)return;
      density=Math.min(2,devicePixelRatio||1,Math.sqrt(2300000/(width*height)));
      canvas.width=layer.width=Math.round(width*density);
      canvas.height=layer.height=Math.round(height*density);
      scale=Math.min(width/W,height/396);
      top=-(height/scale-floor)*.72;
      bottom=top+height/scale;
      const bg=layer.getContext("2d");
      bg.setTransform(density*scale,0,0,density*scale,0,-top*density*scale);
      bg.lineCap="round";backdrop(bg,world,top,bottom);
      dirty=true;paint();
    }
    function shoot(){
      if(!aim||aim.speed<68||!panel.hidden||game.cat)return;
      acc=0;
      lastAim=aim;launchTime=time;
      history.length=0;
      trailTick=0;
      game.launch(aim.vx,aim.vy,kind);
      clearTouch();status();dirty=true;
    }
    function activate(){
      if(!game.cat||!panel.hidden)return;
      game.skill();status();dirty=true;
    }
    // Aim toward the tapped point with the selected power. Sample the
    // launch velocity needed at each possible flight time using the same
    // discrete gravity and wind as course(). Choose the first reachable arc.
    function point(e){
      const r=canvas.getBoundingClientRect();
      const dx=(e.clientX-r.left)/scale-sx,dy=(e.clientY-r.top)/scale+top-sy;
      if(dx<=0||Math.hypot(dx,dy)<34){aim=null;return;}
      const speed=aim?.speed??lastAim?.speed??409;
      let best=Infinity,angle=0;
      for(let i=1;i<=230;i++){
        const sec=i*dt;
        const vx=dx/sec-game.wind*(sec+dt)/2,vy=dy/sec-g*(sec+dt)/2;
        const error=Math.hypot(vx,vy)-speed;
        if(Math.abs(error)<best){
          best=Math.abs(error);
          angle=clamp(Math.atan2(-vy,vx),-.23,1.425);
        }
        if(error<=0)break;
      }
      setVector(Math.round(angle*100)/100,speed);
    }
    function pull(e){
      const dx=drag.x-e.clientX,dy=drag.y-e.clientY;
      if(Math.hypot(dx,dy)<9){aim=drag.old;dirty=true;showPower();return;}
      drag.moved=true;
      const angle=clamp(Math.atan2(-dy,dx),-.23,1.425);
      const speed=dx<=0?0:maxSpeed*clamp(Math.hypot(dx,dy)/Math.min(112,width*.184),0,1);
      setVector(angle,speed);
      showPower();
    }
    canvas.onpointerdown=e=>{
      if(!panel.hidden||!e.isPrimary||e.button!==0||drag||!scale)return;
      // An in-flight skill has a short timing window. Apply it on contact
      // so lifting the finger a frame later cannot move the centre of a pulse.
      if(game.cat){activate();return;}
      drag={id:e.pointerId,x:e.clientX,y:e.clientY,old:aim};
      canvas.setPointerCapture(e.pointerId);status();dirty=true;
    };
    canvas.onpointermove=e=>{if(e.pointerId===drag?.id)pull(e);};
    canvas.onpointerup=e=>{
      if(e.pointerId!==drag?.id)return;
      pull(e);
      const moved=drag.moved,previous=drag.old;
      drag=null;
      if(!moved)point(e);
      else if(aim!==previous&&aim?.speed>=68)shoot();
      else aim=previous;
      status();dirty=true;
    };
    canvas.onpointercancel=canvas.onlostpointercapture=e=>{
      if(e.pointerId===drag?.id){clearTouch(true);status();dirty=true;}
    };
    canvas.onkeydown=e=>{
      if(!panel.hidden||drag||!["ArrowUp","ArrowDown","ArrowRight","ArrowLeft","Enter"," "].includes(e.key))return;
      e.preventDefault();
      if(e.repeat&&(e.key===" "||e.key==="Enter"))return;
      if(game.cat){if(e.key===" "||e.key==="Enter")activate();return;}
      let angle=aim?.angle??lastAim?.angle??.395,speed=aim?.speed??lastAim?.speed??409;
      angle=clamp(angle+(e.key==="ArrowUp"?.028:e.key==="ArrowDown"?-.028:0),-.23,1.425);
      speed=clamp(speed+(e.key==="ArrowLeft"?-12:e.key==="ArrowRight"?12:0),70,maxSpeed);
      setVector(angle,speed);
      if(e.key===" "||e.key==="Enter")shoot();
      status();dirty=true;
    };

    function paint(){
      if(!width||!height)return;
      dirty=false;
      c.setTransform(1,0,0,1,0,0);c.drawImage(layer,0,0);
      c.setTransform(scale*density,0,0,scale*density,0,-top*scale*density);
      c.lineCap=c.lineJoin="round";
      const flying=game.cat;
      // Ambient fireflies drift mostly in the sky and foreground.
      if(!reduced)for(let i=0;i<23;i++){
        const x=36+(i*79)%657+Math.cos(time*.85+i)*24,y=top+(i*119)%(bottom-top)+Math.sin(i+time)*13;
        c.globalAlpha=.65+.25*Math.cos(i*32+time*2);
        ellipse(c,x,y,2.4,2.4,"#fff8ac");
      }
      c.globalAlpha=1;
      ellipse(c,sx,floor+2,50,8,"#2a1f4477");
      if(flying&&!flying.gone){
        const lift=clamp((floor-flying.y)/300,0,1);
        c.globalAlpha=.42-.29*lift;
        ellipse(c,flying.x+lift*10,floor+1,21+lift*12,4+lift*2,"#211838");
        c.globalAlpha=1;
      }
      const vx=aim?.vx||0,vy=aim?.vy||0;
      // A damped return is purely visual. The solver and the first
      // preview point always start at the same world-space anchor.
      const age=time-launchTime;
      const recoil=flying&&!reduced&&age<.4?
        .43*Math.sin(age*43)*Math.exp(-age*12):0;
      const px=sx+86*(recoil*(lastAim?.vx||0)-vx)/maxSpeed;
      const py=sy+86*(recoil*(lastAim?.vy||0)-vy)/maxSpeed;
      function fork(side){
        line(c,"#4b2945",18,sx,floor-4,sx,sy+57,sx+side*20,sy+22,sx+side*22,sy);
        line(c,"#d87e45",11,sx,floor-4,sx,sy+57,sx+side*20,sy+22,sx+side*22,sy);
        line(c,"#f6be69",4,sx-2,floor-5,sx-2,sy+57,sx+side*20-2,sy+22,sx+side*22-2,sy);
        line(c,"#5f3353",8,sx+side*22,sy,px,py);
        line(c,"#f39c95",2,sx+side*22,sy-2,px,py-2);
        line(c,"#49c3b7",16,sx+side*22,sy-3,sx+side*22,sy+6);
        line(c,"#fff4b3",3,sx+side*15,sy+4,sx+side*29,sy+4);
      }
      fork(-1);
      fork(1);
      if(!flying){
        const blink=!reduced&&time%3.4>3.27?1:0;
        c.drawImage(portraits[kind][blink],px-51,py-55,102,102);
      }
      line(c,"#308f97",17,sx,sy+65,sx,sy+86);
      line(c,"#b7ffe8",3,sx-7,sy+70,sx+7,sy+66,sx-7,sy+79,sx+7,sy+75);
      for(const p of game.all){
        if(p.gone||p===flying)continue;
        if(p.type==="lamp"||p.type==="flare")lantern(c,p,time);
        else beam(c,p);
      }
      if(game.bonus&&!game.bonus.taken){
        const {x,y}=game.bonus;
        c.save();c.translate(x,y);if(!reduced)c.rotate(Math.sin(time*3)*.14);
        halo(c,0,0,48,"#fff67dc7");
        path(c,"#a75b53","M0 -26L9 -8L28 -5L14 8L17 27L0 18L-17 27L-14 8L-28 -5L-9 -8Z");
        path(c,ramp(c,-25,42,"#fffee0","#ffdd58","#ffa144"),
          "M0 -23L8 -7L24 -4L12 7L15 23L0 15L-15 23L-12 7L-24 -4L-8 -7Z");
        line(c,"#ffffc7",3,-16,-3,-6,-5,-1,-17);
        c.restore();
      }
      if(!flying){
        if(aim?.speed>=68){
          const dots=aim.dots??=game.preview(vx,vy);
          if(lastAim?.dots&&lastAim!==aim){
            for(const {x,y} of lastAim.dots)ellipse(c,x,y,2.7,2.7,"#f9cba488");
          }
          for(const {x,y,hit} of dots){
            if(hit){
              c.save();c.strokeStyle="#ffe791";c.lineWidth=3;
              c.beginPath();c.arc(x,y,21,0,2*Math.PI);c.stroke();c.restore();
            }
            ellipse(c,x,y,5,5,"#39223992");ellipse(c,x,y,3.7,3.7,"#ffffeb");
          }
        }else if(!game.shots&&!drag){
          const offset=reduced?0:Math.sin(time*4)*6;
          for(const lamp of game.all)if(lamp.type==="lamp"){
            const a=lamp.x,b=lamp.y-36-offset;
            if(level<2){
              line(c,"#57223e",11,a-9,b-6,a,b+3,a+9,b-6);
              line(c,"#fffd93",6,a-9,b-6,a,b+3,a+9,b-6);
            }
          }
        }
      }
      history.forEach(([x,y,born],i)=>{
        c.globalAlpha=.65*clamp(1-(time-born)/.4,0,1);
        ellipse(c,x,y,2+i*.29,2+i*.29,"#fff7c7");
      });c.globalAlpha=1;
      if(flying&&!flying.gone){
        const x=flying.x,y=flying.y;
        if(y<top+22){
          const a=clamp(x,32,W-32);
          line(c,"#fff7de",6,a-7,top+19,a,top+11,a+7,top+19);
          c.drawImage(portraits[kind][0],a-25,top+14,50,50);
        }else{
          c.save();c.translate(x,y);
          if(!reduced)c.rotate(Math.atan2(flying.vy,Math.max(80,flying.vx))*.44);
          if(!flying.spent)halo(c,0,0,53,"#fff3abaf");
          c.drawImage(portraits[kind][0],-34,-34,68,68);c.restore();
        }
      }
      for(const p of sprites){
        const f=p.t/p.life;c.globalAlpha=1-f;
        if(p.extra){
          c.font="bold 31px system-ui";c.textAlign="center";c.fillStyle="#fff9b0";
          c.fillText("+1",p.x,p.y-(reduced?0:f*58));
        }else if(p.ring){
          if(!reduced){
            c.beginPath();c.arc(p.x,p.y,p.ring*(1-(1-f)**3),0,tau);c.lineWidth=8*(1-f);
            c.strokeStyle="#fff5ab";c.stroke();
          }
        }else{
          const x=p.x+p.vx*p.t,y=p.y+p.vy*p.t+(p.firefly?-230:240)*p.t*p.t;
          if(p.firefly)halo(c,x,y,19,"#ffee98");
          if(p.firefly||reduced)ellipse(c,x,y,p.size,p.size,p.colour);
          else{
            c.save();c.translate(x,y);c.rotate(p.rotation+p.spin*p.t);
            c.fillStyle=p.colour;c.fillRect(-p.size,-p.size*.5,p.size*2,p.size);
            c.fillStyle="#fff5d885";c.fillRect(-p.size,-p.size*.5,p.size*2,1);
            c.restore();
          }
        }
      }
      c.globalAlpha=1;
    }
    function tick(now){
      frame=0;
      if(!stage.isConnected||document.hidden)return;
      const elapsed=last?Math.min(.08,(now-last)/1000):0;
      last=now;
      if(panel.hidden){
        time+=elapsed;
        if(game.cat){
          acc+=elapsed;
          while(acc>=dt&&game.cat){
            game.step();acc-=dt;
            // Sample the physics clock at 40 Hz, independently of redraws.
            if(!reduced&&game.cat&&!game.cat.gone&&++trailTick%3===0){
              history.push([game.cat.x,game.cat.y,time-acc]);
            }
          }
          dirty=true;
        }
        if(history.length){
          while(history.length&&time-history[0][2]>=.4)history.shift();
          dirty=true;
        }
        for(let i=sprites.length-1;i>=0;i--){
          sprites[i].t+=elapsed;
          if(sprites[i].t>=sprites[i].life)sprites.splice(i,1);
          dirty=true;
        }
        if(dirty||!reduced&&time>next){paint();next=time+.042;}
      }
      frame=requestAnimationFrame(tick);
    }
    const resize=new ResizeObserver(()=>{
      if(drag&&(height!==field.clientHeight||width!==Math.min(field.clientWidth,Math.round(field.clientHeight*W/396)))){clearTouch(true);status();}
      size();
    });
    const visibility=()=>{
      last=0;
      if(document.hidden){clearTouch(true);status();dirty=true;}
      else if(!frame&&stage.isConnected)frame=requestAnimationFrame(tick);
    };
    const dispose=new MutationObserver(()=>{
      if(stage.isConnected)return;
      document.removeEventListener("visibilitychange",visibility);
      cancelAnimationFrame(frame);resize.disconnect();dispose.disconnect();
    });
    dispose.observe(stage.parentElement,{childList:true});
    document.addEventListener("visibilitychange",visibility);
    start(level);resize.observe(field);frame=requestAnimationFrame(tick);
  };
})();

// Beacon House. The crane carries some lateral momentum into the drop.
// The server decides support, damage, points and whose turn is next.
(()=>{
  "use strict";
  const games=window.OrysaBoards;
  if(!games)return;
  const {sin,cos,PI,min,max}=Math, TAU=2*PI, fall=Math.sqrt(2*1.52/9.81), STEP=.92;
  function add(parent,tag,cls,text=""){
    const item=document.createElement(tag);
    if(tag==="button")item.type="button";
    item.className=cls;item.textContent=text;parent.append(item);return item;
  }
  function horizon(canvas,w,h){
    canvas.width=w;canvas.height=h;
    const g=canvas.getContext("2d");
    let seed=442;
    const rand=()=>((seed=seed*16807%2147483647)/2147483647);
    const sky=g.createLinearGradient(0,0,0,h),sunX=.76*w,sunY=h*.28;
    for(const [s,c] of [[0,"#313469"],[.19,"#b76792"],[.33,"#ff936e"],[.42,"#ffc28e"],[.422,"#cb8c94"],[.56,"#70689b"],[.74,"#344b77"],[1,"#122337"]])sky.addColorStop(s,c);
    g.fillStyle=sky;g.fillRect(0,0,w,h);
    const r=min(w,h)*.105, halo=g.createRadialGradient(sunX,sunY,r,sunX,sunY,r*3.6);
    halo.addColorStop(0,"#ffbe70a8");halo.addColorStop(1,"#f59b7300");
    g.fillStyle=halo;g.fillRect(0,0,w,h);
    g.beginPath();g.arc(sunX,sunY,r,0,TAU);g.fillStyle="#fff2cd";g.fill();
    for(let i=0;i<62;i++){
      const x=rand()*w,y=rand()*.20*h;
      g.fillStyle="#ffefd8a8";g.fillRect(x,y,1+rand(),1+rand());
    }
    for(let k=0;k<4;k++){
      const y=h*(.338+k*.029);
      g.fillStyle=["#91538265","#78477691","#4e416ea0","#303562"][k];
      g.beginPath();g.moveTo(0,y);
      for(let i=0;i<45;i++){
        const u=i/44;
        g.lineTo(u*w,y+h*(sin(u*10+k*3)*.024+sin(u*17-k*3)*.024+rand()*.012));
      }
      g.lineTo(w,h*.432);g.lineTo(0,h*.432);g.fill();
    }
    // Distant lights and the reflection broken by small surface waves.
    for(let i=0;i<90;i++){
      const x=rand()*w,y=h*(.43-rand()*.042);
      g.fillStyle="#383960";g.fillRect(x,y,rand()*w*.022,h*.432-y);
      g.fillStyle="#ffce8d";g.fillRect(x+1,y+3,2.2,2.2);
    }
    for(let i=0;i<1850;i++){
      const x=rand()*w,depth=rand(),y=(.432+.568*depth)*h;
      g.fillStyle=Math.abs(x-sunX)<w*(.03+.15*depth)*rand()?"#ffdba572":rand()>.5?"#ffdce326":"#111e4921";
      g.fillRect(x,y,(.006+rand()*.062)*w,.65+depth*2);
    }
    // Small lighthouse across the bay, with a hazy lantern reflection.
    const unit=min(w,h)/390;
    g.save();g.translate(w*.098,h*.457);g.scale(unit,unit);
    g.fillStyle="#423756";g.beginPath();g.ellipse(0,0,33,6,0,0,TAU);g.fill();
    for(let i=0;i<5;i++){
      const y=-i*9, r=8.8-i;
      g.fillStyle=i%2?"#9c4246":"#ffcca1";
      g.beginPath();g.moveTo(-r,y);g.lineTo(1-r,y-9);g.lineTo(r-1,y-9);g.lineTo(r,y);g.fill();
    }
    g.fillStyle="#302a48";g.fillRect(-9,-47,18,3);g.fillRect(-6,-56,12,9);
    g.beginPath();g.moveTo(-9,-56);g.lineTo(0,-64);g.lineTo(9,-56);g.fill();
    const ray=g.createLinearGradient(0,-51,107,-51);
    ray.addColorStop(0,"#ffde92bc");ray.addColorStop(1,"#fff3a500");g.fillStyle=ray;
    g.beginPath();g.moveTo(0,-52);g.lineTo(107,-82);g.lineTo(107,-52);g.fill();
    g.fillStyle="#fff5bd";g.fillRect(-4,-55,8,7);
    for(let i=0;i<30;i++){
      g.fillStyle="rgba(255,193,99,"+(.77-i/40)+")";
      g.fillRect(-6+Math.sin(i*3.17)*9,9+i*2,3+Math.sin(i*1.47)*3,1);
    }
    g.restore();
    for(let k=0;k<2;k++){
      g.fillStyle=k?"#192742":"#112540";
      g.fillRect(0,h*(.84+k*.055),w,h*.22);
      for(let i=0;i<12;i++){
        const x=w*i/11,y=h*(.86+k*.08-rand()*.20);
        g.fillRect(x,y,w*.12,h);
        g.fillStyle="#ffb98596";
        for(let j=0;j<4;j++)for(let a=0;a<8;a++)if(rand()>.47)g.fillRect(x+w*j*.023,y+9+a*15,w*.012,6);
        g.fillStyle=k?"#111d38":"#192742";
      }
    }
  }
  function module(view,x,y,z,owner,rich=true,rotation=0,axis=0){
    const a=rotation*PI/180, sn=sin(a),cs=cos(a);
    const put=(u,v,d,W,H,D,c,opts)=>axis
      ?view.box(x+u,y+cs*v-sn*d,z+sn*v+cs*d,W,H,D,c,{rx:rotation,...opts})
      :view.box(x+cs*u-sn*v,y+sn*u+cs*v,z+d,W,H,D,c,{rz:rotation,...opts});
    const bright=owner?"#e99565":"#60c8d0";
    const trim=owner?"#854051":"#126477";
    put(0,0,0,2.32,.85,2.32,trim);
    put(0,-.395,0,2.4,.11,2.4,"#232540");
    // Reflect the low sun along the sill. The brass line follows the block
    // through the fall and remains attached to it when the joint tips.
    put(0,-.329,0,2.39,.028,2.39,"#d49b67",{metal:.63,rough:.24});
    put(0,.388,0,2.4,.123,2.4,"#ffddac",{round:.026,edge:true});
    put(0,.455,0,2.27,.02,2.27,bright);
    put(0,.47,0,2.02,.02,2.02,trim);
    if(rich){
      for(const i of [-1,1])for(const j of [-1,1])put(.92*i,.488,.92*j,.104,.043,.104,"#ffe1a3");
      put(0,.486,0,.38,.022,.38,bright);
    }
    for(const side of [0,1]){
      const wall=(u,v,depth,w,h,d,c)=>side?put(-depth,v,u,d,h,w,c):put(u,v,depth,w,h,d,c);
      wall(0,0,1.165,2.21,.62,.038,"#10253c");
      for(let i=-2;i<=2;i++){
        const color=(i+owner+2)%3===1?"#ffbc61":i===1?"#8ec2d4":"#385a79";
        wall(i*.423,0,1.192,.388,.533,.024,color);
        if(rich){
          wall(i*.423+.056,.115,1.207,.263,.239,.01,color==="#ffbc61"?"#fff0a5":"#6799bc");
          wall(i*.423,-.101,1.211,.393,.032,.014,"#253852");
        }
      }
      wall(0,.291,1.21,2.30,.064,.036,bright);
      if(rich){
        wall(0,.246,1.224,2.30,.028,.025,"#1a2e44");
        for(const u of [-1.09,1.09])wall(u,0,1.204,.063,.57,.038,bright);
      }
    }
  }
  // Same equal-mass contact test as chat_tower.support. Keep the critical
  // joint and its load projection so that a failure can tip on the right edge.
  function balance(stack){
    const load=[0,0];
    let weak={margin:Infinity};
    for(let i=stack.length-1;i>=0;i--){
      const a=stack[i],b=stack[i-1]||[0,0],n=stack.length-i;
      load[0]+=a[0];load[1]+=a[1];
      for(let axis=0;axis<2;axis++){
        const lo=max(a[axis],b[axis])-1.2,hi=min(a[axis],b[axis])+1.2;
        const c=load[axis]/n,margin=min(c-lo,hi-c);
        if(margin<weak.margin){
          const sign=hi-c<c-lo?1:-1;
          weak={margin,i,axis,sign,edge:sign>0?hi:lo,x:load[0]/n,z:load[1]/n};
        }
      }
      if(weak.margin<.025)break;
    }
    return weak;
  }

  // Pivot the unsupported floors together for the first instant. Each floor
  // then carries its own tangential velocity into a ballistic arc. Sample at
  // absolute replay time to keep pauses, slow frames and retries consistent.
  function topple(stack,first){
    const {axis,sign,edge}=balance(stack);
    const pieces=stack.slice(first).map((p,i)=>({
      q:sign*(p[axis]-edge),h:(i+.5)*STEP,point:p
    }));
    const inertia=pieces.reduce((total,p)=>total+p.q**2+p.h**2+(2.4**2+STEP**2)/12,0);
    const impulse=9.81*fall*max(0,pieces.at(-1).q);
    const speed=.55+min(1.7,impulse/inertia);
    const accel=9.81*max(0,pieces.reduce((sum,p)=>sum+p.q,0))/inertia;
    // Let go before the lowest centre drops below the pivot and its
    // horizontal velocity would reverse back into the surviving wall.
    const limit=.75*Math.atan2(pieces[0].h,pieces[0].q);
    const release=min(.24,2*limit/(speed+Math.sqrt(speed*speed+2*accel*limit)));
    return (view,elapsed,origin)=>{
      const t=min(release,elapsed),dt=elapsed-t,angle=t*(speed+.5*accel*t),omega=speed+accel*t;
      const c=cos(angle),s=sin(angle);
      for(const {q,h,point} of pieces){
        const out=c*q+s*h,up=c*h-s*q;
        const lateral=edge+sign*(out+omega*up*dt);
        const y=up-omega*out*dt-4.905*dt*dt;
        const rotation=(axis?1:-1)*sign*(angle+omega*dt)*180/PI;
        module(view,(axis?point[0]:lateral)-origin[0],y,
          (axis?lateral:point[1])-origin[1],point[2],false,rotation,axis);
      }
    };
  }

  function chips(view,x,z,time,failed){
    // A short spray of brass and plaster from the joint. Use the impact
    // speed to set the launch impulse and the same gravity as the crane.
    for(let i=0;i<12;i++){
      const a=i*TAU/12,dx=cos(a),dz=sin(a),v=9.81*fall*(.18+.045*(i%4));
      const y=.05+v*time-4.905*time*time;
      if(y<=0)continue;
      const d=1.17/max(Math.abs(dx),Math.abs(dz))+time*v*(failed?2.3:1.55);
      const r=(.043+.012*(i%3))*min(1,y*8);
      view.box(x+d*dx,y,z+d*dz,r*1.5,r,r,i%2?"#ffb143":"#fff1cd",{rx:i*32+time*350,rz:time*265});
    }
  }
  games.tower=(root,s,send,t)=>{
    root.classList.add("tw-game");
    const b=s.board,turn=s.me===b.turn&&!b.done,previous=b.last;
    const frame=add(root,"div","tw-frame");
    const sky=add(frame,"canvas","tw-sky"),fixed=add(frame,"canvas","tw-fixed"),motion=add(frame,"canvas","tw-moving");
    const stamp=add(frame,"div","tw-stamp");
    add(stamp,"span","",t("Хід ","Turn ")+min(b.count+1,12)+" / 12");
    add(stamp,"span","",t("Поверхи · ","Floors · ")+b.levels.length);
    const outcome=add(frame,"div","tw-result");
    outcome.setAttribute("role","status");
    const controls=add(root,"div","tw-controls");
    const hint=add(controls,"span","tw-hint");
    const meter=add(controls,"div","tw-meter");
    meter.setAttribute("aria-hidden","true");
    const needle=add(meter,"div","tw-needle");
    const left=add(controls,"button","tw-push","←");
    const drop=add(controls,"button","tw-drop",t("Опустити","Drop floor"));
    const right=add(controls,"button","tw-push","→");
    left.setAttribute("aria-label",t("Збільшити поштовх ліворуч","Increase left nudge"));
    right.setAttribute("aria-label",t("Збільшити поштовх праворуч","Increase right nudge"));
    const pushLabel=add(controls,"span","tw-force");
    pushLabel.setAttribute("role","status");
    left.onclick=()=>adjust(-25);
    right.onclick=()=>adjust(25);
    const replay=add(controls,"button","tw-replay",t("Повтор","Replay"));
    const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
    let start=performance.now(),width=0,height=0,base,arm,raf=0,playing=false,ready=false,fired=false,phase=0,lastTime=0;
    const world=window.Orysa3D;
    let hold=null,nudge=0,pressed=null;
    const old=previous?[...b.levels,...previous.lost].slice(0,-1):[];
    const collapse=previous?.lost.length?topple([...b.levels,...previous.lost],b.levels.length):null;
    let contacted=false;
    const anchor=(levels)=>levels.at(-1)||[0,0];
    const center=(levels)=>levels.length*STEP;
    const side=(Math.floor(b.count/2)+b.seed)%2;
    function rate(n){return b.quick?2.24+.17*Math.floor(n/2):1.30+.11*Math.floor(n/2);}
    function landing(offset){
      const top=anchor(b.levels);
      const point=[top[0],top[1]];
      point[side]=Number((top[side]+(Math.abs(offset)<.085?0:offset)).toFixed(4));
      return balance([...b.levels,point]);
    }
    function drawBase(levels){
      if(!base)return;
      base.clear();
      const [cx,cz]=anchor(levels);
      const y=-center(levels);
      const by=(v)=>y+v;
      const {box,cylinder}=base;
      if(y>-8){
        cylinder(-cx,by(-.83),-cz,2.11,.64,"#213757");
        cylinder(-cx,by(-.49),-cz,2.19,.099,"#ba8462",{metal:.63});
        cylinder(-cx,by(-.394),-cz,2.22,.1,"#263b5a");
        for(let j=0;j<24;j++){
          const angle=TAU*j/24;
          cylinder(2.10*cos(angle)-cx,by(-.30),2.10*sin(angle)-cz,.042,.12,"#ffe5a9");
        }
        box(-cx,by(-.194),-cz,2.74,.38,2.74,"#38334e",{round:.08,edge:true});
        box(-cx,by(-.04),-cz,2.44,.09,2.44,"#ffcb89");
      }
      levels.forEach(([x,z,o],n)=>{
        if(n>=levels.length-10)module(base,x-cx,by(.46+n*STEP),z-cz,o);
      });
      if(b.done&&levels===b.levels){
        // Commission the beacon once both builders have made six drops.
        cylinder(0,.18,0,.76,.32,"#15243c",{metal:.41});
        cylinder(0,.66,0,.52,.72,"#ffce66");
        cylinder(0,1.09,0,.78,.14,"#b64842");
        for(let i=0;i<8;i++){
          const a=i*PI/4;
          cylinder(.572*cos(a),.65,.572*sin(a),.042,.9,"#2a3851");
        }
        base.ellipsoid(0,1.20,0,.66,.34,.66,"#c5533d",{metal:.42});
        cylinder(0,1.69,0,.037,.71,"#263551");
        base.sphere(0,2.04,0,.087,"#ffdb77");
      }
      base.draw();
    }
    function adjust(delta){
      if(!ready||!b.quick||hold)return;
      nudge=max(-100,min(100,nudge+delta));
      showNudge();
    }
    function showNudge(){
      const label=nudge?(nudge<0?"← ":"→ ")+Math.abs(nudge)+"%":"";
      if(pushLabel.textContent!==label)pushLabel.textContent=label;
      left.disabled=!ready||!!hold||nudge<=-100;
      right.disabled=!ready||!!hold||nudge>=100;
      pushLabel.hidden=!turn||!ready||!nudge;
    }
    function controlsState(wait){
      ready=!wait&&turn&&!fired;
      hint.style.color="";
      drop.hidden=!turn;
      left.hidden=right.hidden=!turn||!b.quick;
      showNudge();
      drop.disabled=!ready;
      replay.hidden=!previous;
      replay.disabled=wait||fired;
      meter.hidden=!turn||wait;
      hint.textContent=wait?t("Приземлення…","Landing…"):b.done?t("Будівництво завершено","Construction complete"):
        turn&&b.quick?t("Стрілки задають поштовх","Tap arrows to set a nudge"):turn?t("Влуч у світлу зону по центру","Hit the bright centre zone"):t("Друг керує краном","Friend at the controls");
    }
    function result(){
      if(!previous)return;
      const n=previous.lost.length;
      outcome.textContent=n?t("Обвал · ","Collapse · ")+n:previous.points===3?t("Точно в центр · +3","Perfect · +3"):t("Стійко · +","Stable · +")+previous.points;
      if(n)outcome.textContent+=t(" · опора "," · joint ")+(b.levels.length+1);
      else if(Number.isFinite(previous.margin)){
        outcome.textContent+=t(" · запас "," · margin ")+Math.round(previous.margin/1.2*100)+"%";
      }
    }
    function settle(){
      playing=false;start=performance.now();
      controlsState(false);drawBase(b.levels);result();
      if(arm){arm.clear();arm.draw();}
    }
    function loop(now){
      if(!root.isConnected)return;
      if(!arm||now-lastTime<15){raf=requestAnimationFrame(loop);return;}
      lastTime=now;
      const elapsed=Math.max(0,now-start)*(b.quick&&playing?.00152:.001);
      if(playing){
        const time=min(elapsed,fall),p=previous,angle=TAU*p.phase/4096;
        const coords=[0,0];
        coords[p.axis]=1.81*(sin(angle)+.09*rate(b.count-1)*cos(angle)*time)+(p.nudge||0)*.007*time;
        const y=.46+1.52-4.905*time*time;
        arm.clear();
        if(elapsed<=fall){
          module(arm,coords[0],y,coords[1],p.player);
        }else{
          const dt=elapsed-fall;
          if(!contacted){
            contacted=true;
            root.sound?.(collapse?"miss":p.points===3?"goal":"bump");
            if(collapse&&p.lost.length>1)drawBase(b.levels);
          }
          if(reduce||dt>(collapse ? .84 : .35)){
            settle();
            if(turn)raf=requestAnimationFrame(loop);
            return;
          }
          if(collapse){
            collapse(arm,dt,anchor(b.levels));
            chips(arm,0,0,dt,true);
          }else{
            // Restitution ≈ 0.22. Rock on the lower edge, then settle exactly
            // at the server position (including its perfect-centre snap).
            const [x,z]=anchor(old),[u,v]=anchor(b.levels);
            const lift=max(0,dt*(.22*9.81*fall-4.905*dt));
            const angle=(p.axis?1:-1)*coords[p.axis]*.09*sin(23*dt)*Math.exp(-12*dt);
            const y=.46*cos(angle)+1.2*Math.abs(sin(angle))+lift;
            module(arm,u-x,y,v-z,p.player,true,angle*180/PI,p.axis);
            chips(arm,u-x,v-z,dt,false);
          }
        }
      }else if(turn&&!fired){
        // For a tap let the displayed placement at first contact stand.
        // A swipe or a longer pause goes back to following the moving crane.
        const touch=hold||pressed;
        if(!touch||touch.moved||now-touch.at>175)
          phase=Math.floor(4096*((b.seed/4096+elapsed*rate(b.count)*(reduce?.52:1)/TAU)%1));
        const a=phase*TAU/4096;
        const target=sin(a)+.09*rate(b.count)*cos(a)*fall+nudge*.007*fall/1.81;
        const x=side?0:1.81*sin(a),z=side?1.81*sin(a):0;
        needle.style.left=max(1,min(99,50+44*target))+"%";
        arm.clear();
        // Keep the exact footprint and critical joint visible between taps.
        {
          const offset=Math.abs(target*1.81)<.085?0:target*1.81;
          const {margin,i,x:mx,z:mz,edge,axis}=landing(offset);
          const tint=margin<.025?"#ff5965":margin<.2?"#ffc35c":"#65f4cd";
          // Project the footprint after momentum and the current swipe.
          const dx=side?0:offset,dz=side?offset:0;
          for(const edge of [-1.2,1.2]){
            arm.box(dx+edge,.056,dz,.043,.04,2.4,tint);
            arm.box(dx,.056,dz+edge,2.4,.04,.043,tint);
          }
          // Project the load and the nearest support edge onto the roof.
          // This remains visible even when the weak floor is below the camera.
          const [ax,az]=anchor(b.levels);
          const u=mx-ax,v=mz-az,d=edge-(axis?mz:mx);
          const reach=max(.025,Math.abs(d));
          arm.box(u+(axis?0:d/2),.095,v+(axis?d/2:0),axis ? .04 : reach,.035,axis?reach:.04,tint);
          arm.box(u+(axis?0:d),.095,v+(axis?d:0),axis ? .36 : .045,.05,axis ? .045 : .36,tint);
          arm.cylinder(u,.10,v,.135,.055,"#162540");
          arm.cylinder(u,.14,v,.092,.044,tint);
          const state=margin<.025?t("Ризик обвалу","Collapse risk"):
            margin<.2?t("На межі","Near the edge"):t("Стійко","Stable");
          const points=margin<.025?0:!offset?3:Math.abs(offset)<=.49?2:1;
          const message=state+t(" · опора "," · joint ")+(i+1)+(points?" · +"+points:"");
          if(hint.textContent!==message){
            hint.textContent=message;
            hint.style.color=tint;
          }
        }
        module(arm,x,1.98,z,s.me,false);
        for(const off of [-.77,.77]){
          arm.box(x+off,2.98,z,.034,.93,.034,"#f8d89b");
          arm.box(x+off,2.52,z,.165,.16,.37,"#e0a447");
        }
        arm.box(x,3.64,z,.33,.30,.32,"#dd8e38",{metal:.54,round:.06});
        arm.cylinder(x,3.64,z+.17,.108,.054,"#293649",{rx:90});
        arm.box(x,3.45,z,2.08,.17,.29,"#ffbb50");
        arm.box(x,8.42,z,.059,9.94,.059,"#161b39");
        for(let i=-4;i<=4;i+=2)arm.box(x+i*.204,3.46,z+.15,.206,.17,.029,"#4d3540",{rz:22});
      }else return;
      arm.draw();raf=requestAnimationFrame(loop);
    }
    function refresh(){
      const w=frame.clientWidth,h=frame.clientHeight;
      if(!root.isConnected){resize.disconnect();return;}
      if(w<1||h<1||w===width&&h===height)return;
      cancelPress();
      width=w;height=h;const d=min(2,devicePixelRatio||1,Math.sqrt(520000/w/h));
      horizon(sky,Math.round(w*d),Math.round(h*d));
      const camera={width:b.quick?max(9.65,w/h*9.4):max(7.25,w/h*7.8),elevation:25,yaw:-39,density:1};
      base=world.scene(fixed,{...camera,pixelWidth:Math.round(w*d),pixelHeight:Math.round(h*d)});
      const r=min(d,Math.sqrt(173000/w/h));
      arm=world.scene(motion,{...camera,pixelWidth:Math.round(w*r),pixelHeight:Math.round(h*r)});
      drawBase(playing&&!(collapse&&contacted)?old:b.levels);
    }
    function repeat(){
      if(!previous||fired)return;
      cancelAnimationFrame(raf);
      start=performance.now();playing=true;contacted=false;outcome.textContent="";
      drawBase(old);controlsState(true);
      raf=requestAnimationFrame(loop);
    }
    function place(){
      if(!ready)return;
      pressed=null;fired=true;ready=false;drop.disabled=replay.disabled=true;showNudge();
      hint.style.color="";
      hint.textContent=t("Відпускаємо…","Releasing…");
      const data=b.parallel?{phase,index:b.count}:{phase};
      if(nudge)data.nudge=nudge;
      root.sound?.("strike");send(data);
    }
    function cancelPress(){
      pressed=null;
      if(!hold)return;
      const {id,previous}=hold;
      nudge=previous;hold=null;
      if(frame.hasPointerCapture?.(id))frame.releasePointerCapture(id);
      controlsState(false);
    }
    frame.onpointerdown=e=>{
      if(!ready||!e.isPrimary||e.button!==0||hold)return;
      hold={id:e.pointerId,x:e.clientX,previous:nudge,at:performance.now()};
      frame.setPointerCapture(e.pointerId);
      drop.disabled=replay.disabled=true;
      showNudge();
    };
    frame.onpointermove=e=>{
      if(hold?.id!==e.pointerId||!b.quick)return;
      const delta=e.clientX-hold.x;
      if(Math.abs(delta)>=8)hold.moved=true;
      nudge=Math.abs(delta)<8?hold.previous:Math.round(max(-100,min(100,delta*420/width)));
      showNudge();
    };
    frame.onpointerup=e=>{
      if(e.pointerId!==hold?.id)return;
      frame.onpointermove(e);hold=null;place();
    };
    frame.onpointercancel=frame.onlostpointercapture=e=>{
      if(e.pointerId===hold?.id)cancelPress();
    };
    drop.onpointerdown=e=>{
      if(ready&&e.isPrimary&&e.button===0)pressed={id:e.pointerId,at:performance.now()};
    };
    drop.onpointercancel=drop.onpointerup=drop.onlostpointercapture=e=>{
      if(pressed?.id===e.pointerId)pressed=null;
    };
    frame.onclick=e=>{if(!e.detail)place();};drop.onclick=place;replay.onclick=repeat;
    if(!world){hint.textContent=t("Не вдалося відкрити сцену","Scene unavailable");drop.disabled=true;return;}
    const resize=new ResizeObserver(refresh);
    resize.observe(frame);
    refresh();
    if(previous&&!reduce)repeat();
    else{
      settle();
      if(turn)raf=requestAnimationFrame(loop);
    }
  };
})();

// Sky Patrol. Server-resolved simultaneous shots. Keep an opponent's sealed
// volley out of the preview, including when a pick arrives during our drag.
(()=>{
  "use strict";
  const games=window.OrysaBoards;
  if(!games)return;
  const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
  const pi=Math.PI, TAU=2*pi, side=["#79ffe0","#ff99a5"];
  const hues=[
    ["#293477","#fa897b","#ffdf91","#a37490","#42295f","#ffce91"],
    ["#152850","#2fa5b4","#d4ffe4","#4b7d99","#1c335d","#9cfff5"],
    ["#281d69","#9168de","#fac4d4","#755ba7","#2c225c","#c4bcff"]
  ];
  function el(root,tag,name,text=""){
    const v=document.createElement(tag);v.className=name;v.textContent=text;
    if(tag==="button")v.type="button";
    root.append(v);return v;
  }
  function interpolate(path,at){
    const i=Math.floor(clamp(at,0,path.length-1)),f=clamp(at-i,0,1);
    return path[i].map((n,k)=>n+((path[i+1]?.[k]??n)-n)*f);
  }
  const played=new Map();
  games.sky=(root,s,move,t)=>{
    const b=s.board, me=s.me, last=b.last, ready=!b.done&&!b.pick;
    const map=el(root,"div","sky-map"),canvas=el(map,"canvas","sky-field");
    const ctx=canvas.getContext("2d");
    canvas.tabIndex=0;
    canvas.setAttribute("aria-label",t("Торкнися цілі й натисни «Залп» або змахни швидко для пострілу. Клавіші напрямків регулюють кут і силу, Enter для пострілу.","Tap a target and Fire, or flick to shoot immediately. Use arrow keys to set angle and power, Enter to fire."));
    root.style.setProperty("--sky-team",side[me]);
    const hud=el(map,"div","sky-hud"),round=el(hud,"span","sky-round");
    const wind=el(hud,"span","sky-wind"),hint=el(map,"span","sky-hint");
    const tuning=el(root,"div","sky-tuning");
    const tray=el(root,"div","sky-powers");
    const heroes=b.pilots.map((p,i)=>p[2]&&Math.floor(i/3)===me?i:-1).filter(i=>i>=0);
    let pilot=heroes.length?heroes[b.round%heroes.length]:3*me,charge=0,power=61,angle=me?141:39;
    if(b.pick)[pilot,charge,angle,power]=b.pick;
    const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
    let drag=null,w=0,h=0,scale=1,sy=1,baseline=0,raf=0,started=null,busy=false;
    const X=x=>x*w/800,Y=y=>baseline+(y-290)*sy;
    const colors=hues[b.world];
    const descriptions=[
      t("Глибока вирва","Deep crater"),t("Сильне відкидання","Heavy push"),t("Один відскок","One bounce")
    ];
    // Display elevation relative to the player's home edge. Both sides can
    // address every legal server angle, including backward shots.
    const elevation=()=>me?180-angle:angle;
    function dial(name,label,lo,hi,unit,get,set){
      const row=el(tuning,"div","sky-dial");
      const less=el(row,"button","sky-less","−");
      const dial=el(row,"button","sky-"+name);
      const more=el(row,"button","sky-more","+");
      less.setAttribute("aria-label",label+" −");
      more.setAttribute("aria-label",label+" +");
      function change(next){
        if(!ready||busy||drag||started!==null)return;
        set(clamp(next,lo,hi));
        show(descriptions[charge]);
      }
      less.onclick=()=>change(get()-1);
      more.onclick=()=>change(get()+1);
      dial.onclick=e=>{
        const r=dial.getBoundingClientRect();
        if(e.detail&&r.width)change(Math.round(lo+(hi-lo)*(e.clientX-r.left)/r.width));
      };
      return block=>{
        const v=get();
        dial.textContent=v+unit;
        dial.setAttribute("aria-label",label+" "+v+unit);
        dial.style.setProperty("--fill",100*(v-lo)/(hi-lo)+"%");
        dial.disabled=block;
        less.disabled=block||v<=lo;
        more.disabled=block||v>=hi;
      };
    }
    const angleDial=dial("angle",t("Кут","Angle"),-45,225,"°",elevation,v=>angle=me?180-v:v);
    const powerDial=dial("power",t("Сила","Power"),1,100,"%",()=>power,v=>power=v);
    const pilots=el(tray,"button","sky-switch");
    const choices=[t("Комета","Comet"),t("Вихор","Gust"),t("Скіп","Skip")].map((label,i)=>{
      const button=el(tray,"button","sky-choice",label);
      button.prepend(el(button,"i","",["✦","◎","⌁"][i]));
      button.title=descriptions[i];
      button.onclick=()=>{charge=i;show(descriptions[i]);};
      return button;
    });
    const fire=el(tray,"button","sky-fire",t("Залп","Fire"));
    const replay=el(tray,"button","sky-repeat","↻");
    replay.setAttribute("aria-label",t("Повтор залпу","Replay volley"));
    replay.hidden=!last;
    pilots.onclick=()=>{pilot=heroes[(heroes.indexOf(pilot)+1)%heroes.length];show();};
    function launch(){
      if(!ready||busy||started!==null||drag)return;
      busy=true;drag=null;show();
      root.sound?.("strike");move({pilot,charge,angle,power});
    }
    fire.onclick=launch;
    const gap=33;
    const peak=last?Math.max(...last.flights.map(f=>f.path.length-1))*gap:0;
    const end=last?peak+Math.max(380,...last.falls.map(p=>p.length*54))+230:0;
    function show(message){
      idleAt=performance.now()+2200;
      const replaying=started!==null;
      const block=busy||!ready||replaying;
      for(const [i,c] of choices.entries()){
        c.setAttribute("aria-pressed",String(charge===i));
        c.disabled=block;
      }
      angleDial(block);powerDial(block);
      pilots.disabled=block||heroes.length<2;
      pilots.textContent=t("Пілот ","Pilot ")+(pilot%3+1);
      fire.disabled=block;
      replay.disabled=replaying||busy;
      round.textContent=t("Раунд ","Round ")+Math.min(12,b.round+(replaying||b.done?0:1))+" / 12";
      const flow=replaying?last.wind:b.wind;
      wind.textContent=t("Вітер ","Wind ")+(flow<0?"← ":flow>0?"→ ":"")+Math.abs(flow);
      hint.textContent=replaying?t("Залп обох команд","Both volleys"):
        b.done?(b.winner==null?t("Нічия","Draw"):b.winner===me?t("Перемога!","Victory!"):t("Суперник переміг","Rival wins")):
        busy?t("Надсилаємо…","Launching…"):b.pick?t("Заряд готовий · чекаємо на суперника","Locked in · waiting for rival"):
        drag||message?(message||descriptions[charge])+"  ·  "+elevation()+"°  ·  "+power+"%":
        t("Ціль і «Залп» або швидкий змах","Tap a target and Fire, or flick");
      request();
    }
    function replayShot(){
      if(!last||busy||drag||started!==null)return;
      started=performance.now();impacts.clear();show();root.sound?.("strike");
    }
    replay.onclick=replayShot;
    const impacts=new Set();
    function circle(x,y,r,fill){
      ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.fillStyle=fill;ctx.fill();
    }
    function line(points,stroke,size){
      ctx.beginPath();
      for(const [x,y] of points)ctx.lineTo(x,y);
      ctx.strokeStyle=stroke;ctx.lineWidth=size;ctx.stroke();
    }
    function gradient(x,y,z,stops){
      const g=ctx.createLinearGradient(x,y,x,z);
      for(const [p,c] of stops)g.addColorStop(p,c);
      return g;
    }
    let backdrop;
    function horizon(){
      const [sky,haze,light,stone,deep]=colors;
      ctx.fillStyle=gradient(0,0,h,[[0,sky],[.49,haze],[.72,light],[1,deep]]);
      ctx.fillRect(0,0,w,h);
      const x=w*.7,y=h*.31,r=Math.min(w*.093,h*.135);
      const halo=ctx.createRadialGradient(x,y,0,x,y,r*2.7);
      halo.addColorStop(0,light);halo.addColorStop(1,light+"00");
      circle(x,y,r*2.7,halo);circle(x,y,r,"#fff5cf");
      for(let i=0;i<54;i++)circle(w*(.23+i*.618)%w,h*.34*(.21+i*.321)%(.34*h),i%7===1?1.13:.6,"#ffffff9b");
      for(let j=0;j<3;j++){
        ctx.beginPath();ctx.moveTo(0,h);
        for(let k=0;k<=32;k++){
          const yy=.61+j*.061+.036*Math.cos(k*2+j)+.11*Math.sin(k*.43+j*.87);
          ctx.lineTo(k*w/32,h*yy);
        }
        ctx.lineTo(w,h);ctx.closePath();
        ctx.fillStyle=[stone+"52",stone+"a8",deep+"aa"][j];ctx.fill();
      }
      backdrop=document.createElement("canvas");
      backdrop.width=canvas.width;backdrop.height=canvas.height;
      backdrop.getContext("2d").drawImage(canvas,0,0);
    }
    // The flag reads the same signed wind as the trajectory and the replay.
    function streamer(field,wind,tick){
      const x=X(400),ground=Y(field[100]),top=ground-scale*55;
      const strength=Math.abs(wind)/48,direction=wind<0?-1:1;
      line([[x,ground],[x,top]],"#293351",3.4*scale);
      line([[x+scale,ground],[x+scale,top]],"#fff0c4",1.2*scale);
      circle(x,top,2.4*scale,"#fff6ce");
      function edge(i){
        const u=i/10,flutter=Math.sin(tick*(3+strength*6)-u*7)*strength*u*5;
        return [x+direction*u*(6+strength*36)*scale,
          top+(3+22*(1-strength)*u*u+flutter)*scale];
      }
      for(let i=0;i<10;i++){
        const [a,b]=edge(i),[c,d]=edge(i+1);
        ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(c,d);
        ctx.lineTo(c,d+(12-i)*scale);ctx.lineTo(a,b+(13-i)*scale);
        ctx.closePath();ctx.fillStyle=i<3||i>5?"#f69456":"#fff4cb";ctx.fill();
      }
    }
    function terrain(field){
      const [,,,stone,deep,edge]=colors,curve=field.map((v,i)=>[X(4*i),Y(v)]);
      ctx.save();
      ctx.beginPath();ctx.moveTo(0,h);
      for(const [x,y] of curve)ctx.lineTo(x,y);
      ctx.lineTo(w,h);ctx.closePath();ctx.clip();
      ctx.fillStyle=gradient(0,Y(170),h,[[0,stone],[.74,deep],[1,"#101932"]]);
      ctx.fillRect(0,0,w,h);
      for(let i=0;i<100;i++){
        const x=X(8*i),y=Y(field[i*2]);
        ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+w*.028,y-h*.05);
        ctx.lineTo(x+w*.015,y+h*(.08+(i%4)*.043));ctx.closePath();
        ctx.fillStyle=["#13172e36","#ffd7db23","#ffdba60d"][i%3];ctx.fill();
      }
      for(const [width,tint] of [[38,"#0b142744"],[21,stone],[12,edge],[5,"#fff6d9"]])line(curve,tint,width*scale);
      ctx.restore();
    }
    function water(level,time){
      const y=Y(level);
      ctx.fillStyle=gradient(0,y,h,[[0,"#74eef9"],[.16,"#337bcf"],[1,"#121e45"]]);
      ctx.beginPath();ctx.moveTo(0,h);
      for(let i=0;i<=70;i++)ctx.lineTo(w*i/70,y+2*Math.sin(i*.54+time)+1.7*Math.sin(i*.82-time*.7));
      ctx.lineTo(w,h);ctx.closePath();ctx.fill();
      for(let i=0;i<24;i++){
        const x=w*((i*.618+time*.012)%1),z=y+6+(h-y)*((i*.423)%1);
        line([[x,z],[x+4+i%14,z]],"#e3fcff72",1.6);
      }
    }
    function pilotArt(p,i,time,active){
      if(!p[2])return;
      const team=i<3?0:1,c=side[team],sel=active&&pilot===i;
      ctx.save();ctx.translate(X(p[0]),Y(p[1])+Math.sin(time*2.5+i)*1.35);
      ctx.scale(scale,scale);
      if(sel){
        circle(0,0,25,c+"45");
        line([[-5,-37],[0,-33],[5,-37]],c,3);
      }
      line([[-16,-25],[16,-25]],"#121937",6);
      line([[-16,-25],[-16+p[2]*.32,-25]],c,4);
      ctx.scale(team?-1:1,1);
      line([[-5,5],[-20,3],[-25,-1+Math.sin(time*3)*2]],c,5);
      circle(-5,11,5,"#272848");circle(6,11,5,"#272848");
      circle(0,4,11,c);circle(0,-3,15,"#233556");
      circle(-1,-4,13,gradient(0,-16,10,[[0,"#fff8dc"],[.55,c],[1,"#4d6287"]]));
      ctx.beginPath();ctx.ellipse(3,-4,11,8,0,0,TAU);ctx.fillStyle="#182543";ctx.fill();
      circle(0,-4,2,c);circle(8,-4,2,c);circle(-13,-1,4,c);
      line([[-3,-13],[1,-14]],"#ffffffa6",2);
      ctx.restore();
    }
    function speed(){return [580,505,620][charge]*(.22+.78*power/100);}
    function prediction(){
      const a=angle*pi/180,v=speed();
      let [x,y]=b.pilots[pilot],vx=Math.cos(a)*v,vy=-Math.sin(a)*v;
      y-=12;
      const c=side[me];
      let bounced=false;
      // Keep a short forecast. Stop on pilots too. Skip has one bounce,
      // governed by the same restitution and terrain rules as chat_sky.py.
      for(let i=0;i<161;i++){
        vx+=b.wind/100;vy+=3.5;x+=vx/100;y+=vy/100;
        if(x<0||x>800||y>=b.water)break;
        const hit=b.pilots.some(([u,v,hp],j)=>j!==pilot&&hp&&(x-u)**2+(y-v)**2<17**2);
        const cell=x/4,lo=Math.floor(cell);
        const ground=b.field[cell-lo===.5&&lo%2===0?lo:Math.round(cell)];
        if(hit||y>=ground-4){
          if(!hit&&charge===2&&vy>0&&!bounced){
            bounced=true;vx*=.82;vy=-Math.max(83,vy*.66);y=ground-6;
            circle(X(x),Y(y),6*scale,"#fff4a6");
          }else{
            circle(X(x),Y(y),6*scale,c);
            circle(X(x),Y(y),3*scale,"#182443");
            break;
          }
        }
        if(i%6===4)circle(X(x),Y(y),scale*(3-i*.009),i<82?c:"#fff7dbb5");
      }
    }
    function tide(){
      if(b.round<5||b.done)return;
      const y=Y(b.water-22);
      ctx.save();ctx.setLineDash([5,5]);
      line([[0,y],[w,y]],"#c8fbffe0",1.5);
      ctx.restore();
    }
    function volley(time){
      for(const [i,f] of last.flights.entries()){
        const u=time/gap,at=f.path.length-1;
        const [x,y]=interpolate(f.path,u);
        if(u<=at){
          for(let j=9;j>=0;j--){
            if(j>u)continue;
            const [x1,y1]=interpolate(f.path,u-j*.35);
            circle(X(x1),Y(y1),(7-j*.55)*scale,side[i]+(j?"b8":"ff"));
          }
          circle(X(x),Y(y),4*scale,"#fffbe7");
        }else if(f.impact){
          // The two shells reach cover at different times. A short flight
          // shouldn't hang in mid-air until the other shot hits the ground.
          const age=(time-at*gap)/480;
          if(age>1)continue;
          if(!impacts.has(i)){impacts.add(i);root.sound?.("bump");}
          const radius=[83,108,74][f.kind];
          ctx.save();ctx.translate(X(x),Y(y));ctx.globalAlpha=1-age;
          const progress=1-(1-age)**3;
          // Project the actual circular blast radius into map coordinates.
          ctx.beginPath();
          ctx.ellipse(0,0,radius*w/800*progress,radius*sy*progress,0,0,TAU);
          ctx.fillStyle=side[i]+"4a";ctx.fill();
          ctx.strokeStyle="#fff1be";ctx.lineWidth=scale*(3-2*age);ctx.stroke();
          circle(0,0,scale*(4+20*(1-age)),"#fff4d3");
          if(!reduced)for(let j=0;j<16;j++){
            const phi=j*2.4,speed=radius*(.54+j%5*.19),z=Math.sin(phi);
            const dx=speed*Math.cos(phi)*age;
            const dy=-speed*(.7+.5*z)*age+92*age*age;
            ctx.save();ctx.translate(dx*w/800,dy*sy);ctx.rotate(phi+age*5);
            const size=(2.6+1.4*z)*scale;
            ctx.fillStyle=j%3?colors[5]:side[i];
            ctx.fillRect(-size,-.55*size,size*2,size*1.1);ctx.restore();
          }
          ctx.restore();
        }
      }
    }
    function request(){if(!raf)raf=requestAnimationFrame(draw);}
    let frameTime=0,idleAt=performance.now()+2400;
    function draw(now){
      raf=0;
      if(!root.isConnected){resize.disconnect();return;}
      if(!w||!h)return;
      const time=started===null?null:now-started;
      if(time!==null&&time>end){
        started=null;show();
        if(b.done)root.sound?.(b.winner===me?"goal":"miss");
        return;
      }
      if(!reduced&&now-frameTime<30&&time===null){request();return;}
      frameTime=now;
      const tick=reduced?0:now*.001;
      ctx.lineJoin=ctx.lineCap="round";
      if(!backdrop)horizon();
      ctx.drawImage(backdrop,0,0,w,h);
      const before=time!==null&&time<peak;
      streamer(before?last.field:b.field,time!==null?last.wind:b.wind,tick);
      terrain(before?last.field:b.field);
      for(let i=0;i<6;i++){
        let p=b.pilots[i];
        if(before)p=last.pilots[i];
        else if(time!==null){
          const path=last.falls[i],u=(time-peak)/54;
          if(u<path.length-1)p=[...interpolate(path,u),last.pilots[i][2]];
        }
        pilotArt(p,i,tick,time===null&&!b.done);
      }
      if(time!==null)volley(time);
      else if(!b.done){prediction();tide();}
      water(before?last.water:b.water,tick);
      if(time!==null||!reduced&&!b.done&&now<idleAt)request();
    }
    const resize=new ResizeObserver(()=>{
      if(!root.isConnected){resize.disconnect();return;}
      if(drag&&(map.clientWidth!==w||map.clientHeight!==h)){
        [angle,power]=drag.old;
        pilot=drag.pilot;drag=null;show();
      }
      w=map.clientWidth;h=map.clientHeight;
      if(!w||!h)return;
      const d=Math.min(2,devicePixelRatio||1,Math.sqrt(1000000/w/h));
      canvas.width=Math.round(w*d);canvas.height=Math.round(h*d);
      ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
      scale=clamp(Math.min(w/530,h/313),.56,1.52);
      sy=Math.min(h/530,w/475);baseline=h*.59;
      backdrop=null;request();
    });
    resize.observe(map);
    function aim(e){
      const dx=e.clientX-drag.x,dy=drag.y-e.clientY;
      const dist=Math.hypot(dx,dy);
      if(dist>9)drag.moved=true;
      drag.ok=dist>=18;
      if(!drag.ok){[angle,power]=drag.old;show();return;}
      let degrees=Math.atan2(dy/sy,dx*800/w)*180/pi;
      if(degrees< -90)degrees+=360;
      angle=clamp(Math.round(degrees),-45,225);
      power=clamp(Math.round(100*dist/Math.min(206,w*.41,h*.64)),1,100);
      show();
    }
    canvas.onpointerdown=e=>{
      if(!ready||busy||started!==null||drag||!e.isPrimary||e.button!==0)return;
      canvas.setPointerCapture(e.pointerId);
      const r=canvas.getBoundingClientRect(),oldPilot=pilot;
      let min=31*scale+10,selected=false;
      for(const i of heroes){
        const [x,y]=b.pilots[i],d=Math.hypot(e.clientX-r.left-X(x),e.clientY-r.top-Y(y));
        if(d<min){pilot=i;min=d;selected=true;}
      }
      drag={id:e.pointerId,x:e.clientX,y:e.clientY,old:[angle,power],pilot:oldPilot,selected,at:e.timeStamp};show();
    };
    canvas.onpointermove=e=>{if(drag?.id===e.pointerId)aim(e);};
    canvas.onpointercancel=canvas.onlostpointercapture=e=>{
      if(drag?.id!==e.pointerId)return;
      [angle,power]=drag.old;pilot=drag.pilot;drag=null;show();
    };
    function tapAim(e){
      const r=canvas.getBoundingClientRect(),[px,py]=b.pilots[pilot];
      const dx=(e.clientX-r.left)*800/w-px,dy=(e.clientY-r.top-Y(py-12))/sy;
      const v=speed();
      let best=Infinity;
      // Solve for the lower arc at the chosen power without altering it.
      // A target beyond reach gives the closest arc; cover still blocks it.
      for(let i=1;i<=400;i++){
        const dt=i/100;
        const vx=dx/dt-b.wind*(dt+.01)/2,vy=dy/dt-350*(dt+.01)/2;
        const error=Math.hypot(vx,vy)-v;
        if(Math.abs(error)<best){
          let degrees=Math.atan2(-vy,vx)*180/pi;
          if(degrees< -90)degrees+=360;
          angle=clamp(Math.round(degrees),-45,225);best=Math.abs(error);
        }
        if(error<=0)break;
      }
    }
    canvas.onpointerup=e=>{
      if(drag?.id!==e.pointerId)return;
      aim(e);
      if(!drag.moved&&!drag.selected)tapAim(e);
      if(drag.moved&&!drag.ok)pilot=drag.pilot;
      // Preserve the tap/precise path and restore a deliberate quick shot.
      // A short slip or a slow adjustment must never spend the turn.
      const elapsed=e.timeStamp-drag.at;
      const d=Math.hypot(e.clientX-drag.x,e.clientY-drag.y);
      const flick=drag.ok&&d>=36&&elapsed<=240&&d>=elapsed*.42;
      drag=null;
      if(flick)launch();else show(descriptions[charge]);
    };
    canvas.onkeydown=e=>{
      if(!ready||busy||started!==null||drag||e.repeat)return;
      if(e.key==="ArrowUp")power=Math.min(100,power+2);
      else if(e.key==="ArrowDown")power=Math.max(1,power-2);
      else if(e.key==="ArrowLeft")angle=Math.min(225,angle+1);
      else if(e.key==="ArrowRight")angle=Math.max(-45,angle-1);
      else if(["Enter"," "].includes(e.key))launch();
      else return;
      e.preventDefault();show(descriptions[charge]);
    };
    if(last&&!reduced&&!b.pick&&played.get(s.id)!==b.round){
      played.set(s.id,b.round);
      if(played.size>36)played.delete(played.keys().next().value);
      replayShot();
    }else show();
  };
})();

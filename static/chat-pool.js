// Amber pool. The table and the aiming guide are local. The server decides
// every contact, rebound and pot and sends the same replay to both players.
(() => {
  'use strict';
  const W=240, H=420, R=8, DEG=Math.PI/1800;
  const pockets=[[0,0],[W,0],[0,H],[W,H],[0,H/2],[W,H/2]];
  const colors=['fff5dc','ffc331','368cff','f54036','8241c9','ff7429','24ca82','d72e70','171926'];
  const sprites=[];
  const played=new Map();
  function surface(width,height){
    const c=document.createElement('canvas');
    c.width=width;c.height=height;
    return c;
  }

  // Orthographic ray / sphere intersection. The two softboxes and the
  // reflection from the cloth remain fixed while the number rolls.
  function sphere(id){
    if(sprites[id])return sprites[id];
    const c=surface(72,72), ctx=c.getContext('2d');
    const pixels=ctx.createImageData(72,72), data=pixels.data;
    const rgb=colors[id>8?id-8:id].match(/../g).map(n=>parseInt(n,16));
    for(let y=0;y<72;y++)for(let x=0;x<72;x++){
      const u=(x-35.5)/36, v=(y-35.5)/36, r=u*u+v*v;
      if(r>1)continue;
      const z=Math.sqrt(1-r), k=(y*72+x)*4;
      const light=.42+.7*Math.max(0,-.34*u-.63*v+.7*z);
      const rim=(1-z)**3, shine=Math.max(0,-.30*u-.47*v+.828*z)**39;
      const stripe=Math.abs(v+.56-.17*u)<.078&&Math.abs(u+.21)<.41;
      const glint=(stripe?107:0)+shine*119+Math.max(0,u*.79-v*.4+z*.46)**25*93;
      for(let ch=0;ch<3;ch++)
        data[k+ch]=(id>8&&Math.abs(v)>.52?[255,245,220][ch]:rgb[ch])*light+glint+rim*[43,88,90][ch]+Math.max(0,v)**3*[2,39,33][ch];
      data[k+3]=Math.min(255,Math.round((1-r)*4500));
    }
    ctx.putImageData(pixels,0,0);
    return sprites[id]=c;
  }

  function circle(ctx,x,y,r,fill){
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);
    if(fill){ctx.fillStyle=fill;ctx.fill();}
  }

  function table(width,height,wide,tilt,mode){
    const c=surface(width*2,height*2), ctx=c.getContext('2d');
    const scene=window.Orysa3D.scene(c,{width,elevation:70,yaw:wide?90:0,
      pixelWidth:width*2,pixelHeight:height*2,density:1});
    const brass={round:2,metal:.74,rough:.24}, leather={round:1.6,rough:.9};
    scene.box(0,-7,0,278,12,458,'#281926',{round:1.4});
    scene.box(0,-4,0,276,3,456,'#c99355',{metal:.68,round:.3});
    scene.box(0,-1,0,274,4,454,'#613421',{round:.55});
    scene.box(0,.7,0,244,1.4,424,'#117362');
    const rail=mode==="eight"?"#12517f":mode==="nine"?"#513579":mode==="pyramid"?"#21623d":"#176253";
    for(const side of [-1,1]){
      // Rosewood rails, polished brass collars and recessed leather jaws.
      scene.box(0,3,side*222,223,8,13,'#774333',{round:1.4});
      scene.box(0,3.7,side*213.5,204,7,7,rail,leather);
      for(const end of [-1,1]){
        scene.box(side*132,3,end*105,13,8,186,'#72402b',{round:1.4});
        scene.box(side*123.5,3.7,end*105,7,7,176,rail,leather);
        scene.box(side*123,2,end*213,30,10,30,'#ddaa65',brass);
      }
      scene.box(side*129,2,0,18,10,30,'#dcac69',brass);
    }
    const opening=mode==="pyramid"?12.5:14;
    for(const [x,y] of pockets){
      scene.cylinder(x-120,6,y-210,opening,2.5,'#30222a');
      scene.cylinder(x-120,7.2,y-210,opening-1.55,1.5,'#0c0911');
    }
    scene.draw();
    // The rasterizer caps its pixel count on small devices.
    // Project all inlays in the same world coordinates as the mesh.
    function plane(y){
      ctx.setTransform(c.width/width,0,0,c.height/height,c.width/2,c.height*(.5-y*.34202/height));
      ctx.scale(1,tilt);
      if(wide)ctx.rotate(Math.PI/2);
      ctx.translate(-120,-210);
    }
    plane(1.45);
    let cloth=ctx.createRadialGradient(96,151,3,116,172,277);
    const dyes=mode==='nine'?['#76549c','#513579','#291647']:mode==='eight'?['#197eac','#10517f','#092c50']:
      mode==='pyramid'?['#459054','#21623d','#103422']:['#168770','#0b6258','#073c3f'];
    dyes.forEach((color,i)=>cloth.addColorStop([0,.7,1][i],color));
    ctx.fillStyle=cloth;ctx.fillRect(0,0,W,H);
    ctx.save();
    ctx.beginPath();ctx.rect(0,0,W,H);ctx.clip();
    ctx.shadowColor='#031615cc';ctx.shadowBlur=16;ctx.lineWidth=4;
    ctx.strokeStyle='#072a29';ctx.strokeRect(-2,-2,W+4,H+4);
    ctx.restore();
    ctx.strokeStyle='#dfedc635';ctx.lineWidth=.75;
    ctx.beginPath();ctx.moveTo(0,315);ctx.lineTo(W,315);ctx.stroke();
    ctx.beginPath();ctx.arc(120,315,37,0,Math.PI);ctx.stroke();
    for(const y of [110,315])circle(ctx,120,y,1.62,'#fff2c275');
    // A fixed seed keeps the nap and the wood grain stable between turns.
    let seed=923;
    function noise(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
    for(const shade of ['#d9ffe60c','#00151510']){
      ctx.fillStyle=shade;
      for(let n=0;n<23500;n++)ctx.fillRect(noise()*W,noise()*H,.55,.7);
    }
    // Shaved cushion lips stay inset from the mouths of the six pockets.
    plane(7);
    function cushion(length){
      const pad=ctx.createLinearGradient(0,-7,0,3);
      for(const [k,c] of [[0,dyes[2]],[.22,dyes[1]],[.68,dyes[0]],[.76,dyes[0]],[.89,dyes[1]],[1,dyes[2]]])
        pad.addColorStop(k,c);
      ctx.fillStyle=pad;
      ctx.beginPath();ctx.moveTo(13,-7);ctx.lineTo(length-13,-7);
      ctx.lineTo(length-18,2);ctx.lineTo(18,2);ctx.closePath();ctx.fill();
    }
    ctx.save();
    cushion(W);
    ctx.translate(W,H);ctx.rotate(Math.PI);
    cushion(W);
    ctx.restore();
    for(const x of [0,W]){
      ctx.save();ctx.translate(x,0);ctx.rotate(Math.PI/2);
      if(!x)ctx.scale(1,-1);
      cushion(H/2);
      ctx.translate(H/2,0);cushion(H/2);
      ctx.restore();
    }
    for(const x of [0,W]){
      ctx.save();
      ctx.translate(x,0);
      if(x)ctx.scale(-1,1);
      const wood=ctx.createLinearGradient(-18,0,-6,0);
      for(const [k,color] of [[0,'#35202a'],[.12,'#cb8551'],[.18,'#7d3827'],[.67,'#a65b36'],[.91,'#743720'],[1,'#deb275']])
        wood.addColorStop(k,color);
      for(const y of [16,226]){
        ctx.fillStyle=wood;ctx.fillRect(-18,y,11,178);
        for(let n=0;n<80;n++){
          ctx.fillStyle=noise()>.5?'#26090942':'#ffdfaa30';
          ctx.fillRect(-18+noise()*10,y+noise()*140,.42,noise()*35);
        }
      }
      for(let i=1;i<8;i++)if(i!==4){
        ctx.save();ctx.translate(-12.7,H*i/8);ctx.rotate(Math.PI/4);
        ctx.fillStyle='#fff0c6';ctx.fillRect(-1.8,-1.8,3.6,3.6);ctx.restore();
      }
      ctx.restore();
    }
    for(const y of [-12,432]){
      const wood=ctx.createLinearGradient(0,y-5.6,0,y+5.6);
      for(const [k,color] of [[0,'#774322'],[.1,'#d69759'],[.23,'#a96143'],[.82,'#813b24'],[1,'#451e1f']])
        wood.addColorStop(k,color);
      ctx.fillStyle=wood;ctx.fillRect(10,y-5.6,220,11.2);
      for(let n=0;n<90;n++){
        ctx.fillStyle=noise()>.5?'#26090942':'#ffdfaa30';
        ctx.fillRect(13+noise()*172,y+noise()*10-5,noise()*37,.39);
      }
      for(let i=1;i<4;i++){
        ctx.save();ctx.translate(60*i,y);ctx.rotate(Math.PI/4);
        ctx.fillStyle='#fff0c6';ctx.fillRect(-1.8,-1.8,3.6,3.6);ctx.restore();
      }
    }
    for(const [x,y] of pockets){
      ctx.save();
      if(mode==="pyramid"){ctx.translate(x,y);ctx.scale(.893,.893);ctx.translate(-x,-y);}
      const brass=ctx.createLinearGradient(x-6,y-13,x+8,y+12);
      for(const [k,color] of [[0,'#ffd899'],[.16,'#9e642e'],[.36,'#ffe5a6'],[.6,'#815331'],[.8,'#5e3924'],[1,'#db9b50']])
        brass.addColorStop(k,color);
      circle(ctx,x,y,14.3,brass);
      const shade=ctx.createRadialGradient(x,y+2,1,x,y,13.6);
      shade.addColorStop(0,'#02030a');shade.addColorStop(.71,'#080a14');
      shade.addColorStop(.78,'#171825');shade.addColorStop(.84,'#0e0e18');
      shade.addColorStop(.95,'#3c2830');shade.addColorStop(1,'#21191d');
      circle(ctx,x,y,13.6,shade);
      ctx.strokeStyle='#f2cbaf45';ctx.lineWidth=.88;
      ctx.beginPath();ctx.arc(x,y,12.8,1.18,2.57);ctx.stroke();ctx.restore();
    }
    return c;
  }

  // Cue centre against expanded spheres and the inner edge of each rail.
  function trace(balls,dx,dy,mouth,origin=balls[0]){
    const [cx,cy]=origin;
    const sx=dx>0?W-R:R, sy=dy>0?H-R:R;
    const tx=dx?(sx-cx)/dx:Infinity, ty=dy?(sy-cy)/dy:Infinity;
    let distance=Math.min(tx,ty), hit=null;
    for(const p of balls.slice(1))if(p&&p!==origin){
      const x=p[0]-cx,y=p[1]-cy, along=x*dx+y*dy;
      const gap=4*R*R-(x*dy-y*dx)**2;
      if(gap<0||along<=0)continue;
      const step=Math.max(0,along-Math.sqrt(gap));
      if(step<distance){distance=step;hit=p;}
    }
    const x=cx+dx*distance,y=cy+dy*distance;
    const pocket=!hit&&pockets.find(([px,py])=>Math.hypot(x-px,y-py)<=mouth);
    return {x,y,hit,pocket,rx:tx<ty?-dx:dx,ry:tx<ty?dy:-dy};
  }

  function decode(frames,count){
    let balls=Array(count).fill(null), spin=Array(count).fill(0);
    return frames.map(frame=>{
      const next=balls.slice();
      for(let i=1;i<frame.length;i+=3){
        const id=frame[i], x=frame[i+1]/10,y=frame[i+2]/10;
        next[id]=x<0?null:[x,y];
        if(balls[id]&&next[id])spin[id]+=Math.hypot(x-balls[id][0],y-balls[id][1])/R;
      }
      balls=next;
      return {time:frame[0]/144,balls,spin:spin.slice()};
    });
  }

  window.OrysaBoards.pool=(root,s,send,t)=>{
    const b=s.board, last=b.last, active=s.status==='active'&&!b.done;
    const mine=active&&s.me===b.turn;
    const reduced=matchMedia('(prefers-reduced-motion: reduce)');
    root.classList.add('pool-stage');
    function el(parent,tag,cls,text=''){
      const node=document.createElement(tag);
      if(tag==='button')node.type='button';
      node.className=cls;node.textContent=text;parent.append(node);
      return node;
    }
    const deck=el(root,'div','pool-deck');
    const canvas=el(deck,'canvas','pool-canvas'), ctx=canvas.getContext('2d');
    canvas.tabIndex=mine?0:-1;canvas.dir='ltr';
    canvas.setAttribute('aria-label',t('Більярдний стіл. Наводь стрілками, пробіл для удару.','Pool table. Aim with arrows, press Space to shoot.'));
    canvas.setAttribute('aria-keyshortcuts','ArrowDown ArrowUp ArrowLeft ArrowRight Space Enter');
    const controls=el(root,'div','pool-tools');
    const info=el(controls,'div','pool-info');
    const message=el(info,'span','pool-message');
    message.setAttribute('role','status');
    const replay=el(info,'button','pool-replay',t('↻ Повтор','↻ Replay'));
    replay.hidden=!last||last.frames.length<2;
    const gauge=el(controls,'label','pool-gauge');
    el(gauge,'span','',t('Сила','Power'));
    const power=el(gauge,'input','pool-power');
    power.type='range';power.min=1;power.max=100;power.value=85;power.step=1;
    power.setAttribute('aria-label',t('Сила удару','Shot power'));
    const readout=el(gauge,'output','');
    const actions=el(controls,'div','pool-actions');
    actions.dir='ltr';
    const left=el(actions,'button','pool-nudge','−');
    left.setAttribute('aria-label',t('Повернути ліворуч на пів градуса','Turn left by half a degree'));
    const angleLabel=el(actions,'output','pool-angle');
    const right=el(actions,'button','pool-nudge','+');
    right.setAttribute('aria-label',t('Повернути праворуч на пів градуса','Turn right by half a degree'));
    const shoot=el(actions,'button','pool-shoot',t('Удар','Shoot'));
    const tilt=Math.sin(70*Math.PI/180), cy=Math.cos(70*Math.PI/180);
    const pyramid=b.mode==='pyramid',eight=b.mode==='eight',mouth=pyramid?12.5:14;
    const onBlack=eight&&b.scores[s.me]===7;
    const nine=b.mode==='nine',lowest=b.balls.findIndex((ball,i)=>i&&ball);
    const targets=b.balls.filter((p,i)=>p&&i&&(!nine||i===lowest)&&(!eight||(onBlack?i===8:i!==8&&Number(i>8)===s.me)));
    const [cx,cz]=b.balls[0];
    const nearest=targets.sort((p,q)=>Math.hypot(p[0]-cx,p[1]-cz)-Math.hypot(q[0]-cx,q[1]-cz))[0];
    const heading=(dx,dz)=>(Math.round(Math.atan2(dx,-dz)/DEG)+3600)%3600;
    let angle=nearest?heading(nearest[0]-cx,nearest[1]-cz):0;
    let wide=false,width=0,height=0,back,drag=null,sent=false;
    let animation=0,current=null,clock=0,begin=0,savedPower=power.value;
    const frames=last?decode(last.frames,b.balls.length):[];
    const idleText=()=>{
      if(sent)return t('Удар надіслано…','Shot sent…');
      if(nine)return active?(last?.foul?t('Фол · ','Foul · '):'')+t('Перший контакт · ','Hit first · ')+lowest:t('Дев’ятка в лузі','9 ball down');
      if(eight){
        if(!active)return last?.scratch?t('Биток разом із 8','Scratch on the 8'):
          last?.player!==b.winner?t('Передчасна вісімка','Early 8'):t('Чорна в лузі','8 ball down');
        const group=onBlack?t('Ціль · 8','Target · 8'):s.me?t('Смугасті · 9–15','Stripes · 9–15'):t('Суцільні · 1–7','Solids · 1–7');
        return (last?.scratch?t('Фол · ','Foul · '):'')+group;
      }
      if(pyramid)return last?.scratch?t('Биток у лузі · перехід ходу','Scratch · turn passed'):
        t('Червоний биток · до 8','Red cue ball · first to 8');
      if(last?.scratch){
        if(!last.potted.length)return t('Біла в лузі · перехід ходу','Scratch · turn passed');
        return last.player===s.me?t('Біла в лузі · очки другу','Scratch · they score')
          :t('Біла в лузі · очки тобі','Scratch · you score');
      }
      if(last?.potted.length)return t('Забито ','Potted ')+last.potted.map(i=>'❶❷❸❹❺❻❼'[i-1]).join(' ');
      if(!active)return t('Партію завершено','Game over');
      if(!mine)return t('Перемагає перший із 4 кулями','First to pot 4 wins');
      return t('Відтягни білу й відпусти для удару','Pull white back and release to shoot');
    };
    function update(){
      const playing=!!current;
      message.textContent=playing?t('Удар у повторі','Shot replay'):idleText();
      for(const control of [left,right,power,shoot])control.disabled=!mine||playing||sent;
      replay.disabled=sent;
      replay.textContent=playing?t('Пропустити','Skip'):t('↻ Повтор','↻ Replay');
      const strength=playing?last.power:+power.value;
      const heading=playing?last.angle:angle;
      readout.textContent=strength+'%';
      power.style.setProperty('--pool-level',strength+'%');
      angleLabel.textContent=(heading/10).toFixed(1)+'°';
    }
    function point(x,z,y=0){
      return [width*.5+(wide?210-z:x-120),height*.5+(wide?x-120:z-210)*tilt-y*cy];
    }
    function plane(y){
      ctx.setTransform(2,0,0,2,width,height-2*y*cy);
      ctx.scale(1,tilt);
      if(wide)ctx.rotate(Math.PI/2);
      ctx.translate(-120,-210);
    }
    function mark(x,z){
      circle(ctx,x,z,R);
      ctx.strokeStyle='#fff7dfc9';ctx.lineWidth=1;ctx.stroke();
    }
    function line(x,z,xx,zz,stroke){
      ctx.beginPath();ctx.moveTo(x,z);ctx.lineTo(xx,zz);
      ctx.lineWidth=1.15;ctx.strokeStyle=stroke;ctx.stroke();
    }
    function halo(x,z,r,color){
      circle(ctx,x,z,r);
      ctx.strokeStyle=color;ctx.lineWidth=1.25;ctx.stroke();
    }
    function guide(){
      const dx=Math.sin(angle*DEG),dz=-Math.cos(angle*DEG);
      const shot=trace(b.balls,dx,dz,mouth);
      plane(9);ctx.save();
      ctx.beginPath();ctx.rect(0,0,W,H);ctx.clip();
      ctx.setLineDash([3.4,3.5]);
      line(cx,cz,shot.x,shot.y,shot.pocket?'#ffab91':'#fff9d9da');
      ctx.setLineDash([]);
      mark(shot.x,shot.y);
      let target=null;
      if(shot.hit){
        // The line of centres at collision gives the object's launch angle.
        const [x,z]=shot.hit, vx=(x-shot.x)/(2*R),vz=(z-shot.y)/(2*R);
        const path=trace(b.balls,vx,vz,mouth,shot.hit);
        const travel=Math.hypot(path.x-x,path.y-z);
        const length=path.pocket?travel:Math.min(53,travel);
        const color=nine&&shot.hit!==b.balls[lowest]?'#ff7768':path.pocket?'#92ffce':'#fcd381';
        if(path.pocket)ctx.setLineDash([4,2.7]);
        line(x,z,x+vx*length,z+vz*length,color);
        ctx.setLineDash([]);
        halo(x,z,R+2.3,color);
        target=nine&&shot.hit!==b.balls[lowest]?null:path.pocket;
      }else if(!shot.pocket){
        line(shot.x,shot.y,shot.x+shot.rx*40,shot.y+shot.ry*40,'#b7fff4aa');
      }
      ctx.restore();
      if(target||shot.pocket){
        plane(7);
        halo(...(target||shot.pocket),14.3,target?'#88ffd7':'#ff826c');
      }
    }
    function stick(ball,a,distance){
      plane(9.4);ctx.save();
      ctx.translate(ball[0],ball[1]);ctx.rotate(a*DEG);
      ctx.translate(0,distance);
      ctx.shadowColor='#021f20aa';ctx.shadowBlur=4;ctx.shadowOffsetX=3;ctx.shadowOffsetY=5;
      const maple=ctx.createLinearGradient(-3,0,3,0);
      for(const [k,c] of [[0,'#804824'],[.3,'#ebc586'],[.5,'#fff1c8'],[.8,'#d79b5c'],[1,'#72421e']])maple.addColorStop(k,c);
      ctx.fillStyle=maple;
      ctx.beginPath();ctx.moveTo(-1.75,2);ctx.lineTo(-3.65,169);
      ctx.lineTo(3.65,169);ctx.lineTo(1.75,2);ctx.closePath();ctx.fill();
      ctx.shadowColor='transparent';
      for(const [y,h,d,color] of [[0,2,1.82,'#8bdcec'],[2,6,1.86,'#f7efe1'],[8,1,1.86,'#2c1b18'],
        [67,5,2.6,'#211931'],[72,1.4,2.6,'#f8d58a'],[80,90,3.25,'#19142b'],[84,1,3.25,'#ffe0a8'],[91,1,3.25,'#ffe0a8']]){
        ctx.fillStyle=color;ctx.fillRect(-d,y,d*2,h);
      }
      ctx.restore();
    }
    function paint(){
      if(!back)return;
      const balls=current?.balls||b.balls;
      ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,width,height);
      ctx.drawImage(back,0,0,width,height);
      if(!current&&mine&&!sent)guide();
      plane(1.5);
      for(const p of balls)if(p){
        const shadow=ctx.createRadialGradient(p[0]+2,p[1]+2,2,p[0]+2,p[1]+2,12);
        shadow.addColorStop(0,'#001414cc');shadow.addColorStop(.7,'#00141266');shadow.addColorStop(1,'#00141900');
        circle(ctx,p[0]+2,p[1]+2,12,shadow);
      }
      if(!current&&mine&&!sent)stick(balls[0],angle,R+3+power.value*.19);
      if(current&&clock<0)stick(balls[0],last.angle,R+Math.min(1,-clock/.16)*last.power*.28);
      ctx.setTransform(2,0,0,2,0,0);
      const order=balls.map((p,i)=>p&&[...point(...p,9.4),i]).filter(Boolean).sort((a,b)=>a[1]-b[1]);
      for(const [x,y,i] of order){
        const radius=R*(current?.scale[i]??1);
        if(radius<=0)continue;
        ctx.drawImage(sphere(pyramid?(i?0:3):i),x-radius,y-radius,2*radius,2*radius);
        if(!i)continue;
        const rotation=current?.spin[i]||0, face=Math.cos(rotation);
        if(face<.22)continue;
        ctx.save();
        ctx.translate(x+Math.sin(rotation)*radius*.69,y+.54);
        ctx.scale(face*radius/R,radius/R);
        circle(ctx,0,0,3.76,'#fff9e9e8');
        ctx.fillStyle='#211934';ctx.textAlign='center';ctx.textBaseline='middle';
        ctx.font='800 5.9px system-ui';ctx.fillText(i,0,.12);
        ctx.restore();
      }
    }

    function layout(){
      if(!root.isConnected){resize.disconnect();return;}
      const next=root.clientWidth>root.clientHeight*1.17;
      root.classList.toggle('pool-wide',next);
      if(!deck.clientWidth||!deck.clientHeight)return;
      if(!back||next!==wide){
        wide=next;width=wide?464:284;height=wide?272:442;
        canvas.width=width*2;canvas.height=height*2;
        back=table(width,height,wide,tilt,b.mode);
      }
      const ratio=Math.min(deck.clientWidth/width,deck.clientHeight/height);
      canvas.style.width=ratio*width+'px';canvas.style.height=ratio*height+'px';
      paint();
    }
    const resize=new ResizeObserver(layout);
    resize.observe(root);
    layout();

    function stop(){
      cancelAnimationFrame(animation);
      current=null;
      power.value=savedPower;
      update();paint();
    }
    function play(){
      if(frames.length<2||sent)return;
      if(current){stop();return;}
      drag=null;
      savedPower=power.value;
      power.value=last.power;
      begin=performance.now();
      let before=-1,pots=frames[0].balls.filter(p=>!p).length,contact=false;
      function step(now){
        if(!root.isConnected||!root.contains(canvas)){resize.disconnect();return;}
        clock=(now-begin)/1000-.17;
        if(document.hidden){stop();return;}
        if(clock>=frames.at(-1).time){
          if(frames.at(-1).balls.filter(p=>!p).length>pots)root.sound?.('goal');
          stop();return;
        }
        if(before<0&&clock>=0)root.sound?.('strike');
        before=clock;
        const time=Math.max(0,clock);
        const i=Math.max(1,frames.findIndex(f=>f.time>=time));
        const from=frames[i-1],to=frames[i];
        const k=Math.max(0,(time-from.time)/(to.time-from.time));
        const balls=[],spin=[],scale=[];
        let sunk=0;
        for(let j=0;j<from.balls.length;j++){
          const a=from.balls[j],b=to.balls[j];
          if(!a){balls.push(null);sunk++;continue;}
          if(!b&&k>.5)sunk++;
          const end=b||pockets.reduce((c,p)=>Math.hypot(a[0]-p[0],a[1]-p[1])<Math.hypot(a[0]-c[0],a[1]-c[1])?p:c);
          balls.push([a[0]+(end[0]-a[0])*k,a[1]+(end[1]-a[1])*k]);
          const travelled=from.spin[j]+(to.spin[j]-from.spin[j])*k;
          spin[j]=travelled;scale[j]=b?1:1-k;
          if(j>0&&travelled>0&&!contact&&clock>=0){contact=true;root.sound?.('bump');}
        }
        if(clock>=0&&sunk>pots)root.sound?.('goal');
        pots=sunk;
        const start=!current;
        current={balls,spin,scale};
        if(start)update();
        paint();
        animation=requestAnimationFrame(step);
      }
      step(begin);
    }
    replay.onclick=play;
    const ready=()=>mine&&!current&&!sent;
    function aim(a){
      if(!ready())return;
      angle=(a+3600)%3600;update();paint();
    }
    async function hit(){
      if(!ready())return;
      sent=true;drag=null;update();
      try{
        await send({angle,power:+power.value});
      }finally{
        // A failed network request may leave this stage mounted for a retry.
        if(root.isConnected){sent=false;update();}
      }
    }
    shoot.onclick=hit;
    left.onclick=()=>aim(angle-5);
    right.onclick=()=>aim(angle+5);
    power.oninput=()=>{update();paint();};
    canvas.onkeydown=e=>{
      if(!ready())return;
      const amount=e.shiftKey?50:5;
      switch(e.key){
        case 'ArrowLeft':aim(angle-amount);break;
        case 'ArrowRight':aim(angle+amount);break;
        case 'ArrowUp':power.stepUp(5);power.oninput();break;
        case 'ArrowDown':power.stepDown(5);power.oninput();break;
        case ' ':case 'Enter':hit();break;
        default:return;
      }
      e.preventDefault();
    };
    function vector(e){
      const rect=canvas.getBoundingClientRect(),[x,y]=point(cx,cz,9.4);
      const u=(e.clientX-rect.left)*width/rect.width-x;
      const v=((e.clientY-rect.top)*height/rect.height-y)/tilt;
      return wide?[v,-u]:[u,v];
    }
    function dragAim(e){
      if(drag?.id!==e.pointerId||!ready())return;
      const [x,z]=vector(e), d=Math.hypot(x,z);
      if(d<4)return;
      if(drag.pull){
        power.value=Math.min(100,Math.max(1,Math.round((d-4)*1.3)));
        aim(heading(-x,-z));
      }else aim(heading(x,z));
    }
    canvas.onpointerdown=e=>{
      if(!ready()||!e.isPrimary||e.button!==0)return;
      const pull=Math.hypot(...vector(e))<18;
      drag={id:e.pointerId,pull,x:e.clientX,y:e.clientY,angle,power:power.value};
      canvas.setPointerCapture(e.pointerId);
      if(!pull)dragAim(e);
    };
    canvas.onpointermove=dragAim;
    function end(e,cancel){
      if(e.pointerId!==drag?.id)return;
      const p=drag;
      if(!cancel)dragAim(e);
      drag=null;
      if(!ready())return;
      if(!cancel&&!p.pull)return;
      // A pull has a dead zone. Moving back to the ball cancels it even if
      // the finger previously passed the release threshold.
      if(!cancel&&Math.hypot(e.clientX-p.x,e.clientY-p.y)>=14&&Math.hypot(...vector(e))>=19){
        hit();return;
      }
      power.value=p.power;aim(p.angle);
    }
    canvas.onpointerup=e=>end(e,false);
    canvas.onlostpointercapture=canvas.onpointercancel=e=>end(e,true);
    update();
    if(!replay.hidden&&!reduced.matches&&played.get(s.id)!==s.revision){
      played.set(s.id,s.revision);
      if(played.size>40)played.delete(played.keys().next().value);
      play();
    }
  };
})();

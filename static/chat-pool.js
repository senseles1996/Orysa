// Amber pool. The table and the aiming guide are local. The server decides
// every contact, rebound and pot and sends the same replay to both players.
(() => {
  'use strict';
  const W=240, H=420, R=8, DEG=Math.PI/1800;
  const pockets=[[0,0],[W,0],[0,H],[W,H],[0,H/2],[W,H/2]];
  const colors=['fff5dc','ffc331','368cff','f54036','8241c9','ff7429','24ca82','d72e70','171926'];
  const sprites=[];
  const lit=[],striped=[],normals=new Float32Array(72*72);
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
      if(!id)normals[k/4]=z;
      const light=.32+.79*Math.max(0,-.34*u-.63*v+.7*z);
      const rim=(1-z)**3, shine=Math.max(0,-.30*u-.47*v+.828*z)**39;
      const stripe=Math.abs(v+.64-.17*u-u*u*.4)<.083&&Math.abs(u+.21)<.41;
      const glint=(stripe?156:0)+shine*118+Math.max(0,u*.79-v*.4+z*.46)**25*107;
      for(let ch=0;ch<3;ch++)
        data[k+ch]=(id>8&&Math.abs(v)>.52?[255,245,220][ch]:rgb[ch])*light+glint+rim*[43,88,90][ch]+Math.max(0,v)**3*[2,39,33][ch];
      data[k+3]=Math.min(255,Math.round((1-r)*4500));
    }
    ctx.putImageData(pixels,0,0);
    lit[id]=new Uint32Array(data.buffer,data.byteOffset,data.length/4);
    return sprites[id]=c;
  }

  // Rotate the label and stripe normals about the rolling axis. Use actual
  // displacement, since a replay interval can span more than one revolution.
  const upright=[0,0,1,0,1,0];
  function roll(frame,dx,dy){
    const distance=Math.hypot(dx,dy);
    if(!distance)return frame;
    const x=dx/distance,y=dy/distance,c=Math.cos(distance/R),s=Math.sin(distance/R);
    const result=[];
    for(let i=0;i<6;i+=3){
      const u=frame[i],v=frame[i+1],z=frame[i+2];
      const along=u*x+v*y,delta=(c-1)*along+s*z;
      result.push(u+x*delta,v+y*delta,c*z-s*along);
    }
    return result;
  }

  // Only the painted band moves. Sample the two cached, lit surfaces for
  // striped balls and leave the reflections in room coordinates.
  function band(id,pose,wide){
    if(!striped[id]){
      sphere(0);sphere(id-8);
      const canvas=surface(72,72),context=canvas.getContext('2d');
      const pixels=context.createImageData(72,72);
      striped[id]={canvas,context,pixels,rgba:new Uint32Array(pixels.data.buffer)};
    }
    const buffer=striped[id];
    const a=wide?-pose[4]:pose[3],b=wide?pose[3]:pose[4],c=pose[5];
    if(a!==buffer.a||b!==buffer.b||c!==buffer.c){
      const white=lit[0],color=lit[id-8];
      for(let y=0,p=0;y<72;y++){
        let d=((y-35.5)*b-35.5*a)/36;
        for(let x=0;x<72;x++,p++,d+=a/36)
          buffer.rgba[p]=Math.abs(d+c*normals[p])>.52?white[p]:color[p];
      }
      buffer.context.putImageData(buffer.pixels,0,0);
      Object.assign(buffer,{a,b,c});
    }
    return buffer.canvas;
  }

  function circle(ctx,x,y,r,fill){
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);
    if(fill){ctx.fillStyle=fill;ctx.fill();}
  }

  function table(width,height,wide,tilt,mode,elevation){
    const lift=Math.cos(elevation*Math.PI/180);
    const c=surface(width*2,height*2), ctx=c.getContext('2d');
    const scene=window.Orysa3D.scene(c,{width,elevation,yaw:wide?90:0,
      pixelWidth:width*2,pixelHeight:height*2,density:1});
    const brass={round:2,metal:.74,rough:.24}, leather={round:1.6,rough:.9};
    scene.box(0,-9,0,275,11,455,'#171d2b',{round:1.8,edge:true});
    scene.box(0,-6,0,278,7,458,'#44272a',{round:1.4,edge:true});
    scene.box(0,-4,0,276,3,456,'#c99355',{metal:.68,round:.3});
    scene.box(0,-1,0,274,4,454,'#613421',{round:.55});
    scene.box(0,.7,0,244,1.4,424,'#12292c');
    const rail=mode==="eight"?"#12517f":mode==="nine"?"#513579":mode==="pyramid"?"#21623d":mode==="drill"?"#104961":"#176253";
    for(const side of [-1,1]){
      // Rosewood rails, polished brass collars and recessed leather jaws.
      scene.box(0,3,side*222,223,8,13,'#774333',{round:1.4});
      scene.box(0,3.7,side*213.5,204,7,7,rail,leather);
      for(const end of [-1,1]){
        scene.box(side*132,3,end*105,13,8,186,'#72402b',{round:1.4});
        scene.box(side*123.5,3.7,end*105,7,7,176,rail,leather);
        scene.box(side*123,2,end*213,30,10,30,'#966739',brass);
      }
      scene.box(side*129,2,0,18,10,30,'#966739',brass);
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
      ctx.setTransform(c.width/width,0,0,c.height/height,c.width/2,c.height*(.5-y*lift/height));
      ctx.scale(1,tilt);
      if(wide)ctx.rotate(Math.PI/2);
      ctx.translate(-120,-210);
    }
    plane(1.45);
    const cloth=ctx.createRadialGradient(112,112,0,118,187,267);
    const dyes=mode==='nine'?['#7655a0','#463078','#1a123c']:mode==='eight'?['#188ebc','#10496f','#071a36']:
      mode==='pyramid'?['#3a9760','#165439','#05231a']:mode==='drill'?['#137e90','#075264','#041c31']:
      ['#12886d','#085a4f','#03212d'];
    dyes.forEach((color,i)=>cloth.addColorStop([0,.63,1][i],color));
    ctx.fillStyle=cloth;ctx.fillRect(0,0,W,H);
    ctx.save();
    ctx.beginPath();ctx.rect(0,0,W,H);ctx.clip();
    // Soft overhead lamps and occlusion from the raised cushions.
    for(const [x,z] of [[85,112],[149,316]]){
      const pool=ctx.createRadialGradient(x,z,0,x,z,158);
      pool.addColorStop(0,'#91fff52c');pool.addColorStop(1,'#8bfff400');
      ctx.fillStyle=pool;ctx.fillRect(0,0,W,H);
    }
    // Fine two-way twill, baked once. Keep contrast far below the guides.
    ctx.lineWidth=.38;
    for(const slope of [-1,1]){
      ctx.beginPath();
      for(let z=-W;z<H+W;z+=2.6){
        ctx.moveTo(0,z);ctx.lineTo(W,z+slope*W*.72);
      }
      ctx.strokeStyle=slope>0?'#00152223':'#ccfff713';ctx.stroke();
    }
    for(const [x,z,w,h] of [[0,0,0,26],[0,H,0,-26],[0,0,26,0],[W,0,-26,0]]){
      const edge=ctx.createLinearGradient(x,z,x+w,z+h);
      edge.addColorStop(0,'#03132198');edge.addColorStop(.32,'#00142435');edge.addColorStop(1,'#00142300');
      ctx.fillStyle=edge;ctx.fillRect(x,z,w||W,h||H);
    }
    ctx.shadowColor='#031615cc';ctx.shadowBlur=16;ctx.lineWidth=4;
    ctx.strokeStyle='#072a29';ctx.strokeRect(-2,-2,W+4,H+4);
    ctx.restore();
    // A tonal club stamp printed into the nap. Its open centre keeps the
    // aiming line and the middle pockets unobstructed.
    ctx.save();ctx.translate(120,210);
    if(wide)ctx.rotate(-Math.PI/2);
    ctx.globalAlpha=.145;
    ctx.strokeStyle=ctx.fillStyle='#c3f3df';
    ctx.lineWidth=.8;
    circle(ctx,0,0,28);ctx.stroke();
    for(const sign of [-1,1]){
      ctx.save();ctx.scale(sign,1);
      ctx.beginPath();ctx.arc(0,0,31.4,-.95,.95);ctx.stroke();
      for(let i=-2;i<=2;i++){
        const q=Math.abs(i),y=i*4;
        ctx.beginPath();ctx.moveTo(35-q,y-1.15);ctx.lineTo(68-q*9,y);
        ctx.lineTo(35-q,y+1.15);ctx.fill();
      }
      ctx.beginPath();ctx.moveTo(0,-16);ctx.lineTo(12,0);ctx.lineTo(0,16);ctx.stroke();
      ctx.restore();
    }
    ctx.lineWidth=2.2;circle(ctx,0,0,9);ctx.stroke();
    ctx.textBaseline='middle';ctx.textAlign='center';
    ctx.font='700 7px system-ui';ctx.fillText('O  R  Y  S  A',0,37);
    ctx.restore();
    ctx.strokeStyle='#dfedc629';ctx.lineWidth=.75;
    ctx.beginPath();ctx.moveTo(0,315);ctx.lineTo(W,315);ctx.stroke();
    ctx.beginPath();ctx.arc(120,315,37,0,Math.PI);ctx.stroke();
    for(const y of [110,315])circle(ctx,120,y,1.62,'#fff2c275');
    // A fixed seed keeps the nap and the wood grain stable between turns.
    let seed=923;
    function noise(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
    for(const shade of ['#d9ffe60c','#00151510']){
      ctx.fillStyle=shade;
      for(let n=0;n<15000;n++)ctx.fillRect(noise()*W,noise()*H,.55,.7);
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
      ctx.strokeStyle='#d3fff74d';ctx.lineWidth=.72;
      ctx.beginPath();ctx.moveTo(16,-.2);ctx.lineTo(length-16,-.2);ctx.stroke();
    }
    ctx.save();
    cushion(W);
    ctx.translate(W,H);ctx.rotate(Math.PI);
    cushion(W);
    ctx.restore();
    function inlay(x,y){
      ctx.save();ctx.translate(x,y);
      const pearl=ctx.createLinearGradient(-2,-3,1,3);
      pearl.addColorStop(0,'#fffadd');pearl.addColorStop(.55,'#ebb56c');pearl.addColorStop(1,'#8e5b2f');
      ctx.beginPath();ctx.moveTo(0,4.2);ctx.lineTo(2.5,0);
      ctx.lineTo(0,-4.2);ctx.lineTo(-2.5,0);ctx.closePath();
      ctx.lineWidth=.9;ctx.strokeStyle='#210d0b';ctx.stroke();ctx.fillStyle=pearl;ctx.fill();
      circle(ctx,0,0,1.12,'#1c393b');ctx.restore();
    }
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
      for(const [k,color] of [[0,'#241718'],[.09,'#d09962'],[.18,'#4a1e1c'],[.6,'#813a2c'],[.87,'#36181f'],[.94,'#f8ce81'],[1,'#573617']])
        wood.addColorStop(k,color);
      for(const y of [16,226]){
        ctx.fillStyle=wood;ctx.fillRect(-18,y,11,178);
        for(let n=0;n<80;n++){
          ctx.fillStyle=noise()>.5?'#26090942':'#ffdfaa30';
          ctx.fillRect(-18+noise()*10,y+noise()*140,.42,noise()*35);
        }
      }
      for(let i=1;i<8;i++)if(i!==4){
        inlay(-12.7,H*i/8);
      }
      ctx.restore();
    }
    for(const y of [-12,432]){
      const wood=ctx.createLinearGradient(0,y-5.6,0,y+5.6);
      for(const [k,color] of [[0,'#583315'],[.08,'#edb772'],[.17,'#521e1c'],[.4,'#8a4030'],[.86,'#381820'],[.94,'#f3c776'],[1,'#451e1f']])
        wood.addColorStop(k,color);
      ctx.fillStyle=wood;ctx.fillRect(10,y-5.6,220,11.2);
      for(let n=0;n<90;n++){
        ctx.fillStyle=noise()>.5?'#26090942':'#ffdfaa30';
        ctx.fillRect(13+noise()*172,y+noise()*10-5,noise()*37,.39);
      }
      for(let i=1;i<4;i++){
        ctx.save();ctx.translate(60*i,y);ctx.rotate(Math.PI/2);
        inlay(0,0);ctx.restore();
      }
    }
    for(const [x,y] of pockets){
      ctx.save();
      // Rounded leather facings with a thin brushed brass surround.
      const ix=x===0?-17:-14,iz=y===0?-17:y===H?-14:-15;
      const cap=ctx.createLinearGradient(x-16,y-13,x+17,y+13);
      cap.addColorStop(0,'#ffe8ba');cap.addColorStop(.17,'#b88049');
      cap.addColorStop(.42,'#5d392a');cap.addColorStop(.75,'#f1c382');cap.addColorStop(1,'#64432f');
      ctx.fillStyle=cap;
      ctx.beginPath();
      if(ctx.roundRect&&typeof ctx.roundRect==='function')ctx.roundRect(x+ix,y+iz,31,30,4);
      else ctx.rect(x+ix,y+iz,31,30);
      ctx.fill();ctx.strokeStyle='#fbd39b99';ctx.lineWidth=.64;ctx.stroke();
      for(const a of [ix+3,ix+28])for(const b of [iz+3,iz+27]){
        circle(ctx,x+a,y+b,1.23,'#38231b');
        circle(ctx,x+a-.15,y+b-.3,.78,'#fed692');
      }
      if(mode==="pyramid"){ctx.translate(x,y);ctx.scale(.893,.893);ctx.translate(-x,-y);}
      const brass=ctx.createLinearGradient(x-6,y-13,x+8,y+12);
      for(const [k,color] of [[0,'#ffd899'],[.16,'#9e642e'],[.36,'#ffe5a6'],[.6,'#815331'],[.8,'#5e3924'],[1,'#db9b50']])
        brass.addColorStop(k,color);
      circle(ctx,x,y,14.3,brass);
      const shade=ctx.createRadialGradient(x,y+2,1,x,y,13.6);
      shade.addColorStop(0,'#01030b');shade.addColorStop(.59,'#090915');
      shade.addColorStop(.78,'#171825');shade.addColorStop(.84,'#0e0e18');
      shade.addColorStop(.95,'#3c2830');shade.addColorStop(1,'#21191d');
      circle(ctx,x,y,13.15,shade);
      ctx.strokeStyle='#b3876a69';ctx.lineWidth=.7;ctx.setLineDash([1.3,2]);
      circle(ctx,x,y,11.3);ctx.stroke();ctx.setLineDash([]);
      ctx.strokeStyle='#f2cbaf45';ctx.lineWidth=.88;
      ctx.beginPath();ctx.arc(x,y,12.8,1.18,2.57);ctx.stroke();ctx.restore();
    }
    return c;
  }

  // A lower bound for the first event. A soft shot can stop before any of
  // these planes or circles. Include side pockets even on a rail-parallel ray.
  function trace(balls,dx,dy,mouth){
    const [cx,cy]=balls[0];
    const tx=dx?((dx>0?W-R:R)-cx)/dx:Infinity;
    const ty=dy?((dy>0?H-R:R)-cy)/dy:Infinity;
    let distance=Math.min(tx,ty);
    function test([x,y],radius){
      x-=cx;y-=cy;
      const along=x*dx+y*dy,gap=radius*radius-(x*dy-y*dx)**2;
      if(gap>=0&&along>=0)distance=Math.min(distance,Math.max(0,along-Math.sqrt(gap)));
    }
    for(let i=1;i<balls.length;i++)if(balls[i])test(balls[i],2*R);
    for(const pocket of pockets)test(pocket,mouth);
    return {x:cx+dx*distance,y:cy+dy*distance,distance};
  }

  // Use the server's 144 Hz order. It tests a pocket BEFORE clamping a
  // cushion, keeping the full tangential travel of that tick. Even a tiny
  // error at the first bank can miss the second one by a ball's width.
  const hz=144,dragLoss=157/hz,bounce=.82;
  function path(x,y,vx,vy,maxBanks=2){
    return {x,y,vx,vy,maxBanks,points:[[x,y]],banks:[],stopped:false,pocket:null};
  }
  function cushion(p,spin){
    for(let axis=0;axis<2;axis++){
      const pos=axis?'y':'x',v=axis?'vy':'vx',t=axis?'vx':'vy';
      const bound=(axis?H:W)-R;
      const out=p[pos]<R?-1:p[pos]>bound?1:0;
      if(!out)continue;
      p[pos]=out<0?R:bound;
      if(out*p[v]<=0)continue;
      if(spin){
        const sign=axis?-out:out,vn=p[v],vt=p[t]*sign;
        const available=Math.sqrt(vt*vt+(1-bounce*bounce)*vn*vn);
        const impulse=Math.sign(spin.side)*Math.min(Math.abs(spin.side)*2/7,.19*Math.abs(vn));
        const transfer=Math.min(available-vt,Math.max(-available-vt,impulse));
        p[t]+=sign*transfer;
        spin.side=.55*(spin.side-2.5*transfer);
        spin.top=spin.slip=0;
      }
      p[v]*=-bounce;
      // A brush against a pocket jaw changes direction but doesn't count
      // as a bank in the Academy. Don't put a cushion marker on a pocket.
      const gap=axis?Math.min(p.x,W-p.x):Math.min(p.y,Math.abs(p.y-H/2),H-p.y);
      if(gap>=18){
        if(p.banks.length===p.maxBanks)return false;
        p.banks.push([p.x,p.y,axis,out]);
      }
      p.points.push([p.x,p.y]);
    }
    return true;
  }
  function travel(p,mouth,spin){
    if(p.stopped||p.pocket)return true;
    p.x+=p.vx/hz;p.y+=p.vy/hz;
    if(Math.min(p.x,W-p.x)<=mouth){
      for(const pocket of pockets){
        if((p.x-pocket[0])**2+(p.y-pocket[1])**2<=mouth*mouth){
          p.pocket=pocket;
          return true;
        }
      }
    }
    return cushion(p,spin);
  }
  function slow(p,spin){
    if(p.pocket||p.stopped)return;
    if(spin){
      spin.side*=.997;spin.top*=.996;
      if(spin.slip){
        p.points.push([p.x,p.y]);
        const push=Math.sign(spin.slip)*Math.min(Math.abs(spin.slip),1280/hz);
        p.vx+=spin.nx*push;p.vy+=spin.ny*push;spin.slip-=push;
      }
    }
    const speed=Math.hypot(p.vx,p.vy);
    if(speed<=dragLoss){
      p.stopped=!spin?.slip;
      p.vx=p.vy=0;
    }else{
      p.vx*=1-dragLoss/speed;p.vy*=1-dragLoss/speed;
    }
  }

  // Rewind one partial tick to the contact normal, then apply the exchanged
  // velocities over the rest of the same tick, just like chat_pool._contact.
  function strike(cue,hit,spin){
    const [x,y]=hit,dx=x-cue.x,dy=y-cue.y;
    const {vx,vy}=cue,dot=vx*dx+vy*dy;
    const gap=(2*R)**2-dx*dx-dy*dy;
    const rewind=dot>0?gap/(Math.sqrt(dot*dot+(vx*vx+vy*vy)*gap)+dot):0;
    if(!(rewind>0&&rewind<=1/hz))return null;
    const nx=(dx+vx*rewind)/(2*R),ny=(dy+vy*rewind)/(2*R);
    const normal=vx*nx+vy*ny,transfer=normal*(1+.965)/2;
    spin.slip=(2/7)*spin.top*normal;spin.nx=nx;spin.ny=ny;
    spin.top=0;spin.side*=.92;
    const object=path(x,y,nx*transfer,ny*transfer);
    cue.x-=vx*rewind;cue.y-=vy*rewind;
    const after=path(cue.x,cue.y,vx-object.vx,vy-object.vy,2-cue.banks.length);
    for(const p of [after,object]){
      p.x+=p.vx*rewind;p.y+=p.vy*rewind;
    }
    return {cue:after,object,hit};
  }

  function shotGuide(balls,dx,dy,ray,power,side,top,mouth){
    const speed=(45+5.75*power)/Math.sqrt(1+.12*(side*side+top*top)/10000);
    const ticks=Math.ceil(speed/dragLoss),run=ticks*(speed-(ticks-1)*dragLoss/2)/hz;
    if(run<ray.distance)return {short:run};
    const spin={side:.62*speed*side/100,top:top/100,slip:0};
    const incoming=path(...balls[0],dx*speed,dy*speed);
    const result={incoming};
    let cue=incoming,object;
    // Follow only the first pair. A rack, kiss or second collision ends
    // both predictions before either can imply a pot through a blocker.
    const near=(p,x,y)=>!p.pocket&&(p.x-x)**2+(p.y-y)**2<(2*R)**2;
    function blocker(p){
      for(let i=1;i<balls.length;i++){
        const ball=balls[i];
        if(ball&&ball!==result.hit&&near(p,ball[0],ball[1]))return ball;
      }
      return null;
    }
    for(let tick=0;tick<576;tick++){
      const ax=cue.x,ay=cue.y,bx=object?.x,by=object?.y;
      if(!travel(cue,mouth,spin)||object&&!travel(object,mouth))break;
      const obstacle=!object&&blocker(cue);
      if(obstacle){
        const split=strike(cue,obstacle,spin);
        if(!split)break;
        Object.assign(result,split);
        ({cue,object}=split);
        if(!cushion(cue,spin)||!cushion(object))break;
      }
      if(object){
        const kiss=!object.pocket&&near(cue,object.x,object.y)&&
            (cue.vx-object.vx)*(object.x-cue.x)+(cue.vy-object.vy)*(object.y-cue.y)>0;
        const a=blocker(cue),b=blocker(object);
        if(kiss||a||b){
          if(kiss||a){
            cue.x=obstacle?incoming.x:ax;cue.y=obstacle?incoming.y:ay;cue.stopped=false;
          }
          if(kiss||b){object.x=bx??result.hit[0];object.y=by??result.hit[1];object.stopped=false;}
          break;
        }
        slow(object);
      }
      slow(cue,spin);
      if((cue.stopped||cue.pocket)&&(!object||object.stopped||object.pocket))break;
    }
    // A ball at rest can still be hit by the other after our bank limit
    // or a combination. Don't draw a final stop until both paths are known.
    if(object&&(!(cue.stopped||cue.pocket)||!(object.stopped||object.pocket))){
      cue.stopped=object.stopped=false;
    }
    // Keep the previous single-bank API for callers measuring the reflection angle.
    [result.x,result.y]=incoming.points[2]||[incoming.x,incoming.y];
    return result;
  }

  // A hard bank appears in a replay as a reversal of the incoming normal
  // component at the exact rail coordinate. Ignore pocket and respot jumps.
  function bankContacts(frames){
    const hits=[];
    for(let i=1;i+1<frames.length;i++){
      const prev=frames[i-1],at=frames[i],next=frames[i+1];
      at.balls.forEach((b,j)=>{
        const a=prev.balls[j],c=next.balls[j];
        if(!a||!b||!c)return;
        for(const axis of [0,1]){
          const end=axis?H:W;
          if(b[axis]!==R&&b[axis]!==end-R)continue;
          const incoming=b[axis]-a[axis],outgoing=c[axis]-b[axis];
          if(incoming*outgoing>=0)continue;
          const speed=Math.abs(incoming)/(at.time-prev.time);
          if(speed<22)continue;
          const point=b.slice();point[axis]=b[axis]===R?0:end;
          hits.push({point,time:at.time,strength:Math.min(1,speed/440)});
        }
      });
    }
    return hits;
  }
  if(typeof window==='undefined'&&typeof module!=='undefined'){
    module.exports={bankGuide:shotGuide,splitGuide:shotGuide,bankContacts,trace,decode};return;
  }

  function decode(frames,count){
    let balls=Array(count).fill(null), spin=Array(count).fill(upright);
    return frames.map(frame=>{
      const next=balls.slice();
      for(let i=1;i<frame.length;i+=3){
        const id=frame[i], x=frame[i+1]/10,y=frame[i+2]/10;
        next[id]=x<0?null:[x,y];
        if(balls[id]&&next[id])spin[id]=roll(spin[id],x-balls[id][0],y-balls[id][1]);
      }
      balls=next;
      return {time:frame[0]/144,balls,spin:spin.slice()};
    });
  }

  // Practice badges and cue finishes are cosmetic and scoped to this account
  // on this browser. The server owns the shot outcome, never a client score.
  const games=window.OrysaBoards;
  const progress=Array(30).fill(0);
  const finishes=['#19142b','#773142','#0d5863','#352761'];
  let equipped=0;
  let cameraAngle=70;
  function userKey(){
    const owner=document.querySelector?.('[data-cat-user]')?.dataset.catUser;
    return owner?'orysa:pool:academy:1:'+owner:null;
  }
  function completed(){return progress.filter(Boolean).length;}
  function unlocked(){return [5,15,30].filter(n=>completed()>=n).length;}
  let loadedKey;
  function readClub(){
    const key=userKey();
    if(key!==loadedKey){loadedKey=key;progress.fill(0);equipped=0;}
    try{
      const data=key&&JSON.parse(localStorage.getItem(key));
      if(!Array.isArray(data?.stars))return;
      for(let i=0;i<30;i++){
        const n=data.stars[i];
        if(Number.isInteger(n)&&n>=0&&n<=3)progress[i]=Math.max(n,progress[i]);
      }
      if(Number.isInteger(data.cue)&&data.cue>=0&&data.cue<=unlocked())equipped=data.cue;
    }catch{/* A private session can play without persistence. */}
  }
  function saveClub(){
    try{
      const key=userKey();
      if(key)localStorage.setItem(key,JSON.stringify({stars:progress,cue:equipped}));
    }catch{}
  }
  function record(drill){
    readClub();
    const i=drill.level-1;
    if(!Number.isInteger(i)||i<0||i>=30||!Number.isInteger(drill.stars)||
       drill.stars>3||drill.stars<=progress[i])return false;
    const before=unlocked();
    progress[i]=drill.stars;
    if(unlocked()>before)equipped=unlocked();
    saveClub();
    return unlocked()>before;
  }
  const finishName=(t,i)=>[t('Чорне дерево','Ebony'),t('Вишня','Cherry'),t('Лагуна','Lagoon'),t('Аметист','Amethyst')][i];
  function academy(parent,el,t,onSelect){
    readClub();
    const chapters=[t('Прямі удари','Straight shots'),t('Різані удари','Cut shots'),t('Контроль битка','Cue control'),
      t('Биток від борту','Kick shots'),t('Куля від борту','Bank shots'),t('Комбінації','Combinations')];
    const summary=el(parent,'div','pc-progress');
    el(summary,'strong','',completed()+' / 30');
    el(summary,'span','',t('Академія','Academy'));
    el(summary,'strong','',progress.reduce((a,b)=>a+b,0)+' / 90 ★');
    const nav=el(parent,'div','pc-chapter');
    const prev=el(nav,'button','','‹');
    prev.setAttribute('aria-label',t('Попередній розділ','Previous chapter'));
    const title=el(nav,'strong','');
    const next=el(nav,'button','','›');
    next.setAttribute('aria-label',t('Наступний розділ','Next chapter'));
    const row=el(parent,'div','pc-levels');
    const buttons=Array.from({length:5},()=>el(row,'button','pc-level'));
    el(parent,'p','pc-tip',t('Один удар. Забий у позначену лузу. Зупини биток у колі для другої зірки, у центрі — для третьої.',
      'One shot. Pot into the marked pocket. Stop the cue ball in the ring for two stars or in the centre for three.'));
    const rack=el(parent,'div','pc-rack');
    const caption=el(parent,'small','pc-finish');
    const cues=finishes.map((color,i)=>{
      const item=el(rack,'button','pc-cue');
      item.style.setProperty('--wrap',color);
      const threshold=[0,5,15,30][i];
      item.disabled=i>unlocked();
      item.setAttribute('aria-label',finishName(t,i)+(item.disabled?' · '+threshold:''));
      if(item.disabled)item.textContent=threshold+' ✓';
      item.onclick=()=>{equipped=i;saveClub();highlight();};
      return item;
    });
    function highlight(){
      cues.forEach((cue,i)=>cue.setAttribute('aria-pressed',String(i===equipped)));
      const target=[5,15,30][unlocked()];
      caption.textContent=t('Кий · ','Cue · ')+finishName(t,equipped)+(target?
        t('   ·   Наступний за ','   ·   Next at ')+target+t(' пройдених вправ',' clears'):'');
    }
    highlight();
    let level=progress.indexOf(0)+1||30;
    function select(value){
      level=value;
      const chapter=Math.floor((level-1)/5);
      prev.disabled=chapter===0;next.disabled=chapter===5;
      title.textContent=(chapter+1)+' / 6   ·   '+chapters[chapter];
      buttons.forEach((button,index)=>{
        const n=chapter*5+index+1,stars=progress[n-1];
        button.textContent=n;
        button.setAttribute('aria-pressed',String(n===level));
        button.setAttribute('aria-label',t('Вправа ','Drill ')+n+' · '+stars+' / 3');
        el(button,'small','','★'.repeat(stars)+'☆'.repeat(3-stars));
        button.onclick=()=>select(n);
      });
      onSelect(level);
    }
    prev.onclick=()=>select(Math.max(1,level-5));
    next.onclick=()=>select(Math.min(30,level+5));
    select(level);
  }
  games.poolClub={academy,record};

  games.pool=(root,s,send,t)=>{
    readClub();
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
    const gauge=el(controls,'div','pool-gauge');
    gauge.dir='ltr';
    el(gauge,'span','pc-force-label',t('Сила','Power'));
    const softer=el(gauge,'button','pc-force-step','−');
    softer.setAttribute('aria-label',t('Зменшити силу на 1%','Reduce power by 1%'));
    const power=el(gauge,'input','pool-power');
    power.type='range';power.min=1;power.max=100;power.value=85;power.step=1;
    power.setAttribute('aria-label',t('Сила удару','Shot power'));
    const harder=el(gauge,'button','pc-force-step','+');
    harder.setAttribute('aria-label',t('Збільшити силу на 1%','Increase power by 1%'));
    const readout=el(gauge,'output','');
    const actions=el(controls,'div','pool-actions');
    actions.dir='ltr';
    let side=0,top=0,aiming=null;
    const tip=el(actions,'button','pool-tip');
    const bead=el(tip,'span','pc-ball');
    const panel=el(root,'div','pc-spin');
    panel.hidden=true;
    panel.setAttribute('role','group');
    const spinName=t('Точка удару','Tip position');
    panel.setAttribute('aria-label',spinName);
    const pad=el(panel,'button','pc-ball pc-pad');
    pad.setAttribute('aria-label',t('Верх — накат, низ — відтяжка, боки — гвинт. Змінюй стрілками.',
      'Top for follow, bottom for draw, sides for English. Use arrow keys to adjust.'));
    const adjustments=el(panel,'div','pc-adjust');
    el(adjustments,'strong','',spinName);
    const vectorText=el(adjustments,'output','pc-vector');
    const follow=el(adjustments,'button','pc-follow',t('Накат','Follow'));
    const draw=el(adjustments,'button','pc-draw',t('Відтяжка','Draw'));
    follow.setAttribute('aria-label',t('Накат 90%','Follow 90%'));
    draw.setAttribute('aria-label',t('Відтяжка 90%','Draw 90%'));
    const center=el(adjustments,'button','pc-center',t('У центр','Centre'));
    const accept=el(adjustments,'button','pc-accept',t('Готово','Done'));
    function spinLabel(x,y){
      const text=[];
      if(y)text.push((y>0?t('Накат','Follow'):t('Відтяжка','Draw'))+' '+Math.abs(y)+'%');
      if(x)text.push((x>0?t('Правий','Right'):t('Лівий','Left'))+' '+Math.abs(x)+'%');
      return text.join(' · ')||t('Без гвинта','Centre hit');
    }
    function showTip(x,y){
      for(const ball of [bead,pad]){
        ball.style.setProperty('--px',(50+x*.40)+'%');
        ball.style.setProperty('--py',(50-y*.40)+'%');
      }
      vectorText.textContent=spinLabel(x,y);
      follow.setAttribute('aria-pressed',String(x===0&&y===90));
      draw.setAttribute('aria-pressed',String(x===0&&y===-90));
      tip.title=spinName+' · '+vectorText.textContent;
      tip.setAttribute('aria-label',tip.title);
      tip.setAttribute('aria-expanded',String(!panel.hidden));
    }
    function position(x,y){
      const scale=Math.max(1,Math.hypot(x,y)/100);
      side=Math.round(x/scale);top=Math.round(y/scale);
      if(Math.hypot(side,top)>100){
        if(Math.abs(side)>Math.abs(top))side-=Math.sign(side);else top-=Math.sign(top);
      }
      showTip(side,top);paint();
    }
    function closePad(focus=true){
      panel.hidden=true;aiming=null;
      showTip(side,top);
      if(focus)tip.focus({preventScroll:true});
    }
    tip.onclick=()=>{
      if(!panel.hidden){closePad();return;}
      if(!ready()||drag||force)return;
      panel.hidden=false;showTip(side,top);pad.focus({preventScroll:true});
    };
    panel.onkeydown=e=>{
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();closePad();}
    };
    center.onclick=()=>position(0,0);
    follow.onclick=()=>position(0,90);
    draw.onclick=()=>position(0,-90);
    accept.onclick=()=>closePad();
    pad.onkeydown=e=>{
      const change={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];
      if(!change)return;
      e.preventDefault();
      const step=e.shiftKey?1:5;
      position(side+step*change[0],top+step*change[1]);
    };
    function selectTip(e){
      if(e.pointerId!==aiming?.id)return;
      const rect=pad.getBoundingClientRect();
      if(!rect.width||!rect.height)return;
      const x=((e.clientX-rect.left)/rect.width-.5)*250;
      const y=(.5-(e.clientY-rect.top)/rect.height)*250;
      if(Math.hypot(x,y)<5)position(0,0);else position(x,y);
    }
    pad.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0||aiming)return;
      aiming={id:e.pointerId,side,top};
      pad.setPointerCapture(e.pointerId);
      selectTip(e);
    };
    pad.onpointermove=selectTip;
    pad.onpointerup=e=>{
      if(aiming?.id!==e.pointerId)return;
      selectTip(e);aiming=null;
    };
    pad.onpointercancel=pad.onlostpointercapture=e=>{
      if(aiming?.id!==e.pointerId)return;
      position(aiming.side,aiming.top);aiming=null;
    };
    const left=el(actions,'button','pool-nudge','‹');
    left.setAttribute('aria-label',t('Повернути ліворуч на пів градуса','Turn left by half a degree'));
    const angleLabel=el(actions,'output','pool-angle');
    const right=el(actions,'button','pool-nudge','›');
    right.setAttribute('aria-label',t('Повернути праворуч на пів градуса','Turn right by half a degree'));
    const shoot=el(actions,'button','pool-shoot',t('Удар','Shoot'));
    const drill=b.mode==='drill'?b.drill:null;
    const previous=drill&&active&&root.attempt?.frames?.length?
      decode(root.attempt.frames,b.balls.length):null;
    let compare=!!previous,review;
    if(previous){
      review=el(info,'button','pc-review',t('Слід','Trail'));
      review.setAttribute('aria-label',t('Слід попереднього удару','Previous shot trail'));
      review.setAttribute('aria-pressed','true');
      review.onclick=()=>{
        compare=!compare;
        review.setAttribute('aria-pressed',String(compare));paint();
      };
    }
    let result,timeline,progressBar,timeMark;
    if(drill&&!active){
      // Keep the table at its aiming position while a lesson switches to
      // replay and results. The player can read back the exact last stroke.
      if(last){
        const stats=el(controls,'div','pc-stroke');
        for(const [name,value] of [[t('Сила','Power'),last.power+'%'],
            [t('Кут','Angle'),(last.angle/10).toFixed(1)+'°'],
            [spinName,spinLabel(last.side||0,last.top||0)]]){
          const field=el(stats,'span','');
          el(field,'small','',name);el(field,'strong','',value);
        }
        timeline=el(controls,'div','pc-timeline');
        timeline.hidden=true;
        const track=el(timeline,'span','pc-track');
        progressBar=el(track,'span','pc-elapsed');
        timeMark=el(timeline,'span','pc-time');
      }
      result=el(controls,'div','pc-end');
      const stars='★'.repeat(drill.stars)+'☆'.repeat(3-drill.stars);
      el(result,'strong','pc-stars',stars);
      const retry=el(result,'button','pc-retry',t('Ще раз','Retry'));
      const next=el(result,'button','pc-next',t('Далі ›','Next ›'));
      next.hidden=!drill.stars||drill.level===30;
      retry.onclick=()=>root.startDrill?.(drill.level);
      next.onclick=()=>root.startDrill?.(drill.level+1);
      games.tapButtons?.(result);
      gauge.hidden=actions.hidden=true;
    }
    let elevation=cameraAngle,tilt=Math.sin(elevation*Math.PI/180),cy=Math.cos(elevation*Math.PI/180);
    const camera=el(info,'button','pc-camera',elevation+'°');
    camera.setAttribute('aria-label',t('Змінити ракурс столу','Change table angle'));
    camera.onclick=()=>{
      if(drag||aiming||force)return;
      if(!panel.hidden)closePad(false);
      elevation=elevation===70?46:70;
      cameraAngle=elevation;
      tilt=Math.sin(elevation*Math.PI/180);cy=Math.cos(elevation*Math.PI/180);
      camera.textContent=elevation+'°';
      back=null;layout();
    };
    const free=b.mode==='free',pyramid=free||b.mode==='pyramid',eight=b.mode==='eight',mouth=pyramid?12.5:14;
    const canSelect=free&&!!last&&mine;
    if(canSelect){
      canvas.setAttribute('aria-keyshortcuts','ArrowDown ArrowUp ArrowLeft ArrowRight Space Enter C');
      canvas.setAttribute('aria-label',t('Вільна піраміда. Обери биток дотиком або клавішею C. Стрілки для прицілу, пробіл для удару.',
        'Free pyramid. Tap a ball or press C to choose the cue ball. Arrow keys aim, Space shoots.'));
    }
    const stepAngle=drill?1:5;
    if(drill){
      left.setAttribute('aria-label',t('Ліворуч на 0,1°','Turn left 0.1°'));
      right.setAttribute('aria-label',t('Праворуч на 0,1°','Turn right 0.1°'));
      power.value=drill.chapter===1?60:75;
    }
    const onBlack=eight&&b.scores[s.me]===7;
    const nine=b.mode==='nine',lowest=b.balls.findIndex((ball,i)=>i&&ball);
    const heading=(dx,dz)=>(Math.round(Math.atan2(dx,-dz)/DEG)+3600)%3600;
    // The network board stays immutable. Only the local shot and the server
    // simulation put the selected ball in slot zero.
    let cue=0,rack,cx,cz,angle;
    function selectBall(index){
      cue=index;
      rack=b.balls.slice();
      [rack[0],rack[cue]]=[rack[cue],rack[0]];
      [cx,cz]=rack[0];
      const targets=rack.filter((p,i)=>p&&i&&(!nine||i===lowest)&&(!eight||(onBlack?i===8:i!==8&&Number(i>8)===s.me)));
      const nearest=!last&&eight?rack[1]:targets.sort((p,q)=>Math.hypot(p[0]-cx,p[1]-cz)-Math.hypot(q[0]-cx,q[1]-cz))[0];
      angle=nearest?heading(nearest[0]-cx,nearest[1]-cz):0;
    }
    selectBall(0);
    if(drill&&active&&root.attempt){
      const shot=root.attempt;
      angle=shot.angle;power.value=shot.power;side=shot.side||0;top=shot.top||0;
    }
    let wide=false,width=0,height=0,back,drag=null,force=null,sent=false;
    let animation=0,current=null,clock=0,begin=0,savedPower=power.value;
    const frames=last?decode(last.frames,b.balls.length):[];
    const rebounds=bankContacts(frames);
    const nearestPocket=([x,z])=>pockets.reduce((a,p)=>
      Math.hypot(x-a[0],z-a[1])<Math.hypot(x-p[0],z-p[1])?a:p);
    const drops=[];
    for(let i=1;i<frames.length;i++){
      const frame=frames[i];
      frames[i-1].balls.forEach((p,j)=>{
        if(p&&!frame.balls[j])drops.push({time:frame.time,point:nearestPocket(p)});
      });
    }
    const impacts=(last?.impacts||[]).map(([tick,x,z,speed])=>({
      time:tick/144,point:[x/10,z/10],strength:Math.min(1,Math.sqrt(speed/520))
    }));
    const pan=([x,z])=>wide?(210-z)/210:(x-120)/120;
    const idleText=()=>{
      if(sent)return t('Удар надіслано…','Shot sent…');
      if(drill){
        if(active)return t(...drill.objective);
        const prize=root.unlocked?t(' · Новий кий · ',' · New cue · ')+finishName(t,equipped):'';
        if(!drill.stars||prize)return t(...drill.result)+prize;
        const [x,z]=b.balls[0],gap=Math.hypot(x-drill.zone[0],z-drill.zone[1]);
        const distance=(gap/(2*R)).toFixed(1).replace('.',t(',','.'));
        return t(...drill.result)+' · '+distance+' ⌀';
      }
      if(nine)return active?(last?.foul?t('Фол · ','Foul · '):'')+t('Перший контакт · ','Hit first · ')+lowest:t('Дев’ятка в лузі','9 ball down');
      if(eight){
        if(!active)return last?.scratch?t('Биток разом із 8','Scratch on the 8'):
          last?.player!==b.winner?t('Передчасна вісімка','Early 8'):t('Чорна в лузі','8 ball down');
        const group=onBlack?t('Ціль · 8','Target · 8'):s.me?t('Смугасті · 9–15','Stripes · 9–15'):t('Суцільні · 1–7','Solids · 1–7');
        return (last?.scratch?t('Фол · ','Foul · '):'')+group;
      }
      if(free){
        if(!active)return t('Партію завершено','Game over');
        if(!last)return t('Розбий піраміду · до 8','Break the rack · first to 8');
        const result=last.foul?t('Без контакту · ','No contact · '):last.cuePotted?t('Своя в лузі · ','Cue ball scored · '):'';
        return result+(mine?t('Торкнися кулі, щоб вибрати биток','Tap any ball to select it'):t('Хід суперника','Opponent’s turn'));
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
      return t('Торкнися столу для прицілу, шкали для сили','Tap the table to aim, the bar for power');
    };
    function update(){
      const playing=!!current;
      if(!panel.hidden)closePad(false);
      message.textContent=playing?t('Удар у повторі','Shot replay'):idleText();
      if(result)result.hidden=playing;
      if(timeline)timeline.hidden=!playing;
      showTip(playing?last.side||0:side,playing?last.top||0:top);
      for(const control of [left,right,power,shoot,tip,softer,harder])control.disabled=!mine||playing||sent;
      softer.disabled||=+power.value<=1;
      harder.disabled||=+power.value>=100;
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
      circle(ctx,x,z,R,'#fffce522');
      ctx.strokeStyle='#fff7dfeb';ctx.lineWidth=1;ctx.stroke();
      circle(ctx,x,z,1.15,'#fffde8');
    }
    function line(x,z,xx,zz,stroke){
      ctx.beginPath();ctx.moveTo(x,z);ctx.lineTo(xx,zz);
      ctx.lineWidth=1.15;ctx.strokeStyle=stroke;ctx.stroke();
    }
    function halo(x,z,r,color){
      circle(ctx,x,z,r);
      ctx.strokeStyle=color;ctx.lineWidth=1.25;ctx.stroke();
    }
    function paintGoal(){
      const [x,z,r]=drill.zone,[px,pz]=drill.pocket;
      plane(1.6);
      ctx.save();
      const light=ctx.createRadialGradient(x,z,0,x,z,r);
      light.addColorStop(0,'#79ffbe77');light.addColorStop(.67,'#58ffb320');light.addColorStop(1,'#58ffb356');
      circle(ctx,x,z,r,light);
      ctx.setLineDash([3,2]);
      halo(x,z,r,'#88ffdfde');
      ctx.setLineDash([]);
      circle(ctx,x,z,r*.5,'#88ffdf31');
      halo(x,z,r*.5,'#b6ffebdf');
      circle(ctx,x,z,1.2,'#d0ffef');
      plane(7.5);
      ctx.shadowColor='#ffe2868a';ctx.shadowBlur=6;
      halo(px,pz,14.3,'#ffdc64');
      ctx.shadowBlur=0;
      const a=Math.atan2(210-pz,120-px);
      ctx.translate(px,pz);ctx.rotate(a);
      ctx.fillStyle='#ffe485';
      ctx.beginPath();ctx.moveTo(16,0);ctx.lineTo(23,-4);ctx.lineTo(22,0);ctx.lineTo(23,4);
      ctx.closePath();ctx.fill();ctx.restore();
    }
    // Only draw paths received in actual academy replays. On a retry the
    // player can change one variable while comparing the preceding run.
    function shotTrace(path){
      if(!path?.length)return;
      plane(9.4);
      ctx.save();
      ctx.lineCap='round';ctx.lineJoin='round';
      for(const index of [1,0]){
        ctx.beginPath();
        let prev=null;
        for(const frame of path){
          const p=frame.balls[index];
          if(!p)break;
          if(prev)ctx.lineTo(...p);else ctx.moveTo(...p);
          prev=p;
        }
        ctx.lineWidth=1.25;
        ctx.strokeStyle=index?'#ffd677a8':'#adf8ffb5';
        ctx.setLineDash(index?[2,3]:[5,3]);
        ctx.stroke();
      }
      const finish=path.at(-1).balls[0];
      if(finish){
        ctx.setLineDash([]);
        halo(...finish,R+1.7,'#adf8ffba');
        const [x,z]=drill.zone;
        if(Math.hypot(finish[0]-x,finish[1]-z)>R){
          ctx.setLineDash([1,3]);
          line(...finish,x,z,'#d0ffe9b3');
        }
      }
      ctx.restore();
    }
    function arrow(x,z,angle,color){
      ctx.save();ctx.translate(x,z);ctx.rotate(angle);
      ctx.lineWidth=1.8;ctx.strokeStyle=color;
      ctx.beginPath();ctx.moveTo(-3.8,-3.25);ctx.lineTo(0,0);ctx.lineTo(-3.8,3.25);ctx.stroke();
      ctx.restore();
    }
    function preview(path,color,isCue,incoming=false){
      const {x,y,points,stopped,pocket,banks}=path;
      const [u,v]=points[0], [a,b]=points.at(-1);
      if(!banks.length&&Math.hypot(x-u,y-v)<4)return;
      ctx.save();ctx.lineJoin='round';ctx.lineCap='round';
      ctx.beginPath();ctx.moveTo(u,v);
      for(let i=1;i<points.length;i++)ctx.lineTo(...points[i]);
      ctx.lineTo(x,y);
      ctx.strokeStyle='#07233387';ctx.lineWidth=3.1;ctx.stroke();
      ctx.strokeStyle=color;ctx.lineWidth=incoming?1.25:isCue?1.7:1.45;
      if(!isCue)ctx.setLineDash(incoming?[5,3.6]:[4.6,3.3]);
      ctx.stroke();ctx.setLineDash([]);
      // Small lights against the cushion connect the centre line to the
      // surface that the ball will touch. Leave the pocket mouths clear.
      for(const [px,py,axis,out] of banks){
        const sx=axis?0:out,sy=axis?out:0;
        const ex=px+sx*(R-1),ey=py+sy*(R-1);
        ctx.strokeStyle=color;ctx.lineWidth=2.7;
        ctx.beginPath();ctx.moveTo(ex-5*sy,ey-5*sx);ctx.lineTo(ex+5*sy,ey+5*sx);ctx.stroke();
        circle(ctx,px,py,3.6,'#062834');
        halo(px,py,3.6,color);
        circle(ctx,px,py,1.3,color);
      }
      if(Math.hypot(x-a,y-b)>27){
        const angle=Math.atan2(y-b,x-a);
        const back=incoming||pocket?Math.hypot(x-a,y-b)*.46:stopped?11:4;
        arrow(x-Math.cos(angle)*back,y-Math.sin(angle)*back,angle,color);
      }
      if(stopped){
        if(incoming)mark(x,y);
        else if(isCue){
          circle(ctx,x,y,R,'#7feefe63');
          halo(x,y,R,color);
          circle(ctx,x,y,2.2,'#042636');circle(ctx,x,y,1.3,'#ffffff');
        }else circle(ctx,x,y,2.15,color);
      }
      ctx.restore();
    }
    // Distance to the practice target, in ball diameters. Place the readout
    // in a clear margin only. Do not cover any part of a bank shot.
    function cueDistance(shot,{cue,object}){
      if(!cue.stopped||drill.chapter>3||shot.banks.length||cue.banks.length||object.banks.length)return;
      const [gx,gz,r]=drill.zone;
      const gap=Math.hypot(gx-cue.x,gz-cue.y);
      const label=t('До центру','To centre')+'  ≈ '+(gap/(2*R)).toFixed(1).replace('.',t(',','.'))+' ⌀';
      const safe=[...rack,[gx,gz],[shot.x,shot.y],[cue.x,cue.y],[object.x,object.y]]
        .filter(Boolean).map(p=>point(...p,9.4));
      const band=[height*.13,height*.87].find(y=>safe.every(p=>Math.abs(p[1]-y)>Math.max(26,r+12)));
      if(!band)return;
      ctx.save();ctx.setTransform(2,0,0,2,0,0);ctx.translate(width/2,band);
      ctx.beginPath();
      if(typeof ctx.roundRect==='function')ctx.roundRect(-62,-10,124,20,10);
      else ctx.rect(-62,-10,124,20);
      ctx.fillStyle='#031e30cb';ctx.fill();
      ctx.lineWidth=.65;ctx.strokeStyle=gap<=r?'#8bffcea1':'#aeedff52';ctx.stroke();
      ctx.fillStyle=gap<=r?'#8bffce':'#c7f8ff';
      ctx.font='650 9.4px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';
      ctx.fillText(label,0,.3);ctx.restore();
    }
    function guide(){
      const dx=Math.sin(angle*DEG),dz=-Math.cos(angle*DEG);
      const shot=shotGuide(rack,dx,dz,trace(rack,dx,dz,mouth),+power.value,side,top,mouth);
      plane(9.4);ctx.save();
      ctx.beginPath();ctx.rect(0,0,W,H);ctx.clip();
      if(shot.short!=null){
        const x=cx+dx*shot.short,z=cz+dz*shot.short;
        ctx.setLineDash([5,3.6]);
        line(cx,cz,x,z,'#ffd499');
        ctx.setLineDash([]);mark(x,z);
        ctx.restore();return;
      }
      const {hit,incoming,cue,object}=shot;
      const scratch=(cue||incoming).pocket;
      const illegal=nine&&hit!==b.balls[lowest];
      const color=illegal?'#ff806e':'#ffdb79';
      preview(incoming,incoming.pocket?'#ffab91':'#fff9e6',false,true);
      if(hit){
        mark(incoming.x,incoming.y);
        preview(object,color,false);
        preview(cue,scratch&&!free?'#ff806e':'#8ef4ff',true);
        halo(...hit,R+2.3,color);
      }
      ctx.restore();
      plane(7);
      if(!illegal&&object?.pocket)halo(...object.pocket,14.3,'#88ffd7');
      if(scratch)halo(...scratch,14.3,free&&hit?'#88ffd7':'#ff826c');
      if(drill&&cue)cueDistance(incoming,shot);
    }
    function stick(ball,a,distance){
      plane(9.4);ctx.save();
      ctx.translate(ball[0],ball[1]);ctx.rotate(a*DEG);
      const offset=current?last.side||0:side;
      ctx.translate(offset*.041,distance-(current?last.top||0:top)*.018);
      ctx.shadowColor='#021f20aa';ctx.shadowBlur=4;ctx.shadowOffsetX=3;ctx.shadowOffsetY=5;
      const maple=ctx.createLinearGradient(-3,0,3,0);
      for(const [k,c] of [[0,'#804824'],[.3,'#ebc586'],[.5,'#fff1c8'],[.8,'#d79b5c'],[1,'#72421e']])maple.addColorStop(k,c);
      ctx.fillStyle=maple;
      ctx.beginPath();ctx.moveTo(-1.75,2);ctx.lineTo(-3.65,169);
      ctx.lineTo(3.65,169);ctx.lineTo(1.75,2);ctx.closePath();ctx.fill();
      ctx.shadowColor='transparent';
      for(const [y,h,d,color] of [[0,2,1.82,'#8bdcec'],[2,6,1.86,'#f7efe1'],[8,1,1.86,'#2c1b18'],
        [67,5,2.6,'#211931'],[72,1.4,2.6,'#f8d58a'],[80,90,3.25,finishes[equipped]],[84,1,3.25,'#ffe0a8'],[91,1,3.25,'#ffe0a8']]){
        ctx.fillStyle=color;ctx.fillRect(-d,y,d*2,h);
      }
      if(equipped){
        for(let i=0;i<3;i++){
          const y=46+i*8;
          ctx.fillStyle=finishes[equipped];ctx.beginPath();
          ctx.moveTo(0,y-6);ctx.lineTo(1.8,y);ctx.lineTo(0,y+3);ctx.lineTo(-1.8,y);ctx.fill();
          circle(ctx,0,y,.73,'#fff2b9');
        }
      }
      ctx.restore();
    }
    function paint(){
      if(!back)return;
      const balls=current?.balls||rack;
      ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,width,height);
      ctx.drawImage(back,0,0,width,height);
      if(drill){
        paintGoal();
        if(!current)shotTrace(active?(compare?previous:null):frames);
      }
      if(current&&!reduced.matches){
        // Contact glints follow recorded rail positions rather than the cue.
        plane(5.8);
        for(const {point,time,strength} of rebounds){
          const life=(clock-time)/.155;
          if(life<0||life>=1)continue;
          const [x,z]=point,r=7+life*9;
          const glow=ctx.createRadialGradient(x,z,0,x,z,r);
          glow.addColorStop(0,'#ffecb1');glow.addColorStop(1,'#ffffe800');
          ctx.save();ctx.globalAlpha=(.31+.58*strength)*(1-life);
          circle(ctx,x,z,r,glow);ctx.restore();
        }
        plane(9.4);
        for(const {point:[x,z],time,strength} of impacts){
          const life=(clock-time)/.14;
          if(life<0||life>=1)continue;
          ctx.save();ctx.globalAlpha=(.36+.64*strength)*(1-life)**2;
          ctx.shadowColor='#ffbf46';ctx.shadowBlur=7;
          circle(ctx,x,z,2.5*(1-life),'#fffbda');
          halo(x,z,2.5+life*(9+strength*8),'#fcf0c1');
          ctx.restore();
        }
      }
      plane(1.5);
      for(const [i,p] of balls.entries())if(p){
        ctx.globalAlpha=current?.scale[i]??1;
        const shadow=ctx.createRadialGradient(p[0]+1,p[1]+1,1.5,p[0]+2.5,p[1]+2.5,13.5);
        shadow.addColorStop(0,'#001017ff');shadow.addColorStop(.4,'#00111ba6');
        shadow.addColorStop(.73,'#00141250');shadow.addColorStop(1,'#00141900');
        circle(ctx,p[0]+2.5,p[1]+2.5,13.5,shadow);
      }
      ctx.globalAlpha=1;
      if(!current&&mine&&!sent){
        stick(balls[0],angle,R+3+power.value*.19);
        // The reflected path can run back under the shaft. Keep it legible.
        guide();
      }
      if(current&&clock<0)stick(balls[0],last.angle,R+(1-(1+clock/.17)**2)*last.power*.28);
      if(current&&clock>0&&!reduced.matches){
        // Reconstruct the last 58 ms of travel. Use replay keyframes so the
        // wake follows a bank rather than cutting straight through its corner.
        plane(9.4);ctx.save();ctx.lineCap='round';
        for(let j=0;j<balls.length;j++)if(balls[j]){
          let [x,z]=balls[j],time=clock;
          for(let k=current.frame;k>=0&&clock-time<.058;k--){
            const f=frames[k],p=f.balls[j];
            if(!p||Math.hypot(x-p[0],z-p[1])<.01)break;
            const blend=Math.min(1,(.058-clock+time)/(time-f.time));
            const a=x+(p[0]-x)*blend,b=z+(p[1]-z)*blend;
            const trail=ctx.createLinearGradient(x,z,a,b);
            const shade=j?'#ffde83':'#a7faff';
            trail.addColorStop(0,shade+(clock===time?'bd':'61'));
            trail.addColorStop(1,shade+(clock-f.time>=.058?'00':'61'));
            ctx.beginPath();ctx.moveTo(x,z);ctx.lineTo(a,b);ctx.lineWidth=2.6;ctx.strokeStyle=trail;ctx.stroke();
            x=a;z=b;time=f.time;
          }
        }
        ctx.restore();
      }
      ctx.setTransform(2,0,0,2,0,0);
      const order=balls.map((p,i)=>p&&[...point(...p,9.4),i]).filter(Boolean).sort((a,b)=>a[1]-b[1]);
      for(const [x,y,i] of order){
        const radius=R*(current?.scale[i]??1);
        if(radius<=0)continue;
        const pose=current?.spin[i]||upright;
        const rolling=pose!==upright;
        const texture=free?sphere(0):pyramid?sphere(i?0:3):i>8&&rolling?band(i,pose,wide):sphere(i);
        if(free&&!i&&(current||mine)){
          ctx.save();
          ctx.lineWidth=1.35;ctx.strokeStyle='#ffdf81';
          ctx.shadowColor='#ffcf68';ctx.shadowBlur=6;
          circle(ctx,x,y,radius*1.27);ctx.stroke();
          ctx.restore();
        }
        ctx.drawImage(texture,x-radius,y-radius,2*radius,2*radius);
        if(!i&&drill){
          // A tiny reference mark on each side of the practice cue ball
          // shows the rolling direction. Project it with the number normals.
          for(const a of [0,3]){
            const face=Math.abs(pose[a+2]);
            if(face<.18)continue;
            const u=wide?-pose[a+1]:pose[a],v=wide?pose[a]:pose[a+1];
            const offset=Math.sign(pose[a+2])*radius*.93;
            ctx.save();ctx.translate(x+u*offset,y+v*offset);
            ctx.rotate(Math.atan2(v,u));
            ctx.scale(face,1);circle(ctx,0,0,radius*.145,'#b5272b');
            ctx.restore();
          }
        }
        if(!i||free)continue;
        const face=Math.abs(pose[2]);
        if(face<.22)continue;
        const u=wide?-pose[1]:pose[0],v=wide?pose[0]:pose[1];
        const offset=Math.sign(pose[2])*radius*.79;
        const angle=Math.atan2(v,u);
        ctx.save();
        ctx.translate(x+u*offset,y+v*offset+.35);
        ctx.rotate(angle);
        ctx.scale(face*radius/R,radius/R);
        ctx.rotate(-angle);
        circle(ctx,0,0,3.76,'#fff9e9e8');
        ctx.fillStyle='#211934';ctx.textAlign='center';ctx.textBaseline='middle';
        ctx.font='800 5.9px system-ui';ctx.fillText(i,0,.12);
        ctx.restore();
      }
      if(drag?.pull&&!current&&!sent)pullMeter();
    }

    // Screen-space feedback shares the release threshold with end().
    function pullMeter(){
      const [x,y]=point(cx,cz,9.4), armed=drag.armed;
      const level=armed?+power.value:0;
      const ink=!armed?'#ffad96':level>85?'#ffcb74':'#85ffdf';
      const bx=Math.max(22,Math.min(width-22,x));
      const by=y<48?y+32:y-32;
      ctx.save();
      ctx.lineCap='round';
      circle(ctx,x,y,14);
      ctx.strokeStyle='#081d29cc';ctx.lineWidth=4;ctx.stroke();
      ctx.beginPath();
      ctx.arc(x,y,14,-Math.PI/2,Math.PI*(level/50-.5),false);
      ctx.strokeStyle=ink;ctx.lineWidth=2.5;ctx.stroke();
      ctx.beginPath();ctx.moveTo(bx-12,by);ctx.lineTo(bx+12,by);
      ctx.lineWidth=18;ctx.strokeStyle='#071a25f5';ctx.stroke();
      ctx.fillStyle=ink;ctx.textAlign='center';ctx.textBaseline='middle';
      ctx.font='800 11px system-ui';ctx.fillText(armed?level+'%':'×',bx,by);
      ctx.restore();
    }

    let boundsKey="";
    function layout(){
      if(!root.isConnected){resize.disconnect();return;}
      const size=root.clientWidth+"x"+root.clientHeight;
      if(boundsKey&&boundsKey!==size){
        if(drag){if(cue!==drag.cue)selectBall(drag.cue);angle=drag.angle;power.value=drag.power;drag=null;update();}
        if(aiming){position(aiming.side,aiming.top);aiming=null;}
        if(force){power.value=force.old;force=null;update();}
      }
      boundsKey=size;
      const sidePanel=root.clientWidth>root.clientHeight*1.17;
      root.classList.toggle('pool-wide',sidePanel);
      if(!deck.clientWidth||!deck.clientHeight)return;
      // A video above the table can leave a wide playing area on a portrait
      // phone. Turn the cloth independently and keep the controls below it.
      const next=sidePanel||deck.clientWidth>deck.clientHeight*1.12;
      if(!back||next!==wide){
        wide=next;width=wide?464:284;
        height=elevation===70?(wide?278:446):(wide?222:346);
        canvas.width=width*2;canvas.height=height*2;
        back=table(width,height,wide,tilt,free?'pyramid':b.mode,elevation);
      }
      const ratio=Math.min(deck.clientWidth/width,deck.clientHeight/height);
      canvas.style.width=ratio*width+'px';canvas.style.height=ratio*height+'px';
      paint();
    }
    const resize=new ResizeObserver(layout);
    resize.observe(root);resize.observe(deck);
    layout();

    function stop(){
      cancelAnimationFrame(animation);
      root.sport?.replaying(false);
      current=null;
      power.value=savedPower;
      update();paint();
    }
    function play(){
      if(frames.length<2||sent||force||drag)return;
      if(current){stop();return;}
      if(!panel.hidden)closePad(false);
      savedPower=power.value;
      power.value=last.power;
      begin=performance.now();
      const pace=root.sport?.clock(begin);
      root.sport?.replaying(true);
      let before=-1,contact=false;
      function step(now){
        if(!root.isConnected||!root.contains(canvas)){resize.disconnect();return;}
        clock=(pace?pace.elapsed(now):now-begin)/1000-.17;
        if(document.hidden){stop();return;}
        if(before<0&&clock>=0)root.sound?.('strike',.3+.7*last.power/100,pan(frames[0].balls[0]));
        for(const bank of rebounds)if(before<bank.time&&clock>=bank.time)
          root.sound?.('rail',bank.strength,pan(bank.point));
        for(const hit of impacts)if(before<hit.time&&clock>=hit.time)
          root.sound?.('bump',hit.strength,pan(hit.point));
        for(const drop of drops)if(before<drop.time&&clock>=drop.time)
          root.sound?.(last.scratch||last.foul||drill&&!drill.stars?'miss':'goal',.8,pan(drop.point));
        if(clock>=frames.at(-1).time){stop();return;}
        before=clock;
        const time=Math.max(0,clock);
        if(timeline){
          const duration=frames.at(-1).time;
          progressBar.style.transform='scaleX('+(time/duration)+')';
          timeMark.textContent=time.toFixed(1)+' / '+duration.toFixed(1)+t(' с',' s');
        }
        const i=Math.max(1,frames.findIndex(f=>f.time>=time));
        const from=frames[i-1],to=frames[i];
        const k=Math.max(0,(time-from.time)/(to.time-from.time));
        const balls=[],spin=[],scale=[];
        for(let j=0;j<from.balls.length;j++){
          const a=from.balls[j],b=to.balls[j];
          if(!a){balls.push(null);continue;}
          const end=b||nearestPocket(a);
          balls.push([a[0]+(end[0]-a[0])*k,a[1]+(end[1]-a[1])*k]);
          spin[j]=roll(from.spin[j],(end[0]-a[0])*k,(end[1]-a[1])*k);
          // A sparse keyframe can start well outside the pocket. Drop
          // below the cloth only as the ball crosses the leather lip.
          const depth=b?0:Math.max(0,1-(1-k)*Math.hypot(a[0]-end[0],a[1]-end[1])/mouth);
          scale[j]=1-depth*depth;
          if(!last.impacts&&j>0&&spin[j]!==upright&&!contact&&clock>=0){
            contact=true;root.sound?.('bump',.7,pan(a));
          }
        }
        const start=!current;
        current={balls,spin,scale,frame:i-1};
        if(start)update();
        paint();
        animation=requestAnimationFrame(step);
      }
      step(begin);
    }
    replay.onclick=play;
    const ready=()=>mine&&!current&&!sent&&panel.hidden;
    function aim(a){
      if(!ready()||force)return;
      angle=(a+3600)%3600;update();paint();
    }
    async function hit(){
      if(!ready()||drag||force)return;
      sent=true;update();
      try{
        const move={angle,power:+power.value};
        if(canSelect)move.cue=cue;
        if(side||top)Object.assign(move,{side,top});
        await send(move);
      }finally{
        // A failed network request may leave this stage mounted for a retry.
        if(root.isConnected){sent=false;update();}
      }
    }
    shoot.onclick=hit;
    left.onclick=()=>aim(angle-stepAngle);
    right.onclick=()=>aim(angle+stepAngle);
    power.oninput=()=>{update();paint();};
    function setForce(v){
      power.value=Math.round(Math.min(100,Math.max(1,v)));
      power.oninput();
    }
    softer.onclick=()=>{if(ready()&&!force&&!drag)setForce(+power.value-1);};
    harder.onclick=()=>{if(ready()&&!force&&!drag)setForce(+power.value+1);};
    // The bar serves both hands. Tapping sets only power. A short upward
    // cue stroke here uses travel, never dwell time, and keeps the aim.
    function adjustForce(e){
      if(e.pointerId!==force?.id)return;
      const r=power.getBoundingClientRect();
      const up=force.y-e.clientY;
      force.shoot=up>=28&&up>Math.abs(e.clientX-force.x)*1.6;
      const ratio=(e.clientX-r.left-10)/Math.max(1,r.width-20);
      setForce(force.shoot?(up-18)*1.25:1+ratio*99);
    }
    power.onpointerdown=e=>{
      if(!ready()||!e.isPrimary||e.button!==0||drag||force)return;
      e.preventDefault();
      force={id:e.pointerId,x:e.clientX,y:e.clientY,old:power.value};
      power.setPointerCapture(e.pointerId);adjustForce(e);
    };
    power.onpointermove=adjustForce;
    power.onpointerup=e=>{
      if(e.pointerId!==force?.id)return;
      adjustForce(e);
      const shootNow=force.shoot;
      force=null;
      if(shootNow)hit();
    };
    power.onpointercancel=power.onlostpointercapture=e=>{
      if(e.pointerId!==force?.id)return;
      const old=force.old;force=null;setForce(old);
    };
    canvas.onkeydown=e=>{
      if(!ready())return;
      const amount=e.shiftKey?50:stepAngle;
      switch(e.key){
        case 'C':case 'c':
          if(!canSelect||drag)return;
          for(let i=1;i<b.balls.length;i++){
            const candidate=(cue+i)%b.balls.length;
            if(b.balls[candidate]){selectBall(candidate);update();paint();break;}
          }
          break;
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
      if(drag.pull){
        drag.armed=Math.hypot(e.clientX-drag.x,e.clientY-drag.y)>=14&&d>=19;
        if(!drag.armed){
          power.value=drag.power;aim(drag.selectedAngle);return;
        }
      }
      if(d<4)return;
      if(drag.pull){
        power.value=Math.min(100,Math.max(1,Math.round((d-4)*1.3)));
        aim(heading(-x,-z));
      }else aim(heading(x,z));
    }
    canvas.onpointerdown=e=>{
      if(!panel.hidden){closePad();return;}
      if(!ready()||!e.isPrimary||e.button!==0||drag||force)return;
      const [dx,dz]=vector(e),oldCue=cue,oldAngle=angle;
      if(canSelect){
        let index=cue,best=13;
        b.balls.forEach((p,i)=>{
          if(!p)return;
          const distance=Math.hypot(p[0]-cx-dx,p[1]-cz-dz);
          if(distance<best){best=distance;index=i;}
        });
        if(index!==cue){selectBall(index);update();paint();}
      }
      const pull=Math.hypot(...vector(e))<18;
      drag={id:e.pointerId,pull,x:e.clientX,y:e.clientY,cue:oldCue,angle:oldAngle,selectedAngle:angle,power:power.value};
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
      if(!cancel&&p.armed){
        paint();
        hit();return;
      }
      if(cancel&&cue!==p.cue)selectBall(p.cue);
      power.value=p.power;aim(cancel?p.angle:p.selectedAngle);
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

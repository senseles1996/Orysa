// Two people play asynchronously. Each serve, bank, bounce and miss is replayed
// from one server snapshot. A frame or a replay never submits a game action.
(() => {
  'use strict';
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const steel={metal:.66,rough:.24}, varnish={round:.02,edge:true,metal:.22,rough:.28};
  const ice='#63fff2', pink='#ff5e85', carbon='#10172e', satin='#a3b4db';
  function add(parent,tag,cls,label=''){
    const el=document.createElement(tag);
    if(tag==='button')el.type='button';
    el.className=cls;el.textContent=label;parent.append(el);
    return el;
  }

  function hockeyTable(w){
    w.box(0,-.47,0,6.65,.62,11.46,'#172543',{round:.13,edge:true,metal:.7});
    w.box(0,-.24,0,6.50,.16,11.27,satin,steel);
    w.box(0,-.10,0,6.44,.18,11.22,'#121d3e',varnish);
    w.box(0,-.026,0,6,.045,10.80,'#123252');
    for(const side of [-1,1]){
      const color=side>0?ice:pink;
      w.box(side*3.14,.038,0,.28,.31,11.14,carbon,steel);
      w.box(side*3.14,.19,0,.23,.04,11.04,'#485d82');
      w.box(side*3.20,.22,0,.06,.034,10.92,satin);
      for(const z of [-2.77,2.77]){
        w.box(side*3.06,.222,z,.066,.032,5.35,z>0?ice:pink);
        for(let i=-1;i<=1;i++)
          w.box(side*3.16,.235,z+i*.21,.22,.03,.096,z>0?ice:pink,{ry:side*27});
      }
      for(const wing of [-1,1]){
        w.box(wing*2.19,.038,side*5.54,2.08,.31,.28,carbon,steel);
        w.box(wing*2.19,.204,side*5.54,2.08,.043,.135,color);
        w.cylinder(wing*1.225,.112,side*5.43,.14,.32,satin,steel);
        w.cylinder(wing*1.225,.28,side*5.43,.083,.03,color);
        w.cylinder(wing*3.11,.118,side*5.48,.18,.29,'#7087ab',steel);
        w.cylinder(wing*3.11,.274,side*5.48,.081,.03,carbon);
        w.box(wing*3.11,.296,side*5.48,.107,.012,.021,satin,{ry:wing*side*42});
        // Flush fasteners sit outside the striking surface.
        for(const z of [.56,4.98]){
          w.cylinder(wing*3.155,.22,side*z,.065,.052,'#8096b5',steel);
          w.cylinder(wing*3.155,.25,side*z,.032,.014,carbon);
        }
      }
      w.box(0,-.047,side*5.64,2.28,.061,.54,'#050815');
      for(let i=-5;i<=5;i++)w.box(i*.184,-.01,side*5.65,.035,.038,.31,'#4e5a75',steel);
      w.box(0,.006,side*5.89,2.38,.153,.12,color);
      for(const x of [-2.29,2.29]){
        w.box(x,-.456,side*5.72,1.62,.3,.062,'#354369',varnish);
        w.box(x,-.453,side*5.76,1.54,.177,.042,carbon);
        for(let i=-3;i<=3;i++)w.box(x+.183*i,-.45,side*5.784,.115,.05,.02,color);
      }
    }
  }

  function tennisTable(w){
    // Competition blue halves with birch core, protective edging and steel frame.
    for(const side of [-1,1]){
      const z=side*2.71;
      w.box(0,-.355,z,6.02,.39,5.40,carbon,varnish);
      w.box(0,-.151,z,6.04,.09,5.40,'#c69562');
      w.box(0,-.059,z,6.08,.111,5.4,'#0b3977',varnish);
      w.box(0,0,z,.029,.016,5.3,'#d9faff');
      w.box(0,.002,side*5.31,5.95,.016,.075,'#f4ffff');
      // Brushed aluminium edge protectors and a recessed front apron.
      w.box(0,-.372,side*5.416,3.74,.18,.016,'#21365d',steel);
      for(const wing of [-1,1]){
        w.box(wing*2.94,0,z,.074,.016,5.32,'#dcf8ff');
        w.box(wing*2.54,-.97,side*4.84,.21,1.37,.21,'#334572',steel);
        w.box(wing*2.54,-1.71,side*4.84,.33,.16,.33,'#151625',varnish);
        w.box(wing*2.58,-.42,side*5.411,.57,.087,.027,'#76baff');
        w.box(wing*2.93,-.285,side*5.421,.18,.42,.042,satin,varnish);
        w.cylinder(wing*2.93,-.30,side*5.45,.039,.018,carbon,{rx:90});
        w.box(wing*1.78,-.96,side*4.84,1.67,.09,.12,'#496186',{rz:wing*-32});
        w.cylinder(wing*2.54,-.94,side*4.95,.06,.037,'#adc6de',{rx:90});
      }
    }
    for(const x of [-3.16,3.16]){
      w.box(x,.12,0,.146,1.04,.15,'#112041',steel);
      w.box(x,.68,0,.158,.065,.152,'#abccdf');
      w.box(x*.966,-.29,0,.41,.15,.31,'#91a6c9',steel);
      w.cylinder(x,.29,0,.094,.24,'#40649b',steel);
      w.cylinder(x,.29,.096,.06,.09,'#ccdeef',{rx:90,...steel});
      w.box(x*.985,.019,0,.31,.063,.31,'#15213c',steel);
      w.box(x*.995,-.49,0,.18,.29,.14,'#192649',varnish);
    }
    w.box(0,.315,0,6.19,.55,.024,'#0c1733');
    w.box(0,.613,0,6.34,.057,.055,'#efffff');
  }

  function mallet(w,x,z,side,lift){
    const color=side>0?ice:pink, edge=side>0?'#047590':'#9f1746';
    w.cylinder(x,lift+.078,z,.51,.14,carbon,steel);
    w.cylinder(x,lift+.164,z,.515,.05,color);
    w.cylinder(x,lift+.232,z,.49,.099,edge,steel);
    w.cylinder(x,lift+.302,z,.441,.05,color,steel);
    w.cylinder(x,lift+.331,z,.357,.018,edge);
    w.cylinder(x,lift+.44,z,.196,.32,carbon);
    w.ellipsoid(x,lift+.588,z,.256,.113,.256,color,steel);
    w.cylinder(x,lift+.69,z,.119,.02,edge);
    w.cylinder(x,lift+.704,z,.071,.012,carbon);
    w.cylinder(x,lift+.716,z,.031,.012,satin,steel);
  }
  function paddle(w,x,z,side,sweep,grip){
    const angle=grip*(51-sweep*11),a=angle*Math.PI/180;
    const y=.87+.22*sweep;
    const bat=(d,r,h,color)=>w.cylinder(x,y,z+d*side,r,h,color,{rx:80*side,rz:angle});
    const handle=(d,len,rad,color)=>{
      w.cylinder(x+d*Math.sin(a),y-d*Math.cos(a),z,rad,len,color,{rz:angle});
    };
    handle(.86,.93,.151,'#c79556');
    handle(.895,.762,.159,'#19233d');
    handle(.642,.063,.162,'#c8996e');
    for(let i=0;i<4;i++)handle(.784+i*.091,.025,.162,'#735335');
    handle(1.18,.043,.166,'#f5ca87');
    handle(1.284,.073,.177,side>0?ice:pink);
    bat(0,.586,.153,'#fad18c');
    bat(-.091,.574,.047,'#151a2d');
    bat(.084,.571,.044,side>0?'#eb2650':'#252942');
    bat(.113,.486,.012,side>0?'#e32349':'#283356');
  }

  // Transparent moving objects are rendered separately. Only the small moving
  // layer changes during a rally. The table and markings are baked on resize.
  function surface(host,hockey,live=false){
    const canvas=add(host,'canvas','rally-table');
    canvas.setAttribute('aria-hidden','true');
    const ctx=canvas.getContext('2d');
    const perspective=.215, shift=.04;
    const sprites=new Map();
    let width,height,base,parts,w,k,angle;
    function make(density,shadows){
      const target=document.createElement('canvas');
      const scene=window.Orysa3D.scene(target,{pixelWidth:width,pixelHeight:height,
        density,minDensity:density,width:width/k,elevation:angle,yaw:0,shadows});
      return [target,scene];
    }
    function xy(x,y,z){
      const rad=angle*Math.PI/180;
      return [width/2+k*x,height/2+k*(Math.sin(rad)*z-Math.cos(rad)*y)];
    }
    function line(c,color,size,...points){
      c.beginPath();c.strokeStyle=color;c.lineWidth=size;
      points.forEach(([x,y])=>c.lineTo(x,y));c.stroke();
    }
    function disc(c,x,y,rx,ry,col){
      c.fillStyle=col;c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fill();
    }
    function glow(c,x,y,rx,ry,col){
      c.save();c.translate(x,y);c.scale(rx,ry);
      const gradient=c.createRadialGradient(0,0,0,0,0,1);
      gradient.addColorStop(0,col);gradient.addColorStop(1,col.slice(0,7)+'00');
      c.fillStyle=gradient;c.fillRect(-1,-1,2,2);c.restore();
    }
    function details(c){
      const [cx,cy]=xy(0,0,0), vertical=Math.sin(angle*Math.PI/180);
      // Bake the long softbox reflection and cushion shadows once. Keeping
      // them beneath all lines preserves the contrast of the playing area.
      const skim=c.createLinearGradient(...xy(-3,0,-4.2),...xy(3,0,.25));
      for(const [p,alpha] of [[0,0],[.18,.04],[.19,.1],[.39,.075],[.46,.025],[1,0]])
        skim.addColorStop(p,'rgba(173,224,255,'+alpha+')');
      c.fillStyle=skim;
      c.fillRect(cx-2.91*k,cy-5.25*k*vertical,5.82*k,10.5*k*vertical);
      for(const dir of [-1,1]){
        const edge=hockey?3:2.89;
        const shade=c.createLinearGradient(cx+dir*edge*k,0,cx+dir*(edge-.67)*k,0);
        shade.addColorStop(0,hockey?'#010b23a8':'#08183c42');
        shade.addColorStop(.24,hockey?'#010b2359':'#08183c25');
        shade.addColorStop(1,'#010b2300');
        c.fillStyle=shade;
        c.fillRect(cx+dir*edge*k,cy-5.25*k*vertical,-dir*.67*k,10.5*k*vertical);
      }
      if(hockey){
        const ring=(x,z,r,col)=>{
          c.strokeStyle=col;c.lineWidth=k*.035;
          c.beginPath();c.ellipse(...xy(x,0,z),k*r,k*r*vertical,0,0,Math.PI*2);c.stroke();
        };
        for(const side of [-1,1]){
          const tone=side>0?ice:pink;
          const [x1,y1]=xy(-2.99,0,side*5.37);
          const shade=c.createLinearGradient(cx,y1,cx,cy);
          shade.addColorStop(0,tone+'45');shade.addColorStop(1,'#080e3300');
          c.fillStyle=shade;c.fillRect(x1,y1,5.98*k,cy-y1);
          line(c,tone+'a2',k*.028,xy(-2.97,0,side*2.61),xy(2.97,0,side*2.61));
          for(const x of [-1.84,1.84]){
            ring(x,side*3.47,.509,tone+'8a');
            disc(c,...xy(x,0,side*3.47),.08*k,.08*k*vertical,tone);
            for(const dir of [-1,1]){
              line(c,tone+'cc',k*.025,xy(x+.42*dir,0,side*3.47),xy(x+.59*dir,0,side*3.47));
              line(c,tone+'cc',k*.025,xy(x,0,side*3.47+.42*dir),xy(x,0,side*3.47+.59*dir));
            }
          }
          c.strokeStyle=tone;c.lineWidth=k*.041;
          c.beginPath();
          c.ellipse(...xy(0,0,side*5.36),1.32*k,1.32*k*vertical,0,side>0?Math.PI:0,side>0?2*Math.PI:Math.PI);
          c.stroke();
          glow(c,...xy(0,0,side*5.55),2.4*k,.65*k,tone+'5a');
          for(const x of [-3.07,3.07])
            glow(c,...xy(x,.21,side*2.71),.41*k,3.4*k*vertical,tone+'47');
        }
        for(let i=-15;i<=15;i++)for(let j=-27;j<=27;j++)
          disc(c,...xy(i*.188,0,j*.191),.014*k,.014*k*vertical,'#b8fff83a');
        line(c,'#8fcdff94',.035*k,xy(-2.95,0,0),xy(2.95,0,0));
        ring(0,0,1.14,'#b9f2ffac');ring(0,0,1.03,'#9adeed61');
        for(let i=0;i<24;i++){
          const theta=i*Math.PI/12, dx=Math.cos(theta), dz=Math.sin(theta);
          const r=i%3?1.22:1.29;
          line(c,i%3?'#a0cce161':'#cdf3ff9c',k*.022,xy(1.18*dx,0,1.18*dz),xy(r*dx,0,r*dz));
        }
        for(const x of [-.239,.239])ring(x,0,.423,'#c6f7ffce');
      }else{
        for(const sign of [-1,1]){
          c.save();
          c.beginPath();c.rect(cx-2.97*k,cy,5.94*k,5.35*k*vertical*sign);c.clip();
          glow(c,...xy(-1.4,0,sign*2.86),4.75*k,3.7*k*vertical,'#45b6ff5d');
          glow(c,...xy(2.24,0,sign*4.2),4.65*k,4.3*k*vertical,'#07145955');
          // The satin finish catches two banks of overhead strip lights.
          // Cache the coating with the table, never with the moving ball.
          for(const wing of [-1,1]){
            const [x,y]=xy(wing*2.03,0,sign*3.91);
            c.save();c.translate(x,y);c.rotate(-.24);
            const gloss=c.createLinearGradient(-.56*k,0,.56*k,0);
            for(const [u,alpha] of [[0,0],[.25,.025],[.33,.08],[.65,.046],[1,0]])
              gloss.addColorStop(u,'rgba(163,222,255,'+alpha+')');
            c.fillStyle=gloss;
            c.fillRect(-.56*k,-3.6*k*vertical,1.12*k,7.2*k*vertical);
            c.restore();
          }
          // White paint crosses the centre of each blue board. Preserve a
          // fine hairline even at fractional device scales.
          line(c,'#d4eeff91',Math.max(.7,k*.024),xy(0,0,sign*.08),xy(0,0,sign*5.29));
          c.restore();
          glow(c,...xy(2.54*sign,-1.82,4.84),.94*k,.23*k,'#03071fbc');
          // A narrow cast shadow on each half beneath the tension posts.
          glow(c,...xy(3.1*sign,0,.11),.29*k,.47*k*vertical,'#0208259c');
        }
        const net='#a9c5d450';
        for(let i=1;i<=6;i++)line(c,net,.48,xy(-3.08,.076*i,0),xy(3.08,.076*i,0));
        for(let i=-34;i<=34;i++)line(c,net,.48,xy(i*.089,.05,0),xy(i*.089,.57,0));
        const shade=c.createLinearGradient(0,cy,0,cy+.43*k);
        shade.addColorStop(0,'#01082377');shade.addColorStop(1,'#04092300');
        c.fillStyle=shade;c.fillRect(cx-3*k,cy,6*k,.43*k);
      }
    }
    function size(cssWidth=host.clientWidth,cssHeight=host.clientHeight){
      width=cssWidth;height=cssHeight;
      if(width<2||height<2)return false;
      const ratio=height/width;
      angle=clamp(Math.asin(clamp((ratio*7.48-1.45)/12,0,1))*180/Math.PI,27,hockey?65:54);
      const a=angle*Math.PI/180;
      k=Math.min(width/7.48,height/(12*Math.sin(a)+2.6*Math.cos(a)+.4));
      // Project the entire depth-tested scene, including painted court
      // markings and the shot guide, through a common vanishing point.
      canvas.style.transform='translateY('+(-shift*100)+'%) matrix3d(1,0,0,0,0,1,0,'+
        (-perspective/height)+',0,0,1,0,0,0,0,1)';
      let table;
      [base,table]=make(2,true);
      sprites.clear();
      if(!live)[parts,w]=make(1.55,false);
      if(!table||(!live&&!w))return false;
      (hockey?hockeyTable:tennisTable)(table);
      table.draw();
      const bg=base.getContext('2d');
      bg.setTransform(base.width/width,0,0,base.height/height,0,0);
      details(bg);
      canvas.width=base.width;canvas.height=base.height;
      ctx.setTransform(base.width/width,0,0,base.height/height,0,0);
      return true;
    }

    // The orthographic camera makes a translated 3D mesh identical at any
    // point on the court. Bake its few poses into small transparent canvases
    // for continuous play instead of clearing a full-screen depth buffer.
    function piece(key,d,x,y,z,build){
      if(!live){build(w,x,y,z);return;}
      let sprite=sprites.get(key);
      if(!sprite){
        sprite=document.createElement('canvas');
        const n=clamp(Math.ceil(d*k*canvas.width/width),24,224);
        const model=window.Orysa3D.scene(sprite,{width:d,elevation:angle,yaw:0,
          pixelWidth:n,pixelHeight:n,density:1,shadows:false});
        build(model,0,0,0);
        model.draw();sprites.set(key,sprite);
      }
      const [u,v]=xy(x,y,z),side=k*d;
      ctx.drawImage(sprite,u-side/2,v-side/2,side,side);
    }

    function paint(frame){
      if(!base||(!live&&!w))return;
      ctx.clearRect(0,0,width,height);
      ctx.drawImage(base,0,0,width,height);
      const {players,ball,guide,tail,flash,focus,twist}=frame;
      const [x,z,h]=ball;
      if(guide){
        ctx.save();
        const route=guide.map(([x,z,h])=>xy(x,h,z));
        ctx.setLineDash([2.5,5]);ctx.lineCap='round';
        line(ctx,'#1321469d',3.6,...route);
        line(ctx,'#fff1b9',1.95,...route);
        ctx.restore();
        const [gx,gz,gh]=guide.at(-1);
        for(const r of [.24,.125]){
          ctx.beginPath();ctx.arc(...xy(gx,gh,gz),k*r,0,Math.PI*2);
          ctx.lineWidth=1.6;ctx.strokeStyle='#fff29f';ctx.stroke();
        }
      }
      for(let i=0;i<tail.length;i++){
        const [tx,tz,th]=tail[i];
        const r=(i+1)*k*.012;
        disc(ctx,...xy(tx,th,tz),r,r,hockey?'#ffe49d5e':'#ffe7a67d');
      }
      if(flash){
        const [fx,fz,life,fy=0,kind]=flash;
        const ground=kind==='bump'&&!hockey;
        const [u,v]=xy(fx,ground?0:fy,fz),r=k*(.19+.46*life);
        // Locate the wave on the receiving surface. A table bounce is
        // foreshortened, a racket strike sits above the cloth.
        ctx.save();ctx.globalAlpha=1-life;
        if(kind==='bump'&&hockey){
          const rail=Math.abs(fx)>2.71;
          glow(ctx,u,v,k*(rail ? .38 : 1.1),k*(rail?1.1:.38),'#ffdb7bd8');
        }
        ctx.beginPath();
        ctx.ellipse(u,v,r,ground?r*Math.sin(angle*Math.PI/180):r,0,0,Math.PI*2);
        ctx.lineWidth=2.2;ctx.strokeStyle=ground?'#adfbff':'#fff0ae';ctx.stroke();
        ctx.restore();
      }
      if(focus){
        const [fx,fz]=focus;
        const center=xy(fx,.04,fz);
        const [bx,bz]=players[0];
        if(Math.hypot(bx-fx,bz-fz)>.85){
          ctx.save();ctx.setLineDash([3,5]);
          line(ctx,'#a8fff7c7',1.5,xy(bx,.04,bz),center);
          ctx.restore();
        }
        glow(ctx,...center,.95*k,.8*k,'#6cf7ff82');
        ctx.beginPath();
        ctx.ellipse(...center,.7*k,.7*k*Math.sin(angle*Math.PI/180),0,0,2*Math.PI);
        ctx.lineWidth=1.6;ctx.strokeStyle='#8ffeffbd';ctx.stroke();
      }
      if(!live)w.clear();
      const actors=[];
      for(const [px,pz,side,swing,grip] of players){
        glow(ctx,...xy(px+.068,.015,pz+.1),k*.85,k*.55,hockey?'#041228f7':'#021337ac');
        actors.push([pz,()=>{
          if(hockey)piece('m'+side,2,px,swing*.103,pz,(scene,u,y,v)=>mallet(scene,u,v,side,y));
          else{
            const pose=live?Math.round(swing*4)/4:swing;
            const wrist=live?Math.round(grip*2)/2:grip;
            piece('p'+side+','+wrist+','+pose,3.25,px,0,pz,
              (scene,u,y,v)=>paddle(scene,u,v,side,pose,wrist));
          }
        }]);
      }
      // A high ball casts a softer displaced shadow. The narrow contact
      // shadow meets the landing point precisely at the bounce.
      if(hockey){
        glow(ctx,...xy(x,0,z),k*.35,k*.185,'#021331df');
        glow(ctx,...xy(x,.012,z+.084),k*.4,k*.25,'#ffb32840');
      }else{
        const lift=clamp(h-.147,0,2.8);
        const [sx,sy]=xy(x+.086*lift,0,z+.13*lift);
        ctx.save();ctx.globalAlpha=1/(1+.6*lift);
        glow(ctx,sx,sy,k*(.24+.14*lift),k*(.137+.075*lift),'#010a26ec');
        ctx.restore();
      }
      glow(ctx,...xy(x,h,z),k*.48,k*.48,'#ffb32864');
      const rotation=live?(Math.round(twist*12/Math.PI)+240)%24:0;
      actors.push([z,()=>piece('b'+rotation,hockey ? .87 : .44,x,hockey?0:h,z,(scene,u,y,v)=>{
        const phi=rotation*Math.PI/12;
        if(hockey){
          scene.cylinder(u,.095,v,.236,.152,'#7a3921',steel);
          scene.cylinder(u,.174,v,.237,.072,'#ffd471',steel);
          scene.cylinder(u,.217,v,.151,.025,'#fb8736');
          scene.box(u,.244,v,.248,.015,.048,'#fff9b0',{ry:live?rotation*15:z*53});
        }else{
          scene.sphere(u,y,v,.147,'#ffb332',{rough:.18});
          scene.sphere(u-.042,y+.086,v+.082,.047,'#fffcc1');
          if(live)scene.sphere(u+.13*Math.sin(phi),y+.066,v+.13*Math.cos(phi),.029,'#a04d20');
        }
      })]);
      if(live)actors.sort((a,b)=>a[0]-b[0]);
      for(const [,draw] of actors)draw();
      if(!live){
        w.draw();ctx.drawImage(parts,0,0,width,height);
      }
    }
    function aimAt(clientX,clientY){
      const box=host.getBoundingClientRect();
      const scale=1+perspective*((clientY-box.top)/box.height-.5+shift);
      const x=(clientX-box.left-box.width/2)/scale;
      return Math.round(clamp(x/(k*2.54),-1,1)*100);
    }
    // Inverse of the same perspective and elevation used to project the
    // court. Coordinates are CSS pixels local to the unrotated host.
    function pick(px,py,elevation){
      const dy=py-height*(.5-shift);
      const scale=1+perspective*dy/height, a=angle*Math.PI/180;
      return [(px-width/2)/(k*scale),(dy/(k*scale)+Math.cos(a)*elevation)/Math.sin(a)];
    }
    return {size,paint,aimAt,pick,canvas};
  }

  function play(root,s,send,t){
    root.classList.add('rally-game');
    const b=s.board,last=b.last,hockey=s.game==='hockey',mine=b.turn===s.me&&s.status==='active';
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const lane=hockey?4.08:5.04, floor=hockey ? .176 : .147, ready=hockey ? floor : .807;
    const host=add(root,'div','rally-host');
    const table=surface(host,hockey);
    const panel=add(root,'div','rally-panel');
    const pressure=add(panel,'div','rally-pressure');
    function gauge(index,cls){
      const meter=add(pressure,'div',cls);
      for(let i=0;i<b.target;i++)add(meter,'i',i<b.pressure[index]?'filled':'');
      meter.setAttribute('role','img');
      meter.setAttribute('aria-label',(index===s.me?t('Твій тиск','Your pressure'):t('Тиск суперника','Rival pressure'))+' '+b.pressure[index]+'/'+b.target);
    }
    gauge(s.me,'rally-home');
    const result=last&&last.result!=='return';
    const gain=last?' +'+last.gain:'';
    add(pressure,'strong',!last?'':last.by===s.me?'rally-home':'rally-away',
      result?(last.by===s.me?t('Твоє очко','Your point'):t('Очко друга','Rival point')):t('Тиск','Pressure')+gain);
    gauge(1-s.me,'rally-away');

    const opts=add(panel,'div','rally-options');
    const aimBar=add(opts,'label','rally-aimbar');
    add(aimBar,'span','',t('Приціл','Aim'));
    const aim=add(aimBar,'input','rally-aim');
    Object.assign(aim,{type:'range',min:-100,max:100,step:1,value:0});
    const styles=add(opts,'div','rally-style');
    styles.setAttribute('role','group');
    styles.setAttribute('aria-label',hockey?t('Рикошет','Bank shot'):t('Обертання','Spin'));
    const controls=add(panel,'div','rally-controls');
    const timing=add(controls,'div','rally-timing');
    const hint=add(timing,'div','rally-hint',t('Влуч у зелену зону','Hit in the green zone'));
    const track=add(timing,'div','rally-track');
    const zone=add(track,'div','rally-zone'), marker=add(track,'i','rally-marker');
    const hit=add(controls,'button','rally-hit',b.rally?t('Удар','Strike'):t('Подати','Serve'));
    hit.setAttribute('aria-description',hint.textContent);
    const replay=add(opts,'button','rally-replay',t('↻ Повтор','↻ Replay'));
    replay.hidden=!last;
    styles.hidden=aimBar.hidden=controls.hidden=!mine;
    const waiting=add(opts,'span','rally-wait',b.done?t('Останній розіграш','Final rally'):t('Хід друга','Friend’s turn'));
    waiting.hidden=mine;
    let spin=0, power=b.contact, pending=false, playback=false, raf=0, start=0, duration=0;
    const side=last?.by===s.me?1:-1, unit=side*.03;
    const path=(last?.path||[]).map(([ms,x,z,h])=>[ms/1000,x*unit,z*unit,floor+.03*h]);
    const bumps=path.slice(1,-1).filter(p=>hockey||p[3]===floor);
    let progress=0,hold=0;
    function sample(f){
      let i=1;
      while(i<path.length-1&&path[i][0]<f)i++;
      const a=path[i-1],z=path[i],r=clamp((f-a[0])/(z[0]-a[0]),0,1);
      return [1,2,3].map(k=>a[k]+(z[k]-a[k])*r);
    }
    function preview(){
      const end=Math.round(Number(aim.value)*(hockey ? .28 : .77));
      if(hockey){
        const points=[[.03*b.at,lane,ready]];
        if(spin){
          const wall=spin*92, f=(wall-b.at)/(2*wall-end-b.at);
          points.push([.03*wall,lane-9.6*f,ready]);
        }
        points.push([.03*end,-5.52,ready]);
        return points;
      }
      return Array.from({length:25},(_,i)=>{
        const f=i/24,u=(f-.25)*2;
        const x=b.at+(end-b.at)*f+56*spin*f*(1-f);
        const height=f>=.75?88*(u-1)*(2-u):b.rally?(1-f/.75)*(22+92*f/.75):
          f<.25?22*(1-16*f*f):128*u*(1-u);
        return [.03*x,lane-10.08*f,floor+.03*height];
      });
    }
    function player(x,sign,swing=0){
      const grip=x===0?sign:-Math.sign(x);
      const offset=grip*(hockey ? .49 : .72)*(1-swing);
      return [clamp(x+offset,-2.40,2.40),sign*(lane+(hockey ? .57 : .45)-.36*swing),sign,swing,grip];
    }
    function draw(){
      if(playback||b.done&&last){
        const f=playback?progress:1;
        const ball=sample(f);
        const striker=player(path[0][1],side,f<.24?Math.sin(Math.PI*f/.24):0);
        const end=path.at(-1)[1];
        const receiver=player(result?(end>0?-1.8:1.8):end,-side);
        receiver[0]*=f*(2-f);
        const tail=[];
        if(f<1)for(let i=8;i>0;i--)tail.push(sample(f-.009*i));
        const bounce=bumps.find(([t])=>f>=t&&f<t+.18);
        const pulse=bounce||f<.16&&path[0];
        const flash=pulse?[pulse[1],pulse[2],(f-pulse[0])/.18]:
          playback&&result&&f===1?[ball[0],hockey?ball[1]:-lane*side,hold]:null;
        table.paint({players:[striker,receiver],ball,tail,flash});
      }else{
        const sign=mine?1:-1,x=.03*b.at*sign;
        const players=[player(x,sign),player(last&&!result?path[0][1]:0,-sign)];
        table.paint({players,ball:[x,lane*sign,ready],guide:mine?preview():null,tail:[]});
      }
    }

    function margin(){return b.window-3*Math.abs(spin)-Math.floor(Math.abs(aim.value)/25);}
    function update(){
      zone.style.left=(b.contact-margin())+'%';
      zone.style.width=2*margin()+'%';
      for(const el of styles.children)el.setAttribute('aria-pressed',String(Number(el.dataset.spin)===spin));
      if(!playback)draw();
    }
    const names=hockey?[t('Лівий борт','Bank left'),t('Прямо','Direct'),t('Правий борт','Bank right')]:
      [t('↶ Ліворуч','↶ Left'),t('Прямо','Direct'),t('Праворуч ↷','Right ↷')];
    names.forEach((name,i)=>{
      const el=add(styles,'button','',name);
      el.dataset.spin=i-1;
      el.onclick=()=>{spin=i-1;update();};
    });
    function point(e){
      aim.value=table.aimAt(e.clientX,e.clientY);
      update();
    }
    if(mine){
      let flick;
      aim.oninput=update;
      table.canvas.onpointerdown=e=>{
        if(!pending&&e.isPrimary&&e.button===0){
          const box=host.getBoundingClientRect();
          flick=!playback&&e.clientY>box.top+box.height/2?e:null;
          table.canvas.setPointerCapture(e.pointerId);point(e);
        }
      };
      table.canvas.onpointermove=e=>{
        if(!pending&&table.canvas.hasPointerCapture(e.pointerId))point(e);
      };
      table.canvas.onpointerup=e=>{
        if(!flick||e.pointerId!==flick.pointerId)return;
        const dy=flick.clientY-e.clientY;
        if(e.timeStamp-flick.timeStamp<480&&dy>Math.max(52,.17*host.clientHeight)
            &&dy>Math.abs(flick.clientX-e.clientX)){
          point(e);hit.click();
        }
        flick=null;
      };
      table.canvas.onpointercancel=()=>{flick=null;};
      host.classList.add('rally-active');
    }
    const cycle=Math.max(1600,2540-100*b.rally);
    function request(){
      if(!raf&&!pending&&(playback||mine))raf=requestAnimationFrame(frame);
    }
    function frame(now){
      raf=0;
      if(!host.isConnected||!host.clientWidth||!host.clientHeight||pending)return;
      if(playback){
        const previous=progress;
        progress=clamp((now-start)/duration,0,1);
        hold=clamp((now-start-duration)/295,0,1);
        if(bumps.some(([t])=>previous<t&&progress>=t))root.sound?.('bump');
        if(result&&previous<1&&progress===1)root.sound?.(last.by===s.me?'goal':'miss');
        if(progress===1&&(!result||hold===1)){
          playback=false;start=now;
          hit.disabled=replay.disabled=false;
        }
        draw();
      }
      if(mine&&!playback){
        const phase=((now-start)/cycle+.25)%1;
        power=Math.round(100-Math.abs(phase*200-100));
        const on=Math.abs(power-b.contact)<=margin();
        if(!reduced)marker.style.left=power+'%';
        else if(track.classList.contains('rally-ready')!==on)
          hint.textContent=on?t('Удар зараз','Strike now'):t('Зачекай…','Wait…');
        track.classList.toggle('rally-ready',on);
      }
      request();
    }
    function watch(ms){
      playback=hit.disabled=replay.disabled=true;
      start=performance.now();progress=0;duration=ms;
      request();
    }
    hit.onclick=async()=>{
      if(!mine||pending||playback)return;
      pending=hit.disabled=replay.disabled=true;
      root.sound?.('strike');
      try{await send({aim:Number(aim.value),spin,power});}
      finally{
        if(root.isConnected){
          pending=hit.disabled=replay.disabled=false;
          request();
        }
      }
    };
    replay.onclick=()=>{if(!pending&&!playback&&last)watch(1500);};
    if(reduced){marker.hidden=true;hint.textContent=t('Зачекай…','Wait…');}
    if(last&&!reduced)watch(915-50*last.gain);
    else start=performance.now();
    const observer=new ResizeObserver(()=>{
      if(!host.isConnected){observer.disconnect();return;}
      root.classList.toggle('rally-flat',root.clientWidth>=500&&root.clientHeight<440);
      root.classList.toggle('rally-short',root.clientHeight<365);
      if(table.size()){update();request();}
    });
    observer.observe(root);observer.observe(host);
  }
  const games=window.OrysaBoards??={};
  games.hockey=games.tennis=play;
  window.OrysaRally={surface};
})();

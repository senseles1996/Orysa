// Penalties. Field, net, ball and the two rigged figures share metre coordinates.
// Only the server's resolved kick can trigger a replay.
(() => {
  "use strict";
  const {sin, cos, PI, min, max, hypot} = Math;
  const clamp = (x,a=0,b=1) => max(a,min(b,x));
  const mix = (a,b,t) => a+(b-a)*t;
  const ease = x => { const t=clamp(x); return t*t*(3-2*t); };
  const vec = (a,b,t) => a.map((x,i)=>mix(x,b[i],t));
  const distance = (a,b) => hypot(...a.map((x,i)=>x-b[i]));
  const make = (parent,tag,cls="",value="") => {
    const el=document.createElement(tag);
    el.className=cls;
    el.textContent=value;
    if(tag==="button")el.type="button";
    parent.append(el);
    return el;
  };
  function line(ctx,points,colour,width,closed=false) {
    ctx.beginPath();
    for(const [x,y] of points)ctx.lineTo(x,y);
    if(closed)ctx.closePath();
    if(width){
      ctx.strokeStyle=colour;ctx.lineWidth=width;ctx.stroke();
    }else{
      ctx.fillStyle=colour;ctx.fill();
    }
  }
  function oval(ctx,x,y,w,h,fill){
    ctx.fillStyle=fill;
    ctx.beginPath();ctx.ellipse(x,y,w,h,0,0,2*PI);ctx.fill();
  }
  function gradient(g,...colours){
    colours.forEach((c,i)=>g.addColorStop(i/(colours.length-1),c));
    return g;
  }
  function halo(ctx,x,y,size,colour){
    const g=gradient(ctx.createRadialGradient(x,y,0,x,y,size),colour,"#7aeaff00");
    oval(ctx,x,y,size,size,g);
  }

  // Perspective from behind the spot. On narrow displays the virtual lens
  // shifts vertically so the ball and the entire mouth remain reachable.
  function camera(w,h){
    const unit=min(.111*w,.147*h), near=min(unit*4.65,h*.431);
    const z=11*near/(near-unit);
    const ground=h*.492+unit*.38;
    const eye=(.80*h-ground+.11*near)/(near-unit);
    const scale=depth=>unit*z/(z-depth);
    const at=(x,y,d=0)=>[w/2+x*scale(d),ground+(eye-y)*scale(d)-eye*unit];
    const turfEnd=z*(1-unit/(unit+(h-ground)/eye));
    return {w,h,unit,eye,at,scale,ground,turfEnd};
  }
  function stadium(ctx,c){
    const {w,h,at,unit:u,ground}=c;
    // Fixed seed keeps every supporter in the same seat on redraw.
    let seed=839;
    const random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
    const sky=gradient(ctx.createLinearGradient(0,0,0,ground),"#050e25","#102f56","#306794");
    ctx.fillStyle=sky;ctx.fillRect(0,0,w,h);
    const base=at(0,0,-4)[1], roof=max(.159*h,base-3.59*u);
    const tier=(base-roof-.41*u)/3;
    const arc=(x,y)=>y-.38*u*((2*x/w-1)**2);
    const band=(y,depth,colour)=>{
      const pts=[];
      for(let i=0;i<=36;i++)pts.push([w*i/36,arc(w*i/36,y)]);
      line(ctx,[...pts,...pts.slice().reverse().map(([x,z])=>[x,z+depth])],colour,0);
    };
    band(roof-.46*u,.58*u,"#102037");
    for(let i=0;i<=50;i++){
      const x=w*i/50, y=arc(x,roof);
      line(ctx,[[x,y],[x+(w/2-x)*.18,y-.45*u]],"#6a87a964",1);
    }
    band(roof-.03*u,.06*u,"#89e5ff");
    const crowd=["#8badd3","#83e9cd","#cfe2fa","#287ecc","#e6a563","#355ea1","#ff6863","#a8a6de"];
    for(let j=0;j<3;++j){
      const y=roof+j*tier+.052*u;
      band(y,tier*1.03,"#0e2038");
      const cols=Math.ceil(w/2.75);
      for(let r=0;r<10;r++)for(let i=0;i<cols;++i){
        const x=(i+random())*w/cols;
        const yy=arc(x,y+tier*(.07+.084*r+random()*.076));
        if((x/w*6+1.3)%1<.09)continue;
        ctx.fillStyle=crowd[Math.floor(random()*crowd.length)];
        ctx.globalAlpha=.25+random()*.52;
        ctx.fillRect(x,yy,1+random()*1.5,1+random()*2);
        ctx.globalAlpha=1;
        if(random()<.012)halo(ctx,x,yy,3,"#ffffff");
      }
      band(y+.898*tier,.07*tier,j===1?"#18aaf0":"#4275ad");
      band(y+.92*tier,.018*tier,"#b5faff");
    }
    // Two banks of stadium lights, with a cooler blue fringe.
    for(const side of [-1,1]){
      const x=w*(.50+.34*side), y=arc(x,roof)-.09*u;
      ctx.save();
      ctx.translate(x,y);ctx.rotate(-side*.115);
      ctx.fillStyle="#142841";ctx.fillRect(-.82*u,-.24*u,u*1.64,u*.48);
      for(let r=-1;r<=1;r++)for(let k=-5;k<=5;k++){
        ctx.fillStyle="#f3fdff";ctx.fillRect((.142*k-.056)*u,(.13*r-.045)*u,u*.113,u*.10);
      }
      halo(ctx,0,0,u*2.4,"#bfe8ffad");
      halo(ctx,-.7*u,0,u,"#b0f6ffad");
      halo(ctx,.7*u,0,u,"#b0eaffad");
      ctx.restore();
      const wash=gradient(ctx.createLinearGradient(0,y,0,ground),"#a9deff2e","#e5ffff00");
      line(ctx,[[x-u*.7,y],[x+u*.7,y],[w*.75,ground],[w*.25,ground]],wash,0);
    }
    // Perimeter ribbon behind the goal.
    const ribbon=base-u*.49;
    ctx.fillStyle=gradient(ctx.createLinearGradient(0,ribbon,w,ribbon),"#1e7388","#063061","#172967","#1e7394");
    ctx.fillRect(0,ribbon,w,base-ribbon+2);
    ctx.save();
    ctx.beginPath();ctx.rect(0,ribbon,w,base-ribbon);ctx.clip();
    ctx.font="bold "+max(7,u*.22)+"px system-ui,sans-serif";
    ctx.fillStyle="#e2ffffcf";ctx.textAlign="center";
    for(let i=-2;i<=2;i++)ctx.fillText(i%2?"✦  ORYSA  ✦":"A R E N A",w*.5+i*u*2.5,base-u*.155);
    ctx.restore();
    ctx.fillStyle=gradient(ctx.createLinearGradient(0,base,0,h),"#399958","#117455","#09463b");
    ctx.fillRect(0,base,w,h-base);
    for(let i=-10;i<=10;i+=2){
      line(ctx,[at(i,0,-4),at(i+1,0,-4),at(i+1,0,c.turfEnd),at(i,0,c.turfEnd)],"#aff0851c",0);
    }
    for(let i=-3;i<12;i+=3)line(ctx,[at(-24,0,i),at(24,0,i),at(24,0,i+1.5),at(-24,0,i+1.5)],"#baed810d",0);
    // Short blades breaking up the turf, progressively larger near the camera.
    for(let i=0;i<w*(h-base)/6;i++){
      const x=random()*w,y=base+random()*(h-base);
      ctx.fillStyle=random()<.5?"#d6ffb51c":"#031c2e1c";
      ctx.fillRect(x,y,.6+random(),random()*(y-base)/(h-base)*2+.65);
    }
    for(const z of [0,5.5]){
      const a=at(-10,0,z), b=at(10,0,z);
      line(ctx,[a,b],"#23593980",max(2,c.scale(z)*.067));
      line(ctx,[a,b],"#faffebde",max(1,c.scale(z)*.038));
    }
    const [sx,sy]=at(0,0,11);
    oval(ctx,sx,sy,c.scale(11)*.112,c.scale(11)*.029,"#e9ffe7");
    line(ctx,[at(-3.8,0,.03),at(3.8,0,.03),at(3.8,0,-2.1),at(-3.8,0,-2.1)],"#063b4888",0);
    for(const side of [-1,1]){
      line(ctx,[at(side*3.72,0,0),at(side*3.72+side*.9,0,2.25)],"#072b3b65",u*.12);
      line(ctx,[at(side*3.72,0,0),at(side*3.72-side*.73,0,1.61)],"#092e412b",u*.10);
      oval(ctx,...at(side*3.72,0),u*.21,u*.085,"#021c27a0");
    }
    const vignette=ctx.createRadialGradient(w*.5,h*.5,min(w,h)*.20,w*.5,h*.5,hypot(w,h)*.54);
    ctx.fillStyle=gradient(vignette,"#05142c00","#0312236e");
    ctx.fillRect(0,0,w,h);
  }

  // A short outward impulse followed by smaller, opposite oscillations.
  // The wave reaches distant knots later, and tension fixes the front seam.
  function flex(impact,age,radius=0){
    const phase=age-.082*radius;
    return phase<=0?0:impact.force*sin(phase*PI/.142)*Math.exp(-7.8*phase-1.15*radius*radius);
  }
  function goal(ctx,c,impact=null,age=0){
    const {at,unit:u}=c;
    function mesh(x,y,z){
      if(!impact||y===0||z===0)return at(x,y,z);
      const [ix,iy,iz]=impact.point, [nx,ny,nz]=impact.normal;
      const d2=(x-ix)**2+(y-iy)**2+(z-iz)**2;
      if(d2>4.8)return at(x,y,z);
      const offset=flex(impact,age,Math.sqrt(d2))*clamp(-z/.26);
      return at(x+nx*offset,y+ny*offset,z+nz*offset);
    }
    // Project each knot once. Side and roof strands join the rear mesh
    // exactly, even for high shots or contact near either upright.
    ctx.lineJoin="round";
    const net=(p)=>line(ctx,p,"#e0fbff83",max(.55,u*.014));
    const rear=[];
    for(let j=0;j<=13;j++){
      const y=j*2.44/13, row=[];
      for(let i=0;i<=38;i++)row.push(mesh(3.66*(i/19-1),y,-1.86+y*.28));
      rear.push(row);
    }
    const ribs=[];
    for(let i=0;i<7;i++){
      const rib=[];
      const knot=(x,y)=>mesh(x,y,(-1.86+y*.28)*i/7);
      for(let j=0;j<13;j++)rib.push(knot(-3.66,j*2.44/13));
      for(let q=0;q<=38;q++)rib.push(knot(3.66*(q/19-1),2.44));
      for(let j=12;j>=0;j--)rib.push(knot(3.66,j*2.44/13));
      if(i)net(rib);
      ribs.push(rib);
    }
    for(let j=0;j<=13;j++)net([...ribs.map(p=>p[j]),...rear[j],...ribs.map(p=>p[64-j]).reverse()]);
    for(let i=0;i<=38;i++)net([...rear.map(row=>row[i]),...ribs.map(p=>p[13+i]).reverse()]);
    const posts=[at(-3.72,0),at(-3.72,2.5),at(3.72,2.5),at(3.72,0)];
    line(ctx,posts.map(([x,y])=>[x+1,y+1]),"#163444",u*.17);
    line(ctx,posts,"#adc3d3",u*.132);
    line(ctx,posts.map(([x,y])=>[x-.018*u,y-.02*u]),"#f9feff",u*.086);
    for(const side of [-1,1]){
      const x=side*3.72;
      line(ctx,[at(x,0),at(x,.1)],"#7999ac",u*.14);
      line(ctx,[at(x,.1),at(x,.14)],"#d6eaff",u*.14);
      halo(ctx,...at(x,2.5),u*.37,"#f3fdff55");
    }
  }

  // Orthographic close-ups of the articulated meshes are composited at their
  // perspective depths. Mesh detail is higher for the close-up striker.
  function figures(goalSize,kickSize){
    function model(size,width){
      const tile=document.createElement("canvas");
      const world=window.Orysa3D?.scene(tile,{pixelWidth:size,pixelHeight:size,
        density:1,minDensity:1,elevation:2,width,shadows:false});
      return {world,tile,width};
    }
    const goalie=model(goalSize,3.70), kicker=model(kickSize,2.2);
    if(!goalie.world||!kicker.world){
      // A missing optional mesh layer must not disable aiming or playback.
      return (ctx,c,keeper,hip,lean,arms,legs)=>{
        const scale=c.scale(hip[2]);
        const point=p=>c.at(...p.map((n,i)=>n+hip[i]));
        const crown=point([.75*sin(lean),.75*cos(lean),0]);
        const neck=point([.52*sin(lean),.52*cos(lean),0]);
        ctx.save();
        ctx.lineCap="round";
        for(const leg of legs)line(ctx,[point([0,0,0]),...leg.map(point)],"#11274a",scale*.17);
        for(const arm of arms)line(ctx,[neck,...arm.map(point)],"#ffca99",scale*.14);
        line(ctx,[point([0,0,0]),neck],keeper?"#ff9c24":"#38cde1",scale*.4);
        oval(ctx,...crown,scale*.13,scale*.16,"#9a5636");
        ctx.restore();
      };
    }
    return (ctx,c,keeper,hip,lean,arms,legs,turn=0)=>{
      const {world,tile,width}=keeper?goalie:kicker;
      world.clear();
      const {ellipsoid,box,cylinder,sphere}=world;
      const skin=keeper?"#ac5737":"#84452f", dark="#0d1930", hair="#171725";
      const shirt=keeper?"#ff9419":"#08bde3", trim=keeper?"#ffe94a":"#d8ffff";
      const boot=keeper?"#ff5333":"#ffc824", socks=keeper?"#eceeef":"#057590";
      const a=sin(lean), b=cos(lean), rot=-lean*180/PI;
      const pos=(x,y,z=0)=>[x*b+y*a,y*b-x*a,z];
      function segment(p,q,r,colour){
        const amount=distance(p,q);
        if(amount<.001)return;
        const angles={rx:Math.asin(clamp((q[2]-p[2])/amount,-1,1))*180/PI,
          rz:-Math.atan2(q[0]-p[0],q[1]-p[1])*180/PI};
        cylinder(...vec(p,q,.5),r,amount,colour,angles);
      }
      function shirtPart(x,y,z,dx,dy,dz,colour){
        box(...pos(x,y,z),dx,dy,dz,colour,{round:.06,rz:rot,ry:turn});
      }
      // Shorts, jersey, shoulder seam and contrasting collar.
      shirtPart(0,.015,0,.406,.215,.27,dark);
      shirtPart(0,.297,0,.403,.516,.257,shirt);
      shirtPart(0,.490,0,.482,.213,.266,shirt);
      shirtPart(0,.104,0,.398,.037,.268,trim);
      shirtPart(0,.575,0,.224,.064,.281,dark);
      if(!keeper){
        for(const side of [-1,1])shirtPart(.173*side,.31,.132,.037,.404,.012,"#0284b3");
        shirtPart(0,.541,.142,.182,.012,.013,trim);
        shirtPart(0,.18,.14,.301,.016,.012,"#038db3");
      }
      segment(pos(0,.512),pos(0,.695),.089,skin);
      if(keeper){
        shirtPart(.115,.433,.139,.076,.09,.015,dark);
        shirtPart(.115,.443,.148,.044,.044,.01,trim);
        for(const side of [-1,1])shirtPart(side*.182,.272,.123,.029,.269,.025,"#ce4815");
      }else{
        // Number nine on the back of the striker's shirt.
        shirtPart(0,.495,.145,.147,.033,.015,trim);
        shirtPart(-.058,.436,.146,.033,.123,.015,trim);
        shirtPart(.058,.381,.146,.034,.244,.015,trim);
        shirtPart(0,.387,.144,.147,.033,.015,trim);
        shirtPart(0,.26,.145,.147,.033,.015,trim);
      }
      ellipsoid(...pos(0,.741),.136,.167,.133,skin,{rz:rot});
      ellipsoid(...pos(0,keeper ? .814 : .775,keeper ? -.033 : .032),.146,keeper ? .112 : .151,.15,hair,{rz:rot});
      ellipsoid(...pos(0,.862,.016),.135,.077,.118,hair,{rz:rot});
      for(const side of [-1,1]){
        sphere(...pos(side*.132,.745),.036,skin);
        ellipsoid(...pos(.075*side,.851,.021),.078,.066,.092,hair,{rz:rot});
        if(keeper){
          sphere(...pos(.051*side,.75,.124),.016,hair);
          shirtPart(.055*side,.784,.116,.062,.014,.032,hair);
        }
      }
      if(keeper){
        shirtPart(0,.66,.108,.114,.038,.046,hair);
        sphere(...pos(0,.716,.135),.025,"#ca7243");
      }
      for(const [i,side] of [-1,1].entries()){
        const thigh=pos(.115*side,-.02), [knee,foot]=legs[i];
        const hem=vec(thigh,knee,.56), ankle=vec(knee,foot,.19);
        segment(thigh,hem,.116,dark);
        segment(vec(thigh,hem,.88),hem,.119,trim);
        segment(hem,knee,.084,skin);
        sphere(...knee,.084,skin);
        segment(knee,ankle,.083,skin);
        segment(ankle,foot,.078,socks);
        segment(vec(ankle,foot,.065),vec(ankle,foot,.16),.080,dark);
        ellipsoid(foot[0]+.028*side,foot[1],foot[2]+(keeper ? .068 : -.072),.096,.071,.151,boot,{rz:rot});
        const shoulder=pos(.232*side,.488), [elbow,hand]=arms[i];
        const cuff=vec(shoulder,elbow,.62);
        sphere(...shoulder,.103,shirt);
        segment(shoulder,cuff,.1,shirt);
        segment(vec(shoulder,cuff,.82),cuff,.102,trim);
        segment(cuff,elbow,.076,keeper?dark:skin);
        sphere(...elbow,.076,keeper?dark:skin);
        segment(elbow,hand,.065,keeper?dark:skin);
        if(keeper){
          segment(vec(elbow,hand,.62),hand,.081,"#0bc8dd");
          ellipsoid(...hand,.11,.123,.105,"#fffded",{rz:rot});
          sphere(hand[0]-side*.082,hand[1]-.012,hand[2]+.027,.05,"#f3fcff");
        }else sphere(...hand,.076,skin);
      }
      world.draw();
      const [x,y]=c.at(...hip), d=width*c.scale(hip[2]);
      ctx.drawImage(tile,x-d/2,y-d/2,d,d);
    };
  }
  function shadow(ctx,c,x,y,z,width){
    const [cx,cy]=c.at(x,0,z), s=c.scale(z);
    ctx.save();
    ctx.globalAlpha=1/(1+max(0,y)*1.7);
    ctx.translate(cx,cy);ctx.scale(1,.24);
    const r=s*width;
    const g=gradient(ctx.createRadialGradient(0,0,0,0,0,r),"#031922bb","#07292000");
    oval(ctx,0,0,r,r,g);
    ctx.restore();
  }
  function keeperPose(dive,t,land,positioning=false,save=false){
    const [dx,dy]=dive, dir=dx<0?-1:1, extent=clamp(Math.abs(dx)/2.75);
    const travel=ease(t), fall=ease(land);
    // Recoil through the wrists after a parry. Push off before the reach
    // and compress into the landing instead of holding a mid-air pose.
    const recoil=save?sin(PI*clamp(land*2.9)):0;
    const spring=sin(PI*clamp((land-.9)/.47))*extent;
    // While aiming, move on the line with planted feet. The actual dive only
    // appears when both players have made their choices.
    const angle=positioning ? dx*.058 : dir*mix(1.16*extent,1.51*extent,fall)*travel;
    const hipX=positioning ? dx*.78 : dx*.623*travel+dir*.18*extent*fall;
    const height=clamp(dy-.52+.28*extent,.40,1.64);
    const hipY=positioning ? .84+.12*(dy-1.2) :
      mix(.865,mix(height,.25+.43*(1-extent),fall),travel)+.15*sin(travel*PI)
        -.072*sin(PI*clamp(t*3))+.068*spring;
    // Shift the torso with the leading shoulder rather than stretching the arm
    // to cover a far corner. Keep this correction through the first recoil.
    const shoulderX=dir*.232*cos(angle)+.488*sin(angle);
    const shoulderY=.488*cos(angle)-dir*.232*sin(angle);
    const rx=dx-hipX-shoulderX, ry=dy-hipY-shoulderY;
    const shift=save?max(0,1-.68/max(.001,hypot(rx,ry)))*travel*(1-fall):0;
    const hip=[hipX+rx*shift,max(.23,hipY+ry*shift),.29], arms=[],legs=[];
    for(const side of [-1,1]){
      const lead=side===dir;
      // At contact the server places the ball centre 45 cm from the line.
      // The leading glove touches its surface, not the centre of the ball.
      const lock=save&&lead;
      const depth=lock ? .45-.11-.105-hip[2]:.155;
      const hand=vec([side*.663,positioning ? .19+.40*(dy-1.2) : .19,.094],
        [dx-hip[0]+(lock?0:lead ? .03 : -.26)*dir, mix(dy,.24,fall)-hip[1]+(lead?0:.17),depth],travel);
      hand[0]-=dir*.16*recoil;
      hand[1]+=.083*recoil;
      hand[2]-=.17*recoil;
      const shoulder=[side*.232*cos(angle)+.488*sin(angle),.488*cos(angle)-side*.232*sin(angle),0];
      const reach=distance(shoulder,hand);
      if(reach>.71){
        const limited=vec(shoulder,hand,.71/reach);
        hand.splice(0,3,...limited);
      }
      const elbow=vec(shoulder,hand,.55);
      elbow[0]+=.095*side*(1-travel);
      elbow[1]-=.12*(1-travel)+.068;
      arms.push([elbow,hand]);
      const lift=travel*extent;
      const foot=vec([side*.395,.076-hip[1],0],
        [-dir*.81+.05*side,max(.078-hip[1],-.29+side*.22),lead ? .15 : -.12],lift);
      foot[0]+=side*travel*(1-extent)*.18;
      const knee=vec([side*.119,0,0],foot,.50);
      knee[2]+=.16;knee[0]+=.051*side;
      legs.push([knee,foot]);
    }
    return {hip,angle,arms,legs,spread:.85+extent*travel};
  }
  function goalkeeper(draw,ctx,c,...args){
    const {hip,angle,arms,legs,spread}=keeperPose(...args);
    shadow(ctx,c,hip[0],max(0,hip[1]-.86),hip[2],spread);
    draw(ctx,c,true,hip,angle,arms,legs);
  }
  function striker(draw,ctx,c,run,follow){
    const phase=ease(run), through=ease(follow), reach=sin(PI*phase);
    const hip=[mix(-1.89,-.238,phase)+through*.115,.89+reach*.032,11.13-.21*through];
    if(c.at(...hip)[0]<-1.3*c.scale(hip[2]))return;
    const kick=clamp((run-.68)/.32), arms=[],legs=[];
    const swing=mix(-.91,.19,ease(kick))+1.12*through;
    shadow(ctx,c,hip[0],0,hip[2],.61);
    for(const side of [-1,1]){
      const elbow=[side*(.425-side*.07),.245+side*(through-.5)*.23,.2*side*reach];
      const hand=[side*(.57+.066*reach)-.135,.17+through*.38-side*.143,.07*side];
      arms.push([elbow,hand]);
      const angle=side===1?swing:mix(-.32,.21,phase)-through*.18;
      const knee=[side*.149,-.41*cos(angle),-.41*sin(angle)];
      const foot=[side*.19,knee[1]-.434*cos(angle),knee[2]-.434*sin(angle)];
      if(side===1)foot[0]+=.037;
      else foot[1]=.07-hip[1];
      legs.push([knee,foot]);
    }
    draw(ctx,c,false,hip,.107-.24*through,arms,legs);
  }

  // Truncate an icosahedron at the thirds to obtain the twelve black panels.
  // Their connecting seams and the panel normals rotate with the travelling ball.
  const panels=(()=>{
    const f=(1+Math.sqrt(5))/2, v=[];
    const normal=p=>p.map(x=>x/hypot(...p));
    for(const i of [-1,1])for(const j of [-1,1])v.push([0,i,j*f],[i,j*f,0],[j*f,0,i]);
    return v.map(a=>{
      const points=v.filter(b=>distance(a,b)<2.01&&b!==a);
      const u=normal(a), x=normal([u[1],-u[0],0]);
      const y=[-u[2]*x[1],u[2]*x[0],u[0]*x[1]-u[1]*x[0]];
      const dot=(b,z)=>b.reduce((sum,n,i)=>sum+n*z[i],0);
      const angle=b=>Math.atan2(dot(b,y),dot(b,x));
      points.sort((b,c)=>angle(b)-angle(c));
      return {p:points.map(b=>normal(vec(a,b,1/3))),e:points.map(b=>normal(vec(a,b,2/3)))};
    });
  })();
  function football(ctx,c,[x,y,z],spin,yaw=.23){
    const [bx,by]=c.at(x,y,z),r=.11*c.scale(z);
    shadow(ctx,c,x,y-.11,z,.19);
    ctx.save();
    ctx.translate(bx,by);ctx.scale(r,r);
    const map=([a,b,d])=>{
      const u=b*cos(spin)-d*sin(spin),v=b*sin(spin)+d*cos(spin);
      return [a*cos(yaw)+v*sin(yaw),u,v*cos(yaw)-a*sin(yaw)];
    };
    ctx.beginPath();ctx.arc(0,0,1,0,2*PI);ctx.clip();
    ctx.fillStyle="#f1fbff";ctx.fillRect(-1,-1,2,2);
    for(const panel of panels){
      const p=panel.p.map(map);
      if(p.every(q=>q[2]<0))continue;
      const visible=([x,y,z])=>z<0?[x/hypot(x,y),y/hypot(x,y)]:[x,y];
      for(let j=0;j<5;j++){
        if(p[j][2]>0)line(ctx,[visible(p[j]),visible(map(panel.e[j]))],"#203047",.021);
      }
      line(ctx,p.map(visible),"#0d1b35",0);
    }
    ctx.fillStyle=gradient(ctx.createRadialGradient(-.36,-.56,0,-.25,-.35,1.49),
      "#ffffff82","#ebffff03","#02122f9c");
    ctx.fillRect(-1,-1,2,2);
    ctx.restore();
  }
  // The preview uses the same launch model as chat_penalty._kick. Every
  // replay uses the server's resolved velocity and lateral acceleration.
  function preview({x,y,power,spin=0}){
    const force=power/100, speed=17+17*force, seconds=11/speed;
    const ax=13.5*(speed/25.5)**1.25*spin/100;
    const vx=((x-50)*.07*(1+.28*(force-.5))-.42*.5*ax*seconds**2)/seconds;
    const vy=(y*.0219+4.905*(11/25.5)**2)/seconds;
    return {velocity:[vx,vy,-speed],seconds,ax};
  }
  function flight({velocity:[vx,vy,vz],ax=0},time){
    return [vx*time+.5*ax*time*time,max(.11,.11+vy*time-4.905*time*time),11+vz*time];
  }
  // Follow the resolved shot past the goal line. A curling ball can meet
  // the sides or roof before the sloped back. Solve once for the ball skin.
  function netImpact(last){
    const speed=-last.velocity[2];
    let lo=last.seconds, hi=lo+1.9/speed;
    for(let i=0;i<12;i++){
      const mid=(lo+hi)/2, [x,y,z]=flight(last,mid);
      if(Math.abs(x)>=3.55||y>=2.33||z<=-1.75+.28*y)hi=mid;
      else lo=mid;
    }
    const [x,y,z]=flight(last,hi);
    const normal=Math.abs(x)>=3.55?[Math.sign(x),0,0]:y>=2.33?[0,1,0]:[0,0,-1];
    return {time:hi,point:[x,y,z],normal,force:clamp(speed*.037,.52,1.25)};
  }
  function bouncedHeight(y,vy,dt){
    // A damped secondary bounce on grass, with .11 m clearance for the ball.
    for(let i=0;i<3;i++){
      const speed=Math.sqrt(vy*vy+19.62*max(0,y-.11));
      const hit=(vy+speed)/9.81;
      if(dt<hit)return y+vy*dt-4.905*dt*dt;
      dt-=hit;y=.11;vy=.46*speed;
    }
    return .11;
  }
  function path(last,elapsed,impact){
    const {velocity:[vx,vy,vz],seconds:t,result}=last;
    if(elapsed<=t)return flight(last,max(0,elapsed));
    const [x,y,z]=flight(last,t), f=elapsed-t;
    const exit=(1-Math.exp(-1.27*f))/1.27;
    if(result==="save"){
      const dir=Math.sign(x)||Math.sign(last.keeper[0])||1;
      const lateral=(vx+(last.ax||0)*t)*.17-dir*vz*.071;
      return [x+lateral*exit,bouncedHeight(y,1.15+.17*(vy-9.81*t),f),z-vz*.28*exit];
    }
    if(result==="post"){
      // The adjudicator classifies a frame hit at the line. Resolve its
      // visual rebound against the nearest round tube in goal coordinates.
      // The outside edge deflects away from goal, unlike the inner edge.
      const dx=x-clamp(x,-3.72,3.72),dy=y-2.50;
      const post=Math.abs(Math.abs(x)-3.72)<hypot(dx,dy)&&y<=2.50;
      const px=post?x-Math.sign(x)*3.72:dx, py=post?0:dy;
      const r=hypot(px,py), lateral=min(.43,r/.17);
      const nx=r?px*lateral/r:0,ny=r?py*lateral/r:0,nz=Math.sqrt(1-lateral*lateral);
      const inX=vx+(last.ax||0)*t,inY=vy-9.81*t;
      const impulse=1.64*max(0,-(nx*inX+ny*inY+nz*vz));
      return [x+(inX+impulse*nx)*exit,
        bouncedHeight(y,inY+impulse*ny,f),z+(vz+impulse*nz)*exit];
    }
    if(result==="miss")return flight(last,elapsed);
    if(!impact||elapsed<=impact.time)return flight(last,elapsed);
    const [px,py,pz]=impact.point,[nx,ny,nz]=impact.normal;
    const dt=elapsed-impact.time;
    const push=flex(impact,min(dt,.142));
    const release=max(0,dt-.142), spring=1-Math.exp(-6*release);
    return [px+nx*(push-.67*spring),
      bouncedHeight(py,-1.8-ny,release)+ny*push,
      pz+nz*(push-.86*spring)-(nz?0:.34*spring)];
  }
  if(typeof window==="undefined"&&typeof module!=="undefined"){
    module.exports={netImpact,flight,path,flex,keeperPose};
    return;
  }
  function crosshair(ctx,c,pick,shoot,locked){
    const {x,y}=pick;
    const [cx,cy]=shoot?c.at((x-50)*.07,.11+y*.0219):c.at((x-50)*.068,.24+y*.02);
    const radius=clamp(c.unit*.335,10,22);
    const tint=shoot?"#65ffe3":"#ffda66";
    const [bx,by]=c.at(0,.11,11);
    ctx.save();
    if(shoot){
      const sim=preview(pick), [dx,dy]=flight(sim,sim.seconds);
      const [tx,ty]=c.at(dx,dy);
      const risk=Math.abs(dx)>=3.55||dy>=2.33;
      const ink=risk?"#ffac79":pick.spin?"#9cfff0":"#f3ffffd1";
      // Space markers evenly in perspective rather than clustering at the net.
      const ratio=c.scale(11)/c.unit;
      for(let i=1;i<19;i++){
        const u=i/19;
        const time=sim.seconds*u/(ratio-(ratio-1)*u);
        const [xx,yy]=c.at(...flight(sim,time));
        if(hypot(xx-cx,yy-cy)>radius+4 && hypot(xx-bx,yy-by)>.15*c.scale(11))
          oval(ctx,xx,yy,2.25-u,2.25-u,ink);
      }
      if(hypot(tx-cx,ty-cy)>5){
        oval(ctx,tx,ty,5,risk?"#ff735b":"#d3fff6");
        oval(ctx,tx,ty,2,"#112031");
      }
      if(!locked){
        ctx.strokeStyle="#a6fffbb0";ctx.lineWidth=1.5;
        ctx.beginPath();ctx.arc(bx,by,c.scale(11)*.11+5,0,2*PI);ctx.stroke();
      }
    }
    ctx.translate(cx,cy);
    ctx.shadowColor="#021126";ctx.shadowBlur=4;
    ctx.strokeStyle=tint;ctx.lineWidth=2.4;
    ctx.beginPath();ctx.arc(0,0,radius,0,2*PI);ctx.stroke();
    oval(ctx,0,0,radius,tint+"32");
    if(locked)line(ctx,[[-6,0],[-2,4],[7,-5]],"#fff",2.5);
    else{
      oval(ctx,0,0,2.5,2.5,"#fff");
      for(let j=0;j<4;j++){
        ctx.rotate(PI/2);
        line(ctx,[[radius-3,0],[radius+5,0]],"#fff",1.8);
      }
    }
    ctx.restore();
  }

  // A peer's sealed move can bump the revision during aiming. Keep just the
  // current viewer's unsubmitted aim for this kick in memory, never on disk.
  let draft;
  window.OrysaBoards.penalty=(root,s,send,t)=>{
    const b=s.board, me=s.me, last=b.last;
    const shoot=b.shooter===me, active=!b.done && b.pick===null;
    const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
    const key=[s.id,me,b.shot].join("/");
    const fresh=draft?.key!==key;
    if(fresh)draft={key,aim:{x:shoot?75:50,y:shoot?69:50,power:50,spin:0}};
    const aim=b.pick?{...b.pick}:draft.aim;
    const label=shoot?t("Твій удар","Your kick"):t("Ти на воротах","You're in goal");
    const outcome={
      goal:t("Гол!","Goal!"),save:t("Сейв!","Saved!"),
      post:t("Каркас воріт","Woodwork"),miss:t("Повз ворота","Wide")
    };
    root.classList.add("op-penalty");
    const layout=make(root,"div","op-layout");
    layout.dataset.role=shoot?"strike":"keeper";
    const field=make(layout,"div","op-field");
    const canvas=make(field,"canvas","op-pitch");
    canvas.tabIndex=active?0:-1;
    canvas.setAttribute("role",active?"group":"img");
    // Keep the two kick histories in the same order as the arena scoreboard.
    let latestDot;
    if(b.shot&&b.history?.length){
      const row=make(field,"div","op-attempts");
      const start=b.shot>10?10+2*Math.floor((b.shot-11)/2):0;
      for(const side of [me,1-me]){
        const group=make(row,"div","op-side");
        make(group,"span","",side===me?t("Ти","You"):s.solo?t("Бот","Bot"):t("Друг","Rival"));
        for(let i=start+side;i<start+(start?2:10);i+=2){
          const goal=b.history[b.history.length-b.shot+i];
          const dot=make(group,"b",goal==null?"":goal?"op-in":"op-out",goal==null?"":goal?"✓":"×");
          if(i===b.shot-1)latestDot={dot,goal};
          dot.setAttribute("aria-label",goal==null?t("Далі","Pending"):goal?outcome.goal:t("Без гола","No goal"));
        }
      }
    }
    const panel=make(layout,"div","op-panel");
    const title=make(panel,"div","op-title");
    make(title,"strong","",b.done?t("Серію завершено","Shootout over"):label);
    const round=Math.ceil((b.shot+(b.done?0:1))/2);
    make(title,"span","op-round",round<=5?t("Раунд ","Round ")+round+" / 5":t("До переваги","Sudden death"));
    const hint=make(panel,"div","op-hint");
    const feedback=make(field,"div","op-feedback");
    feedback.setAttribute("role","status");
    const result=last?(last.shooter===me?t("Твій удар","Your kick"):t("Удар суперника","Their kick"))+" · "+outcome[last.result]:"";
    const curl=make(panel,"div","op-curl");
    curl.setAttribute("role","group");
    curl.setAttribute("aria-label",t("Закрутка","Curl"));
    curl.hidden=!shoot||!active;
    const curlLeft=make(curl,"button","op-curl-left","↶");
    const curlReset=make(curl,"button","op-curl-reset");
    const curlRight=make(curl,"button","op-curl-right","↷");
    curlLeft.setAttribute("aria-label",t("Закрутити ліворуч","Curl left"));
    curlRight.setAttribute("aria-label",t("Закрутити праворуч","Curl right"));
    const rangeArea=make(panel,"div","op-range");
    const powerLabel=make(rangeArea,"label","op-power");
    const value=make(powerLabel,"span","op-value");
    const power=make(powerLabel,"input","op-slider");
    power.type="range";power.min=0;power.max=100;power.value=aim.power??50;
    power.setAttribute("aria-label",t("Сила удару","Kick power"));
    rangeArea.hidden=!shoot||!active;
    const controls=make(panel,"div","op-controls");
    const replay=make(controls,"button","op-replay",t("↻ Повтор","↻ Replay"));
    replay.hidden=!last;
    const confirm=make(controls,"button","op-confirm",shoot?t("Удар!","Kick!"):t("Стрибок!","Dive!"));
    confirm.hidden=!active;
    const impact=last?.result==="goal"?netImpact(last):null;
    let sprite;
    const ctx=canvas.getContext("2d",{alpha:false});
    const turf=document.createElement("canvas");
    const ready=document.createElement("canvas");
    const readyCtx=ready.getContext("2d",{alpha:false});
    const back=turf.getContext("2d",{alpha:false});
    let c, frame=0, timeline=null, pointer=null, announced=false, hit=false, dragFrame=0;
    const direction=()=>[
      aim.x<36?t("ліворуч","left"):aim.x>64?t("праворуч","right"):t("по центру","centre"),
      aim.y<33?t("низ","low"):aim.y>66?t("верх","high"):t("середина","middle")
    ].join(", ");
    function details(){
      if(b.done)hint.textContent=result;
      else if(!active)hint.textContent=t("Вибір зафіксовано · ","Locked · ")+direction();
      else if(!shoot)hint.textContent=t("Торкнися воріт і натисни «Стрибок!»","Tap the goal, then Dive!");
      else if(aim.spin)hint.textContent=(aim.spin>0?t("Закрутка праворуч","Right curl"):t("Закрутка ліворуч","Left curl"))+" · "+Math.abs(aim.spin)+"%";
      else if(aim.power>67)hint.textContent=t("Сильний удар летить вище й ширше.","Hard shots fly higher and wider.");
      else if(aim.power<34)hint.textContent=t("Слабкий удар летить нижче.","Soft shots drop lower.");
      else hint.textContent=t("Торкнися воріт або змахни від м’яча.","Tap the goal or flick from the ball.");
      if(!curl.hidden){
        const name=t("Закрутка","Curl");
        curlLeft.setAttribute("aria-pressed",String(aim.spin<0));
        curlRight.setAttribute("aria-pressed",String(aim.spin>0));
        curlReset.textContent=name+(aim.spin?" "+(aim.spin>0?"+":"")+aim.spin+"%":"");
        curlReset.setAttribute("aria-label",curlReset.textContent+" · "+t("Скинути","Reset"));
      }
      power.value=aim.power??50;
      value.textContent=t("Сила ","Power ")+power.value+"%";
      power.style.setProperty("--power",power.value+"%");
      canvas.setAttribute("aria-label",active?label+". "+direction()+". "+
        t("Стрілки для прицілу. Enter для підтвердження.","Arrow keys to aim. Enter to confirm.")+
        (shoot?t(" Page Up і Page Down для закрутки."," Page Up and Page Down to curl."):""):
        b.done?result:hint.textContent);
    }
    function flightStatus(pending){
      if(root.classList.contains("op-flight")===pending)return;
      root.classList.toggle("op-flight",pending);
      root.setFlight?.(pending);
      if(latestDot){
        const {dot,goal}=latestDot;
        dot.className=pending?"":goal?"op-in":"op-out";
        dot.textContent=pending?"":goal?"✓":"×";
        dot.setAttribute("aria-label",pending?t("Далі","Pending"):goal?outcome.goal:t("Без гола","No goal"));
      }
      if(b.done)hint.style.visibility=pending?"hidden":"";
    }
    // Keep the last successful outcome visible without covering the new target.
    function idle(){
      flightStatus(false);
      timeline=null;
      cancelAnimationFrame(frame);
      feedback.hidden=!last || b.done;
      feedback.textContent=result;
      if(active&&shoot&&(pointer?.swipe&&pointer.length>4||aim.spin)){
        feedback.hidden=false;
        const sim=preview(aim);
        const [dx,dy]=flight(sim,sim.seconds);
        const wide=Math.abs(dx)>=3.55||dy>=2.33;
        feedback.textContent=(wide?t("Поза ціллю","Off target"):value.textContent)+
          (aim.spin?"  ·  "+(aim.spin>0?"↷ ":"↶ ")+Math.abs(aim.spin)+"%":"");
      }
      replay.removeAttribute("data-playing");
      replay.textContent=t("↻ Повтор","↻ Replay");
      if(!ctx||!c)return;
      if(b.done&&last){
        ctx.drawImage(turf,0,0,c.w,c.h);
        goal(ctx,c,null);
        moment(last.seconds);
      }else{
        ctx.drawImage(ready,0,0,c.w,c.h);
        if(!shoot)goalkeeper(sprite,ctx,c,[(aim.x-50)*.068,.24+aim.y*.02],0,0,true);
        if(pointer?.swipe&&pointer.trail.length>1){
          ctx.lineJoin="round";
          line(ctx,pointer.trail,"#62ffda4a",7);
          line(ctx,pointer.trail,"#a3fff3ba",2);
        }
        crosshair(ctx,c,aim,shoot,!active);
        football(ctx,c,[0,.11,11],.46);
      }
    }
    function moment(elapsed){
      const {seconds,keeper}=last;
      const pos=path(last,elapsed,impact);
      const progress=clamp(elapsed/seconds);
      const after=max(0,elapsed-seconds);
      const dive=keeper.slice();
      if(last.result==="save"){
        const capture=flight(last,seconds);
        dive[0]=capture[0];dive[1]=capture[1];
      }
      goalkeeper(sprite,ctx,c,dive,progress,after/.42,false,last.result==="save");
      if(elapsed<.18){
        ctx.save();
        ctx.globalAlpha=1-ease((elapsed-.03)/.15);
        striker(sprite,ctx,c,clamp(1+elapsed/.51),elapsed/.2);
        ctx.restore();
      }
      if(!reduced&&elapsed>0&&elapsed<.34){
        // Blades of turf follow short ballistic arcs from the boot. Draw in
        // metre coordinates so the effect stays on the spot in both layouts.
        const speed=-last.velocity[2];
        ctx.save();
        ctx.globalAlpha=.9*(1-elapsed/.34);
        for(let i=0;i<13;i++){
          const leaf=t=>[.07*sin(i*5)+t*.046*speed*sin(i*1.9),
            (.77+.085*i)*t-4.905*t*t,11-.06*speed*t*(1+.44*cos(i*4))];
          const p=leaf(elapsed);
          if(p[1]<=0)continue;
          line(ctx,[c.at(...leaf(max(0,elapsed-.019))),c.at(...p)],
            i%2?"#ceea71":"#47953e",max(1,.009*c.scale(p[2])));
        }
        ctx.restore();
      }
      const roll=clamp(elapsed,0,seconds)+after*(impact ? .18 : .42);
      if(last.spin && elapsed>0 && after<.12 && !reduced){
        const tail=[];
        for(let i=0;i<=12;i++)tail.push(c.at(...path(last,max(0,elapsed-(12-i)*.009),impact)));
        line(ctx,tail,"#98ffef97",max(1.5,c.unit*.055));
      }
      football(ctx,c,pos,.46+roll*21,.23+roll*(last.spin||0)*.235);
    }
    function drawReplay(now){
      if(!root.isConnected || timeline===null || !c || !last)return;
      const sec=(now-timeline)/1000;
      const elapsed=(sec-.51)*.64;
      const after=elapsed-last.seconds;
      if(after>.66){idle();return;}
      const force=clamp(-last.velocity[2]/34);
      if(elapsed>=0&&!hit){hit=true;root.sound?.("strike",force);}
      if(after>=0&&!announced){
        announced=true;
        flightStatus(false);
        feedback.textContent=result;
        root.sound?.(last.result==="save"?"bump":last.result,force);
      }
      ctx.drawImage(turf,0,0,c.w,c.h);
      if(impact&&elapsed>impact.time)goal(ctx,c,impact,elapsed-impact.time);
      else goal(ctx,c);
      moment(elapsed);
      frame=requestAnimationFrame(drawReplay);
    }
    function play(first=false){
      if(timeline!==null){idle();return;}
      if(!last||!ctx||!c)return;
      hit=announced=false;
      if(first&&!reduced)flightStatus(true);
      timeline=performance.now();
      feedback.hidden=false;
      feedback.textContent=t("Повтор","Replay");
      replay.dataset.playing="";
      replay.textContent=t("Пропустити","Skip");
      if(reduced){
        // Show a single contact frame, still dismissible with the same button.
        ctx.drawImage(turf,0,0,c.w,c.h);
        goal(ctx,c,null);
        moment(last.seconds);
        feedback.textContent=result;
        replay.textContent=t("Назад","Back");
      }else frame=requestAnimationFrame(drawReplay);
    }
    function resize(){
      const w=canvas.clientWidth,h=canvas.clientHeight;
      if(!w||!h||!ctx||!back||!readyCtx||!root.isConnected)return;
      if(c && c.w===w&&c.h===h)return;
      if(pointer){
        cancelAnimationFrame(dragFrame);dragFrame=0;
        Object.assign(aim,pointer.original);pointer=null;details();
      }
      c=camera(w,h);
      const density=min(2,max(1,window.devicePixelRatio||1),Math.sqrt(1350000/(w*h)));
      // Match the tiny goalie in the distance to its actual display size.
      // Keep the close-up striker sharper, bounded by the old pixel budget.
      sprite=figures(clamp(Math.ceil(3.7*c.scale(.29)*density),124,348),
        clamp(Math.ceil(2.2*c.scale(11.13)*density),240,536));
      ready.width=turf.width=canvas.width=Math.round(w*density);
      ready.height=turf.height=canvas.height=Math.round(h*density);
      for(const plane of [ctx,back,readyCtx])plane.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
      stadium(back,c);
      // Cache the stationary meshes so touch aiming never re-rasterises the keeper.
      readyCtx.drawImage(turf,0,0,w,h);
      goal(readyCtx,c,null);
      if(shoot)goalkeeper(sprite,readyCtx,c,[0,1],0,0);
      idle();
    }
    details();
    resize();
    if(window.ResizeObserver)new ResizeObserver(resize).observe(canvas);
    if(last&&fresh&&!reduced)play(true);
    replay.onclick=()=>play();
    if(!active)return;

    power.oninput=()=>{
      aim.power=Number(power.value);
      details();idle();
    };
    function spinBy(step){
      if(pointer||confirm.disabled)return;
      aim.spin=step?clamp(aim.spin+step,-100,100):0;
      details();idle();
    }
    curlLeft.onclick=()=>spinBy(-20);
    curlReset.onclick=()=>spinBy(0);
    curlRight.onclick=()=>spinBy(20);
    async function commit(){
      if(!root.isConnected||pointer||confirm.disabled)return;
      confirm.disabled=true;idle();
      const choice={x:aim.x,y:aim.y};
      if(shoot){
        choice.power=aim.power;
        if(aim.spin)choice.spin=aim.spin;
      }
      try{await send(choice);}
      finally{if(root.isConnected)confirm.disabled=false;}
    }
    // Chromium may suppress the compatibility click after a drag on the pitch.
    // Accept a tap released inside the button, then consume its synthetic click.
    let pressed=null, touchEnd=-Infinity;
    confirm.onpointerdown=e=>{
      if(!e.isPrimary)return;
      touchEnd=-Infinity;
      pressed=e.pointerType==="touch"?e.pointerId:null;
    };
    confirm.onpointercancel=()=>{pressed=null;};
    confirm.onpointerup=e=>{
      if(e.pointerId!==pressed)return;
      pressed=null;
      touchEnd=e.timeStamp;
      const r=confirm.getBoundingClientRect();
      if(e.clientX>=r.left&&e.clientX<r.right&&e.clientY>=r.top&&e.clientY<r.bottom)commit();
    };
    confirm.onclick=e=>{
      if(e.detail&&e.timeStamp-touchEnd<800)return;
      commit();
    };
    function adjust(x,y){
      aim.x=Math.round(clamp(x,0,100));
      aim.y=Math.round(clamp(y,0,100));
    }
    canvas.onkeydown=e=>{
      const n=e.shiftKey?1:5;
      const step={ArrowLeft:[-n,0],ArrowRight:[n,0],ArrowUp:[0,n],ArrowDown:[0,-n]}[e.key];
      if(step)adjust(aim.x+step[0],aim.y+step[1]);
      else if(e.key==="Home"){adjust(50,50);aim.spin=0;}
      else if(shoot&&(e.key==="PageUp"||e.key==="PageDown"))aim.spin=clamp(aim.spin+(e.key==="PageUp"?10:-10),-100,100);
      else if(e.key==="Enter"||e.key===" "){e.preventDefault();if(!e.repeat)commit();return;}
      else return;
      e.preventDefault();
      details();idle();
    };
    function point(event){
      const r=canvas.getBoundingClientRect();
      return [event.clientX-r.left,event.clientY-r.top];
    }
    // Integrate the signed area between the stroke and its start/end chord.
    // A straight diagonal has no spin, regardless of pointer sampling rate.
    function trace(p,x,y,stamp){
      const length=hypot(x-p.lastX,y-p.lastY);
      if(length>0){
        p.area+=((p.lastX+x)*.5-p.x)*(p.lastY-y);
        p.length+=length;
        p.lastX=x;p.lastY=y;
        p.trail.push([x,y]);
        if(p.trail.length>64)p.trail=p.trail.filter((_,i)=>i%2===0);
      }
      const up=p.y-y, right=x-p.x;
      if(up<9)return;
      const chord=hypot(up,right);
      const bend=(right*up*.5-p.area)/chord;
      const deadzone=max(2,.012*chord);
      const fullBend=max(10,min(.20*chord,c.unit*.62));
      aim.spin=Math.round(100*Math.sign(bend)*clamp((Math.abs(bend)-deadzone)/fullBend));
      // Normalise by the distance to the middle of the goal so a short
      // landscape drag and a long portrait drag are comparable.
      const travel=min(p.length,chord*1.4)/p.reference;
      const speed=travel*1000/max(65,stamp-p.start);
      aim.power=Math.round(clamp(8+26*min(1.8,travel)+46*clamp(speed/6),0,100));
    }
    function aimAt(event){
      const p=pointer;
      if(!p||p.id!==event.pointerId)return;
      const [x,y]=point(event);
      const [l,bottom]=shoot?c.at(-3.5,.11):c.at(-3.4,.24);
      const [r,top]=shoot?c.at(3.5,2.30):c.at(3.4,2.24);
      if(p.swipe){
        for(const sample of event.getCoalescedEvents?.()||[]){
          const [sx,sy]=point(sample);
          trace(p,sx,sy,sample.timeStamp);
        }
        trace(p,x,y,event.timeStamp);
        const up=p.y-y;
        p.release=up>=max(18,p.reference*.32)&&y<=bottom+min(12,c.h*.042)&&y>=0&&x>=0&&x<=c.w;
        if(up<9)return;
        if(y>bottom){
          const multiplier=(p.y-(top+bottom)/2)/up;
          adjust(50+(x-p.x)*multiplier/(r-l)*100,clamp(up/(p.y-bottom),.10,1)*50);
          return;
        }
      }
      adjust((x-l)/(r-l)*100,(bottom-y)/(bottom-top)*100);
    }
    function refresh(){
      dragFrame=0;
      if(root.isConnected){details();idle();}
    }
    canvas.onpointerdown=e=>{
      if(!c||e.button!==0||!e.isPrimary||pointer||confirm.disabled)return;
      const [x,y]=point(e);
      canvas.setPointerCapture(e.pointerId);
      const [bx,by]=c.at(0,.11,11);
      const swipe=shoot&&hypot(x-bx,y-by)<clamp(.24*c.scale(11),23,44);
      pointer={id:e.pointerId,x,y,swipe,original:{...aim},start:e.timeStamp,
        reference:max(1,by-c.at(0,1.205)[1]),length:0,area:0,lastX:x,lastY:y,trail:[[x,y]]};
      // A target tap changes just the aim. Preserve the chosen curl and power.
      aimAt(e);refresh();
    };
    canvas.onpointermove=e=>{
      if(pointer?.id!==e.pointerId)return;
      aimAt(e);
      if(!dragFrame)dragFrame=requestAnimationFrame(refresh);
    };
    function finish(event,cancelled){
      const p=pointer;
      if(!p||p.id!==event.pointerId)return;
      cancelAnimationFrame(dragFrame);
      if(!cancelled)aimAt(event);
      pointer=null;
      if(cancelled||(p.swipe&&!p.release))Object.assign(aim,p.original);
      refresh();
      // Fast sweeps dive immediately. Slower drags still allow fine tuning.
      const [x,y]=point(event);
      const dive=!shoot&&hypot(x-p.x,y-p.y)>=max(24,min(c.w,c.h)*.14)
        &&event.timeStamp-p.start<=205&&x>=0&&y>=0&&x<=c.w&&y<=c.h;
      if(!cancelled&&(p.swipe&&p.release||dive))commit();
    }
    canvas.onpointerup=e=>finish(e,false);
    canvas.onlostpointercapture=canvas.onpointercancel=e=>finish(e,true);
  };
})();

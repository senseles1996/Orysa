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
    // Separate aluminium chassis, elastomer bumper, and recessed light strips.
    w.box(0,-.47,0,6.68,.62,11.50,'#101631',{round:.15,edge:true,metal:.7});
    w.box(0,-.24,0,6.61,.13,11.42,satin,steel);
    w.box(0,-.11,0,6.58,.206,11.40,'#142142',varnish);
    w.box(0,-.026,0,6,.045,10.80,'#0b1835');
    for(const side of [-1,1]){
      const color=side>0?ice:pink;
      w.box(side*3.16,.052,0,.32,.31,11.14,carbon,steel);
      w.box(side*3.18,.189,0,.247,.07,11.04,'#32476b',steel);
      w.box(side*3.28,.226,0,.04,.034,10.92,satin,steel);
      for(const z of [-2.77,2.77]){
        const tone=z>0?ice:pink;
        w.box(side*3.054,.225,z,.073,.034,5.35,tone);
        w.box(side*3.181,.227,z,.127,.021,5.13,'#060e20');
        for(let i=-2;i<=2;i++){
          w.box(side*3.185,.246,z+i*.133,.105,.014,.065,tone,{ry:side*Math.sign(z)*31});
        }
        for(const dir of [-1,1])
          w.box(side*3.18,.244,z+dir*1.245,.03,.03,1.51,'#7289a4',steel);
      }
      for(const wing of [-1,1]){
        w.box(wing*2.19,.05,side*5.57,2.08,.33,.34,carbon,steel);
        w.box(wing*2.19,.224,side*5.474,2.08,.038,.072,color);
        w.box(wing*2.22,.224,side*5.635,1.93,.035,.037,satin,steel);
        w.cylinder(wing*1.225,.112,side*5.43,.14,.32,'#91a7ca',steel);
        w.cylinder(wing*1.225,.28,side*5.43,.101,.036,color);
        w.cylinder(wing*1.225,.303,side*5.43,.05,.015,carbon);
        w.cylinder(wing*3.11,.118,side*5.48,.201,.29,'#8297b2',steel);
        w.cylinder(wing*3.11,.273,side*5.48,.155,.035,carbon);
        w.cylinder(wing*3.11,.293,side*5.48,.097,.023,color);
        w.cylinder(wing*3.11,.311,side*5.48,.061,.02,carbon);
        w.box(wing*3.11,.325,side*5.48,.094,.012,.02,satin,{ry:wing*side*42});
        // Flush fasteners sit outside the striking surface.
        for(const z of [.56,4.98]){
          w.cylinder(wing*3.155,.22,side*z,.065,.052,'#8096b5',steel);
          w.cylinder(wing*3.155,.25,side*z,.032,.014,carbon);
        }
      }
      w.box(0,-.047,side*5.64,2.28,.061,.54,'#020614');
      for(let i=-6;i<=6;i++)w.box(i*.155,.005,side*5.55,.016,.038,.26,'#4c5a74',steel);
      w.box(0,.01,side*5.84,2.53,.15,.38,'#273551',varnish);
      w.box(0,.099,side*5.84,2.38,.04,.293,'#020616',varnish);
      w.box(0,.106,side*6.014,2.42,.042,.032,color);
      for(const x of [-2.29,2.29]){
        w.box(x,-.456,side*5.72,1.62,.3,.062,'#354369',varnish);
        w.box(x,-.453,side*5.76,1.54,.177,.042,carbon);
        for(let i=-3;i<=3;i++)w.box(x+.183*i,-.45,side*5.784,.115,.05,.02,color);
      }
    }
  }

  function tennisTable(w){
    // Porcelain lines stop at the playing surface, above the maple edge.
    for(const side of [-1,1]){
      const z=side*2.71;
      w.box(0,-.355,z,6.08,.39,5.40,'#101d39',varnish);
      w.box(0,-.151,z,6.11,.09,5.40,'#e5ac77');
      w.box(0,-.059,z,6.12,.111,5.4,'#09667a',{rough:.62});
      w.box(0,0,z,.026,.016,5.3,'#e2ffff');
      w.box(0,.002,side*5.33,6,.016,.078,'#f4ffff');
      w.box(0,-.357,side*5.419,4.05,.25,.042,'#203959',steel);
      w.box(0,-.357,side*5.449,3.9,.19,.026,'#050c22');
      w.box(0,-.56,side*5.393,5.68,.042,.056,'#8bafcf',steel);
      w.box(0,-1.12,side*4.78,5.14,.14,.17,'#274963',steel);
      for(const wing of [-1,1]){
        w.box(wing*2.96,0,z,.078,.016,5.32,'#e6ffff');
        w.box(wing*3.045,-.09,z,.07,.18,5.41,'#10263a',steel);
        w.box(wing*3.096,-.276,z,.035,.084,5.12,'#bb926b',steel);
        w.box(wing*3.047,-.018,side*5.23,.11,.11,.37,'#ffc777',steel);
        w.box(wing*2.54,-.97,side*4.84,.21,1.37,.21,'#334572',steel);
        w.box(wing*2.54,-1.52,side*4.84,.266,.32,.267,'#0a1730',varnish);
        w.cylinder(wing*2.54,-1.70,side*4.84,.19,.13,'#536b86',steel);
        w.cylinder(wing*2.54,-1.79,side*4.84,.197,.065,'#0e1421');
        w.box(wing*2.48,-.252,side*5.418,.68,.044,.042,'#ffce89',steel);
        for(let j=0;j<5;j++)
          w.box(wing*(2.23+j*.122),-.39,side*5.426,.045,.13,.031,'#486586',{rz:-24*wing});
        w.box(wing*2.93,-.285,side*5.421,.18,.42,.042,satin,varnish);
        w.cylinder(wing*2.93,-.30,side*5.45,.039,.018,carbon,{rx:90});
        w.box(wing*1.78,-.96,side*4.84,1.67,.09,.12,'#496186',{rz:wing*-32});
        w.cylinder(wing*2.54,-.94,side*4.95,.06,.037,'#adc6de',{rx:90});
      }
    }
    for(const x of [-3.16,3.16]){
      w.cylinder(x,.12,0,.083,1.04,'#182e45',steel);
      w.cylinder(x,.635,0,.105,.08,'#ffc785',steel);
      w.cylinder(x,.697,0,.083,.06,'#395979',steel);
      w.cylinder(x,.736,0,.045,.017,'#d9ecff',steel);
      w.box(x*.966,-.29,0,.41,.15,.31,'#91a6c9',steel);
      w.cylinder(x,.29,0,.094,.24,'#40649b',steel);
      w.cylinder(x,.29,.096,.06,.09,'#ccdeef',{rx:90,...steel});
      w.box(x*.985,.019,0,.31,.063,.31,'#15213c',steel);
      w.box(x*.995,-.49,0,.18,.29,.14,'#192649',varnish);
    }
    w.box(0,.315,0,6.19,.55,.024,'#0d2538');
    w.box(0,.613,0,6.34,.057,.055,'#efffff');
  }

  function mallet(w,x,z,side,lift){
    const color=side>0?ice:pink, edge=side>0?'#057e99':'#ba1444';
    const layer=(h,r,d,tone,mat=steel)=>w.cylinder(x,lift+h,z,r,d,tone,mat);
    layer(.056,.486,.097,carbon);
    layer(.122,.515,.066,edge);
    layer(.172,.514,.042,color);
    layer(.214,.502,.045,carbon);
    layer(.245,.471,.02,color);
    layer(.27,.433,.044,edge);
    layer(.293,.365,.018,'#0a1122');
    for(let i=0;i<8;i++){
      const a=i*Math.PI/4;
      w.box(x+.308*Math.cos(a),lift+.306,z+.308*Math.sin(a),.107,.027,.023,
        i%2?edge:color,{ry:-45*i+14});
    }
    layer(.345,.24,.069,color);
    layer(.444,.214,.143,carbon);
    layer(.505,.226,.042,satin);
    w.ellipsoid(x,lift+.568,z,.278,.125,.278,edge,steel);
    layer(.661,.209,.039,color);
    layer(.685,.157,.029,carbon);
    layer(.71,.084,.024,edge);
    layer(.732,.041,.022,'#eeffff');
  }
  function paddle(w,x,z,side,sweep,grip){
    // All plies, the neck and the flared handle share the same blade basis.
    // The contact centre stays on the simulation's .87 plane during a stroke.
    const angle=grip*(56-sweep*16),a=angle*Math.PI/180;
    // At mid-switch the handle turns towards the camera, clear of the table.
    const pitch=Math.min(73-9*sweep,Math.asin(Math.min(1,.52/Math.cos(a)))*180/Math.PI);
    const tilt=pitch*Math.PI/180;
    const sx=Math.sin(a),cx=Math.cos(a),st=Math.sin(tilt),ct=Math.cos(tilt);
    const centre=(length,sideways=0,lift=0)=>[
      x+sx*(length*st-lift*ct)+sideways*cx,
      .87-cx*(length*st-lift*ct)+sideways*sx,
      z+length*ct+lift*st
    ];
    const bat=(d,r,h,color,rough=.69)=>w.cylinder(...centre(0,0,d),r,h,color,{rx:pitch,rz:angle,rough});
    const handle=(d,len,rad,color)=>w.cylinder(...centre(d),rad,len,color,{rx:pitch-90,rz:angle});
    const stripe=(d,dx,depth,width,len,color)=>w.box(...centre(d,dx,depth),
      width,len,.018,color,{rx:pitch-90,rz:angle});
    const rubber=side>0?'#ff3959':'#1b5689';
    const trim=side>0?'#ffb790':'#88eaff';
    handle(.84,.88,.139,'#dda668');
    handle(.68,.28,.146,'#553323');
    handle(1.02,.60,.159,'#0b263d');
    handle(1.26,.122,.174,'#deb276');
    handle(1.29,.046,.178,'#392922');
    stripe(.98,0,.157,.091,.55,'#f3c578');
    for(const wing of [-1,1])stripe(.98,wing*.09,.132,.024,.53,trim);
    bat(0,.586,.149,'#fee3a9');
    bat(.008,.589,.029,'#844f2d');
    bat(-.09,.575,.039,'#101725');
    bat(.089,.579,.04,'#10162a');
    bat(.114,.561,.031,rubber);
    // Impressed twin circles and a pair of small grooves turn with the face.
    const stamp=(dx,d,rad,color)=>w.cylinder(...centre(.26,dx,d),rad,.008,color,{rx:pitch,rz:angle,rough:.84});
    for(const wing of [-1,1]){
      stamp(wing*.076,.134,.088,trim);
      stamp(wing*.076,.144,.051,rubber);
      stripe(.40,wing*.062,.132,.095,.028,trim);
    }
  }

  // In the receiver's coordinates, predict the first table bounce only.
  // This is a visual guide. No positions or commands go back to the server.
  function landing(ball,motion){
    if(!motion||motion.landed||motion.vz<=0)return null;
    const [x,z,h]=ball,{vz,spin,dt}=motion;
    const vx=motion.vx+spin*dt,vy=motion.vy-24*dt;
    const t=(vy+Math.sqrt(vy*vy+48*Math.max(0,h-.147)))/24;
    const tx=x+(vx+.5*spin*t)*t,tz=z+vz*t;
    if(!(t>.012&&tz>0&&tz<=5.4&&Math.abs(tx)<=3))return null;
    // Reject shots that will first land on the server's half or clip the net.
    const untilNet=-z/vz;
    if(z<0&&h+(vy-12*untilNet)*untilNet<=.787)return null;
    // A strong cut may travel wide before curving back over the table.
    const turn=spin ? -vx/spin : 0;
    if(turn>0&&turn<t&&Math.abs(x+.5*vx*turn)>3.147)return null;
    return [tx,tz,t];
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
    function farPanel(){
      // Place the far score strip above the racket's highest swing,
      // including the shallow projection used by the video dock.
      return height/2-k*(5.4*Math.sin(angle*Math.PI/180)+1.10);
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
        const ring=(x,z,r,col,pen=.035)=>{
          c.strokeStyle=col;c.lineWidth=k*pen;
          c.beginPath();c.ellipse(...xy(x,0,z),k*r,k*r*vertical,0,0,Math.PI*2);c.stroke();
        };
        // A perforated indigo laminate with under-lit goal areas. Paint the
        // fixed optics once; only live points and impacts are composited later.
        for(let i=-18;i<=18;i++)for(let j=-33;j<=33;j++){
          const [u,v]=xy(i*.159,0,j*.158);
          disc(c,u,v+.012*k,.017*k,.017*k*vertical,'#b5deff37');
          disc(c,u,v,.017*k,.017*k*vertical,'#04081cbc');
        }
        for(const side of [-1,1]){
          const tone=side>0?ice:pink;
          c.save();
          const [x1,y1]=xy(-2.99,0,side*5.34);
          c.beginPath();c.rect(x1,y1,5.98*k,cy-y1);c.clip();
          const shade=c.createLinearGradient(cx,y1,cx,cy);
          shade.addColorStop(0,tone+'38');shade.addColorStop(.57,tone+'0d');shade.addColorStop(1,'#080e3300');
          c.fillStyle=shade;c.fillRect(x1,y1,5.98*k,cy-y1);
          // Recessed perimeter channels and diagonal end-zone inlays.
          for(const wing of [-1,1]){
            glow(c,...xy(wing*2.98,0,side*3.58),1.45*k,3.18*k*vertical,tone+'34');
            const at=(x,z)=>xy(wing*x,0,side*z);
            line(c,tone+'99',k*.022,at(2.85,.12),at(2.85,4.65),at(2.31,5.19),at(1.58,5.19));
            line(c,tone+'57',k*.024,at(2.75,3.9),at(2.75,4.6),at(2.27,5.09),at(1.81,5.09));
            for(let i=0;i<8;i++){
              const z=1.88+i*.149;
              line(c,tone+'73',k*.032,at(2.99,z),at(2.84,z+.081));
            }
            line(c,tone+'2e',k*.106,at(3,1.34),at(1.87,2.47),at(.72,2.47));
            line(c,tone+'80',k*.022,at(3,1.2),at(1.81,2.39),at(.69,2.39));
            line(c,tone+'ac',k*.043,at(2.85,2.76),at(2.61,2.76));
            const x=wing*1.846,z=side*3.48;
            ring(x,z,.52,tone+'a0',.026);
            ring(x,z,.438,tone+'4e',.018);
            disc(c,...xy(x,0,z),.081*k,.081*k*vertical,tone);
            for(const d of [-1,1]){
              line(c,tone+'da',k*.033,xy(x+.36*d,0,z),xy(x+.62*d,0,z));
              line(c,tone+'da',k*.033,xy(x,0,z+.36*d),xy(x,0,z+.62*d));
            }
          }
          line(c,tone+'90',k*.025,xy(-2.84,0,side*2.76),xy(2.84,0,side*2.76));
          disc(c,...xy(0,0,side*5.38),1.30*k,1.30*k*vertical,'#0718388e');
          glow(c,...xy(0,0,side*5.38),1.47*k,1.33*k*vertical,tone+'55');
          ring(0,side*5.38,1.31,tone,.045);
          ring(0,side*5.38,1.415,tone+'81',.016);
          c.restore();
          glow(c,...xy(0,0,side*5.54),1.63*k,.57*k,tone+'51');
          for(const x of [-3.05,3.05]){
            glow(c,...xy(x,.21,side*2.71),.48*k,3.31*k*vertical,tone+'66');
            glow(c,...xy(x,.21,side*5.5),.62*k,.61*k,tone+'4b');
          }
        }
        const enamel=c.createLinearGradient(cx,cy-1.31*k*vertical,cx,cy+1.31*k*vertical);
        enamel.addColorStop(0,pink+'ca');enamel.addColorStop(.5,'#c8d8ff9c');enamel.addColorStop(1,ice+'ca');
        glow(c,cx,cy,1.9*k,1.86*k*vertical,'#235ec47e');
        disc(c,cx,cy,1.15*k,1.15*k*vertical,'#05132fa1');
        ring(0,0,1.16,enamel,.039);ring(0,0,1.069,'#afbeff58',.018);
        for(const d of [-1,1]){
          line(c,'#bcdcff83',.026*k,xy(1.18*d,0,0),xy(2.97*d,0,0));
          line(c,'#bbdcffce',.044*k,xy(2.44*d,0,0),xy(2.97*d,0,0));
        }
        for(let i=0;i<48;i++){
          const theta=i*Math.PI/24, dx=Math.cos(theta), dz=Math.sin(theta);
          const r=i%4?1.279:1.368;
          line(c,enamel,i%4?k*.016:k*.035,xy(1.213*dx,0,1.213*dz),xy(r*dx,0,r*dz));
        }
        for(const dir of [-1,1])ring(.313*dir,0,.423,dir>0?ice+'93':pink+'a0',.079);
      }else{
        // The floor sits behind the opaque meshes. Keep the margins clear
        // for the player's hand, with dim light reflecting from the apron.
        c.save();c.globalCompositeOperation='destination-over';
        const boardY=farPanel();
        // Dark rubber arena flooring. A small reflection starts underneath
        // each plinth and disappears before the safe area for the controls.
        for(const wing of [-1,1]){
          glow(c,...xy(wing*2.49,-1.83,4.9),.85*k,.22*k,'#02081bfc');
          glow(c,...xy(wing*2.5,-1.82,4.84),.28*k,.58*k,'#6bddff32');
          const strip=(x,y)=>[cx+wing*k*x,boardY+y*k];
          line(c,'#bed7d331',k*.018,strip(1.44,0),strip(3.10,0),strip(3.47,.37),strip(3.47,2.08));
          line(c,'#fcd99a7d',k*.022,strip(1.67,0),strip(3.10,0),strip(3.47,.37),strip(3.47,.78));
          for(let i=0;i<3;i++){
            const start=1.72+i*.435;
            line(c,'#8bd3ff9e',k*.048,strip(start,.095),strip(start+.34,.095));
            glow(c,...strip(start+.17,.12),.8*k,.63*k,'#6bbdff55');
          }
          const edge=c.createLinearGradient(cx,boardY+.66*k,cx,cy+6.4*k*vertical);
          edge.addColorStop(0,'#8cddec48');edge.addColorStop(.28,'#75d9fb0f');
          edge.addColorStop(.82,'#88d5f321');edge.addColorStop(1,'#83d5e100');
          line(c,edge,k*.021,strip(3.47,.78),[cx+wing*k*3.47,cy+6.4*k*vertical]);
        }
        c.lineCap='round';
        for(const [thickness,offset,tone] of [[.24,.006,'#061023'],[.36,.03,'#0a1830'],[.39,0,'#567697']]){
          line(c,tone,k*thickness,[cx-1.32*k,boardY+offset*k],[cx+1.32*k,boardY+offset*k]);
        }
        for(let i=-6;i<=6;i++){
          const dx=k*i*.56;
          const flood=c.createLinearGradient(cx,boardY,cx,cy+height*.5);
          flood.addColorStop(0,'#cfecff24');flood.addColorStop(.5,'#b7dee90e');flood.addColorStop(1,'#b7dee900');
          line(c,flood,k*.009,[cx+dx,boardY],[cx+dx,cy+height*.5]);
        }
        glow(c,cx,cy+.36*k,k*4.8,k*(5.95*vertical+1.3),'#02081cff');
        glow(c,cx,cy+.26*k,k*5.4,k*(6.34*vertical+1.9),'#0c8d9855');
        c.restore();
        for(const sign of [-1,1]){
          c.save();
          c.beginPath();c.rect(cx-2.92*k,cy,5.84*k,5.29*k*vertical*sign);c.clip();
          const coat=c.createLinearGradient(cx,cy,cx,cy+5.29*k*vertical*sign);
          coat.addColorStop(0,'#09385cbc');coat.addColorStop(.46,'#01647955');
          coat.addColorStop(1,'#06345a77');
          c.fillStyle=coat;c.fillRect(cx-3*k,cy,6*k,sign*5.31*k*vertical);
          glow(c,...xy(-1.49,0,sign*3.54),4.65*k,3.73*k*vertical,'#20f9d742');
          glow(c,...xy(2.24,0,sign*3.42),4.65*k,4.3*k*vertical,'#0d206872');
          // Fine woven finish, deterministic on every resize.
          const weave=c.createLinearGradient(cx-3*k,0,cx+3*k,0);
          weave.addColorStop(0,'#e8fff912');weave.addColorStop(.46,'#affbe908');
          weave.addColorStop(1,'#03264515');
          c.fillStyle=weave;
          for(let i=0;i<102;i++){
            const y=cy+sign*(i+.5)*k*.052*vertical;
            c.fillRect(cx-2.92*k,y,k*5.84,Math.max(.42,k*.009));
          }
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
          line(c,'#e4ffffba',Math.max(.8,k*.026),xy(0,0,sign*.08),xy(0,0,sign*5.29));
          c.restore();
          for(const wing of [-1,1]){
            const strip=c.createLinearGradient(cx,cy,cx,cy+sign*5.4*k*vertical);
            strip.addColorStop(0,'#cbd7e6');strip.addColorStop(.44,'#fff0c2');
            strip.addColorStop(1,'#cd8232');
            line(c,strip,k*.022,xy(3.054*wing,0,sign*.13),xy(3.054*wing,0,sign*5.33));
            // End-line chevrons are outside active rubber.
            for(let j=0;j<3;j++){
              const x=wing*(1.98+j*.17);
              line(c,'#d7fffc76',.032*k,xy(x,0,5.10*sign),xy(x+.078*wing,0,4.995*sign));
            }
          }
          // A narrow cast shadow on each half beneath the tension posts.
          glow(c,...xy(3.1*sign,0,.11),.29*k,.47*k*vertical,'#0208259c');
        }
        const net='#a5c6d469';
        for(let i=1;i<=6;i++)line(c,net,.54,xy(-3.08,.078*i,0),xy(3.08,.078*i,0));
        for(let i=-34;i<=34;i++)line(c,net,.56,xy(i*.089,.05,0),xy(i*.089,.57,0));
        line(c,'#bce3e886',k*.023,xy(-3.08,.03,0),xy(3.08,.03,0));
        line(c,'#ffffffeb',Math.max(.85,k*.024),xy(-3.08,.625,0),xy(3.08,.625,0));
        for(const x of [-3.05,3.05])line(c,'#f5c385c9',k*.046,xy(x,.04,0),xy(x,.606,0));
        const shade=c.createLinearGradient(0,cy,0,cy+.46*k);
        shade.addColorStop(0,'#010823aa');shade.addColorStop(.52,'#01112d56');shade.addColorStop(1,'#04092300');
        c.fillStyle=shade;c.fillRect(cx-3*k,cy,6*k,.46*k);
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
      if(hockey){
        // The live score is camera-relative. The near strip is always ours.
        // Turn-based matches have their own three-point scoreboard.
        const sy=Math.sin(angle*Math.PI/180);
        ctx.save();ctx.lineCap='round';
        if(live)for(const dir of [-1,1]){
          const color=dir>0?ice:pink;
          const goals=frame.scores?.[dir>0?0:1]||0;
          for(let i=0;i<5;i++){
            const lit=i<goals;
            const [u,v]=xy(dir*(i-2)*.441,.122,dir*5.84);
            if(lit)glow(ctx,u,v,k*.49,k*.29,color+'ce');
            const a=[u-.108*k,v],b=[u+.108*k,v];
            line(ctx,lit?color:color+'83',Math.max(2.15,k*sy*.164),a,b);
            line(ctx,lit?'#f2ffff':'#071529',Math.max(1,k*sy*.081),a,b);
          }
        }
        // Carry the afterglow along the sampled path, including the kink
        // at a bank. No velocity extrapolation through rails or goal resets.
        if(tail.length>1&&!frame.reduced){
          let prev=xy(tail[0][0],tail[0][2],tail[0][1]);
          for(let i=1;i<=tail.length;i++){
            const [tx,tz,th]=tail[i]||ball;
            const next=xy(tx,th,tz),weight=i/tail.length;
            ctx.globalAlpha=.08+.33*weight;
            line(ctx,'#ff8a29',k*.286*weight,prev,next);
            line(ctx,'#fff6a1',k*.085*weight,prev,next);
            prev=next;
          }
        }
        ctx.restore();
      }
      if(!hockey){
        const sy=Math.sin(angle*Math.PI/180);
        ctx.save();ctx.lineCap='round';
        if(frame.scores){
          for(const side of [-1,1]){
            const lit=frame.scores[side>0?0:1],accent=side>0?'#ff858a':'#87edff';
            const [u,v]=side>0?xy(0,-.36,5.46):[width/2,farPanel()];
            for(let i=0;i<5;i++){
              const cx=u+(i-2)*.54*k;
              if(i<lit)glow(ctx,cx,v,.49*k,.162*k,accent+'ae');
              line(ctx,i<lit?accent:'#738fa980',k*.066,[cx-.156*k,v],[cx+.156*k,v]);
            }
          }
        }
        const aim=landing(ball,frame.incoming);
        if(aim){
          const [tx,tz,t]=aim,[cx,cy]=xy(tx,0,tz);
          const radius=k*(frame.reduced ? .32 : .2+.45*Math.min(.61,t));
          const spin=frame.incoming.spin;
          ctx.globalAlpha=frame.reduced ? .85 : Math.min(1,t*18);
          disc(ctx,cx,cy,radius,radius*sy,'#06203080');
          disc(ctx,cx,cy,.055*k,.055*k*sy,'#fff9dc');
          ctx.strokeStyle='#ffdf8b';ctx.lineWidth=Math.max(1.25,k*.036);
          // Gaps on the ellipse distinguish the bounce cue from the blue
          // ring marking a chosen racket destination.
          for(let i=0;i<4;i++){
            const a=i*Math.PI/2;
            ctx.beginPath();ctx.ellipse(cx,cy,radius,radius*sy,0,a+.17,a+1.40);ctx.stroke();
          }
          if(Math.abs(spin)>1.8){
            const d=Math.sign(spin)*k;
            line(ctx,'#ffeab8',k*.034,[cx+.43*d,cy-.085*k],[cx+.53*d,cy],[cx+.43*d,cy+.085*k]);
          }
        }
        ctx.restore();
      }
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
          const rail=Math.abs(Math.abs(fx)-2.763)<.002;
          const px=Math.sign(fx)*1.225,pz=Math.sign(fz)*5.43;
          if(Math.abs(Math.hypot(fx-px,fz-pz)-.377)<.002){
            // A rounded goal post rings locally, unlike the long flat rails.
            const center=xy(px,.305,pz),radius=k*(.14+life*.31);
            glow(ctx,...center,k*.6,k*.56,'#ffcc53ee');
            ctx.beginPath();ctx.strokeStyle='#fffdd9';ctx.lineWidth=.045*k;
            ctx.ellipse(...center,radius,radius*Math.sin(angle*Math.PI/180),0,0,Math.PI*2);
            ctx.stroke();
          }else{
            const contact=rail?xy(3.044*Math.sign(fx),.199,fz):xy(fx,.199,5.409*Math.sign(fz));
            glow(ctx,...contact,k*(rail ? .48 : 1.12),k*(rail?1.1:.48),'#ffdb7bed');
            for(const direction of [-1,1]){
              const spread=k*(.11+life*.86)*direction;
              const [a,b]=contact;
              const tip=rail?[a,b+spread]:[a+spread,b];
              line(ctx,'#fffed1',Math.max(1.2,k*.076*(1-life)),contact,tip);
            }
          }
        }else if(hockey&&kind==='goal'){
          const side=fz>0?1:-1, color=side===1?pink:ice;
          glow(ctx,...xy(0,.07,side*5.4),k*2.24,k*.91,color+'dc');
          const d=1.22+life*1.63;
          for(const wing of [-1,1])
            line(ctx,'#ffffe4',k*.083,xy(wing*1.22,.24,side*5.47),xy(wing*d,.24,side*5.47));
        }
        if(!hockey&&kind==='goal'&&Math.abs(fz)<.015&&fy<.79){
          // A white tape ripple appears exactly where the shot met the net.
          const [a,b]=xy(fx,.614,0);
          const shake=k*.09*Math.sin(12*life)*(1-life);
          glow(ctx,a,b,k*1.15,k*.32,'#ff8058b9');
          line(ctx,'#fff4ca',k*.042,[a-.62*k,b],[a,b+shake],[a+.62*k,b]);
        }
        if(!hockey&&kind==='bump'){
          glow(ctx,u,v,k*.56,k*.35,'#a6ffef8b');
          disc(ctx,u,v,k*.106,k*.106*Math.sin(angle*Math.PI/180),'#e6fffbcd');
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
          if(hockey){
            const tone=side>0?ice:pink;
            const [u,v]=xy(px,0,pz);
            glow(ctx,u,v,k*(.84+swing*.35),k*(.66+swing*.34),tone+'70');
            if(swing>.03){
              ctx.save();ctx.globalAlpha=swing*.87;
              ctx.beginPath();ctx.strokeStyle=tone;ctx.lineWidth=k*.041;
              const r=k*(.54+.15*swing);
              ctx.ellipse(u,v,r,r*Math.sin(angle*Math.PI/180),0,0,2*Math.PI);ctx.stroke();
              ctx.restore();
            }
            piece('m'+side,2,px,swing*.042,pz,(scene,s,y,t)=>mallet(scene,s,t,side,y));
          }
          else{
            const pose=live?Math.round(swing*5)/5:swing;
            const wrist=live?Math.round(grip*3)/3:grip;
            glow(ctx,...xy(px+.52*wrist,.02,pz+.32),.63*k,.32*k,'#00182c7a');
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
        if(!frame.reduced&&tail.length>1&&Math.abs(frame.spin)>1.8){
          const s=Math.sign(frame.incoming?.spin||frame.spin);
          let prev=xy(tail[0][0],tail[0][2],tail[0][1]);
          ctx.lineCap='round';
          for(let i=1;i<=tail.length;i++){
            const [tx,tz,ty]=tail[i]||ball,weight=i/tail.length;
            const next=xy(tx,ty,tz);
            next[0]+=s*.14*k*(1-weight);
            ctx.globalAlpha=.18+.47*weight;
            line(ctx,'#ffcb5f',k*.096*weight,prev,next);
            prev=next;
          }
        }
        ctx.restore();
      }
      glow(ctx,...xy(x,h,z),k*.48,k*.48,'#ffb32864');
      const rotation=live?(Math.round(twist*12/Math.PI)+240)%24:0;
      actors.push([z,()=>piece('b'+rotation,hockey ? .87 : .44,x,hockey?0:h,z,(scene,u,y,v)=>{
        const phi=rotation*Math.PI/12;
        if(hockey){
          scene.cylinder(u,.068,v,.236,.109,'#501724',steel);
          scene.cylinder(u,.132,v,.237,.038,'#ff7434',steel);
          scene.cylinder(u,.175,v,.236,.054,'#ffe58b',steel);
          scene.cylinder(u,.21,v,.188,.023,'#f86613');
          scene.cylinder(u,.226,v,.119,.014,'#6a2420');
          // An off-centre index makes glancing spin distinguishable from
          // a head-on strike, even when travelling in the opposite direction.
          // Positive server spin turns +X toward +Z, opposite the mesh yaw.
          scene.box(u,.246,v,.173,.022,.05,'#fffbd7',{ry:live?-rotation*15:z*53});
          if(live)scene.cylinder(u+.15*Math.cos(phi),.236,v+.15*Math.sin(phi),.028,.025,'#fffbd7');
        }else{
          scene.sphere(u,y,v,.147,'#ffd149',{rough:.24});
          // A thin equatorial inlay turns with the simulated ball. Its
          // back face is hidden by the depth buffer, even on the far side.
          if(live){
            scene.cylinder(u,y,v,.148,.033,'#944327',{rx:90,ry:rotation*15,rough:.55});
            scene.sphere(u+.13*Math.sin(phi),y+.048,v+.13*Math.cos(phi),.027,'#fffddb');
          }
          scene.sphere(u-.054,y+.125,v+.053,.032,'#ffffdc');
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

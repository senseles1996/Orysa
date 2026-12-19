// The imported torso and two arms already have skin weights and a continuous
// wrap (u=.5 faces forward). Tailor those panels in metres before skinning.
const {PI,sin,cos,min,max,abs,exp}=Math;
const defaults={
  tshirt:'#ffffff', hoodie:'#d2b89c', shirt:'#7894b9', jacket:'#22252a',
  sweater:'#771e32', blazer:'#444550', orysa_loop:'#ffffff',
  orysa_pulse:'#22252a', orysa_grid:'#7894b9', sofia_biker:'#22252a',
  sofia_bomber:'#444550', sofia_lilac:'#aa93cd', sofia_trench:'#e7dac6'
};
const bell=(n,r)=>exp(-((n/r)**2));
function ease(a,b,v) {
  const f=min(1,max(0,(v-a)/(b-a)));
  return f*f*(3-2*f);
}

// The advancing thigh lifts the front of a hem much further than its back.
// Borrow only pelvis weight below the waist, blending across both side seams
// and the centre line. Keep the original skin available for the next fitting.
function followStride(part,rig,front,back) {
  const {xyz,uv}=part;
  if(!rig?.names||!part.joints||!part.weights)return;
  const [pelvis,left,right]=['pelvis','thigh_l','thigh_r'].map(n=>rig.names.indexOf(n));
  if(min(pelvis,left,right)<0)return;
  const joints=part.joints=part.joints.slice(),weights=part.weights=part.weights.slice();
  for(let k=0,i=0;k<xyz.length;k+=3,i+=2) {
    const hem=ease(.825,1,uv[i+1]);
    if(!hem)continue;
    const amount=hem*(back+(front-back)*ease(-.046,.078,xyz[k+2]));
    const j=i*2,hip=joints[j]===pelvis?j:j+1;
    if(joints[hip]!==pelvis||weights[j+2]||weights[j+3])continue;
    const l=ease(-.087,.087,xyz[k]),share=amount*weights[hip];
    joints[j+2]=left;joints[j+3]=right;
    weights[hip]-=share;weights[j+2]=share*l;weights[j+3]=share*(1-l);
  }
}

export function top(part,{top:key,top_color,bottoms},wide,rig) {
  if(!Object.hasOwn(defaults,key))return false;
  const {xyz,norm,uv,tag}=part;
  const color=/^#[a-f0-9]{6}$/i.test(top_color)?top_color:defaults[key];
  const body=tag==='Tee',side=body?0:tag==='Arm.L'?1:-1;
  const tee=key==='tshirt'||key==='orysa_loop', hood=key==='hoodie'||key==='orysa_pulse';
  const sweater=key==='sweater', shirt=key==='shirt'||key==='orysa_grid';
  const bomber=key==='sofia_lilac'||key==='sofia_bomber';
  const biker=key==='sofia_biker', trench=key==='sofia_trench';
  const suit=key==='blazer', jacket=key==='jacket', rib=hood||sweater||bomber;
  const short=tee&&!body;
  const overSkirt=bottoms==='skirt';
  // Clearance for the seat and pockets on close-fitting cuts, in metres.
  const room=overSkirt?0:suit?.017:shirt?.015:tee?.008:rib?.002:0;
  const hem=a=>(wide?.375:.305)-.022*side*sin(a)+.006*cos(a);
  if(!body)part.sleeveEnd=short?hem(side*PI/2)-.012:.975;

  const colors=part.colors=new Float32Array(xyz.length);
  for(let j=0,i=0;j<xyz.length;j+=3,i+=2) {
    // The two copies of the rear seam are padded by a few texels in UV.
    // Use one physical angle there, or the flare opens a slit down the back.
    const u=uv[i],v=uv[i+1],a=u<.005||u>.995?PI:2*PI*(u-.5),x=sin(a),z=cos(a);
    const end=short?hem(a):1;
    const mask=short?ease(end+.006,end-.015,v):1;
    if(!mask){colors.fill(1,j,j+3);continue;}
    const cuff=rib?ease(.867,.932,v):0;
    const stress=body?bell(v-.795,.115):bell(v-.574,.135)+.63*bell(v-.82,.092);
    const fold=stress*(sin(v*94+x*3+z*4)+.47*cos(v*155-x*5+z*2));
    const grain=sin(a*9+v*4)*.62+.38*sin(a*15-5*v);
    const relief=(fold+.61*grain)*(rib||jacket?.003:.0018)*(1-.8*cuff);
    let width,depth;
    if(body) {
      const neck=ease(.136,0,v),waist=bell(v-.609,.23),skirt=ease(.657,1,v);
      const loose=rib?.027:jacket?.022:tee||shirt?.01:.014;
      width=(tee?.006:shirt?.009:.014)+loose*waist+relief;
      width+=bomber?.007:0;
      if(trench)width+=.032*skirt-.012*bell(v-.652,.05);
      if(rib)width+=.007*bell(v-.858,.05)-.006*cuff;
      width+=room*ease(.79,1,v)*(.8+.8*x*x*z*z);
      depth=width+(tee?.003:.009)*waist;
      // Loft the hood over the shoulder blades and fold it around the neck.
      if(hood) {
        const back=ease(.12,-.91,z);
        depth+=back*.055*bell(v-.146,.132);
        width+=.022*bell(v-.089,.064);
        xyz[j+1]+=(.024+.036*back)*neck;
      } else if(!tee)xyz[j+1]+=(shirt||suit||trench?.021:.012)*neck;
      // The A-line skirt flares forward on a stride. Keep the coat
      // above its moving folds and let the front panel clear both knees.
      const extension=trench?(overSkirt?.045:.074):suit?.03:shirt?.014:rib?-.009:0;
      xyz[j+1]-=extension*skirt;
      if(trench)depth+=skirt*(.015+(overSkirt?.018*ease(0,.64,z):0));
      // Collar roll and front fastening sit proud of the fabric.
      if(!tee&&!hood&&!sweater) {
        depth+=.011*bell(abs(u-.5)-.071,.05)*bell(v-.162,.111);
        depth+=.004*bell(u-.5+(biker?.13*(.72-v):0),.025);
      }
    } else {
      const easeIn=ease(.01,.138,v),gather=bell(v-.81,.1);
      const sleeve=tee?.008:shirt?.011:bomber?.025:hood?.022:sweater?.018:.015;
      width=(sleeve+(rib?.009*gather:0)+relief)*(1-.61*cuff)*(.36+.64*easeIn);
      if(!rib)width*=1-.53*ease(.85,.983,v);
      depth=width;
    }
    xyz[j]+=mask*width*x;
    xyz[j+2]+=mask*depth*z;
    const shine=biker?.31: bomber?.091:.024;
    const underarm=body?bell(z,.48)*bell(v-.34,.185):bell(x+side,.73)*bell(v-.195,.31);
    const light=.923-.165*underarm+.081*norm[j+1]+.078*z-.058*x+.037*grain+.068*fold
      +shine*(bell(x+.59,.14)+.5*bell(x-.81,.08))-.084*bell(v-end+.012,.009);
    colors.fill(1+mask*(light-1),j,j+3);
  }
  // A skirt already delays its own thigh motion under the top.
  if(body&&!overSkirt) {
    const front=trench?.78:suit?.70:shirt?.52:rib?.20:.34;
    const back=trench?.49:suit?.30:shirt?.21:.10;
    followStride(part,rig,front,back);
  }
  part.image=material(part,key,color,side,short?hem:null,{tee,hood,sweater,shirt,bomber,biker,trench,suit,jacket,rib});
  return true;
}

// Paint in normalised panel space. Motifs and bands follow the same positions
// as the catalogue cuts, including across the underarm and back seams.
function material(part,key,color,side,hem,{tee,hood,sweater,shirt,bomber,biker,trench,suit,jacket,rib}) {
  const canvas=document.createElement('canvas'), body=!side;
  canvas.width=body?1024:384; canvas.height=640;
  const g=canvas.getContext('2d');
  g.scale(canvas.width/1000,canvas.height/1000);
  const shade='#160f203c', seam='#0e112358', glint='#fff8e85a', ivory='#f9e6c7', navy='#202b40';
  function box(paint,x,y,w,h) {g.fillStyle=paint;g.fillRect(x,y,w,h);}
  function path(paint,d,w=0) {
    const p=new Path2D(d);
    if(w){g.lineWidth=w;g.strokeStyle=paint;g.stroke(p);}
    else {g.fillStyle=paint;g.fill(p);}
  }
  function gradient(x,y,X,Y,...colors) {
    const ramp=g.createLinearGradient(x,y,X,Y);
    colors.forEach((c,i)=>ramp.addColorStop(i/(colors.length-1),c));
    return ramp;
  }
  function mirrored(draw) {
    draw();g.save();g.translate(1000,0);g.scale(-1,1);draw();g.restore();
  }
  function button(x,y,large=false) {
    const r=large?10:6;
    const dot='M'+(x-r)+' '+y+'a'+r+' '+r*1.7+' 0 1 0 '+(2*r)+' 0a'+r+' '+r*1.7+' 0 1 0 '+(-2*r)+' 0';
    path('#00000067',dot,4);
    path(gradient(x-r,y-r,x+r,y+r,ivory,'#b59c82','#655445'),dot);
    box(seam,x-2,y-3,4,7);
  }
  function binding(y,h) {
    box(color,0,y,1000,h);box(shade,0,y,1000,h);
    for(let x=0;x<1000;x+=body?5:11)box('#fff9f626',x,y,body?1.7:4,h);
    box(seam,0,y,1000,3);box(glint,0,y+4,1000,2);
  }
  function zip(x,y,X,Y) {
    const d='M'+x+' '+y+'L'+X+' '+Y;
    path('#111322c5',d,14);path('#ada6a0',d,6);
    g.setLineDash([3,4]);path('#fffbee',d,4);g.setLineDash([]);
    box('#c7c3bc',x-5,y,10,28);box('#4f4843',x-2,y+10,4,11);
  }
  function logo(x,y,scale) {
    g.save();g.translate(x,y);g.scale(scale,scale*1.65);
    const ribbon='M0 0 C-120 -139 -120 139 0 0 S120 139 0 0';
    path('#272141',ribbon,23);
    path(gradient(-90,40,90,-40,'#9250dc','#c4abff','#faf7ff'),ribbon,14);
    g.restore();
  }
  if(hem) {
    g.drawImage(part.image,0,0,1000,1000);
    g.beginPath();g.moveTo(0,0);
    for(let i=0;i<=80;i++)g.lineTo(i*12.5,1000*hem((i/40-1)*PI));
    g.lineTo(1000,0);g.closePath();g.clip();
  }
  if(side<0){g.translate(1000,0);g.scale(-1,1);}
  box(color,0,0,1000,1000);
  // Fine wale and side light follow the textile even where the material
  // is very pale. The sheen is stronger on the leather cut.
  for(let x=0;x<1000;x+=body?4:9)box('#170f2008',x,0,body?1:2,1000);
  if(biker) {
    for(const x of (body?[179,381,666,793]:[122,391,718]))
      box(gradient(x-45,0,x+49,0,'#fff4f000','#fff4f01f','#fff4f000'),x-45,0,95,1000);
  }
  const width=body?1:2.75;
  if(shirt||suit) {
    const grid=key==='orysa_grid', pitch=(suit?25:grid?48:73)*width;
    for(let x=500-22*pitch;x<1000;x+=pitch) {
      if(suit)box('#fff3d465',x,0,2*width,1000);
      else {
        box(grid?'#24375440':shade,x-pitch*(grid?.028:.15),0,pitch*(grid?.056:.3),1000);
        if(!grid)box('#f6e1c378',x+pitch*.3,0,2.6*width,1000);
      }
    }
    if(shirt)for(let y=65;y<1030;y+=grid?89:138) {
      box(grid?'#24375440':shade,0,y,1000,grid?4:39);
      if(!grid)box('#f6e1c378',0,y+61,1000,3);
    }
  }
  if(tee&&body) {
    if(key==='orysa_loop')logo(500,408,1.03);
    else {
      g.save();g.translate(500,407);g.scale(1,1.69);
      const disc='M-90 0a90 90 0 1 0 180 0a90 90 0 1 0 -180 0';
      path(ivory,disc,12);g.clip(new Path2D(disc));
      box(gradient(0,-90,0,40,ivory,'#f98f69'),-95,-95,190,190);
      path(ivory,'M-2 -31a28 28 0 1 0 56 0a28 28 0 1 0 -56 0');
      path('#526f75','M-96 15L-44 -34L9 10L45 -14L99 32V100H-96Z');
      path(navy,'M-94 60Q-37 107 9 50T95 61V99H-94Z');
      g.restore();
    }
  }
  if(sweater) {
    g.save();g.translate(500,body?367:347);g.scale(body?1000/960:width,1);
    box(navy,-510,-89,1020,178);
    for(const y of [-111,111])box(ivory,-510,y-6,1020,12);
    for(let x=-480;x<=480;x+=80) {
      g.save();g.translate(x,0);
      path(ivory,'M-32 0L0 -58L32 0L0 58Z',9);
      path('#eb634d','M-17 0L0 -31L17 0L0 31Z');
      path(ivory,'M32 0L40 -14L48 0L40 14Z');
      g.restore();
    }
    g.restore();
  }
  if(hood||jacket) {
    const pulse=key==='orysa_pulse';
    const y=body?(jacket?274:pulse?421:282):(jacket?206:pulse?398:238);
    const rise=body?(jacket?-91:pulse?86:142):0;
    const d=body?'M-10 '+y+'H250L500 '+(y+rise)+'L750 '+y+'H1010':
      'M-10 '+(y-40)+'Q230 '+y+' 512 '+(y+12)+'T1010 '+(y-40);
    if(jacket) {path(navy,d+'V0H-10Z');path(ivory,d,9);}
    else if(pulse) {
      path(ivory,d,75);path(color,d,62);path('#9a60eb',d,38);
      if(body)logo(500,333,.68);
    } else {
      path(ivory,d,77);g.save();g.translate(0,66);path('#eb5039',d,29);g.restore();
    }
  }
  if(body) {
    // The larger rear ribbon straddles the UV seam.
    if(key.startsWith('orysa_'))for(const x of [0,1000])logo(x,428,1.15);
    if(hood) {
      const cowl='M242 24Q291 91 490 198L513 175L408 59L374 -10Z';
      mirrored(()=>{
        path(shade,cowl,9);path(color,cowl);
        path(gradient(361,42,345,144,shade,glint,shade),cowl);
        path('#110d2048','M398 43Q429 145 496 191',9);
        path(glint,'M398 42Q429 141 496 187',4);
        path(seam,'M0 295 Q75 290 132 140 L217 35',5);
        path(gradient(0,84,0,304,glint,shade),'M0 0H217L132 140Q75 290 0 295Z');
        button(460,166);
        path(seam,'M459 170Q451 213 455 294',6);
        path(ivory,'M458 169Q450 212 454 293',3);
        box('#998577',451,272,6,26);
      });
      const pocket='M368 863L381 813Q422 764 427 698H573Q578 764 619 813L632 863Z';
      path(seam,pocket,5);path('#fffbf010',pocket);
      g.setLineDash([5,4]);path(glint,pocket,2);g.setLineDash([]);
    } else if(tee||sweater)binding(0,41);
    if(shirt) {
      box(shade,482,0,36,1000);
      box(glint,483,0,2,1000);box(glint,515,0,2,1000);
      for(let y=164;y<975;y+=125)button(500,y);
      mirrored(()=>{
        const collar='M325 0L500 29L498 89L452 198L412 104Z';
        path(seam,collar,7);path(color,collar);
        path(gradient(460,56,457,198,shade,'#fff8e833','#fffef01a'),collar);
      });
      if(key==='orysa_grid')logo(584,342,.413);
    }
    if(suit||biker||trench) {
      const V=suit?537:trench?405:333;
      path(suit?'#272633':trench?'#f3e8dc':'#19181e','M301 0H699L574 78L500 '+V+'L426 78Z');
      mirrored(()=>{
        const lapel='M281 27L345 0L431 81L500 '+V+'L363 227L412 189L350 150Z';
        path(seam,lapel,11);path(color,lapel);
        path(gradient(393,156,458,93,'#ffffff18','#ffffff08',shade),lapel);
        path('#fff8ec71','M354 151L415 190L366 227L496 '+V,3);
        const welt=suit?'M334 711L416 711':trench?'M350 820L396 729':'M351 795L400 637';
        if(biker){button(400,229);zip(398,637,350,796);}
        else {path(seam,welt,29);path(glint,welt,12);}
      });
      if(biker) {
        zip(421,246,546,984);
        zip(572,346,650,331);
        binding(937,63);box('#8e8d89',478,938,44,61);box('#21212a',485,948,30,41);
      } else if(trench) {
        for(const y of [434,579,783,909])for(const x of [450,550])button(x,y,true);
        box(shade,0,614,1000,98);box(color,0,620,1000,78);box(shade,0,620,1000,78);
        box(glint,0,626,1000,3);box(glint,0,689,1000,3);
        path('#8a715b','M461 615H539V703H461Z',11);
        path(ivory,'M461 615H539V703H461Z',4);
        box('#8a715b',491,653,50,9);
      } else {
        box(seam,498,527,3,459);button(496,576,true);button(496,735,true);
        box(seam,558,391,82,18);box(glint,558,392,82,5);
      }
    }
    if(jacket||bomber) {
      binding(0,bomber?84:64);
      mirrored(()=>{
        const pocket='M335 389H447V591L429 617H351L335 590Z';
        path(seam,pocket,8);path('#05041220',pocket);
        path(gradient(0,378,0,464,glint,shade),'M333 380H450V445L395 464L333 445Z');
        button(393,434);
        path('#0e0c2188','M366 838L422 707',17);
        path(glint,'M360 838L416 707',4);
        if(jacket)path('#fff7e540','M322 118Q379 456 310 959',3);
      });
      box('#17141b6b',469,0,62,1000);zip(500,55,500,991);
    }
    box(gradient(0,0,0,151,'#0f0b1760','#130f1500'),0,0,1000,152);
    for(const x of [250,750])box(gradient(x-100,0,x+100,0,'#0f0f1c00',shade,'#0f0f1c00'),x-100,0,202,1000);
  } else {
    if(bomber||biker||jacket) {
      const d='M674 284H851V510H674Z';
      path(seam,d,10);path('#0f0c1823',d);
      zip(723,296,723,472);
    }
    if(shirt) {binding(862,138);button(648,921,true);}
    if(hem) {
      let d='M0 '+(1000*hem(PI)-19);
      for(let i=1;i<=40;i++)d+='L'+i*25+' '+(1000*hem(side*PI*(i/20-1))-19);
      path(shade,d,4);g.translate(0,6);path(glint,d,2);g.translate(0,-6);
    }
    box(gradient(0,0,0,242,'#14132758','#14132700'),0,0,1000,244);
  }
  if(rib)binding(body?916:902,body?84:98);
  else if(!hem){box(seam,0,976,1000,4);box(glint,0,984,1000,3);}
  return canvas;
}

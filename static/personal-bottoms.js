// Catalog leg panels share the imported studio skin. The UV seam is at the
// back, with v increasing from the waistband toward the ankle.
const {sin,cos,PI,abs,min,max,exp}=Math;
const step=(a,b,x)=>{
  const u=max(0,min(1,(x-a)/(b-a)));
  return u*u*(3-2*u);
};
const bell=(x,c,w)=>exp(-(((x-c)/w)**2));
const palette={jeans:'#2e4a7a',trousers:'#6b7280',shorts:'#c2a878',cargo:'#59583e',skirt:'#cd958d'};

export function bottoms(part,fit,wide,parts) {
  const key=fit.bottoms;
  if(!Object.hasOwn(palette,key)||!/^Leg\.[LR]$/.test(part.tag))return false;
  const color=/^#[a-f\d]{6}$/i.test(fit.bottom_color)?fit.bottom_color:palette[key];
  if(key==='skirt')return skirt(parts,color);
  const side=part.tag==='Leg.L'?1:-1;
  const hem=key==='shorts'?(wide?.435:.444):1;
  const {xyz,uv}=part;
  part.image=trouserMap(part.image,key,color,side,hem);
  const colors=part.colors=new Float32Array(xyz.length);
  for(let k=0,i=0;k<xyz.length;k+=3,i+=2){
    // The two edges share position, but their UVs stop just short of 0
    // and 1 to prevent texture bleed. Keep the seam closed as cuffs widen.
    const u=uv[i],v=uv[i+1],a=(u<.005||u>.995?-.5:u-.5)*2*PI*side;
    const sn=sin(a),cs=cos(a);
    const mask=hem===1?1:step(hem+.009,hem-.01,v);
    const folds=sin(a*6+.9*sin(v*11))+.4*sin(a*11-v*10);
    const knee=bell(v,.515,.085),calf=bell(v,.748,.124);
    const wrinkles=(knee+.78*bell(v,.87,.108)+.56*bell(v,.165,.061))*
      (sin(v*94+sn*3+cs*6+side)+.55*cos(v*122-cs*6));
    const lower=step(.28,.62,v), ankle=step(.839,1,v);
    let room=.007+.002*(folds*.31+wrinkles),pocket=0;
    if(key==='shorts')room+=.014*step(.2,.42,v);
    else {
      room+=lower*(.016-.014*calf+.021*ankle);
      if(key==='cargo'){
        room+=.009*step(.11,.35,v);
        pocket=.018*step(.161,.126,abs(a/(2*PI)-.25))*step(.205,.24,v)*step(.438,.396,v);
      }
      if(key==='trousers')room+=.006*step(.26,.55,v)+.004*Math.pow(abs(cs),25);
      if(key==='jeans')room+=.005*step(.894,.921,v);
      xyz[k+1]-=.046*step(.79,1,v);
    }
    const ease=mask*step(.012,.097,v);
    xyz[k]+=side*sn*(room+pocket)*ease*step(0,.054,abs(xyz[k]));
    xyz[k+2]+=cs*(room+.005*lower+pocket*.28)*ease*step(0,.022,abs(xyz[k]));
    const light=.89+.104*cs-.043*sn+.051*folds+.071*wrinkles-.073*bell(v,hem-.008,.012);
    colors.fill(1+mask*(light-1),k,k+3);
  }
  return true;
}

function textile(w,h) {
  const canvas=document.createElement('canvas');
  canvas.width=w;canvas.height=h;
  const ctx=canvas.getContext('2d');
  ctx.scale(w/1000,h/1000);
  const box=(color,x,y,width,height)=>{
    ctx.fillStyle=color;
    ctx.fillRect(x,y,width,height);
  };
  const stroke=(color,d,width)=>{
    ctx.lineWidth=width;
    ctx.strokeStyle=color;
    ctx.stroke(new Path2D(d));
  };
  return {canvas,ctx,box,stroke};
}

function trouserMap(skin,key,color,side,hem) {
  const {canvas,ctx,box,stroke}=textile(448,704);
  const shorts=key==='shorts',denim=key==='jeans',tailored=key==='trousers';
  const trim=shorts?'#f9e7c8c9':denim?'#d7b99296':'#ffeee86b';
  if(shorts)ctx.drawImage(skin,0,0,1000,1000);
  if(side<0){ctx.translate(1000,0);ctx.scale(-1,1);}
  const H=1000*hem;
  box(color,0,0,1000,H);
  const wash=ctx.createRadialGradient(520,H*.45,0,520,H*.45,shorts?182:308);
  wash.addColorStop(0,denim?'#d9eaff58':'#ffebdd32');
  wash.addColorStop(1,'#fffef400');
  box(wash,0,0,1000,H);
  if(tailored) {
    for(let x=0;x<1000;x+=40)box('#fff4f153',x,0,2,H);
    box('#11111a23',488,0,9,H);
    box('#fffff63d',497,0,4,H);
  } else {
    // Slanted twill and topstitching, mirrored for the opposite leg.
    let twill='';
    for(let x=-1000;x<1000;x+=7)twill+='M'+x+' 0l'+H+' '+H;
    stroke('#201d2a21',twill,1.8);
  }
  box('#10122048',740,0,16,H);
  box(trim,739,0,3,H);
  box(trim,757,0,3,H);
  box('#08071863',0,0,1000,37);
  box(trim,0,36,1000,3);
  const pocket='M545 34 Q549 108 633 133 Q691 148 733 144 M811 79L975 87V196L897 230L810 210Z';
  stroke('#160e193f',pocket,8);
  ctx.setLineDash([7,4]);stroke(trim,pocket,2);ctx.setLineDash([]);
  stroke('#120f2159','M560 14L582 63 M848 17L828 69',25);
  stroke(color,'M556 11L578 60 M845 14L825 66',18);
  if(denim) {
    box('#c2ceeb5e',0,911,1000,89);
    box('#110e1968',0,901,1000,9);
    box(trim,0,910,1000,5);
    box(trim,0,919,1000,3);
  } else if(shorts) {
    box('#de654ed9',0,H-90,1000,14);
    box('#ffefe9aa',0,H-76,1000,37);
  } else if(key==='cargo') {
    // Bellows pocket, folded flap and reinforced knee.
    box('#1d120d3b',0,458,1000,134);
    for(const y of [452,592])box('#1a170f50',0,y,1000,5);
    box('#130d1a88',600,210,300,222);
    box(color,606,214,288,206);
    box('#2018101f',606,214,288,206);
    stroke('#14101750','M638 277V415 M857 277V415',9);
    box('#130d1a94',592,215,316,68);
    box(color,596,208,308,64);
    box('#ffefd92d',596,208,308,64);
    for(const x of [624,860]) {
      box('#251d15',x,244,16,10);
      box('#ead4a4',x,244,12,3);
    }
    box('#160f1848',0,933,1000,67);
  }
  box('#10111b5e',0,H-14,1000,5);
  box(trim,0,H-8,1000,2);
  return canvas;
}

// A-line tartan needs one continuous surface across the thighs. Find the
// waistband and the two thigh influences on the actual skin, without
// assuming any particular joint order or resolution in the GLB.
function skirt(parts,color){
  if(!parts)return false;
  if(parts.some(p=>p.tag==='Skirt'))return true;
  const legs=['Leg.L','Leg.R'].map(tag=>parts.find(p=>p.tag===tag));
  if(legs.some(p=>!p?.joints||!p.weights||!p.index||!p.uv))return false;
  const bones=[];
  let waist=-Infinity,ankle=Infinity,radius=0,front=0,back=0;
  for(const {xyz,uv,joints,weights} of legs) {
    let pelvis,thigh;
    for(let k=0,i=0;k<xyz.length;k+=3,i+=2){
      const y=xyz[k+1],z=xyz[k+2],v=uv[i+1],j=2*i;
      waist=max(waist,y);ankle=min(ankle,y);
      if(v<.26){
        radius=max(radius,abs(xyz[k]));
        front=max(front,z);back=min(back,z);
      }
      for(let b=j;b<j+4;b++)if(weights[b]>.95) {
        if(v<.04)pelvis=joints[b];
        if(v>.21&&v<.34)thigh=joints[b];
      }
    }
    if(pelvis==null||thigh==null||pelvis===thigh)return false;
    bones.push(thigh,pelvis);
  }
  if(bones[1]!==bones[3]||bones[0]===bones[2]||waist<=ankle||radius<=0||front<=back)return false;
  // Keep the skirt narrower under long coats.
  let hem=waist;
  const tee=parts.find(p=>p.tag==='Tee');
  if(tee)for(let k=1;k<tee.xyz.length;k+=3)hem=min(hem,tee.xyz[k]);
  const rows=22,cols=56;
  const xyz=[],norm=[],uv=[],weights=[],joints=[],index=[],colors=[];
  const length=(waist-ankle)*.517;
  const overlap=step(.13,.30,(waist-hem)/length);
  for(let row=0;row<=rows;row++){
    const v=row/rows, hip=step(.067+.03*overlap,.348+.094*overlap,v);
    const drape=step(.15,.75,v);
    for(let col=0;col<=cols;col++){
      const u=col/cols,a=2*PI*(u-.5),sn=sin(a),cs=cos(a);
      const fold=cos(10*a+v*.6)+.6*sin(16*a-.4*v);
      const ripple=.018*fold*v;
      const x=radius*sn*(.858+.154*hip+.157*v+.146*cs*cs*hip+ripple);
      const y=waist-length*v+.003*fold*v;
      const z=.5*(front+back)+cs*.5*(front-back)*(.735+.36*hip+.11*v+.254*sn*sn*hip+ripple);
      // The knee pushes the front forward, while the back hangs from the
      // hips. Rotating both equally pulls the rear hem through a bent calf.
      const follow=drape*(.68+.32*cs);
      const left=step(-.1,.1,x);
      xyz.push(x,y,z);
      uv.push(u,v);
      norm.push(sn,0,cs);
      joints.push(bones[0],bones[2],bones[1],0);
      weights.push(follow*left,follow*(1-left),1-follow,0);
      const light=.88+.092*cs-.056*sn+.077*fold*v-.085*bell(v,.08,.09);
      colors.push(light,light,light);
      if(col&&row){
        const n=row*(cols+1)+col;
        index.push(n-cols-2,n-1,n,n,n-cols-1,n-cols-2);
      }
    }
  }
  const {canvas,box,stroke}=textile(768,384);
  box(color,0,0,1000,1000);
  for(const d of [330,-330])for(let x=-375;x<=1375;x+=125){
    const line='M'+x+' 0l'+d+' 1000';
    stroke('#210f1e26',line,48);
    stroke('#180d1815',line,32);
    stroke('#fff8dd86',line,4);
    stroke('#fff2d976','M'+(x+62.5)+' 0l'+d+' 1000',5);
  }
  box('#271c24be',0,961,1000,39);
  box('#fff2d9ad',0,951,1000,6);
  // Keep the underlayer below mid-thigh. Hidden hip triangles would
  // otherwise poke through the waistband on a long stride.
  for(const leg of legs) {
    const kept=[];
    for(let i=0;i<leg.index.length;i+=3) {
      const a=leg.index[i],b=leg.index[i+1],c=leg.index[i+2];
      if(leg.uv[2*a+1]+leg.uv[2*b+1]+leg.uv[2*c+1]>1.03)kept.push(a,b,c);
    }
    leg.index=new Uint16Array(kept);
  }
  const f=values=>new Float32Array(values);
  parts.push({tag:'Skirt',image:canvas,xyz:f(xyz),norm:f(norm),uv:f(uv),colors:f(colors),
    weights:f(weights),joints:new Uint8Array(joints),index:new Uint16Array(index)});
  return true;
}

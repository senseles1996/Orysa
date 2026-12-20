// Studio garments share the underlying skin weights, UV seams and joint order.
// The sleeve and trouser panels are lofted with the front at u=.5. Keep their
// original skin texture below each short hem, including on a turned avatar.
import {top} from './personal-tops.js?v=2';
import {bottoms} from './personal-bottoms.js?v=2';

const {sin,cos,PI,abs,min,max,exp}=Math;
const smooth=(a,b,x)=>{
  const t=min(1,max(0,(x-a)/(b-a)));
  return t*t*(3-2*t);
};
const bump=(x,m,r)=>exp(-(((x-m)/r)**2));
const navy='#243043', ink='#181f2d', ice='#aacbdd', white='#f2f1e8';
const knit='#eee6d3', denim='#61819d', carbon='#272932', wine='#a12c3e', coral='#ff826a';

// Some imported panels already include trousers and turned-up sleeves.
// Detect a rolled hem from its inward and outward facing rings. An exposed
// shin or a plain arm has only the outward surface, irrespective of skin tone.
function rolled(part,start,end) {
  const {uv,norm}=part;
  if(!norm)return false;
  let count=0,inside=0,outside=0;
  for(let i=0,j=0;i<uv.length;i+=2,j+=3) {
    if(uv[i+1]<start||uv[i+1]>end)continue;
    const a=(uv[i]-.5)*2*PI,d=norm[j]*sin(a)+norm[j+2]*cos(a);
    count++;
    if(d<-.5)inside++;
    if(d>.5)outside++;
  }
  return inside>=8&&inside>.11*count&&outside>.3*count;
}

// Shorts cannot reveal a bare calf when the source contains only trousers.
// Make the layer below the shorts a close-fitting knit, with articulated
// knees and a reflective outer seam. Do not sample the source trouser print.
function tights(side,sport) {
  const canvas=document.createElement('canvas');
  canvas.width=320;canvas.height=512;
  const g=canvas.getContext('2d');
  g.scale(.32,.512);
  if(side<0){g.translate(1000,0);g.scale(-1,1);}
  const base=g.createLinearGradient(0,0,1000,0);
  for(const [x,color] of [[0,'#191b23'],[.25,'#11131a'],[.46,'#353842'],[.75,'#20232c'],[1,'#191b23']])
    base.addColorStop(x,color);
  g.fillStyle=base;g.fillRect(0,0,1000,1000);
  g.fillStyle='#0b0d165e';
  g.fill(new Path2D('M0 420L309 512Q417 645 308 767L74 847H0ZM1000 420L766 512Q637 674 831 826L1000 847Z'));
  g.lineWidth=6;g.strokeStyle='#7f879642';
  g.stroke(new Path2D('M766 434Q722 509 718 585T801 807L788 950 M337 572Q518 503 694 572'));
  g.strokeStyle=sport?coral:'#c7ced6';
  g.stroke(new Path2D('M766 441Q731 503 721 548 M799 820L797 846'));
  g.fillStyle='#10121a99';g.fillRect(0,951,1000,49);
  return canvas;
}

// Take up the extra ease already built into a trouser leg. Anchor the
// waistband and keep room for the shoe collar beneath the turned edge.
function refitLeg(part,source,layer) {
  const {xyz,uv}=part;
  for(let k=0,i=0;k<xyz.length;k+=3,i+=2) {
    const v=uv[i+1];
    if(v<.39)continue;
    if(layer) {
      const a=uv[i]<.005||uv[i]>.995?PI:(uv[i]-.5)*2*PI;
      const take=smooth(.44,.56,v)*(.009-.006*bump(v,.73,.082)+.003*bump(v,.9,.08)-.005*smooth(.94,1,v));
      const front=smooth(.835,.938,v)*max(0,cos(a));
      xyz[k]-=take*sin(a);xyz[k+2]+=(front*(take+.009)-take)*cos(a);
    } else {
      const take=.41*smooth(.39,.6,v)+.27*smooth(.74,.99,v);
      for(let j=k;j<k+3;j++)xyz[j]+=take*(source[j]-xyz[j]);
      const room=.009*smooth(.84,.94,v)*max(0,cos((uv[i]-.5)*2*PI));
      if(room>0)xyz[k+2]=max(xyz[k+2],source[k+2]+room);
    }
  }
}

// Bring the jacket ribbing around the sides of a curved shirttail. Both
// the material coordinate and the physical hem follow the new seam.
function levelHem(part) {
  const {xyz,uv}=part,edge=new Float32Array(48);
  let low=Infinity,high=-Infinity;
  for(let k=0,i=0;k<xyz.length;k+=3,i+=2) {
    const n=Math.round(uv[i]*48)%48;
    edge[n]=max(edge[n],uv[i+1]);
    low=min(low,xyz[k+1]);high=max(high,xyz[k+1]);
  }
  if(min(...edge)<.8||min(...edge)>.96)return;
  const next=part.uv=uv.slice();
  for(let k=0,i=0;k<xyz.length;k+=3,i+=2) {
    const t=uv[i]<.005||uv[i]>.995?0:uv[i]*48,n=Math.floor(t),v=uv[i+1];
    const end=edge[n%48]+(t-n)*(edge[(n+1)%48]-edge[n%48]);
    const depth=v/end;
    next[i+1]=min(1,v+(depth-v)*smooth(.7,1,depth));
    xyz[k+1]+=(high-low)*(v-.94*depth)*smooth(.68,1,depth);
  }
}

function unroll({xyz,uv}) {
  for(let k=0,i=0;k<xyz.length;k+=3,i+=2) {
    const v=uv[i+1];
    if(v<.18||v>.58)continue;
    const a=uv[i]<.005||uv[i]>.995?PI:(uv[i]-.5)*2*PI;
    const adjust=.002*bump(v,.412,.065)-.006*bump(v,.311,.054);
    xyz[k]+=sin(a)*adjust;xyz[k+2]+=cos(a)*adjust;
  }
}

function clothMap(part,look,body,arm,side,shortCut) {
  const canvas=document.createElement('canvas');
  canvas.width=body?896:384;
  canvas.height=body?640:576;
  const ctx=canvas.getContext('2d');
  ctx.scale(canvas.width/1000,canvas.height/1000);
  function box(color,x,y,w,h) {
    ctx.fillStyle=color;
    ctx.fillRect(x,y,w,h);
  }
  function path(color,d,width=0) {
    const shape=new Path2D(d);
    if(width){ctx.lineWidth=width;ctx.strokeStyle=color;ctx.stroke(shape);}
    else {ctx.fillStyle=color;ctx.fill(shape);}
  }
  function patch(x,y,s,color) {
    ctx.save();
    ctx.translate(x,y);
    ctx.scale(s,s);
    ctx.lineCap='round';
    path(color,'M-1 0 C-44 -65 -58 66 -1 0 S50 66 -1 0',7);
    ctx.restore();
  }
  function binding(y,h,color) {
    box(color,0,y,1000,h);
    for(let x=0;x<1000;x+=5)box('#0000001c',x,y,1.8,h);
    box('#00000045',0,y,1000,2);
    box('#ffffff2a',0,y+3,1000,2);
    box('#00000040',0,y+h-3,1000,3);
  }
  function zip(y,end) {
    box('#0000004a',490,y,20,end-y);
    box(ink,493,y,14,end-y);
    box('#8f9daa',499,y,2,end-y);
    for(let j=y;j<end;j+=7)box('#dddeda',497,j,6,2);
    box('#aeb7be',495,y,10,30);
    box('#43474a',498,y+14,4,11);
  }
  if(!body&&shortCut) {
    ctx.drawImage(part.image,0,0,1000,1000);
    ctx.beginPath();
    ctx.moveTo(0,0);
    for(let i=0;i<=80;i++)ctx.lineTo(i*12.5,1000*shortCut((i/40-1)*PI));
    ctx.lineTo(1000,0);
    ctx.closePath();ctx.clip();
  }
  if(side===-1){ctx.translate(1000,0);ctx.scale(-1,1);}
  if(look===1) {
    box(body||arm?navy:ink,0,0,1000,1000);
    if(body) {
      // Colour-block nylon yoke, reflective piping, reverse coil zip and welt pockets.
      const yoke='M0 237 Q175 227 293 260 Q360 308 500 286 Q640 308 707 260 Q825 227 1000 237';
      path(ice,yoke+' L1000 0 H0Z');
      path(white,yoke,12);
      path(ice,'M0 267 Q175 257 293 290 Q360 338 500 316 Q640 338 707 290 Q825 257 1000 267',4);
      for(const x of [0,1]) {
        ctx.save();if(x){ctx.translate(1000,0);ctx.scale(-1,1);}
        path('#b9cbd644','M299 51 Q351 124 363 284',3);
        path('#171d2d','M293 540 Q349 753 366 948 H193 V420Z');
        path('#060910','M389 667 L351 828',15);
        path('#8294a4','M395 667 L357 828',2);
        ctx.restore();
      }
      binding(0,46,ink);binding(930,70,ink);
      zip(8,986);
      patch(575,385,.61,white);
    } else {
      if(arm) {
        path(ice,'M0 0H1000V271 Q750 182 500 259 T0 259 Z');
        path(white,'M0 259 Q250 336 500 259 T1000 271',12);
      }
      box(ice,716,0,68,1000);
      box(white,700,0,7,1000);
      box(white,793,0,7,1000);
      binding(919,81,ink);
      if(!arm) {
        path('#090c13','M664 35 L599 144',13);
        path('#606e84','M657 32 L592 141',2);
        if(side===1)patch(567,202,.84,ice);
      }
    }
  } else if(look===2) {
    box(body||arm?knit:denim,0,0,1000,1000);
    if(body||arm) {
      // Narrow raised ribs, contrast neck and sleeve piping, embroidered chest mark.
      for(let x=0;x<1000;x+=5)box('#553d2715',x,0,1,1000);
      if(body) {
        binding(0,34,'#d6ccb7');binding(968,32,'#d8d0bf');
        box('#544536',0,21,1000,4);
        patch(575,313,.63,'#5e5145');
      } else {
        const hem=shortCut(PI/2*side)*1000;
        box('#b9ac94',0,hem-31,1000,4);
        box('#77624f',0,hem-21,1000,6);
      }
    } else {
      const wash=ctx.createRadialGradient(510,426,20,510,426,295);
      wash.addColorStop(0,'#e0f2ff66');wash.addColorStop(1,'#b3ddff00');
      box(wash,0,0,1000,1000);
      for(let i=-1000;i<1000;i+=6)path('#12345720',`M${i} 0l1000 1000`,1.7);
      box('#2e4a64',737,0,25,1000);
      box('#ba9973',731,0,4,1000);
      box('#b48c62',762,0,4,1000);
      const pockets='M568 39 Q559 101 735 150 M816 75 L978 85 V210 L891 239 L815 218Z';
      path('#223950',pockets,11);
      ctx.setLineDash([7,4]);path('#e1c398',pockets,3);ctx.setLineDash([]);
      box('#203b55',0,978,1000,6);
      box('#d6baa1',0,985,1000,3);
    }
  } else {
    box(carbon,0,0,1000,1000);
    if(body) {
      path(wine,'M0 0H1000V475Q760 245 500 421Q240 245 0 475Z');
      const dart='M322 0 Q296 380 422 452 Q322 610 369 1000 H198 V0 Z';
      for(const flip of [false,true]) {
        ctx.save();if(flip){ctx.translate(1000,0);ctx.scale(-1,1);}
        path('#181923',dart);path(coral,dart,4);
        ctx.restore();
      }
      binding(0,34,ink);
      binding(978,22,'#141721');
      // Move the emblem off the opening of a deep V-neck.
      let neck=1;
      for(let i=0;i<part.uv.length;i+=2)
        if(abs(part.uv[i]-.5)<.016)neck=min(neck,part.uv[i+1]);
      if(neck>.19)patch(578,315,.7,white);
      else patch(500,254,.7,white);
      zip(4,131);
    } else if(arm) {
      box(wine,0,0,1000,1000);
      path(carbon,'M565 0 Q561 198 960 413 H1000 V0 Z');
      path(coral,'M565 0 Q561 198 960 413',8);
    } else {
      path(wine,'M673 0H820V340L728 391Z');
      path(coral,'M670 0L725 391',7);
      box('#12151c',0,shortCut(0)*1000-35,1000,20);
      if(side===1)patch(559,317,.85,white);
    }
  }
  // Soft contact shadows where sleeve, body and waistband overlap.
  function shade(x,y,w,h,color) {
    ctx.save();
    ctx.translate(x,y);ctx.scale(w,h);
    const g=ctx.createRadialGradient(0,0,0,0,0,1);
    g.addColorStop(0,color);g.addColorStop(1,'#14132100');
    box(g,-1,-1,2,2);
    ctx.restore();
  }
  if(body) {
    shade(260,355,140,470,'#090d2073');
    shade(740,355,140,470,'#090d2073');
    shade(500,9,200,140,'#27150938');
    shade(492,440,205,120,'#090c201e');
  } else if(arm) {
    shade(225,190,240,330,'#100c2288');
  } else {
    shade(203,211,200,285,'#0a0c2192');
    shade(486,49,700,86,'#1a132067');
  }
  return canvas;
}

// Sizing in metres. Widen the lower leg from the knee to preserve a straight
// denim cut; the nylon jacket and trousers gather into narrower ribbed cuffs.
function garment(part,look,wide) {
  const {xyz,uv,tag,norm}=part;
  const body=tag==='Tee',arm=tag.startsWith('Arm.'),leg=!body&&!arm;
  const side=body?0:tag.endsWith('.L')?1:-1;
  const street=look===1, casual=look===2;
  const shortCut=arm&&!street
    ? a=>(wide?.37:.299)-.022*sin(a)*side+.006*cos(a)
    : leg&&look===3 ? a=>(wide?.425:.45)+.006*cos(a) : null;
  part.image=clothMap(part,look,body,arm,side,shortCut);
  const colors=part.colors=new Float32Array(xyz.length);
  for(let j=0,i=0;j<xyz.length;j+=3,i+=2) {
    // Both sides of the UV seam are the same row of vertices. The
    // texture's half-texel inset must not split the back of the trousers.
    const u=uv[i]<.005||uv[i]>.995?0:uv[i];
    const a=(u-.5)*2*PI,v=uv[i+1],sn=sin(a),cs=cos(a);
    const cut=shortCut?shortCut(a):1;
    const mask=shortCut?smooth(cut+.008,cut-.01,v):1;
    const across=sin(a*7+v*4)+.5*cos(a*12-v*9);
    const creases=sin(v*88+2.4*sn+cs*4)+.38*sin(v*157+cs*6);
    const bunch=body?bump(v,.81,.13):arm?bump(v,.58,.128):bump(v,.51,.098)+bump(v,.84,.115);
    const drape=bunch*creases;
    const cuff=street&&!body?smooth(.88,.922,v):0;
    const relief=(street?.003:.0016)*(drape+across*.45)*(1-.93*cuff);
    let width,depth;
    if(body) {
      const atNeck=smooth(.135,0,v);
      const loosen=smooth(.1,.42,v)*(1-smooth(.89,.962,v));
      width=(street?.011:casual?.009:.006)+loosen*(street?.021:casual?.012:0)+relief;
      depth=width+loosen*(street?.012:.002);
      if(street)xyz[j+1]+=.014*atNeck;
      if(casual)xyz[j+1]-=.013*smooth(.7,1,v);
    } else if(arm) {
      width=(street?.014+(.008-.014*cuff)*smooth(.05,.42,v):casual?.008:.005)+relief;
      width*=.28+.72*smooth(0,.1,v);
      depth=width;
    } else {
      const below=smooth(.29,.6,v);
      const calf=bump(v,.745,.133);
      width=(street?.007+below*(.014-.014*cuff-.013*calf)
        :casual?.006+below*(.017+.021*smooth(.71,1,v)-.016*calf):.005)+relief;
      depth=width+below*(casual?.009:0);
      width*=smooth(0,.062,abs(xyz[j]));
      depth*=smooth(0,.03,abs(xyz[j]));
    }
    xyz[j]+=mask*width*sn;
    xyz[j+2]+=mask*depth*cs;
    const light=.884+.078*norm[j+1]+.094*cs-.064*sn+.044*across+.078*drape
      -.066*bump(v,cut-.01,.012)-.10*bump(v,.918,.009)*cuff;
    colors.fill(1+mask*(light-1),j,j+3);
  }
}

export function dress(model,look,fit={}) {
  const parts=model.parts.map(part=>({...part,xyz:part.xyz.slice()}));
  const preset=[1,2,3].includes(look);
  if(!preset&&!fit.top&&!fit.bottoms&&!fit.shoes)return parts;
  const panels=[];
  for(const tag of ['Tee','Arm.L','Arm.R','Leg.L','Leg.R']) {
    const found=parts.filter(p=>p.tag===tag);
    if(found.length!==1 || !found[0].image || !found[0].uv)return parts;
    panels.push(found[0]);
  }
  // Studio cuts have different sleeve and shorts lengths. Measure the torso
  // panel in bind space, independent of the hairstyle and the mesh density.
  const {xyz}=panels[0];
  let left=Infinity,right=-Infinity;
  for(let i=0;i<xyz.length;i+=3) {
    left=min(left,xyz[i]);right=max(right,xyz[i]);
  }
  const wide=right-left>.225*model.height;
  const tailored=(preset||fit.bottoms)&&panels.slice(3).every(p=>rolled(p,.965,1));
  const folded=panels.slice(1,3).every(p=>rolled(p,.32,.388));
  const ribbed=fit.top?['hoodie','orysa_pulse','sweater','jacket','sofia_lilac','sofia_bomber'].includes(fit.top):look===1||look===3;
  const layer=fit.bottoms?fit.bottoms==='shorts'||fit.bottoms==='skirt':look===3;
  for(const part of panels) {
    if(part.tag.startsWith('Leg.')) {
      const original=model.parts[parts.indexOf(part)];
      if(tailored&&layer)part.image=tights(part.tag==='Leg.L'?1:-1,look===3&&!fit.bottoms);
      const fitted=fit.bottoms&&bottoms(part,fit,wide,parts);
      if(!fitted&&!preset) {part.image=original.image;continue;}
      if(!fitted)garment(part,look,wide);
      if(tailored)refitLeg(part,original.xyz,layer);
      continue;
    }
    if(folded&&ribbed&&part.tag==='Tee')levelHem(part);
    const fitted=fit.top&&top(part,fit,wide,model.rig);
    if(!fitted&&preset)garment(part,look,wide);
    const long=fitted ? !['orysa_loop','tshirt'].includes(fit.top) : look===1;
    if(folded&&long&&part.tag!=='Tee')unroll(part);
  }
  return preset||fit.shoes ? parts.filter(part=>!/^Foot\.[LR]$/.test(part.tag)) : parts;
}

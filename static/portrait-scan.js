// All frames, textures and landmark coordinates stay on this device.
// Only editable proportions and (for a video) normalized motion are shared.
const clamp=(n,limit=10)=>Math.max(-limit,Math.min(limit,Math.round(n)));
const canvas=(w,h)=>{
  const c=document.createElement('canvas');
  c.width=w;c.height=h;
  return c;
};
function waitFor(target,event,start,signal,timeout=18000) {
  return new Promise((ok,fail)=>{
    const stop=e=>{
      target.removeEventListener(event,stop);
      target.removeEventListener('error',stop);
      signal.removeEventListener('abort',stop);
      clearTimeout(timer);
      if(e?.type===event)ok();else fail(Error('decode'));
    };
    const timer=setTimeout(stop,timeout);
    signal.addEventListener('abort',stop,{once:true});
    target.addEventListener(event,stop);
    target.addEventListener('error',stop);
    if(signal.aborted)return stop();
    try{start();}catch{stop();}
  });
}

function metrics(points,w,h) {
  if(!Array.isArray(points)||points.length<468 || points.some(v=>
      !v||!Number.isFinite(v.x)||!Number.isFinite(v.y)||!Number.isFinite(v.z)))throw Error('missing');
  const p=points.map(({x,y,z})=>[x*w,y*h,z*w]);
  const length=(a,b)=>Math.hypot(p[a][0]-p[b][0],p[a][1]-p[b][1]);
  const width=length(234,454),height=length(10,152),eyes=length(33,263);
  if(width<74||height<85||!isFinite(height)||!eyes)throw Error('close');
  const yaw=(length(33,1)-length(263,1))/eyes;
  const pitch=length(1,152)/height;
  const roll=Math.atan2(p[263][1]-p[33][1],p[263][0]-p[33][0]);
  const features=[
    (height/width-1.26)*31,(length(93,323)/width-.96)*125,
    (length(133,362)/width-.23)*116,(length(61,291)/width-.36)*86,
    (length(98,327)/width-.23)*136,((p[234][2]+p[454][2]-2*p[1][2])/width-.85)*32,
    (length(1,152)/height-.37)*84,(length(152,17)/height-.18)*84
  ].map(n=>clamp(n));
  // Bilateral measures in the upright face frame. Width/height ratios
  // remove camera distance. The lip gap is excluded to suppress jaw motion.
  const pair=(a,b,c,d)=>(length(a,b)+length(c,d))*.5;
  const control=(ratio,neutral,gain)=>clamp((ratio-neutral)*gain);
  // Centre near the five active atlas layouts, retaining headroom for
  // individual differences even at the edges of the fitted roster.
  const contour=[
    control(pair(33,133,362,263)/width,.19,160),
    control(pair(105,159,334,386)/height,.13,145),
    control(length(168,2)/height,.295,106),
    control((length(0,13)+length(14,17))/height,.105,122),
    control(length(148,377)/width,.19,90),
    control(((p[234][2]-p[50][2])+(p[454][2]-p[280][2]))/(2*width),.43,42)
  ];
  return {p,yaw,pitch,roll,features,contour,face:clamp((width/height-.84)*38),
    jaw:clamp((length(172,397)/width-.82)*39)};
}

const oval=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109];
const openings=[[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7],
 [362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382],
 [78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]];

// Transfer the facial region between corresponding triangles. UV islands and
// their feathered borders are defined in each outfit's own rest coordinates.
// Reuse only the public, versioned layout. Do not share pending requests:
// cancelling one editor must not cancel a different viewer's load.
let layout;
async function atlas(url,signal) {
  signal?.throwIfAborted();
  if(layout?.url===url)return layout.data;
  const res=await fetch(url,{signal});
  if(!res.ok)throw Error('atlas');
  const data=await res.json();
  signal?.throwIfAborted();
  if(!Array.isArray(data.refs)||data.refs.length<27||data.refs.some(r=>r?.length!==468)||
     !Array.isArray(data.triangles)||!data.triangles.length)throw Error('atlas');
  layout={url,data};
  return data;
}

// createImageBitmap cannot be cancelled. Release the editor immediately on
// timeout or Reset, then close any image that arrives after cancellation.
function copyFit(out,signal) {
  if(!signal)return createImageBitmap(out);
  signal.throwIfAborted();
  return new Promise((resolve,reject)=>{
    const abort=()=>reject(signal.reason);
    signal.addEventListener('abort',abort,{once:true});
    createImageBitmap(out).then(image=>{
      if(signal.aborted)image.close();
      else resolve(image);
    },reject).finally(()=>signal.removeEventListener('abort',abort));
  });
}

// Refit from the original UV patch, never a previously resampled outfit.
export async function retarget(patch,num,versioned,signal) {
  const data=await atlas(versioned('/static/face-atlas.json'),signal);
  signal?.throwIfAborted();
  const frame=canvas(patch.image.width,patch.image.height);
  try {
    frame.getContext('2d').drawImage(patch.image,0,0);
    const scale=512/Math.max(patch.w,patch.h);
    const source=data.refs[patch.num-1].map(([x,y])=>[(x*.1-patch.x)*scale,(y*.1-patch.y)*scale]);
    // A fitted image is transient. Only the original scan needs PNG storage.
    const {out,...fit}=project(frame,source,num,data);
    try {
      const image=await copyFit(out,signal);
      if(signal?.aborted){image.close();signal.throwIfAborted();}
      return {...fit,image};
    } finally {out.width=out.height=0;}
  } finally {frame.width=frame.height=0;}
}
// MediaPipe returns 468 mesh landmarks plus, on some models, ten iris
// landmarks. The extra vertices are not part of the atlas topology. Reserve
// the same indices on both sides before filling each eye and the inner mouth.
export function faceTriangles(points,uv,triangles) {
  if(points.length < uv.length) throw Error('missing');
  const source=points.slice(0,uv.length), dst=uv.slice(), faces=triangles.slice();
  const depth=uv.map(point=>point[2]??0);
  for(const open of openings) {
    const center=pts=>[0,1].map(k=>open.reduce((n,i)=>n+pts[i][k],0)/open.length);
    const extra=dst.length;
    depth.push(open.reduce((n,i)=>n+depth[i],0)/open.length);
    dst.push(center(dst));
    source.push(center(source));
    open.forEach((a,i)=>faces.push([extra,a,open[(i+1)%open.length]]));
  }
  return {source,dst,faces,depth};
}

// Work in patch pixels. The fade widens below the eyes towards the jaw.
// Only rasterized face triangles carry nonzero alpha, so each contour
// segment only needs to visit its immediate neighbourhood.
function featherFace({data,width,height},dst) {
  const side=Math.min(54,width*.14);
  const jaw=Math.min(68,height*.14);
  // Outer eye corners and lower lip, including the off-centre 12th face.
  const anchors=[33,263,61,146,91,181,84,17,314,405,321,375,291].map(i=>dst[i]);
  for(let n=0;n<oval.length;n++) {
    const [ax,ay]=dst[oval[n]],[bx,by]=dst[oval[(n+1)%oval.length]];
    const dx=bx-ax,dy=by-ay,len2=dx*dx+dy*dy;
    if(!len2)continue;
    const distance2=(x,y)=>{
      const u=Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/len2));
      return (x-ax-u*dx)**2+(y-ay-u*dy)**2;
    };
    const lower=Math.max(0,Math.min(1,((ay+by)/2/height-.45)/.4));
    const radius=Math.min(side+(jaw-side)*lower,
      ...anchors.map(([x,y])=>Math.sqrt(distance2(x,y))-2));
    if(radius<=2)continue;
    const left=Math.max(0,Math.floor(Math.min(ax,bx)-radius));
    const right=Math.min(width-1,Math.ceil(Math.max(ax,bx)+radius));
    const top=Math.max(0,Math.floor(Math.min(ay,by)-radius));
    const bottom=Math.min(height-1,Math.ceil(Math.max(ay,by)+radius));
    for(let y=top;y<=bottom;y++)for(let x=left;x<=right;x++) {
      const alpha=4*(y*width+x)+3;
      if(!data[alpha])continue;
      const d2=distance2(x,y);
      if(d2>=radius*radius)continue;
      const t=Math.max(0,(Math.sqrt(d2)-2)/(radius-2));
      // A retargeted PNG already has a soft edge. Never multiply it twice.
      data[alpha]=Math.min(data[alpha],255*t*t*(3-2*t));
    }
  }
}

// Fuse only the cheek which gained real sampling area in a side view.
// The eye axis and chin provide a roll- and distance-independent frame.
// Keep movable features, the nose, hairline and silhouette purely frontal.
function cheekView(source,faces,{frame,points}) {
  if(!frame?.data||!points||points.length<468)return;
  const height=p=>Math.hypot(p[152][0]-p[10][0],p[152][1]-p[10][1]);
  const h=height(source),scale=(h/height(points))**2;
  if(!(scale>.48&&scale<2))return;
  const [x0,y0]=source[33],dx=source[263][0]-x0,dy=source[263][1]-y0;
  const eyes=Math.hypot(dx,dy),cos=dx/eyes,sin=dy/eyes;
  const x=([px,py])=>cos*(px-x0)+sin*(py-y0)-eyes/2;
  const span=x(source[454])-x(source[234]);
  if(!(span>0&&eyes>0))return;
  const area=([x,y],[u,v],[s,t])=>(u-x)*(t-y)-(v-y)*(s-x);
  const base=new Float32Array(468),side=new Float32Array(468);
  const eligible=new Uint8Array(faces.length);
  for(let n=0;n<faces.length;n++) {
    const tri=faces[n],[a,b,c]=tri;
    if(a>=468||b>=468||c>=468)continue;
    const f=area(source[a],source[b],source[c]),s=area(points[a],points[b],points[c]);
    // Reversed or collapsed triangles can belong to the far side of the face.
    const valid=s*f>0 && Math.abs(s)>.1 && Math.abs(s/f)>.7;
    if(valid)eligible[n]=1;
    for(const i of tri) {
      base[i]+=Math.abs(f);
      if(valid)side[i]+=Math.abs(s);
    }
  }
  const ramp=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  const weight=new Float32Array(468);
  const mouth=Math.max(Math.abs(x(source[61])),Math.abs(x(source[291])))/span;
  let usable=false;
  for(let i=0;i<468;i++) {
    if(!base[i])continue;
    const p=source[i],u=Math.abs(x(p))/span,v=((p[1]-y0)*cos-(p[0]-x0)*sin)/h;
    const central=.125+ramp((v-.21)/.07)*Math.max(0,mouth+.035-.125);
    const mask=ramp((u-central)/.095)*ramp((.493-u)/.095)*
      ramp((v-.08)/.075)*ramp((.49-v)/.105);
    const gain=scale*side[i]/base[i];
    weight[i]=mask*ramp((gain-1.01)/.31)*ramp((5-gain)/2);
    if(weight[i]>.01)usable=true;
  }
  for(const ring of [oval,...openings])for(const i of ring)weight[i]=0;
  if(usable)return {weight,points,eligible,frame};
}

// Keep the original camera colour and lighting. Estimate the local RGB
// offset on a small weighted grid, then blend only aligned detail. A softer
// side image or an occluding object contributes little or nothing.
function addCheekDetail({data,width,height},detail) {
  const step=Math.max(6,Math.round(width/32)),cols=Math.ceil(width/step)+2;
  const grid=new Float32Array(cols*(Math.ceil(height/step)+2)*6);
  const neighbours=[4,width*4];
  for(let y=1;y<height;y++)for(let x=1;x<width;x++) {
    const i=(y*width+x)*4,w=detail[i+3];
    if(!w)continue;
    const cell=6*(Math.round(y/step)*cols+Math.round(x/step));
    grid[cell]+=w;
    for(let k=0;k<3;k++)grid[cell+1+k]+=w*(detail[i+k]-data[i+k]);
    for(const d of neighbours) {
      const pair=Math.min(w,detail[i-d+3]);
      grid[cell+4]+=pair*Math.abs(detail[i+1]-detail[i-d+1]);
      grid[cell+5]+=pair*Math.abs(data[i+1]-data[i-d+1]);
    }
  }
  const offsets=[0,6,cols*6,cols*6+6];
  for(let y=0;y<height;y++)for(let x=0;x<width;x++) {
    const i=(y*width+x)*4,w=detail[i+3];
    if(!w||!data[i+3])continue;
    const u=x/step,v=y/step,ix=Math.floor(u),iy=Math.floor(v),fx=u-ix,fy=v-iy;
    const cell=6*(iy*cols+ix);
    let count=0,r=0,g=0,b=0,side=0,front=0;
    for(let n=0;n<4;n++) {
      const f=(n&1?fx:1-fx)*(n&2?fy:1-fy),t=cell+offsets[n];
      count+=f*grid[t];
      r+=f*grid[t+1];g+=f*grid[t+2];b+=f*grid[t+3];
      side+=f*grid[t+4];front+=f*grid[t+5];
    }
    if(count<1)continue;
    const offset=Math.max(Math.abs(r),Math.abs(g),Math.abs(b))/count;
    if(offset>=76)continue;
    r=detail[i]-data[i]-r/count;
    g=detail[i+1]-data[i+1]-g/count;
    b=detail[i+2]-data[i+2]-b/count;
    const sharp=Math.min(1,(side+count)/(front+count));
    const error=Math.max(Math.abs(r),Math.abs(g),Math.abs(b));
    const trust=Math.min(1,(76-offset)/34,(40-error)/25);
    if(trust<=0)continue;
    const alpha=.68*(w/255)*sharp*sharp*trust;
    data[i]+=alpha*r;data[i+1]+=alpha*g;data[i+2]+=alpha*b;
  }
}

// Keep the image transfer independent of Canvas filters and PNG encoding.
export function transferFace(pixels,frame,{source,dst,faces,depth},sides=[]) {
  const views=sides.slice(0,2).map(side=>cheekView(source,faces,side)).filter(Boolean);
  const detail=views.length?new Uint8ClampedArray(pixels.data.length):null;
  // A turned cheek can project over a lip in the UV plane. Use the atlas
  // depth (smaller is nearer) so triangle order cannot cover the lip.
  const nearest=new Float32Array(pixels.width*pixels.height).fill(Infinity);
  const input=frame.data;
  for(let n=0;n<faces.length;n++) {
    const [a,b,c]=faces[n];
    const [ax,ay]=dst[a],[bx,by]=dst[b],[cx,cy]=dst[c];
    const dx=bx-ax,dy=by-ay,ex=cx-ax,ey=cy-ay;
    const area=dx*ey-dy*ex;
    if(Math.abs(area)<.0001)continue;
    const l=Math.max(0,Math.floor(Math.min(ax,bx,cx))),r=Math.min(pixels.width-1,Math.ceil(Math.max(ax,bx,cx)));
    const t=Math.max(0,Math.floor(Math.min(ay,by,cy))),d=Math.min(pixels.height-1,Math.ceil(Math.max(ay,by,cy)));
    const improved=detail&&views.filter(({weight,eligible})=>eligible[n]&&(weight[a]||weight[b]||weight[c]));
    for(let j=t;j<=d;j++)for(let i=l;i<=r;i++) {
      const u=((i-ax)*ey-(j-ay)*ex)/area,v=((j-ay)*dx-(i-ax)*dy)/area;
      if(u<-.001||v<-.001||u+v>1.001)continue;
      const pixel=j*pixels.width+i;
      const z=(1-u-v)*depth[a]+u*depth[b]+v*depth[c];
      if(z>nearest[pixel])continue;
      const sx=(1-u-v)*source[a][0]+u*source[b][0]+v*source[c][0];
      const sy=(1-u-v)*source[a][1]+u*source[b][1]+v*source[c][1];
      if(sx<0||sy<0||sx>=frame.width||sy>=frame.height)continue;
      // Interpolate neighbouring texels instead of snapping fine details
      // (eyelashes, lips) to a single pixel on each outfit.
      const ix=Math.floor(sx), iy=Math.floor(sy), fx=sx-ix, fy=sy-iy;
      const tl=(iy*frame.width+ix)*4, tr=tl+(ix+1<frame.width?4:0);
      const row=iy+1<frame.height?frame.width*4:0;
      nearest[pixel]=z;
      const at=pixel*4;
      // Interpolate premultiplied colour so transparent neighbours in a
      // saved portrait cannot leave a dark fringe on the next outfit.
      const a00=input[tl+3]*(1-fx)*(1-fy), a10=input[tr+3]*fx*(1-fy);
      const a01=input[tl+row+3]*(1-fx)*fy, a11=input[tr+row+3]*fx*fy;
      const alpha=a00+a10+a01+a11;
      pixels.data[at+3]=alpha;
      if(detail)detail[at+3]=0;
      if(!alpha)continue;
      for(let k=0;k<3;k++) {
        pixels.data[at+k]=(input[tl+k]*a00+input[tr+k]*a10+
          input[tl+row+k]*a01+input[tr+row+k]*a11)/alpha;
      }
      if(!improved?.length)continue;
      for(const {points,frame:view,weight} of improved) {
        const w=255*((1-u-v)*weight[a]+u*weight[b]+v*weight[c]);
        if(w<=detail[at+3])continue;
        const x=(1-u-v)*points[a][0]+u*points[b][0]+v*points[c][0];
        const y=(1-u-v)*points[a][1]+u*points[b][1]+v*points[c][1];
        if(!(x>=0&&y>=0&&x<view.width-1&&y<view.height-1))continue;
        const p=Math.floor(x),q=Math.floor(y),s=x-p,t=y-q;
        const top=4*(q*view.width+p),bottom=top+view.width*4,src=view.data;
        if(Math.min(src[top+3],src[top+7],src[bottom+3],src[bottom+7])<254)continue;
        for(let k=0;k<3;k++)detail[at+k]=
          (src[top+k]*(1-s)+src[top+k+4]*s)*(1-t)+(src[bottom+k]*(1-s)+src[bottom+k+4]*s)*t;
        detail[at+3]=w;
      }
    }
  }
  featherFace(pixels,dst);
  if(detail)addCheekDetail(pixels,detail);
}

export function faceLayout(landmarks) {
  const ref=landmarks.map(([x,y,z])=>[x*.1,y*.1,z]);
  const box=axis=>[Math.floor(Math.min(...ref.map(v=>v[axis])))-2,Math.ceil(Math.max(...ref.map(v=>v[axis])))+2];
  const [x,right]=box(0),[y,bottom]=box(1),w=right-x,h=bottom-y;
  const scale=512/Math.max(w,h);
  const uv=ref.map(([u,v,z])=>[(u-x)*scale,(v-y)*scale,z]);
  return {x,y,w,h,uv,width:Math.ceil(w*scale),height:Math.ceil(h*scale)};
}

function project(frame,points,num,{refs,triangles},sides=[]) {
  const {x,y,w,h,uv,width,height}=faceLayout(refs[num-1]);
  const mesh=faceTriangles(points,uv,triangles);
  // The 468-point topology has no pupil vertex. Only direct camera
  // measurements provide the ten additional iris points. Keep retargeting
  // on the original topology, and never use an outlying gaze as a UV pivot.
  if([8,10,13,14,15,16,17,18,19,22,23,24,25,26,27].includes(num)&&points.length>=478){
    for(let eye=0;eye<2;eye++){
      const i=468+5*eye;
      const rim=points.slice(i+1,i+5);
      const pivot=mesh.source[uv.length+eye];
      const [a,b]=eye?[362,263]:[33,133];
      const span=Math.hypot(points[a][0]-points[b][0],points[a][1]-points[b][1]);
      const center=[0,1].map(k=>.5*points[i][k]+.125*rim.reduce((sum,q)=>sum+q[k],0));
      if(span>8 && Math.hypot(center[0]-pivot[0],center[1]-pivot[1])<span*.13){
        mesh.source[uv.length+eye]=pivot.map((v,k)=>v+.55*(center[k]-v));
      }
    }
  }
  const out=canvas(width,height);
  const ctx=out.getContext('2d',{willReadFrequently:true});
  const pixels=ctx.createImageData(out.width,out.height);
  const input=frame.getContext('2d').getImageData(0,0,frame.width,frame.height);
  const views=sides.map(({frame,points})=>({
    frame:frame.getContext('2d').getImageData(0,0,frame.width,frame.height),points
  }));
  transferFace(pixels,input,mesh,views);
  ctx.putImageData(pixels,0,0);
  return {num,x,y,w,h,out};
}

async function texture(frame,points,num,data,sides=[]) {
  const {out,...patch}=project(frame,points,num,data,sides);
  try {
    const blob=await new Promise(resolve=>out.toBlob(resolve,'image/png'));
    if(!blob)throw Error('decode');
    return {...patch,blob};
  } finally {out.width=out.height=0;}
}

// Keep the image from one frame. Estimate shape from up to five
// near-frontal frames so one detection cannot distort a saved portrait.
function stableShape(samples,best) {
  const usable=samples.filter(s=>s && s.score<=best.score+.12 &&
    Math.abs(s.angles[0])<.24 && Math.abs(s.angles[2])<.32)
    .sort((a,b)=>a.score-b.score).slice(0,5);
  if(usable.length<3)return best;
  const median=get=>usable.map(get).sort((a,b)=>a-b)[Math.floor(usable.length/2)];
  return {face:median(s=>s.face),jaw:median(s=>s.jaw),
    contour:best.contour.map((_,i)=>median(s=>s.contour[i])),
    features:best.features.map((_,i)=>median(s=>s.features[i]))};
}

// Interpolate between detections, holding only at the clip boundaries.
function fillGaps(samples) {
  return samples.map((s,i)=>{
    if(s)return s;
    let a=i-1,b=i+1;
    while(a>=0&&!samples[a])a--;
    while(b<samples.length&&!samples[b])b++;
    if(a<0)return samples[b];
    if(b===samples.length)return samples[a];
    const mix=k=>samples[a][k].map((v,j)=>v+(samples[b][k][j]-v)*(i-a)/(b-a));
    return {angles:mix('angles'),shape:mix('shape')};
  });
}

// A clip contains only 24 samples. Filter symmetrically so the mouth and
// head stay in sync. Estimate each side's resting offset independently from
// measured frames. Cap the offset so a held smile or wink survives.
function recordedMotion(samples) {
  const observed=samples.filter(Boolean);
  const rest=[.04,.07,.07,.09,.22,.22].map((cap,k)=>{
    const values=observed.map(s=>s.shape[k]).sort((a,b)=>a-b);
    return Math.min(cap,values[Math.floor(values.length*.15)]+.018);
  });
  const scale=[235,550,-340,0];
  // Reject isolated jumps before filling gaps, so an outlier cannot
  // propagate through missing frames or bias the whole clip at the start.
  let index=0;
  const seq=fillGaps(samples.map(s=>{
    if(!s)return null;
    const i=index++,last=observed.length-1;
    const angles=s.angles.map((v,k)=>{
      const a=observed[i===0?2:i-1].angles[k]*scale[k];
      const b=v*scale[k],c=observed[i===last?last-2:i+1].angles[k]*scale[k];
      const mid=Math.min(Math.max(a,c),Math.max(Math.min(a,c),b));
      return Math.abs(a-c)<18 && Math.abs(b-mid)>42?mid:b;
    });
    return {angles,shape:s.shape};
  }));
  const start=seq[0].angles.map((v,k)=>.8*v+.2*seq[1].angles[k]);
  const gesture=[],emotes=[];
  for(let i=0;i<seq.length;i++) {
    const left=Math.max(0,i-1),right=Math.min(seq.length-1,i+1);
    seq[i].angles.forEach((v,k)=>{
      const turn=.6*v+.2*(seq[left].angles[k]+seq[right].angles[k]);
      const delta=turn-start[k];
      gesture.push(Math.abs(delta)<1.5?0:clamp(delta,100));
    });
    seq[i].shape.forEach((v,k)=>{
      const a=seq[left].shape[k], b=seq[right].shape[k];
      const blink=k>=4;
      // Preserve single-frame eyelid closures and fast speech. During
      // tracking loss, avoid stretching one blink across the whole gap.
      const steady=Math.max(Math.abs(a-v),Math.abs(b-v))<.1;
      const weight=steady ? .23 : blink ? 0 : k===0 ? .06 : .12;
      let value=v+weight*(a+b-2*v);
      if(blink&&!samples[i])value=samples[left]&&samples[right]?Math.min(a,b):0;
      const peak=blink ? .92 : 1;
      emotes.push(clamp(100*Math.max(0,value-rest[k])/(peak-rest[k]),100));
    });
  }
  return {motion:5,gesture,emotes};
}

// The guided camera records a frontal texture and two views of the shape.
// Express points in a head-local basis before measuring. The jaw should not
// narrow just because the person turned. Z uses MediaPipe's image-width units.
function upright(raw,w,h) {
  const xyz=raw.map(p=>[p.x*w,p.y*h,p.z*w]);
  const diff=(i,j)=>xyz[i].map((n,k)=>n-xyz[j][k]);
  const unit=a=>{
    const norm=Math.hypot(...a);
    if(!Number.isFinite(norm)||norm<1e-5)throw Error('missing');
    return a.map(n=>n/norm);
  };
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const side=unit(diff(263,33)),normal=unit(cross(side,diff(152,10)));
  const down=cross(normal,side);
  return metrics(xyz.map(p=>({x:dot(p,side),y:dot(p,down),z:dot(p,normal)})),1,1);
}

// Geometry is measured in a head-local frame. With a partial profile, the
// far cheek can be occluded. Clamp each side's influence around the front.
function combineViews(poses) {
  const blend=get=>{
    const [front,left,right]=poses.map(samples=>{
      const ordered=samples.map(get).sort((a,b)=>a-b);
      const mid=ordered.length>>1;
      return (ordered[mid]+ordered[ordered.length-1-mid])/2;
    });
    return clamp(front+.25*(clamp(left-front,6)+clamp(right-front,6)));
  };
  return {face:blend(v=>v.face),jaw:blend(v=>v.jaw),
    contour:poses[0][0].contour.map((_,i)=>blend(v=>v.contour[i])),
    features:poses[0][0].features.map((_,i)=>blend(v=>v.features[i]))};
}

// Normalize the area around the eyes, nose and mouth before measuring
// detail. Background texture, clothing or a bright wall must not bias it.
function inspectLight(source,p,probe) {
  const w=probe.width,h=probe.height,ctx=probe.getContext('2d',{willReadFrequently:true});
  const x=(p[234][0]+p[454][0])/2, y=(p[10][1]+p[152][1])/2;
  const width=Math.abs(p[454][0]-p[234][0])*.8, height=Math.abs(p[152][1]-p[10][1])*.73;
  if(width<1||height<1)return {issue:'missing',detail:0};
  ctx.drawImage(source,x-width/2,y-height/2,width,height,0,0,w,h);
  const pixels=ctx.getImageData(0,0,w,h).data;
  const grey=new Uint8Array(w*h),hist=new Uint32Array(256);
  for(let i=0;i<grey.length;i++){
    const j=i*4;
    grey[i]=(54*pixels[j]+183*pixels[j+1]+19*pixels[j+2])>>8;
  }
  let high=0,low=0,left=0,right=0,n=0;
  for(let r=2;r<h-2;r++) {
    const edge=Math.max(2,Math.ceil(w*.5*(1-Math.sqrt(1-(2*(r+.5)/h-1)**2))));
    for(let c=edge;c<w-edge;c++) {
      const i=r*w+c,v=grey[i];
      hist[v]++; n++;
      if(c<w/2)left+=v;else right+=v;
      // Compare short- and long-baseline gradients. Cap individual edges so
      // one sharp specular highlight cannot rescue a defocused photograph.
      high+=Math.min(60,Math.abs(2*v-grey[i+1]-grey[i-1])+Math.abs(2*v-grey[i+w]-grey[i-w]));
      low+=Math.min(100,Math.abs(grey[i+2]-grey[i-2])+Math.abs(grey[i+2*w]-grey[i-2*w]));
    }
  }
  const percentile=q=>{
    let remaining=n*q;
    for(let i=0;i<256;i++){remaining-=hist[i];if(remaining<=0)return i;}
    return 255;
  };
  const mean=(left+right)/n, imbalance=Math.abs(left-right)*2/n;
  const contrast=percentile(.95)-percentile(.05);
  const detail=high/(low+2*n);
  let issue='';
  if(mean<25 || percentile(.90)<42)issue='dim';
  else if(mean>239 || percentile(.12)>228)issue='bright';
  else if(imbalance>Math.max(68,mean*.61))issue='uneven';
  else if(contrast<10 || high/n<.72 || detail<.067)issue='blur';
  const penalty=Math.min(.12,imbalance/680)+Math.max(0,.34-detail)*.38+
    Math.max(0,.75-contrast/95)*.045;
  return {issue,detail,penalty};
}

function cameraPose(m,c,step,w,h,baseline) {
  const {p,roll,pitch}=m;
  if(Math.abs(roll)>.19||pitch<.24||pitch>.52)return {issue:'level'};
  const height=(p[152][1]-p[10][1])/h;
  if(height<.41)return {issue:'closer'};
  if(height>.83)return {issue:'farther'};
  if(Math.abs((p[234][0]+p[454][0])/(2*w)-.5)>.13||
     Math.abs((p[10][1]+p[152][1])/(2*h)-.5)>.11||
     oval.some(i=>Math.hypot(p[i][0]/w-.5,p[i][1]/h-.5)>.47))return {issue:'center'};
  if(c.eyeBlinkLeft>.50||c.eyeBlinkRight>.50)return {issue:'eyes'};
  if(c.jawOpen>.32||c.mouthSmileLeft>.76||c.mouthSmileRight>.76)return {issue:'neutral'};
  const dx=p[263][0]-p[33][0],dy=p[263][1]-p[33][1];
  const offset=((p[1][0]-p[33][0])*dx+(p[1][1]-p[33][1])*dy)/(dx*dx+dy*dy)-.5;
  // The preview is mirrored. Calibrate each turn against this user's front.
  const amount=step ? (offset-baseline)*(step===1?1:-1) : Math.abs(offset);
  if(step ? amount<.125 : amount>.075)return {issue:'turn'};
  if(step && amount>.35)return {issue:'less'};
  return {height,roll,offset,x:p[1][0]/w,y:p[1][1]/h,
    error:Math.abs(amount-(step ? .21 : 0))+.34*Math.abs(roll)+.18*Math.abs(height-.64)};
}

function moved(a,b) {
  return Math.hypot(a.x-b.x,a.y-b.y)>.028 || Math.abs(a.height-b.height)>.045 ||
    Math.abs(a.offset-b.offset)>.049 || Math.abs(a.roll-b.roll)>.062;
}

async function thumbnail({frame,points:p}) {
  // Retain only the face region in the temporary review, never the room.
  const small=canvas(240,300),ctx=small.getContext('2d');
  try {
    const x=(p[234][0]+p[454][0])/2,y=(p[10][1]+p[152][1])/2;
    const h=(p[152][1]-p[10][1])*1.23;
    ctx.fillStyle='#201b2d';ctx.fillRect(0,0,240,300);
    ctx.beginPath();ctx.ellipse(120,150,117,147,0,0,Math.PI*2);ctx.clip();
    ctx.drawImage(frame,x-h*.4,y-h*.5,h*.8,h,0,0,240,300);
    return await new Promise((resolve,reject)=>small.toBlob(
      blob=>blob?resolve(blob):reject(Error('decode')),'image/jpeg',.9));
  } finally {small.width=small.height=0;}
}

export async function guidedScan(video,num,versioned,signal,update,drawPoints=()=>{}) {
  const frame=canvas(720,900),probe=canvas(112,128);
  const ctx=frame.getContext('2d',{willReadFrequently:true});
  const views=[[],[],[]],w=frame.width,h=frame.height;
  const winners=views.map(()=>({frame:canvas(w,h),score:Infinity,points:null}));
  let step=0,anchor,started,lastFrame=-1,lastFresh=performance.now(),lost=0,baseline=0;
  let detector;
  function reset(i){
    views[i].length=0;
    const best=winners[i];
    best.score=Infinity;
    best.points=null;
    best.frame.getContext('2d').clearRect(0,0,w,h);
    anchor=null;
  }
  try {
    await import(versioned('/static/mediapipe-face.js'));
    signal.throwIfAborted();
    detector=window.OrysaFaceLandmarker.createSession?.() || window.OrysaFaceLandmarker;
    while(step<3) {
      signal.throwIfAborted();
      await new Promise(resolve=>setTimeout(resolve,80));
      signal.throwIfAborted();
      if(document.hidden||!video.srcObject?.active)throw Error('interrupted');
      if(video.readyState<2||video.currentTime===lastFrame) {
        if(performance.now()-lastFresh>4800)throw Error('interrupted');
        continue;
      }
      lastFrame=video.currentTime;
      lastFresh=performance.now();
      const vw=video.videoWidth,vh=video.videoHeight,scale=Math.min(vw/w,vh/h);
      ctx.drawImage(video,(vw-w*scale)/2,(vh-h*scale)/2,w*scale,h*scale,0,0,w,h);
      let sample,shape,issue,pose,quality,channels;
      try {
        const found=await detector.measure(frame);
        signal.throwIfAborted();
        channels=found.channels||{};
        sample=metrics(found.points,w,h);
        pose=cameraPose(sample,channels,step,w,h,baseline);
        issue=pose.issue;
        if(!issue && anchor && moved(pose,anchor))issue='steady';
        if(!issue) {
          quality=inspectLight(frame,sample.p,probe);
          issue=quality.issue;
          if(!issue)shape=upright(found.points,w,h);
        }
      } catch(error) {
        if(!['missing','close'].includes(error.message))throw error;
        issue=error.message==='missing'?'missing':'closer';
      }
      drawPoints(sample?.p,w,h);
      if(issue==='missing') {
        lost ||= performance.now();
        if(step>0 && performance.now()-lost>2100) {
          winners.forEach((_,i)=>reset(i));
          step=baseline=0;
          issue='return';
        }
      } else lost=0;
      if(issue) {
        if(views[step].length)reset(step);
        update(step,issue,0);
        continue;
      }
      const samples=views[step], now=performance.now();
      if(!samples.length){started=now;anchor=pose;}
      const score=pose.error+quality.penalty+.35*Math.max(channels.eyeBlinkLeft||0,channels.eyeBlinkRight||0)
        +.24*(channels.jawOpen||0);
      const best=winners[step];
      if(score<best.score) {
        best.frame.getContext('2d').drawImage(frame,0,0);
        best.score=score;best.points=sample.p;
      }
      samples.push({face:shape.face,jaw:shape.jaw,features:shape.features,contour:shape.contour,offset:pose.offset});
      const held=Math.min(samples.length/5,(now-started)/460,1);
      update(step,'still',held);
      if(held<1)continue;
      if(!step)baseline=samples.map(s=>s.offset).sort((a,b)=>a-b)[samples.length>>1];
      anchor=null;
      step++;
      update(step,step===3?'processing':'turn',0);
    }
    // Release the camera and detector before the CPU-heavy UV pass.
    detector.close();detector=null;
    const data=await atlas(versioned('/static/face-atlas.json'),signal);
    signal.throwIfAborted();
    const front=winners[0];
    const patch=await texture(front.frame,front.points,num,data,winners.slice(1));
    signal.throwIfAborted();
    const blobs=await Promise.all(winners.map(thumbnail));
    signal.throwIfAborted();
    return {patch,settings:combineViews(views),pointCount:front.points.length,previews:blobs.map(blob=>URL.createObjectURL(blob))};
  } finally {
    frame.width=probe.width=0;
    for(const {frame} of winners)frame.width=frame.height=0;
    detector?.close();
  }
}

export async function scan(file,num,versioned,signal,progress) {
  const movie=file.type.startsWith('video/');
  if(!movie&&!['image/jpeg','image/png','image/webp','image/heic','image/heif','image/avif'].includes(file.type))throw Error('decode');
  if(file.size>(movie?120:18)*1024*1024)throw Error('size');
  const media=movie?document.createElement('video'):new Image();
  const url=URL.createObjectURL(file);
  let frame,detector,best=null,bestScore=Infinity,failure='missing';
  const probe=canvas(112,128);
  const samples=[];
  try {
    if(movie) {
      media.playsInline=media.muted=true;media.preload='auto';
      await waitFor(media,'loadeddata',()=>{media.src=url;},signal);
      if(!isFinite(media.duration)||media.duration<1.2)throw Error('short');
    } else await waitFor(media,'load',()=>{media.src=url;},signal);
    const w=movie?media.videoWidth:media.naturalWidth,h=movie?media.videoHeight:media.naturalHeight;
    if(!w||!h||w*h>54000000)throw Error('size');
    const gain=Math.min(1,1024/Math.max(w,h));
    frame=canvas(Math.round(w*gain),Math.round(h*gain));
    const ctx=frame.getContext('2d',{willReadFrequently:true});
    await import(versioned('/static/mediapipe-face.js'));
    signal.throwIfAborted();
    detector=window.OrysaFaceLandmarker.createSession?.() || window.OrysaFaceLandmarker;
    const total=movie?24:1;
    for(let i=0;i<total;i++){
      signal.throwIfAborted();
      if(movie)await waitFor(media,'seeked',()=>{media.currentTime=(i+.2)*Math.min(media.duration,3)/24;},signal);
      ctx.drawImage(media,0,0,frame.width,frame.height);
      progress(i+1,total);
      let found;
      try{found=await detector.measure(frame);}
      catch(err){
        if(movie&&err.message==='missing'){samples.push(null);continue;}
        throw err;
      }
      signal.throwIfAborted();
      let result;
      try{result=metrics(found.points,frame.width,frame.height);}
      catch(err){
        if(movie&&err.message==='close'){samples.push(null);continue;}
        throw err;
      }
      const f=found.channels;
      const shape=[f.jawOpen,f.mouthSmileLeft,f.mouthSmileRight,f.browInnerUp,f.eyeBlinkLeft,f.eyeBlinkRight]
        .map(v=>Number.isFinite(v)?Math.max(0,Math.min(1,v)):0);
      // Avoid baking a strong expression into the base texture and then
      // applying the same expression again as motion.
      // A blink can be part of recorded motion, but never use it for skin
      // projection. Test lighting on the face, independently of the room.
      const quality=inspectLight(frame,result.p,probe);
      const issue=quality.issue || (Math.max(shape[4],shape[5])>.56?'eyes':'');
      if(issue)failure=issue;
      const score=issue?Infinity:quality.penalty+Math.abs(result.yaw)+.36*Math.abs(result.roll)+.35*(shape[4]+shape[5])
        +.25*shape[0]+.06*(shape[1]+shape[2])+.04*shape[3];
      if(score<bestScore) {
        const copy=best?.frame??canvas(frame.width,frame.height);
        copy.getContext('2d').drawImage(frame,0,0);
        best={...result,score,frame:copy};bestScore=score;
      }
      samples.push({score,face:result.face,jaw:result.jaw,features:result.features,contour:result.contour,
        angles:[result.yaw,result.pitch,result.roll,0],shape});
    }
    if(!best)throw Error(failure);
    if(samples.filter(Boolean).length<total*.65)throw Error('missing');
    if(Math.abs(best.yaw)>.38||Math.abs(best.roll)>.58)throw Error('angle');
    const {face,jaw,features,contour}=movie?stableShape(samples,best):best;
    const patch=await texture(best.frame,best.p,num,await atlas(versioned('/static/face-atlas.json'),signal));
    signal.throwIfAborted();
    const settings={face,jaw,features,contour};
    if(movie)Object.assign(settings,recordedMotion(samples));
    return {patch,settings};
  } finally {
    media.removeAttribute('src');if(movie)media.load();
    URL.revokeObjectURL(url);
    detector?.close();
    probe.width=0;
    if(frame)frame.width=0;
    if(best)best.frame.width=0;
  }
}

// One optional, cropped UV patch per signed-in owner, tied to the saved
// revision. Only the current browser can restore it. No original frames.
async function access(owner,change) {
  if(!owner)return;
  const db=await new Promise((ok,fail)=>{
    const req=indexedDB.open('orysa-portraits',2);
    let blocked=false;
    req.onupgradeneeded=e=>{
      if(!e.oldVersion)req.result.createObjectStore('faces');
      // Keep only revision numbers after a deletion. A delayed tab must
      // never be able to put the erased image back on the device.
      req.result.createObjectStore('revisions');
    };
    req.onblocked=()=>{blocked=true;fail(Error('storage blocked'));};
    req.onerror=()=>fail(req.error);
    req.onsuccess=()=>{if(blocked)req.result.close();else ok(req.result);};
  });
  try {
    return await new Promise((ok,fail)=>{
      const tx=change?db.transaction(['faces','revisions'],'readwrite'):db.transaction('faces');
      const faces=tx.objectStore('faces');
      const current=faces.get(owner);
      tx.onabort=()=>fail(tx.error);
      tx.oncomplete=()=>ok(change?undefined:current.result);
      if(!change)return;
      const revisions=tx.objectStore('revisions');
      // Requests in a transaction complete in order. Read the v1 row too,
      // since it may predate the separate revision store.
      const last=revisions.get(owner);
      last.onsuccess=()=>{
        const {revision,patch,preserve}=change, row=current.result;
        if(revision<=Math.max(last.result??0,row?.revision??0))return;
        const next=preserve&&row?.revision===revision-1?row.patch:patch;
        if(next)faces.put({revision,patch:next},owner);
        else faces.delete(owner);
        revisions.put(revision,owner);
      };
    });
  } finally {db.close();}
}
export async function loadFace(owner,revision) {
  const row=await access(owner);
  return row?.revision===revision?row.patch:null;
}
export function saveFace(owner,revision,patch,{preserve=false}={}) {
  return access(owner,{revision,patch,preserve});
}
export async function openPatch(patch) {
  return patch?{...patch,image:await createImageBitmap(patch.blob)}:null;
}

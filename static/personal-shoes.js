// Shoes in bind space. Size the last from the foot mesh, align it with the
// metatarsal joint and keep the sock and upper on the same skinning curve.
const {sin,cos,PI,sqrt,min,max}=Math;
const mix=(a,b,f)=>a+(b-a)*f;
function ease(a,b,x) {
  const t=min(1,max(0,(x-a)/(b-a)));
  return t*t*(3-2*t);
}
// Mesh, suede, piping, laces, foam, rubber, rib knit.
const palettes=[
  null,
  [0x273951,0x52738e,0xb2e8ff,0xf2f6ee,0xebefea,0x182537,0xe8ebe8],
  [0xe0dace,0xb7a895,0x695348,0xfff9ef,0xf1e6d3,0x93735d,0xe5ddd0],
  [0x262831,0x464651,0xf06457,0xc1b8b5,0x716f73,0x191c22,0x35343a]
];

// Rigid inverse bind matrices in column-major glTF order.
function pivot(inverse,i) {
  const k=i*16;
  return [0,4,8].map(j=>-inverse[k+j]*inverse[k+12]-inverse[k+j+1]*inverse[k+13]-inverse[k+j+2]*inverse[k+14]);
}
function shoe(model,look,side) {
  const label=side>0?'.L':'.R',suffix=side>0?'_l':'_r';
  const {names,inverse}=model.rig;
  const calf=names.indexOf('calf'+suffix),foot=names.indexOf('foot'+suffix),toe=names.indexOf('ball'+suffix);
  const part=model.parts.find(p=>p.tag==='Foot'+label);
  if(!part||min(calf,foot,toe)<0)return null;
  const [ax,ay,az]=pivot(inverse,foot), [,,bz]=pivot(inverse,toe);
  const floor=model.lo[1];
  let back=Infinity,front=-Infinity,top=-Infinity,left=Infinity,right=-Infinity;
  for(let k=0;k<part.xyz.length;k+=3){
    const x=part.xyz[k],y=part.xyz[k+1],z=part.xyz[k+2];
    back=min(back,z);front=max(front,z);top=max(top,y);
    if(Math.abs(z-bz)<.016){left=min(left,x);right=max(right,x);}
  }
  const length=(front-back)*1.095;
  if(length<.08||length>.50||az>=bz||ay<=floor||top<=ay||left>=right)return null;
  const yaw=max(-.26,min(.26,Math.atan2(side*((left+right)*.5-ax),bz-az)));
  const c=cos(yaw),s=sin(yaw);
  const [mesh,panel,accent,lace,foam,rubber,sock]=palettes[look];
  const xyz=[],index=[],colors=[],joints=[],weights=[];
  function vertex([x,y,z],color,shade) {
    const X=ax+side*(x*c+z*s),Z=az+z*c-x*s;
    xyz.push(X,y,Z);
    const a=ease(ay-length*.135,ay+length*.2,y),b=ease(bz-length*.1,bz+length*.09,Z)*(1-a);
    joints.push(calf,foot,toe,0);
    weights.push(a,max(0,1-a-b),b,0);
    for(const shift of [16,8,0])colors.push(min(1,shade*((color>>shift)&255)/255));
  }
  function grid(n,m,point,reverse=false) {
    for(let i=0;i<=n;i++)for(let j=0;j<=m;j++){
      point(i/n,j/m,i,j);
      if(i&&j){
        const d=xyz.length/3-1,b=d-m-1,a=b-1,f=d-1;
        if((side<0)!==reverse)index.push(a,b,f,f,b,d);
        else index.push(a,f,b,f,d,b);
      }
    }
  }

  // The final ring goes inside the shin. The lower ring is inside the shoe.
  const cuff=top-floor;
  const rings=[[.22,.107],[.44,.119],[.64,.111],[.79,.119],[.815,.12],[.827,.12],
               [.859,.12],[.874,.12],[.89,.118],[.91,.113],[.97,.086]];
  grid(rings.length-1,32,(_,t,i,j)=>{
    const [h,r]=rings[i],angle=2*PI*t;
    const rib=j%2?.94:1;
    vertex([length*r*sin(angle),floor+cuff*h,length*r*1.33*cos(angle)],
           i===4||i===6?accent:sock,rib*(.86+.12*h+.05*cos(angle)));
  },true);

  // Parameter t runs from heel to toe, q across the arch from -1 to 1.
  const anchor=(az-back)/length+.046;
  function section(t) {
    const heel=ease(.25,0,t),rocker=ease(.79,1,t);
    const taper=sqrt(max(0,1-(max(0,1-t/.16,(t-.72)/.28))**2));
    const width=(.16+.037*ease(.35,.7,t)-.021*ease(.24,.46,t)*(1-ease(.46,.68,t)))*taper;
    const shift=.012*sin(PI*t)-.047*rocker;
    const base=.04*rocker+.019*ease(.08,0,t)+.018*sin(PI*ease(.23,.62,t));
    const seam=base+(look===2?.084:.11)+.025*heel-.014*t;
    const rise=(.214+.094*ease(.74,.43,t)-.07*ease(.43,.25,t)+.04*heel-.102*ease(.53,.92,t))
      *sqrt(1-max(ease(.055,0,t),ease(.895,1,t))*.985);
    return {width,shift,base,seam,rise,z:t-anchor};
  }
  function point(x,y,z){return [x*length,floor+y*length,z*length];}
  function upper(t,q,lift=0){
    const {width,shift,seam,rise,z}=section(t);
    const u=PI*q*.5,r=cos(u)**.68;
    return point(shift+(.94*width+min(lift,.4*width))*sin(u),seam+(rise+lift)*r,z+lift*ease(.85,.97,t));
  }
  const along=u=>.5-.5*cos(u*PI);
  // Wrapped rubber outsole, contrasting reveal and sculpted midsole.
  const bands=[[.88,0,rubber],[.98,.043,rubber],[1,.21,rubber],[1.016,.24,foam],
    [1.027,.31,foam],[1,.69,foam],[.998,.74,look===1?panel:foam],[.996,.85,foam],[.97,1,foam],[.91,1.05,foam]];
  grid(32,bands.length*2-1,(u,v,i,j)=>{
    const {base,seam,z,width,shift}=section(along(u));
    const [radius,h,color]=bands[j<bands.length?j:2*bands.length-j-1];
    vertex(point(shift+width*radius*(j<bands.length?-1:1),mix(base,seam,h),z),
      color,.82+.15*h-.09*(h===.74));
  });
  grid(32,1,(u,v)=>{
    const {base,z,width,shift}=section(along(u));
    vertex(point(shift+.88*width*(1-2*v),base,z),rubber,.8);
  });
  grid(32,18,(u,v)=>{
    const t=along(u),q=2*v-1;
    vertex(upper(t,q),mesh,.78+.19*cos(q*1.5)-.16*ease(.91,1,Math.abs(q)));
  });
  // Toe bumper overlaps the upper. Keep the lace bed recessed between stays.
  grid(9,16,(u,v)=>{
    const q=2*v-1,t=mix(.87-.16*q*q,1,along(u));
    vertex(upper(t,q,.008),panel,.86+.12*sin(u*PI));
  });
  grid(12,6,(u,v)=>vertex(upper(.363+.35*u,(2*v-1)*.33,.008),mesh,.75+.19*sin(u*PI)));
  grid(2,6,(u,v)=>vertex(upper(.385+.019*u,(2*v-1)*.155,.011),accent,.93));
  for(const sign of [-1,1]){
    grid(12,4,(u,v)=>{
      const t=mix(.038,.62-.26*v,u);
      vertex(upper(t,sign*mix(.99,.47-.16*u,v),.006),panel,.8+.17*sin(v*PI));
    },sign>0);
    grid(12,3,(u,v)=>{
      vertex(upper(.37+.36*u,sign*mix(.285,.455,v),.012),panel,.86+.1*sin(v*PI));
    },sign<0);
    // Two interlaced sweeps echo the Orysa mark on the quarter.
    for(const bend of [-1,1])grid(18,2,(u,v)=>{
      const q=.715+.105*bend*sin(2*PI*u)+.036*(2*v-1);
      vertex(upper(.205+.384*u,q*sign,.014),accent,v===.5?1:.87);
    },sign<0);
    for(let row=0;row<5;row++)grid(9,3,(u,v)=>{
      const t=.426+row*.052+.05*u+.014*(v-.5);
      const lift=.014+.004*(1+sign)+.005*sin(PI*v);
      vertex(upper(t,(1-2*u)*sign*.367,lift),lace,.72+.26*sin(v*PI));
    },sign<0);
  }
  const norm=new Float32Array(xyz.length);
  for(let i=0;i<index.length;i+=3) {
    const a=3*index[i],b=3*index[i+1],d=3*index[i+2];
    const x=xyz[b]-xyz[a],y=xyz[b+1]-xyz[a+1],z=xyz[b+2]-xyz[a+2];
    const X=xyz[d]-xyz[a],Y=xyz[d+1]-xyz[a+1],Z=xyz[d+2]-xyz[a+2];
    for(const k of [a,b,d]){
      norm[k]+=y*Z-z*Y;norm[k+1]+=z*X-x*Z;norm[k+2]+=x*Y-y*X;
    }
  }
  for(let i=0;i<norm.length;i+=3){
    const len=Math.hypot(norm[i],norm[i+1],norm[i+2]);
    if(len)for(let j=0;j<3;j++)norm[i+j]/=len;
    else norm[i+1]=1;
  }
  return {tag:'Sneaker'+label,xyz:new Float32Array(xyz),norm,index:new Uint16Array(index),
    colors:new Float32Array(colors),weights:new Float32Array(weights),joints:new Uint8Array(joints),uv:null,image:null};
}

export function footwear(model,look) {
  if(!Number.isInteger(look)||!palettes[look]||!model.rig.names)return [];
  const pair=[shoe(model,look,1),shoe(model,look,-1)];
  return pair.every(Boolean)?pair:[];
}

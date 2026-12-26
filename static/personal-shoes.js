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

// The catalogue selects a cut independently of the three editorial looks.
// Dye the leather or canvas, leaving outsoles, hardware and socks intact.
const catalog={
  sneakers:['Sneaker',0xf8f3ea,.084],
  boots:['Boot',0x986741,.119],
  shoes:['Loafer',0x473f3c,.061],
  sandals:['Sandal',0xb77843,.064],
  platform:['Platform',0x54434b,.185]
};
function designFor(look,fit) {
  const kind=fit?.shoes;
  if(!kind) {
    if(!Number.isInteger(look)||!palettes[look])return null;
    return {tag:'Sneaker',palette:palettes[look],depth:look===2?.084:.11};
  }
  if(typeof kind!=='string'||!Object.hasOwn(catalog,kind))return null;
  const [tag,base,depth]=catalog[kind];
  const color=typeof fit.shoe_color==='string' && /^#[0-9a-f]{6}$/i.test(fit.shoe_color)
    ? parseInt(fit.shoe_color.slice(1),16) : base;
  const tint=(to,f)=>[16,8,0].reduce((sum,k)=>sum|(Math.round(mix((color>>k)&255,(to>>k)&255,f))<<k),0);
  const trim=tint(0xf5e9df,.17),dark=tint(0x16131d,.23);
  const palette={
    sneakers:[color,trim,0xe2604b,0xfff9f0,0xfff8eb,0xc7b8a7,0xfaf3e9],
    boots:[color,dark,0xd5ab73,0x41312a,0x3a3641,0x252431,0x34323b],
    shoes:[color,trim,dark,0x322b28,0x382e28,0x262126,0x584d4a],
    sandals:[color,dark,0xdebe87,trim,0xffead4,0xcfac85,0],
    platform:[color,trim,0xe3ccaa,dark,0x383341,0x252333,0xeadbd6]
  }[kind];
  return {tag,kind,depth,palette};
}

// Rigid inverse bind matrices in column-major glTF order.
function pivot(inverse,i) {
  const k=i*16;
  return [0,4,8].map(j=>-inverse[k+j]*inverse[k+12]-inverse[k+j+1]*inverse[k+13]-inverse[k+j+2]*inverse[k+14]);
}
function shoe(model,look,side,design) {
  const label=side>0?'.L':'.R',suffix=side>0?'_l':'_r';
  const {names,inverse}=model.rig;
  const calf=names.indexOf('calf'+suffix),foot=names.indexOf('foot'+suffix),toe=names.indexOf('ball'+suffix);
  const part=model.parts.find(p=>p.tag==='Foot'+label);
  if(!part||min(calf,foot,toe)<0 || inverse.length<16*(1+max(calf,foot,toe)))return null;
  const [ax,ay,az]=pivot(inverse,foot), [,,bz]=pivot(inverse,toe);
  const floor=model.lo[1];
  let back=Infinity,front=-Infinity,top=-Infinity,left=Infinity,right=-Infinity;
  for(let k=0;k<part.xyz.length;k+=3){
    const x=part.xyz[k],y=part.xyz[k+1],z=part.xyz[k+2];
    back=min(back,z);front=max(front,z);top=max(top,y);
    if(Math.abs(z-bz)<.016){left=min(left,x);right=max(right,x);}
  }
  const length=(front-back)*1.095;
  if(![length,ax,ay,az,bz,floor,top].every(Number.isFinite)||length<.08||length>.50||az>=bz||ay<=floor||top<=ay||left>=right)return null;
  const yaw=max(-.26,min(.26,Math.atan2(side*((left+right)*.5-ax),bz-az)));
  const c=cos(yaw),s=sin(yaw);
  const {kind,tag,depth,palette}=design;
  const [mesh,panel,accent,lace,foam,rubber,sock]=palette;
  const open=kind==='sandals',low=kind==='shoes'||kind==='platform';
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
               [.859,.12],[.874,.12]];
  // Turn the knit edge inward over a short distance. A long taper lets
  // the curved front of the shin cut an uneven notch in the ribbing.
  if(kind)rings.push([.902,.123],[.928,.124],[.936,.122],[.951,.086]);
  else rings.push([.89,.118],[.91,.113],[.97,.086]);
  if(!open)grid(rings.length-1,32,(_,t,i,j)=>{
    const [h,r]=rings[i],angle=2*PI*t;
    const rib=j%2?.94:1,ratio=kind?1.33+.075*ease(.84,.93,h):1.33;
    const stripe=kind==='boots'?i===8:i===4||i===6;
    vertex([length*r*sin(angle),floor+cuff*h,length*r*ratio*cos(angle)],
           stripe?accent:sock,rib*(.86+.12*h+.05*cos(angle)));
  },true);

  // Parameter t runs from heel to toe, q across the arch from -1 to 1.
  const anchor=(az-back)/length+.046;
  function section(t) {
    const heel=ease(.25,0,t),rocker=ease(.79,1,t);
    const taper=sqrt(max(0,1-(max(0,1-t/.16,(t-.72)/.28))**2));
    const width=((open ? .173 : .16)+.037*ease(.35,.7,t)-.021*ease(.24,.46,t)*(1-ease(.46,.68,t)))*taper;
    const shift=.012*sin(PI*t)-.047*rocker;
    const base=(open ? .24 : 1)*(.04*rocker+.019*ease(.08,0,t)+.018*sin(PI*ease(.23,.62,t)));
    const seam=base+depth+(open?0:.025*heel-.014*t);
    const rise=(low ? .82 : 1)*(.214+.094*ease(.74,.43,t)-.07*ease(.43,.25,t)+.04*heel-.102*ease(.53,.92,t))
      *sqrt(1-max(ease(.055,0,t),ease(.895,1,t))*.985);
    return {width,shift,base,seam,rise,z:t-anchor};
  }
  function point(x,y,z){return [x*length,floor+y*length,z*length];}
  function upper(t,q,lift=0){
    const {width,shift,seam,rise,z}=section(t);
    const u=PI*q*.5,r=cos(u)**.68;
    return point(shift+(.94*width+min(lift,.4*width))*sin(u),seam+(rise+lift)*r,z+lift*ease(.85,.97,t));
  }
  // Lift the imported skin onto the footbed, tapering to zero before the
  // ankle. Sampling the actual instep lets both straps fit either avatar.
  function sandal() {
    const skin={...part,xyz:part.xyz.slice()};
    const samples=[];
    for(let i=0;i<skin.xyz.length;i+=3) {
      const x=side*(skin.xyz[i]-ax),z=skin.xyz[i+2]-az;
      const t=(x*s+z*c)/length+anchor,h=(skin.xyz[i+1]-floor)/length;
      const lift=(section(t).seam-.006)*(1-ease(.065,.34,h));
      skin.xyz[i+1]+=lift*length;
      samples.push([t,(x*c-z*s)/length,h+lift]);
    }
    // Fit a convex sleeve to each transverse slice of the foot. Adjacent
    // support planes leave enough room for the instep and individual toes.
    const sides=20;
    const directions=Array.from({length:sides+1},(_,j)=>[
      sin(PI*(j/sides-.5)),cos(PI*(j/sides-.5))
    ]);
    for(const start of [.443,.69]) {
      const rows=10;
      let distances;
      grid(rows,sides,(u,v,i,j)=>{
        const t=start+u*.11;
        const {width,shift,seam,z}=section(t);
        if(!j) {
          const near=samples.filter(p=>Math.abs(p[0]-t)<.018);
          distances=directions.map(([dx,dy])=>{
            let value=0;
            for(const [,x,h] of near)value=max(value,dx*(x-shift)+dy*(h-seam));
            return value ? value+.012 : width;
          });
          // Each side enters the footbed at its edge.
          distances[0]=distances[sides]=width*.99;
        }
        const [dx,dy]=directions[j];
        let radius=Infinity;
        directions.forEach(([x,y],k)=>{
          const dot=x*dx+y*dy;
          if(dot>.01)radius=min(radius,distances[k]/dot);
        });
        const base=j===0||j===sides?seam*.57:seam;
        vertex(point(shift+dx*radius,base+dy*radius,z),i===0||i===rows?panel:mesh,.77+.23*dy);
      });
    }
    // A leather heel sling with two anchored side tabs and a stitched edge.
    grid(32,5,(u,v,i,j)=>{
      const a=max(-1,min(1,(u-.5)*3.2))*PI/2;
      const end=max(0,Math.abs(u-.5)-.3125)/.1875;
      const {width,shift}=section(.47);
      const x=mix(.148*sin(a),shift+width*.985*Math.sign(a),end);
      const z=mix(-.211*cos(a),.47-anchor,end),h=mix(.202+.067*v,.04+.091*v,end);
      vertex(point(x,h,z),j===1?accent:panel,.9+.07*v);
    });
    return skin;
  }
  // A raised apron around the vamp, a penny strap, and a narrow metal bar.
  function loafer() {
    grid(24,4,(u,v)=>{
      const a=PI*(u-.5),q=(.58+.04*v)*sin(a),t=.525+(.336+.02*v)*cos(a);
      vertex(upper(t,q,-.003+.011*sin(v*PI)),v===.5?accent:panel,.82+.18*sin(v*PI));
    },true);
    grid(8,18,(u,v,i)=>{
      const q=(2*v-1)*.72;
      vertex(upper(.475+.101*u+.041*q*q,q,i===0||i===8?-.001:.012),i===0||i===8?mesh:panel,.83+.17*sin(u*PI));
    });
    grid(3,10,(u,v)=>vertex(upper(.51+.025*u,.39*(v-.5),.016),accent,.76+.24*sin(u*PI)));
  }
  function boot() {
    // Centre the padded rim on the actual trouser hem. The studio legs
    // overlap their foot panels by different amounts. Leave the instep
    // fixed while extending the tongue and upper eyelets with the shaft.
    const leg=model.parts.find(p=>p.tag==='Leg'+label);
    let hem=floor+cuff*.86;
    if(leg?.xyz)for(let i=1;i<leg.xyz.length;i+=3)hem=min(hem,leg.xyz[i]);
    const rise=max(.07,(hem-floor)/cuff-.73);
    const levels=[[.31,.139],[.5,.15],[.61,.143],[.69,.143],[.71,.153],[.755,.154],[.78,.146],[.796,.112]];
    grid(levels.length-1,32,(u,v,i)=>{
      const [h,r]=levels[i],a=2*PI*v;
      const height=h+rise*ease(.5,.69,h);
      vertex([r*length*sin(a),floor+cuff*height,r*length*1.16*cos(a)],i>=4?panel:mesh,.71+.16*u+.1*cos(a));
    },true);
    // Use one surface for the tongue and laces. Sink the ends into the
    // shaft so the top crosses can't float free when seen in profile.
    function tongue(q,h,lift=0) {
      const z=.188-.039*q*q-.046*q**4+lift;
      return [.105*q*length,floor+cuff*h,z*length];
    }
    grid(8,14,(u,v)=>{
      vertex(tongue(2*v-1,.425+(.354+rise)*u),panel,.88+.1*u);
    },true);
    const spacing=.081+rise/3;
    for(const sign of [-1,1])for(let row=0;row<3;row++){
      grid(2,10,(u,v)=>{
        const a=2*PI*v,r=.006+.007*u;
        vertex(tongue(sign*.68+r*cos(a)/.105,.442+spacing*(row+1)+r*sin(a)*length/cuff,
          .003+.005*sin(PI*u)),u===0?lace:accent,.82+.16*sin(a));
      });
      grid(9,3,(u,v)=>{
        const q=sign*(1-2*u),y=.442+spacing*(row+u)+.025*(v-.5);
        const lift=(.006+.002*sign)*(1-q**8)-.002*q**8;
        vertex(tongue(.68*q,y,lift),lace,.83+.17*sin(PI*v));
      },sign>0);
    }
  }
  const along=u=>.5-.5*cos(u*PI);
  // Wrapped rubber outsole, contrasting reveal and sculpted midsole.
  const welt=kind==='boots'||kind==='platform'||kind==='sneakers'?accent:foam;
  const bands=kind?[[.92,0,rubber],[1,.08,rubber],[1.004,.32,rubber],[1.014,.37,foam],
    [1.025,.45,foam],[1.018,.70,foam],[1.008,.74,welt],[1.008,.83,welt],[.998,.87,foam],[.98,1,foam]]
    :[[.88,0,rubber],[.98,.043,rubber],[1,.21,rubber],[1.016,.24,foam],
    [1.027,.31,foam],[1,.69,foam],[.998,.74,look===1?panel:foam],[.996,.85,foam],[.97,1,foam],[.91,1.05,foam]];
  grid(32,bands.length*2-1,(u,v,i,j)=>{
    const {base,seam,z,width,shift}=section(along(u));
    const [radius,h,color]=bands[j<bands.length?j:2*bands.length-j-1];
    vertex(point(shift+width*radius*(j<bands.length?-1:1),mix(base,seam,h),z),
      color,.82+.15*h-.09*(h===.74));
  });
  grid(32,1,(u,v)=>{
    const {base,z,width,shift}=section(along(u));
    vertex(point(shift+(kind ? .92 : .88)*width*(1-2*v),base,z),rubber,.8);
  });
  const skin=open?sandal():null;
  if(!open) {
    grid(32,18,(u,v)=>{
      const t=along(u),q=2*v-1;
      vertex(upper(t,q),mesh,.78+.19*cos(q*1.5)-.16*ease(.91,1,Math.abs(q)));
    });
    if(low)loafer();
    else laceUp();
    if(kind==='boots')boot();
  }
  function laceUp() {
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
      if(!kind)for(const bend of [-1,1])grid(18,2,(u,v)=>{
        const q=.715+.105*bend*sin(2*PI*u)+.036*(2*v-1);
        vertex(upper(.205+.384*u,q*sign,.014),accent,v===.5?1:.87);
      },sign<0);
      for(let row=0;row<5;row++)grid(9,3,(u,v)=>{
        const t=.426+row*.052+.05*u+.014*(v-.5);
        const lift=(kind ? .008 : .014)+.004*(1+sign)+.005*sin(PI*v);
        vertex(upper(t,(1-2*u)*sign*.367,lift),lace,.72+.26*sin(v*PI));
      },sign<0);
    }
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
  const result={tag:tag+label,xyz:new Float32Array(xyz),norm,index:new Uint16Array(index),
    colors:new Float32Array(colors),weights:new Float32Array(weights),joints:new Uint8Array(joints),uv:null,image:null};
  return skin?[result,skin]:[result];
}

export function footwear(model,look,fit={}) {
  const design=designFor(look,fit);
  if(!design||!model.rig?.names||!model.rig.inverse)return [];
  const pair=[shoe(model,look,1,design),shoe(model,look,-1,design)];
  return pair.every(Boolean)?pair.flat():[];
}

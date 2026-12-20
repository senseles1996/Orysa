// Portrait camera for a self-contained studio GLB. No network assets.
import { decodeAvatar } from './personal-format.js?v=2';
import { extendRig } from './personal-rig.js';
import { motionFor, presenceAt } from './personal-motion.js?v=6';
import { dynamicsFor } from './personal-dynamics.js?v=5';
import { clothFor } from './personal-cloth.js?v=1';
import { clipSampler } from './runway-moves.js?v=atelier1';
import { dress } from './personal-fashion.js?v=4';
import { footwear } from './personal-shoes.js?v=3';

const { min, max, cos, sin } = Math;
const lights = [[1.005,1.01,1.03], [1.03,.994,.964], [.98,.93,1.095]];

// Keep the scanned colour, with less gloss on fabric than on leather.
function sheen(tag) {
  if(/^(Foot|Boot|Loafer)\./.test(tag))return .085;
  return (tag==='Portrait'||tag==='Neck') ? .033 : .012;
}

// Project rig landmarks with the same lens as the mesh. Perspective is
// relative to body height, so the framing is independent of import units.
function project(x,y,z,height,full) {
  const zoom=1/max(.25,1-.40*z/height);
  return [x*zoom,(y-full*(.036*y+.094*z))*zoom];
}

// Fade contact under each shoe as it lifts. Two samples per pad follow
// the toes and heels independently through turns and walking transitions.
function contacts({pads,rig,lo,height}) {
  if(!pads||!rig)return null;
  const samples=[];
  pads.forEach(([x,z,width,length],side)=>{
    if(!(width>0&&length>0&&width<.18*height&&length<.3*height))return;
    for(const toe of [false,true]) {
      const joint=rig.names.indexOf((toe?'ball_':'foot_')+(side?'l':'r'));
      if(joint>=0)samples.push({joint:joint*16,x,z:z+(toe?.27:-.25)*length,width,length});
    }
  });
  if(!samples.length)return null;
  const y=lo[1];
  return (m,center,c,s,scale,w,h,full)=>{
    let sum=0,cx=0,cy=0;
    const layers=[];
    for(const {joint:i,x,z,width,length} of samples) {
      const px=m[i]*x+m[i+4]*y+m[i+8]*z+m[i+12]-center[0];
      const pz=m[i+2]*x+m[i+6]*y+m[i+10]*z+m[i+14]-center[2];
      const lift=max(0,m[i+1]*x+m[i+5]*y+m[i+9]*z+m[i+13]-y)/height;
      const [dx,dy]=project(c*px+s*pz,y-center[1],c*pz-s*px,height,full);
      const u=Math.round(w*.5+dx*scale),v=Math.round(h*.5-dy*scale);
      const rx=max(1,Math.round(scale*(width*.84+length*.24*Math.abs(s)+lift*height)));
      const ry=max(1,Math.round(scale*height*(.013+lift*.44)));
      const weight=1/(1+38*lift);
      sum+=weight;cx+=u*weight;cy+=v*weight;
      const opacity=(.73*full*weight).toFixed(2);
      layers.push(`radial-gradient(${rx}px ${ry}px at ${u}px ${v}px,rgba(20,10,18,${opacity}) 12%,transparent)`);
    }
    // The softer shadow follows the weight-bearing foot through depth
    // changes and turns. Screen-space percentages drift when the lens widens.
    const r=scale*height;
    layers.push(`radial-gradient(${.21*r}px ${.039*r}px at ${Math.round(cx/sum)}px ${Math.round(cy/sum)}px,rgba(32,14,27,${(.48*full).toFixed(2)}),transparent)`);
    return layers.join(',');
  };
}

// Keep the original positions intact across outfit changes. New clothing
// and shoes share the character's skin and are animated before rasterizing.
function wardrobe(model,value) {
  const {look,fit}=typeof value==='number'?{look:value}:value;
  const parts=dress(model,look,fit);
  if((look||fit?.shoes) && !parts.some(part=>part.tag==='Foot.L') && model.parts.some(p=>p.tag==='Foot.L')) {
    const shoes=footwear(model,look,fit);
    if(!shoes.length)return wardrobe(model,0);
    parts.push(...shoes);
  }
  return {...model,parts};
}

// A lathed upholstered pouf in the same depth buffer as the actor.
// Bind only to Root so the cushion stays planted as the hips descend.
function pouf({x,z,top,floor},h,root,visible) {
  const xyz=[],norm=[],colors=[],index=[],joints=[],weights=[];
  const fabric=[.32,.405,.445],welt=[.18,.25,.28],brass=[.75,.57,.34];
  const rings=[
    [.118,floor,-.4,welt],[.12,floor+.012*h,0,welt],
    [.135,floor+.016*h,-.6,brass],[.135,floor+.021*h,0,brass],
    [.146,floor+.03*h,-.36,fabric],[.147,top-.066*h,0,fabric],
    [.143,top-.058*h,.42,welt],[.149,top-.054*h,-.45,fabric],
    [.152,top-.034*h,0,fabric],[.15,top-.016*h,.38,fabric],
    [.14,top-.005*h,1.3,fabric],[.118,top,7,fabric],[0,top,100,welt]
  ];
  const n=40;
  for(const [i,[r,y,slope,color]] of rings.entries())for(let j=0;j<n;j++){
    const a=2*Math.PI*j/n,u=cos(a),v=sin(a),l=Math.hypot(1,slope);
    xyz.push(x+h*r*u,y,z+h*r*v);
    norm.push(u/l,slope/l,v/l);
    colors.push(...color);
    joints.push(root,0,0,0);weights.push(1,0,0,0);
    const b=i*n+j,c=i*n+(j+1)%n;
    if(i)index.push(b-n,b,c,c,c-n,b-n);
  }
  return {tag:'Seat',visible,xyz:new Float32Array(xyz),norm:new Float32Array(norm),
    colors:new Float32Array(colors),index:new Uint16Array(index),
    joints:new Uint8Array(joints),weights:new Float32Array(weights)};
}

function gpu(canvas,gl,model) {
  const program=gl.createProgram(), release=[()=>gl.deleteProgram(program)];
  const dispose=()=>release.forEach(fn=>fn());
  function shader(type,source) {
    const s=gl.createShader(type);
    gl.shaderSource(s,source);
    gl.compileShader(s);
    gl.attachShader(program,s);
    gl.deleteShader(s);
  }
  shader(gl.VERTEX_SHADER,`#version 300 es
    layout(location=0) in vec3 position;
    layout(location=1) in vec3 normal;
    layout(location=2) in vec2 uv;
    layout(location=3) in vec3 color;
    layout(location=4) in vec4 joints;
    layout(location=5) in vec4 weights;
    uniform mat4 bones[62];
    uniform vec3 pivot,scale;
    uniform vec2 turn;
    uniform float full;
    out vec2 st;
    out vec3 paint,worldNormal;
    vec3 rotateY(vec3 p) {
      return vec3(turn.x*p.x+turn.y*p.z,p.y,turn.x*p.z-turn.y*p.x);
    }
    void main() {
      mat4 skin = weights.x * bones[int(joints.x)] + weights.y * bones[int(joints.y)] +
                  weights.z * bones[int(joints.z)] + weights.w * bones[int(joints.w)];
      vec3 p=rotateY((skin*vec4(position,1.)).xyz-pivot);
      // Lower the viewing angle on close-ups. Account for the depth of
      // the toe box at full length, with room below the floor for steps.
      p.y-=full*(.036*p.y+.094*p.z);
      vec3 clip=p*scale;
      gl_Position=vec4(clip,max(.25,1.+.40*clip.z));
      worldNormal=rotateY(mat3(skin)*normal);
      paint=color;
      st=uv;
    }`);
  shader(gl.FRAGMENT_SHADER,`#version 300 es
    precision highp float;
    in vec2 st;
    in vec3 paint,worldNormal;
    uniform vec3 tint;
    uniform float gloss;
    uniform sampler2D tex;
    out vec4 frag;
    void main() {
      vec3 albedo=texture(tex,st,-.47).rgb*paint;
      vec3 n=worldNormal*inversesqrt(max(.0001,dot(worldNormal,worldNormal)));
      float key=clamp(.33+dot(n,vec3(-.46,.36,.49)),0.,1.);
      float light=.687+.391*key+.057*n.y;
      float edge=max(0.,dot(n,vec3(-.91,.30,-.28)));
      float shine=max(0.,dot(n,vec3(-.346,.27,.898)));
      vec3 reflection=edge*edge*edge*(vec3(.074,.056,.038)+.25*albedo);
      reflection+=gloss*pow(shine,28.)*vec3(1.,.91,.80);
      vec3 bounce=vec3(.011,.016,.031)*(1.-key);
      frag=vec4((albedo*light+reflection+bounce)*tint,1.);
    }`);
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS)) {
    dispose();
    throw Error('3D shader');
  }
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  const loc=name=>gl.getUniformLocation(program,name);
  const turn=loc('turn'),scale=loc('scale'),pivot=loc('pivot'),tint=loc('tint'),bones=loc('bones[0]');
  const full=loc('full'),gloss=loc('gloss');

  function bind(target,data,dynamic=false) {
    const buffer=gl.createBuffer();
    release.push(()=>gl.deleteBuffer(buffer));
    gl.bindBuffer(target,buffer);
    gl.bufferData(target,data,dynamic?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
    return buffer;
  }
  function prepare(part) {
    const {index,xyz,norm,uv,colors,joints,weights,image}=part;
    let position;
    const vao=gl.createVertexArray(), map=gl.createTexture();
    release.push(()=>gl.deleteVertexArray(vao),()=>gl.deleteTexture(map));
    gl.bindVertexArray(vao);
    [xyz,norm,uv,colors,joints,weights].forEach((data,i)=>{
      if(!data)return;
      const buffer=bind(gl.ARRAY_BUFFER,data,i===0);
      if(!i)position=buffer;
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i,[3,3,2,3,4,4][i],i===4?gl.UNSIGNED_BYTE:gl.FLOAT,false,0,0);
    });
    bind(gl.ELEMENT_ARRAY_BUFFER,index);
    gl.bindTexture(gl.TEXTURE_2D,map);
    if(image)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
    else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);
    return {vao,map,count:index.length,part,position,finish:sheen(part.tag)};
  }
  try {
    const parts=model.parts.map(prepare);
    if(gl.getError()!==gl.NO_ERROR)throw Error('3D resources');
    function draw(center,pixels,c,s,light,matrices,changed,framing) {
      const {width,height}=canvas;
      gl.viewport(0,0,width,height);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniform3fv(pivot,center);
      gl.uniform2f(turn,c,s);
      gl.uniform3f(scale,2*pixels/width,2*pixels/height,-1/model.height);
      gl.uniform3fv(tint,light);
      gl.uniform1f(full,framing);
      gl.uniformMatrix4fv(bones,false,matrices);
      for(const {vao,map,count,part,position,finish} of parts) {
        if(part.visible&&!part.visible())continue;
        if(changed.has(part)) {
          gl.bindBuffer(gl.ARRAY_BUFFER,position);
          gl.bufferSubData(gl.ARRAY_BUFFER,0,part.xyz);
        }
        gl.bindVertexArray(vao);
        gl.uniform1f(gloss,finish);
        gl.vertexAttrib3f(3,1,1,1);
        gl.bindTexture(gl.TEXTURE_2D,map);
        gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_SHORT,0);
      }
    }
    return {draw,dispose,animated:!!model.rig.duration||model.rig.names.includes("pelvis")};
  } catch(error) {
    dispose();
    throw error;
  }
}

// On devices without WebGL2 apply the same skin transforms on the CPU.
// Use a smaller pixel and frame budget, especially with two avatars.
function software(canvas,model,limit=Infinity) {
  const ctx=canvas.getContext('2d');
  function sample(image) {
    if(!image)return {width:1,height:1,data:new Uint8Array([255,255,255,255])};
    const a=document.createElement('canvas');
    const scale=min(1,limit/max(image.width,image.height));
    a.width=max(1,Math.round(image.width*scale));a.height=max(1,Math.round(image.height*scale));
    const g=a.getContext('2d');
    g.drawImage(image,0,0,a.width,a.height);
    const out=g.getImageData(0,0,a.width,a.height);
    a.width=a.height=1;
    return out;
  }
  const parts=model.parts.map(p=>({...p,pixels:sample(p.image),finish:sheen(p.tag),
    points:new Float32Array(p.xyz.length*2),reflection:new Float32Array(p.xyz.length)}));
  let target,depth;
  function draw(center,scale,c,s,tint,matrices,changed,framing=0) {
    const {width:w,height:h}=canvas;
    if(target?.width!==w||target.height!==h) {
      target=ctx.createImageData(w,h);
      depth=new Float32Array(w*h);
    }
    const out=target.data;
    out.fill(0);depth.fill(-Infinity);
    let budget=24*w*h;
    for(const {xyz,index,norm,uv,colors,joints,weights,pixels,points:f,finish,reflection,visible} of parts) {
      if(visible&&!visible())continue;
      const {width:W,height:H,data:src}=pixels,X=W-1,Y=H-1;
      for(let i=0;i<xyz.length;i+=3) {
        const k=i*2,base=i/3*4,X0=xyz[i],Y0=xyz[i+1],Z0=xyz[i+2];
        const Xn=norm[i],Yn=norm[i+1],Zn=norm[i+2];
        let ax=0,ay=0,az=0;
        let x=-center[0],y=-center[1],z=-center[2];
        for(let j=base;j<base+4;j++) {
          const w=weights[j],p=joints[j]*16;
          if(!w)continue;
          x+=w*(matrices[p]*X0+matrices[p+4]*Y0+matrices[p+8]*Z0+matrices[p+12]);
          y+=w*(matrices[p+1]*X0+matrices[p+5]*Y0+matrices[p+9]*Z0+matrices[p+13]);
          z+=w*(matrices[p+2]*X0+matrices[p+6]*Y0+matrices[p+10]*Z0+matrices[p+14]);
          ax+=w*(matrices[p]*Xn+matrices[p+4]*Yn+matrices[p+8]*Zn);
          ay+=w*(matrices[p+1]*Xn+matrices[p+5]*Yn+matrices[p+9]*Zn);
          az+=w*(matrices[p+2]*Xn+matrices[p+6]*Yn+matrices[p+10]*Zn);
        }
        const dz=c*z-s*x,zoom=1/max(.25,1-.40*dz/model.height);
        f[k]=scale*(c*x+s*z)*zoom+w*.5;
        f[k+1]=h*.5-scale*(y-framing*(.036*y+.094*dz))*zoom;f[k+2]=dz*zoom;
        f[k+3]=uv?uv[2*i/3]*W-.5:0;f[k+4]=uv?uv[2*i/3+1]*H-.5:0;
        // Evaluate the studio lights once per vertex on the CPU.
        const len=1/Math.sqrt(max(.0001,ax*ax+ay*ay+az*az));
        const nx=(c*ax+s*az)*len,ny=ay*len,nz=(c*az-s*ax)*len;
        const key=min(1,max(0,.33-.46*nx+.36*ny+.49*nz));
        const edge=max(0,-.91*nx+.30*ny-.28*nz)**3;
        const shine=finish*max(0,-.346*nx+.27*ny+.898*nz)**28;
        const bounce=1-key;
        f[k+5]=.687+.391*key+.057*ny;
        reflection[i]=255*(.074*edge+shine+.011*bounce);
        reflection[i+1]=255*(.056*edge+.91*shine+.016*bounce);
        reflection[i+2]=255*(.038*edge+.8*shine+.031*bounce);
        f[k+5]+=.25*edge;
      }
      for(let j=0;j<index.length;j+=3) {
        const a=index[j]*6,b=index[j+1]*6,d=index[j+2]*6;
        const ax=f[a],ay=f[a+1],bx=f[b],by=f[b+1],dx=f[d],dy=f[d+1];
        const x0=max(0,Math.ceil(min(ax,bx,dx)-.5)),x1=min(w-1,Math.floor(max(ax,bx,dx)-.5));
        const y0=max(0,Math.ceil(min(ay,by,dy)-.5)),y1=min(h-1,Math.floor(max(ay,by,dy)-.5));
        if(x1<x0||y1<y0)continue;
        const det=(by-dy)*(ax-dx)+(dx-bx)*(ay-dy);
        if(Math.abs(det)<1e-7)continue;
        budget-=(x1-x0+1)*(y1-y0+1);
        if(budget<0)throw Error('Excessive overdraw');
        const au=(by-dy)/det,av=(dx-bx)/det,bu=(dy-ay)/det,bv=(ax-dx)/det;
        for(let y=y0;y<=y1;y++) {
          let u=(x0+.5-dx)*au+(y+.5-dy)*av,v=(x0+.5-dx)*bu+(y+.5-dy)*bv;
          for(let x=x0;x<=x1;x++,u+=au,v+=bu) {
            if(u<-.00001||v<-.00001||u+v>1.00001)continue;
            const q=1-u-v,key=y*w+x,z=u*f[a+2]+v*f[b+2]+q*f[d+2];
            if(z<=depth[key])continue;
            const tx=min(X,max(0,u*f[a+3]+v*f[b+3]+q*f[d+3])),ty=min(Y,max(0,u*f[a+4]+v*f[b+4]+q*f[d+4]));
            const ix=tx|0,iy=ty|0,fx=tx-ix,fy=ty-iy;
            const s0=(iy*W+ix)*4,s1=ix<X?s0+4:s0,s2=iy<Y?s0+4*W:s0,s3=s1+s2-s0;
            const light=u*f[a+5]+v*f[b+5]+q*f[d+5];
            for(let k=0;k<3;k++) {
              const top=(1-fx)*src[s0+k]+fx*src[s1+k],bottom=(1-fx)*src[s2+k]+fx*src[s3+k];
              const paint=colors?u*colors[a/2+k]+v*colors[b/2+k]+q*colors[d/2+k]:1;
              const shine=u*reflection[a/2+k]+v*reflection[b/2+k]+q*reflection[d/2+k];
              out[key*4+k]=(((1-fy)*top+fy*bottom)*light*paint+shine)*tint[k];
            }
            out[key*4+3]=255;depth[key]=z;
          }
        }
      }
    }
    ctx.putImageData(target,0,0);
  }
  return {draw,software:true,animated:!!model.rig.duration||model.rig.names.includes("pelvis"),dispose(){parts.length=0;}};
}

// Render only the garment in its bind pose. The rack uses the exact cut
// and texture from the fitting, without a second GL context or portrait.
function garmentCard(model,canvas,value) {
  const parts=dress(model,value).filter(p=>/^Arm\.[LR]$|^Tee$/.test(p.tag));
  const top=parts.find(p=>p.tag==='Tee');
  if(!top||parts.length!==3)return;
  let low=Infinity, high=-Infinity, radius=0;
  for(let i=0;i<top.xyz.length;i+=3) {
    low=min(low,top.xyz[i+1]);high=max(high,top.xyz[i+1]);
    radius=max(radius,Math.abs(top.xyz[i]));
  }
  const long=value===1;
  // The arm mesh also carries skin below each cuff. Clip the thumbnail
  // inside the seam so only the cloth appears on the rack.
  for(const p of parts)if(p!==top) {
    const indices=[];
    const end=long ? .975 : radius>model.height*.1125 ? .31 : .24;
    for(let i=0;i<p.index.length;i+=3) {
      const a=p.index[i],b=p.index[i+1],c=p.index[i+2];
      if((p.uv[2*a+1]+p.uv[2*b+1]+p.uv[2*c+1])/3>end)continue;
      indices.push(a,b,c);
    }
    p.index=new Uint16Array(indices);
  }
  const matrices=new Float32Array(model.rig.names.length*16);
  for(let i=0;i<matrices.length;i+=16)matrices[i]=matrices[i+5]=matrices[i+10]=matrices[i+15]=1;
  canvas.width=canvas.height=196;
  const renderer=software(canvas,{...model,parts},320);
  try {
    const scale=min(173/(high-low),182/(model.height*(long?.5:.39)));
    renderer.draw([0,(low+high)/2,model.center[1]],scale,1,0,lights[1],matrices);
  } finally {renderer.dispose();}
}

function surface() {
  const canvas=document.createElement('canvas');
  canvas.setAttribute('aria-hidden','true');
  canvas.className='studio-action';
  canvas.style.cssText='width:100%;height:100%;left:0';
  return canvas;
}

export function viewer(options) {
  return actor(options,decodeAvatar);
}

// Sample a cross-section once per outfit. The middle stays inside the
// garment when it turns, even when a front-facing vertex would be hidden.
function garmentAnchor(model,field) {
  if(!model||!field)return null;
  const part=tag=>model.parts.find(p=>p.tag===tag);
  const mesh=field==='shoes'
    ? model.parts.find(p=>/^(Sneaker|Boot|Loafer|Sandal|Platform)\.R$/.test(p.tag))||part('Foot.R')
    : field==='bottoms' ? part('Skirt')||part('Leg.R') : part('Tee');
  if(!mesh?.xyz.length)return null;
  const {xyz,joints,weights}=mesh;
  let left=Infinity,right=-Infinity,back=Infinity,front=-Infinity;
  for(let k=0;k<xyz.length;k+=3) {
    left=min(left,xyz[k]);right=max(right,xyz[k]);
    back=min(back,xyz[k+2]);front=max(front,xyz[k+2]);
  }
  // On open sandals the continuous footbed is the reliable target.
  const shoe=mesh.tag==='Sandal.R' ? .008 : .03;
  const level=model.lo[1]+model.height*(field==='shoes' ? shoe : field==='bottoms' ? .38 : .704);
  const midX=(left+right)/2, midZ=(back+front)/2;
  const samples=[[left,midZ],[right,midZ],[midX,back],[midX,front]].map(([x,z])=>{
    let best=Infinity,at=0;
    for(let k=0;k<xyz.length;k+=3) {
      const d=(xyz[k]-x)**2+4*(xyz[k+1]-level)**2+(xyz[k+2]-z)**2;
      if(d<best){best=d;at=k;}
    }
    return at;
  });
  // Read the live cloth positions and skin them with the very same pose
  // used for this frame, in both WebGL and the software renderer.
  return (bones,center,c,s)=>{
    let x=0,y=0,z=0,edge=Infinity;
    for(const k of samples) {
      const a=xyz[k],b=xyz[k+1],d=xyz[k+2],base=k/3*4;
      let px=0,pz=0;
      for(let j=base;j<base+4;j++) {
        const w=weights[j],p=joints[j]*16;
        if(!w)continue;
        px+=w*(bones[p]*a+bones[p+4]*b+bones[p+8]*d+bones[p+12]);
        y+=w*(bones[p+1]*a+bones[p+5]*b+bones[p+9]*d+bones[p+13]);
        pz+=w*(bones[p+2]*a+bones[p+6]*b+bones[p+10]*d+bones[p+14]);
      }
      const u=c*(px-center[0])+s*(pz-center[2]);
      edge=min(edge,u);x+=u;z+=c*(pz-center[2])-s*(px-center[0]);
    }
    // Leave the centre print on tees visible.
    x/=samples.length;
    return [mesh.tag==='Tee'?(x+edge)/2:x,y/samples.length-center[1],z/samples.length];
  };
}

function actor({preview=false,onFallback,furnishings}={},read) {
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  let canvas=surface(), target, model, renderer, disposed=false, epoch=0;
  let original,pose,physics,cloth,shadow,mode=0,look=0,gesture,emotes,tilt=0,goal=0;
  let furniture='',lastSeat='',lamp=false;
  const displayed=()=>furniture||(pose?.seated&&mode!==14?lastSeat:'');
  const choice=part=>part==='lamp'?!!displayed()&&lamp:displayed();
  let previousShadow='',headJoint=-1,room=0;
  let shown=true, paused=false, time=0, last=0, handle=0, dirty=false;
  let lag=0;
  let angle=0, frame=0, tint=lights[1], detail=false;
  const lens=[1,0,0];
  let transition=null, ready=false;
  let tracked,anchor,point,follow,settling=false;
  const closeZoom=preview?3.9:3.5;
  function updateLens(now) {
    if(!transition)return;
    const f=min(1,max(0,(now-transition.start)/580)), tail=(1-f)**3;
    for(let i=0;i<3;i++)lens[i]=transition.from[i]*tail+(i===frame?1-tail:0);
    if(f>=1)transition=null;
  }
  function snapLens() {
    transition=null;
    for(let i=0;i<3;i++)lens[i]=i===frame?1:0;
  }
  const interval=1000/(preview?20:30);
  const visible=()=>target && shown && !document.hidden && !disposed;
  const playing=()=>renderer?.animated && mode!==2 && !paused && !reduced.matches;
  function draw(dt=0) {
    const width=target.clientWidth,height=target.clientHeight;
    if(!width||!height)return;
    const density=max(height<560?1.45:1,devicePixelRatio||1);
    const ratio=min(detail?3.5:min(density,2.25),Math.sqrt((renderer.software?(model.sharedFit?180000:340000):model.sharedFit?1050000:2000000)/(width*height)));
    const w=max(1,Math.round(width*ratio)), h=max(1,Math.round(height*ratio));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    const size=model.height;
    const fit=model.sharedFit||model;
    // Make space for the travelling foot and the extended hand. Ease
    // alongside the pose instead of abruptly resizing on clip selection.
    const seated=displayed();
    const action=seated?14:!reduced.matches&&pose.canPerform?mode:0;
    const wide=seated&&(lamp||seated==='sofa')?1.48:
      action===14||pose.seated||action===8||action===9?1:
      action===10||action===11?.72:action>=12?.38:0;
    if(!ready||paused||reduced.matches)room=wide;
    else if(dt)room+=(wide-room)*(1-Math.exp(-10*dt));
    const full=min((.92-.10*room)*h/fit.height,.91*w/max(fit.width,(.32+.45*room)*fit.height));
    // Mix the anchors in screen space so the hairline never flies out of
    // frame between two differently scaled shots. Refit on every resize.
    const cap=.94*w/(.187*size);
    const waist=lens[1]*min(.96*h*1.94/size,cap);
    const face=lens[2]*min(.96*h*closeZoom/size,cap);
    const pixels=lens[0]*full+waist+face;
    const blend=(waist*.94/2.4+face*min(1,(closeZoom-1)/2.4))/pixels;
    const center=[
      model.center[0]+(model.head[0]-model.center[0])*blend,
      (model.lo[1]*full*lens[0]+model.hi[1]*(waist+face)+((2*lens[0]-1)*.46-lens[0]*room*.061)*h)/pixels,
      model.center[1]+(model.head[1]-model.center[1])*blend
    ];
    // Reserve the fixed CSS shadow for imports without usable sole markers.
    if(!frame)target.style.setProperty('--footprint',shadow?'0px':(.39*size*full/ratio).toFixed(1)+'px');
    // A short inertial head lag during a drag settles back to the pointer.
    lag*=Math.exp(-4.5*dt);
    tilt+=(goal+lag-tilt)*(1-Math.exp(-9*dt));
    const motion=reduced.matches?(furniture?14:2):mode;
    const life=presenceAt(time,motion,model.partnerSide,tilt);
    const matrices=pose(reduced.matches&&furniture?2:time,motion,tilt,gesture,emotes,life);
    physics.apply(dt,time,motion,tilt,gesture,emotes,matrices,life);
    cloth(dt,time,motion,tilt,gesture,emotes,matrices,life);
    if(headJoint>=0&&blend) {
      const j=headJoint,x=model.head[0],y=model.hi[1]-.067*size,z=model.head[1];
      const delta=d=>matrices[j+d]*x+matrices[j+4+d]*y+matrices[j+8+d]*z+matrices[j+12+d];
      const follow=blend**2*.82;
      center[0]+=follow*(delta(0)-x);
      center[1]+=follow*(delta(1)-y);
      center[2]+=follow*(delta(2)-z);
    }
    const c=cos(angle),s=sin(angle);
    // Follow the actual pelvis through the sit and rise. Orbit around the
    // cushion instead of making the furniture swing out of a narrow frame.
    if(seated&&pose.seat){
      const joint=model.rig.names.indexOf('pelvis')*16;
      const depth=matrices[joint+14];
      center[2]+=depth*.83*lens[0];
      center[1]-=min(.045*size,max(0,-depth*.21))*lens[0];
    }
    const lighting=choice('lamp')?[tint[0]*1.13,tint[1]*1.045,tint[2]*.92]:tint;
    renderer.draw(center,pixels,c,s,lighting,matrices,physics.changed,lens[0]);
    if(shadow) {
      let image=lens[0]>.1?shadow(matrices,center,c,s,pixels/ratio,width,height,lens[0]):'';
      if(image&&seated&&pose.seat){
        const {x,z,floor}=pose.seat;
        const dx=x-center[0],dz=z-center[2],scale=pixels/ratio;
        const r=scale*size;
        const glow=(a,b,y,rx,ry,color)=>{
          const X=dx+a*size,Z=dz+b*size;
          const [u,v]=project(c*X+s*Z,floor+y*size-center[1],c*Z-s*X,size,lens[0]);
          image+=',radial-gradient('+r*rx+'px '+r*ry+'px at '+
            (width/2+u*scale)+'px '+(height/2-v*scale)+'px,'+color+',transparent)';
        };
        const spread=seated==='sofa'?.58:.36;
        glow(0,0,0,.31+(spread-.31)*c*c,.074,'rgba(22,12,20,.72)');
        for(const a of [-1,1])for(const b of [-1,1])
          glow(a*(seated==='sofa'?.356:.1955),.132*b-.021,0,.063,.016,'rgba(30,14,18,.66)');
        if(lamp){
          glow(-.32,-.315,0,.115,.024,'rgba(30,14,18,.56)');
          glow(-.32,-.315,.675,.282,.282,'rgba(255,191,81,.62)');
        }
      }
      if(previousShadow!==image)canvas.style.backgroundImage=previousShadow=image;
    }
    if(follow) {
      // A custom GLB without studio tags can only point to the torso.
      const [x,y]=anchor?project(...anchor(matrices,center,c,s),size,lens[0]):[0,model.lo[1]+size*.704-center[1]];
      point={x:width*(.5+x*pixels/w),y:height*(.5-y*pixels/h),height:size*pixels*height/h,
        floor:height*(.5-(model.lo[1]-center[1])*pixels/h)};
    }
    target.classList.add('live');
  }
  function tick(now) {
    handle=0;
    if(!visible()||!renderer){last=0;return;}
    const run=playing();
    const cadence=renderer.software?(model.sharedFit?120:85):interval;
    const redraw=dirty||!last||((run||transition)&&now-last>=cadence-1);
    if(redraw) {
      const dt=last?min(.1,(now-last)/1000):0;
      if(run)time+=dt;
      last=now;
      dirty=false;
      ready=true;
      updateLens(now);
      draw(run?dt:0);
    }
    // An easing camera may finish between two renders, or in a still
    // pose. Reuse the last projection instead of reskinning a paused rig.
    if(follow&&point&&(redraw||settling))settling=follow(point,now);
    if(run||transition||settling)handle=requestAnimationFrame(tick);
    else last=0;
  }
  function update() {
    dirty=true;
    if(visible()&&renderer&&!handle)handle=requestAnimationFrame(tick);
  }
  function resumeClock() {
    last=0;
    if(!visible() || reduced.matches)snapLens();
    if(!visible() || reduced.matches || paused) {
      cancelAnimationFrame(handle);
      handle=0;
      lag=0;
    }
    update();
  }
  const resize=new ResizeObserver(update);
  const observer=new IntersectionObserver(entries=>{
    shown=entries.at(-1).isIntersecting;
    resumeClock();
  });
  function fallback() {
    renderer?.dispose();
    canvas.removeEventListener('webglcontextlost',lost);
    const fresh=surface();
    canvas.replaceWith(fresh);
    canvas=fresh;
    previousShadow='';
    renderer=software(canvas,model);
  }
  function lost(event) {
    event.preventDefault();
    if(!model||disposed)return;
    fallback();
    onFallback?.();
    update();
  }
  canvas.addEventListener('webglcontextlost',lost);
  document.addEventListener('visibilitychange',resumeClock);
  reduced.addEventListener('change',resumeClock);
  function reset() {
    cancelAnimationFrame(handle);
    time=handle=last=tilt=goal=lag=room=0;
    ready=false;
    snapLens();
    resize.disconnect();
    observer.disconnect();
    target?.classList.remove('live');
    target?.style.removeProperty('--footprint');
    canvas.remove();
    renderer?.dispose();
    renderer=target=model=original=physics=pose=shadow=cloth=null;
    previousShadow=canvas.style.backgroundImage='';
    tracked=anchor=point=follow=null;
    settling=false;
  }
  function fit(value) {
    const next=wardrobe(original,value);
    const nextPose=motionFor(next,clipSampler()),nextPhysics=dynamicsFor(next);
    cloth=clothFor(next,original);
    headJoint=(next.rig?.names.indexOf('head')??-1)*16;
    renderer?.dispose();
    renderer=null;
    model=next;look=value;
    shadow=contacts(model);
    anchor=garmentAnchor(model,tracked);
    pose=nextPose;physics=nextPhysics;
    if(pose.seat){
      const root=next.rig.names.indexOf('Root');
      model={...next,parts:[...next.parts,
        pouf(pose.seat,next.height,root,()=>pose.seated&&!displayed()),
        ...(furnishings?.(pose.seat,next.height,root,choice)||[])]};
    }
    try {
      const gl=canvas.getContext('webgl2',{antialias:true,alpha:true,depth:true});
      if(gl)renderer=gpu(canvas,gl,model);
    } catch { /* Use software skinning if GPU allocation fails. */ }
    if(!renderer)fallback();
    update();
  }
  return {
    get animated(){return !!renderer?.animated;},
    canPerform(){return !!pose?.canPerform;},
    async select(fig,input,outfit=0) {
      if(disposed)return;
      const token=++epoch;
      reset();
      const avatar=await read(input);
      if(disposed||token!==epoch)return;
      target=fig;original=extendRig(avatar);shown=true;
      fit(outfit);
      target.append(canvas);
      resize.observe(target);
      observer.observe(target);
      draw();
      update();
    },
    frame(value){
      if(disposed||frame===value||![0,1,2].includes(value))return;
      frame=value;
      if(ready&&visible()&&!reduced.matches)
        transition={from:lens.slice(),start:performance.now()};
      else snapLens();
      update();
    },
    wear(value=0){
      if(original&&look!==value&&JSON.stringify(look)!==JSON.stringify(value))fit(value);
    },
    detail(value){detail=value;update();},
    track(field,listener) {
      if(disposed||tracked===field&&follow===listener)return;
      tracked=field;follow=listener;
      anchor=garmentAnchor(model,tracked);
      point=null;settling=false;
      if(follow)update();
    },
    thumbnail(canvas,value) {
      if(original)garmentCard(original,canvas,value);
    },
    canDress(){
      return !!original && ['Tee','Arm.L','Arm.R','Leg.L','Leg.R']
        .every(tag=>original.parts.filter(p=>p.tag===tag).length===1 &&
          original.parts.some(p=>p.tag===tag&&p.image&&p.uv)) &&
        footwear(original,1).length===2;
    },
    turn(radians){
      if(playing() && visible() && last) {
        const delta=radians-angle;
        physics.turn(delta);
        if(mode===0)lag=max(-.096,min(.096,lag-.27*Math.atan2(sin(delta),cos(delta))));
      }
      angle=radians;update();
    },
    light(value){tint=lights[value]||lights[1];update();},
    furnish(kind,lit){
      if(!furnishings||!pose?.seat)return;
      furniture=kind==='chair'||kind==='sofa'?kind:'';
      if(furniture)lastSeat=furniture;
      lamp=!!lit;
      update();
    },
    pose(value,frames,expression) {
      const next=Number.isInteger(value)?value:value==='still'?2:value==='walk'?1:0;
      if(next!==mode||gesture!==frames)time=last=lag=0;
      mode=next;gesture=frames;emotes=expression;
      update();
    },
    suspend(value){if(paused!==value){paused=value;resumeClock();}},
    gaze(x){goal=max(-1,min(1,x))*.105;update();},
    dispose() {
      if(disposed)return;
      disposed=true;
      epoch++;
      reset();
      document.removeEventListener('visibilitychange',resumeClock);
      reduced.removeEventListener('change',resumeClock);
      canvas.removeEventListener('webglcontextlost',lost);
      canvas.width=canvas.height=1;
    }
  };
}

// Keep both floor positions and pixels per metre identical in full length.
// The two closer frames fit each face independently.
export function duoViewer(options) {
  const slots=[0,1].map(()=>{
    const el=document.createElement('div');
    el.className='pm-actor';
    return {el,view:actor(options,model=>model)};
  });
  let target,epoch=0,disposed=false;
  function detach() {
    target?.classList.remove('live','pm-duo');
    for(const {el} of slots)el.remove();
    target=null;
  }
  function dispose() {
    if(disposed)return;
    disposed=true;
    epoch++;
    for(const {view} of slots)view.dispose();
    detach();
  }
  const both=method=>(...args)=>slots.forEach(({view})=>view[method](...args));
  return {
    get animated(){return slots.some(({view})=>view.animated);},
    async select(fig,left,right,first=0,second=0) {
      if(disposed)return;
      const token=++epoch;
      detach();
      try {
        const models=await Promise.all([decodeAvatar(left),decodeAvatar(right)]);
        if(token!==epoch)return;
        const sharedFit={
          height:max(models[0].height,models[1].height),
          width:max(models[0].width,models[1].width)
        };
        target=fig;
        fig.classList.add('pm-duo');
        fig.append(slots[0].el,slots[1].el);
        await Promise.all(slots.map(({el,view},i)=>view.select(el,{...models[i],sharedFit,partnerSide:i?-1:1},i?second:first)));
        if(token===epoch)fig.classList.add('live');
      } catch(error) {
        if(token!==epoch)return;
        dispose();
        throw error;
      }
    },
    wear(first,second){slots[0].view.wear(first);slots[1].view.wear(second);},
    detail(value,index){slots.forEach(({view},i)=>view.detail(value&&i===index));},
    track(field,listener,index){slots.forEach(({view},i)=>view.track(i===index?field:null,i===index?listener:null));},
    thumbnail(canvas,value,index=0){slots[index].view.thumbnail(canvas,value);},
    canDress(index=0){return slots[index].view.canDress();},
    canPerform(){return slots.every(({view})=>view.canPerform());},
    frame:both('frame'),turn:both('turn'),light:both('light'),
    pose:both('pose'),suspend:both('suspend'),gaze:both('gaze'),dispose
  };
}

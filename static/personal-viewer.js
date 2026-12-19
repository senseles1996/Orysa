// Orthographic preview for a self-contained studio GLB. No network assets.
import { decodeAvatar } from './personal-format.js?v=2';
import { extendRig } from './personal-rig.js';
import { motionFor, presenceAt } from './personal-motion.js?v=2';
import { dynamicsFor } from './personal-dynamics.js?v=3';
import { dress } from './personal-fashion.js?v=3';
import { footwear } from './personal-shoes.js?v=3';

const { min, max, cos, sin } = Math;
const lights = [[1.025,1.03,1.045], [1.045,.998,.961], [.98,.93,1.095]];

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
    out vec2 st;
    out vec3 paint;
    vec3 rotateY(vec3 p) {
      return vec3(turn.x*p.x+turn.y*p.z,p.y,turn.x*p.z-turn.y*p.x);
    }
    void main() {
      mat4 skin = weights.x * bones[int(joints.x)] + weights.y * bones[int(joints.y)] +
                  weights.z * bones[int(joints.z)] + weights.w * bones[int(joints.w)];
      gl_Position=vec4(rotateY((skin*vec4(position,1.)).xyz-pivot)*scale,1.);
      vec3 n=rotateY(mat3(skin)*normal);
      float light=.973+.058*dot(n,vec3(-.32,.55,.77))+.016*n.y-.015*abs(n.z);
      paint=light*color;
      st=uv;
    }`);
  shader(gl.FRAGMENT_SHADER,`#version 300 es
    precision highp float;
    in vec2 st;
    in vec3 paint;
    uniform vec3 tint;
    uniform sampler2D tex;
    out vec4 frag;
    void main() {
      frag=vec4(texture(tex,st,-.81).rgb*paint*tint,1.);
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
    return {vao,map,count:index.length,part,position};
  }
  try {
    const parts=model.parts.map(prepare);
    if(gl.getError()!==gl.NO_ERROR)throw Error('3D resources');
    function draw(center,pixels,c,s,light,matrices,changed) {
      const {width,height}=canvas;
      gl.viewport(0,0,width,height);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniform3fv(pivot,center);
      gl.uniform2f(turn,c,s);
      gl.uniform3f(scale,2*pixels/width,2*pixels/height,-1/model.height);
      gl.uniform3fv(tint,light);
      gl.uniformMatrix4fv(bones,false,matrices);
      for(const {vao,map,count,part,position} of parts) {
        if(changed.has(part)) {
          gl.bindBuffer(gl.ARRAY_BUFFER,position);
          gl.bufferSubData(gl.ARRAY_BUFFER,0,part.xyz);
        }
        gl.bindVertexArray(vao);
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
  const parts=model.parts.map(p=>({...p,pixels:sample(p.image),points:new Float32Array(p.xyz.length*2)}));
  let target,depth;
  function draw(center,scale,c,s,tint,matrices) {
    const {width:w,height:h}=canvas;
    if(target?.width!==w||target.height!==h) {
      target=ctx.createImageData(w,h);
      depth=new Float32Array(w*h);
    }
    const out=target.data;
    out.fill(0);depth.fill(-Infinity);
    let budget=24*w*h;
    for(const {xyz,index,norm,uv,colors,joints,weights,pixels,points:f} of parts) {
      const {width:W,height:H,data:src}=pixels,X=W-1,Y=H-1;
      for(let i=0;i<xyz.length;i+=3) {
        const k=i*2,base=i/3*4,X0=xyz[i],Y0=xyz[i+1],Z0=xyz[i+2];
        let x=-center[0],y=-center[1],z=-center[2];
        for(let j=base;j<base+4;j++) {
          const w=weights[j],p=joints[j]*16;
          if(!w)continue;
          x+=w*(matrices[p]*X0+matrices[p+4]*Y0+matrices[p+8]*Z0+matrices[p+12]);
          y+=w*(matrices[p+1]*X0+matrices[p+5]*Y0+matrices[p+9]*Z0+matrices[p+13]);
          z+=w*(matrices[p+2]*X0+matrices[p+6]*Y0+matrices[p+10]*Z0+matrices[p+14]);
        }
        f[k]=scale*(c*x+s*z)+w*.5;f[k+1]=h*.5-scale*y;f[k+2]=c*z-s*x;
        f[k+3]=uv?uv[2*i/3]*W-.5:0;f[k+4]=uv?uv[2*i/3+1]*H-.5:0;
        const nx=c*norm[i]+s*norm[i+2],ny=norm[i+1],nz=c*norm[i+2]-s*norm[i];
        f[k+5]=.973+.058*(-.32*nx+.55*ny+.77*nz)+.016*ny-.015*Math.abs(nz);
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
              out[key*4+k]=((1-fy)*top+fy*bottom)*tint[k]*light*paint;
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
    let x=0,y=0,edge=Infinity;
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
      edge=min(edge,u);x+=u;
    }
    // Leave the centre print on tees visible.
    x/=samples.length;
    return [mesh.tag==='Tee'?(x+edge)/2:x,y/samples.length-center[1]];
  };
}

function actor({preview=false,onFallback}={},read) {
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  let canvas=surface(), target, model, renderer, disposed=false, epoch=0;
  let original,pose,physics,mode=0,look=0,gesture,emotes,tilt=0,goal=0;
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
    const ratio=min(detail?3.5:min(devicePixelRatio||1,2),Math.sqrt((renderer.software?(model.sharedFit?180000:340000):model.sharedFit?1050000:2000000)/(width*height)));
    const w=max(1,Math.round(width*ratio)), h=max(1,Math.round(height*ratio));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    const size=model.height;
    const fit=model.sharedFit||model;
    const full=min(.92*h/fit.height,.91*w/max(fit.width,.32*fit.height));
    // Mix the anchors in screen space so the hairline never flies out of
    // frame between two differently scaled shots. Refit on every resize.
    const cap=.94*w/(.187*size);
    const waist=lens[1]*min(.96*h*1.94/size,cap);
    const face=lens[2]*min(.96*h*closeZoom/size,cap);
    const pixels=lens[0]*full+waist+face;
    const blend=(waist*.94/2.4+face*min(1,(closeZoom-1)/2.4))/pixels;
    const center=[
      model.center[0]+(model.head[0]-model.center[0])*blend,
      (model.lo[1]*full*lens[0]+model.hi[1]*(waist+face)+(2*lens[0]-1)*.46*h)/pixels,
      model.center[1]+(model.head[1]-model.center[1])*blend
    ];
    if(!frame)target.style.setProperty('--footprint',(.39*size*full/ratio).toFixed(1)+'px');
    // A short inertial head lag during a drag settles back to the pointer.
    lag*=Math.exp(-4.5*dt);
    tilt+=(goal+lag-tilt)*(1-Math.exp(-9*dt));
    const motion=reduced.matches?2:mode;
    const life=presenceAt(time,motion,model.partnerSide,tilt);
    const matrices=pose(time,motion,tilt,gesture,emotes,life);
    physics.apply(dt,time,motion,tilt,gesture,emotes,matrices,life);
    const c=cos(angle),s=sin(angle);
    renderer.draw(center,pixels,c,s,tint,matrices,physics.changed);
    if(follow) {
      // A custom GLB without studio tags can only point to the torso.
      const [x,y]=anchor?anchor(matrices,center,c,s):[0,model.lo[1]+size*.704-center[1]];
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
    time=handle=last=tilt=goal=lag=0;
    ready=false;
    snapLens();
    resize.disconnect();
    observer.disconnect();
    target?.classList.remove('live');
    target?.style.removeProperty('--footprint');
    canvas.remove();
    renderer?.dispose();
    renderer=target=model=original=physics=pose=null;
    tracked=anchor=point=follow=null;
    settling=false;
  }
  function fit(value) {
    const next=wardrobe(original,value);
    const nextPose=motionFor(next), nextPhysics=dynamicsFor(next);
    renderer?.dispose();
    renderer=null;
    model=next;look=value;
    anchor=garmentAnchor(model,tracked);
    pose=nextPose;physics=nextPhysics;
    try {
      const gl=canvas.getContext('webgl2',{antialias:true,alpha:true,depth:true});
      if(gl)renderer=gpu(canvas,gl,model);
    } catch { /* Use software skinning if GPU allocation fails. */ }
    if(!renderer)fallback();
    update();
  }
  return {
    get animated(){return !!renderer?.animated;},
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
    frame:both('frame'),turn:both('turn'),light:both('light'),
    pose:both('pose'),suspend:both('suspend'),gaze:both('gaze'),dispose
  };
}

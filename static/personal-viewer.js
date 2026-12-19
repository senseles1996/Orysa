// Orthographic preview for a self-contained studio GLB. No network assets.
import { decodeAvatar } from './personal-format.js';

const { min, max, cos, sin } = Math;
const lights = [[1.025,1.03,1.045], [1.045,.998,.961], [.98,.93,1.095]];

// glTF stores matrices column first. Transform each joint through its parent
// before applying the inverse bind matrix. Reuse this palette between frames.
function multiply(dst, a, b) {
  for (let i=0;i<16;i+=4) {
    for (let j=0;j<4;j++) {
      dst[i+j]=a[j]*b[i]+a[4+j]*b[i+1]+a[8+j]*b[i+2]+a[12+j]*b[i+3];
    }
  }
}
function palette({parents,translations,rotations,inverse,tracks,duration}) {
  const q=rotations.slice(), local=new Float32Array(16), result=new Float32Array(inverse.length);
  const bones=Array.from(parents,(parent,i)=>({
    parent, world:new Float32Array(16),
    bind:inverse.subarray(i*16,i*16+16), out:result.subarray(i*16,i*16+16)
  }));
  local[15]=1;
  return elapsed=>{
    const t=duration ? elapsed%duration : 0;
    for(const {joint,times,rotations:r} of tracks) {
      let end=1;
      while(end<times.length-1 && times[end]<t)end++;
      const k=4*end;
      const f=max(0,min(1,(t-times[end-1])/(times[end]-times[end-1])));
      const sign=r[k-4]*r[k]+r[k-3]*r[k+1]+r[k-2]*r[k+2]+r[k-1]*r[k+3]<0?-1:1;
      for(let j=0;j<4;j++)q[4*joint+j]=r[k-4+j]*(1-f)+sign*r[k+j]*f;
    }
    for(let i=0;i<bones.length;i++) {
      const {parent,world,bind,out}=bones[i], k=i*4;
      const x=q[k], y=q[k+1], z=q[k+2], w=q[k+3], s=2/(x*x+y*y+z*z+w*w);
      local[0]=1-s*(y*y+z*z); local[1]=s*(x*y+z*w); local[2]=s*(x*z-y*w);
      local[4]=s*(x*y-z*w); local[5]=1-s*(x*x+z*z); local[6]=s*(y*z+x*w);
      local[8]=s*(x*z+y*w); local[9]=s*(y*z-x*w); local[10]=1-s*(x*x+y*y);
      local[12]=translations[3*i]; local[13]=translations[3*i+1]; local[14]=translations[3*i+2];
      if(parent<0)world.set(local);
      else multiply(world,bones[parent].world,local);
      multiply(out,world,bind);
    }
    return result;
  };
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
    uniform mat4 bones[53];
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
  const pose=palette(model.rig);
  function bind(target,data) {
    const buffer=gl.createBuffer();
    release.push(()=>gl.deleteBuffer(buffer));
    gl.bindBuffer(target,buffer);
    gl.bufferData(target,data,gl.STATIC_DRAW);
  }
  function prepare({index,xyz,norm,uv,colors,joints,weights,image}) {
    const vao=gl.createVertexArray(), map=gl.createTexture();
    release.push(()=>gl.deleteVertexArray(vao),()=>gl.deleteTexture(map));
    gl.bindVertexArray(vao);
    [xyz,norm,uv,colors,joints,weights].forEach((data,i)=>{
      if(!data)return;
      bind(gl.ARRAY_BUFFER,data);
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
    return {vao,map,count:index.length};
  }
  try {
    const parts=model.parts.map(prepare);
    if(gl.getError()!==gl.NO_ERROR)throw Error('3D resources');
    function draw(center,pixels,c,s,light,time) {
      const {width,height}=canvas;
      gl.viewport(0,0,width,height);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniform3fv(pivot,center);
      gl.uniform2f(turn,c,s);
      gl.uniform3f(scale,2*pixels/width,2*pixels/height,-1/model.height);
      gl.uniform3fv(tint,light);
      gl.uniformMatrix4fv(bones,false,pose(time));
      for(const {vao,map,count} of parts) {
        gl.bindVertexArray(vao);
        gl.vertexAttrib3f(3,1,1,1);
        gl.bindTexture(gl.TEXTURE_2D,map);
        gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_SHORT,0);
      }
    }
    return {draw,dispose,animated:!!model.rig.duration};
  } catch(error) {
    dispose();
    throw error;
  }
}

// The software path displays the bind pose. Keep rotation, framing and light
// usable on devices without WebGL2 and avoid running an animation timer.
function software(canvas,model) {
  const ctx=canvas.getContext('2d');
  function sample(image) {
    if(!image)return {width:1,height:1,data:new Uint8Array([255,255,255,255])};
    const a=document.createElement('canvas');
    a.width=image.width;a.height=image.height;
    const g=a.getContext('2d');
    g.drawImage(image,0,0);
    const out=g.getImageData(0,0,a.width,a.height);
    a.width=a.height=1;
    return out;
  }
  const parts=model.parts.map(p=>({...p,pixels:sample(p.image),points:new Float32Array(p.xyz.length*2)}));
  let target,depth;
  function draw(center,scale,c,s,tint) {
    const {width:w,height:h}=canvas;
    if(target?.width!==w||target.height!==h) {
      target=ctx.createImageData(w,h);
      depth=new Float32Array(w*h);
    }
    const out=target.data;
    out.fill(0);depth.fill(-Infinity);
    let budget=24*w*h;
    for(const {xyz,index,norm,uv,colors,pixels,points:f} of parts) {
      const {width:W,height:H,data:src}=pixels,X=W-1,Y=H-1;
      for(let i=0;i<xyz.length;i+=3) {
        const k=i*2,x=xyz[i]-center[0],y=xyz[i+1]-center[1],z=xyz[i+2]-center[2];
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
  return {draw,animated:false,dispose(){parts.length=0;}};
}

function surface() {
  const canvas=document.createElement('canvas');
  canvas.setAttribute('aria-hidden','true');
  canvas.className='studio-action';
  canvas.style.cssText='width:100%;height:100%;left:0';
  return canvas;
}

export function viewer({preview=false,onFallback}={}) {
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  let canvas=surface(), target, model, renderer, disposed=false, epoch=0;
  let shown=true, paused=false, idle=true, time=0, last=0, handle=0, dirty=false;
  let angle=0, frame=0, tint=lights[1], zoom=1;
  const interval=1000/(preview?20:30);
  const visible=()=>target && shown && !document.hidden && !disposed;
  const playing=()=>renderer?.animated && idle && !paused && !reduced.matches;
  function draw() {
    const width=target.clientWidth,height=target.clientHeight;
    if(!width||!height)return;
    const ratio=min(devicePixelRatio||1,2,Math.sqrt((renderer.animated?2000000:970000)/(width*height)));
    const w=max(1,Math.round(width*ratio)), h=max(1,Math.round(height*ratio));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    const size=model.height;
    const full=min(.92*h/size,.91*w/max(model.width,.32*size));
    const near=min(.96*h*zoom/size,.94*w/(.187*size));
    const blend=min(1,max(0,(zoom-1)/2.4));
    const pixels=frame?near:full;
    const center=[
      model.center[0]+(model.head[0]-model.center[0])*blend,
      frame?model.hi[1]-.46*h/pixels:model.lo[1]+.46*h/pixels,
      model.center[1]+(model.head[1]-model.center[1])*blend
    ];
    if(!frame)target.style.setProperty('--footprint',(.39*size*pixels/ratio).toFixed(1)+'px');
    renderer.draw(center,pixels,cos(angle),sin(angle),tint,time);
    target.classList.add('live');
  }
  function tick(now) {
    handle=0;
    if(!visible()||!renderer){last=0;return;}
    const run=playing();
    if(dirty||!last||now-last>=interval-1) {
      const dt=last?min(.1,(now-last)/1000):0;
      if(run)time+=dt;
      last=now;
      dirty=false;
      draw();
    }
    if(run)handle=requestAnimationFrame(tick);
    else last=0;
  }
  function update() {
    dirty=true;
    if(visible()&&renderer&&!handle)handle=requestAnimationFrame(tick);
  }
  const resize=new ResizeObserver(update);
  const observer=new IntersectionObserver(entries=>{
    shown=entries.at(-1).isIntersecting;
    update();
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
  document.addEventListener('visibilitychange',update);
  reduced.addEventListener('change',update);
  function reset() {
    cancelAnimationFrame(handle);
    time=handle=last=0;
    resize.disconnect();
    observer.disconnect();
    target?.classList.remove('live');
    target?.style.removeProperty('--footprint');
    canvas.remove();
    renderer?.dispose();
    renderer=target=model=null;
  }
  return {
    get animated(){return !!renderer?.animated;},
    async select(fig,buffer) {
      if(disposed)return;
      const token=++epoch;
      reset();
      if(buffer.byteLength>8*1024*1024)throw Error('GLB size');
      const avatar=await decodeAvatar(buffer);
      if(disposed||token!==epoch)return;
      target=fig;model=avatar;shown=true;
      try {
        const gl=canvas.getContext('webgl2',{antialias:true,alpha:true,depth:true});
        if(gl)renderer=gpu(canvas,gl,avatar);
      } catch { /* Fall back to the software path if shader compilation fails. */ }
      if(!renderer)fallback();
      target.append(canvas);
      resize.observe(target);
      observer.observe(target);
      draw();
      update();
    },
    frame(value){frame=value;zoom=[1,1.94,preview?3.9:3.5][frame]||1;update();},
    turn(radians){angle=radians;update();},
    light(value){tint=lights[value]||lights[1];update();},
    pose(mode){idle=mode!=='still';update();},
    suspend(value){paused=value;update();},
    gaze(){},
    dispose() {
      if(disposed)return;
      disposed=true;
      epoch++;
      reset();
      document.removeEventListener('visibilitychange',update);
      reduced.removeEventListener('change',update);
      canvas.removeEventListener('webglcontextlost',lost);
      canvas.width=canvas.height=1;
    }
  };
}

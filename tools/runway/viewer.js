import {dressScan,faceFollow,followFabric} from './scan-layers.js';
// Bundle as ESM with Three.js and GLTFLoader, see README.md.
import { AnimationMixer, CanvasTexture, Scene, PerspectiveCamera, WebGLRenderer, SRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
// Reuse the existing Three build when inspecting a room accessory.
export { Scene, PerspectiveCamera, WebGLRenderer, GLTFLoader };
export { DirectionalLight } from 'three';
import { gestureRig, bakeGesture } from './gesture.js';
import { dynamicsFor } from './dynamics.js';
import { presenceFor, lightBlend } from '../../static/runway-presence.js';
import { fitCollar } from '../../static/runway-collar.js';
import { zones, sculpt } from './portrait.js';
import { software } from './software.js';
import { lights, material } from './material.js';

// The fitted scans have uniformly spaced loops: six keys/sec at rest and
// 36 per stride. Resample periodically before the mixer, once per load.
// This keeps rendering and gesture baking on the same curve.
function smoothRunwayLoop(clip,id){
  if(![8,10,13,14].includes(id))return clip;
  const factor=clip.name.startsWith('Idle')?10:3;
  for(const track of clip.tracks){
    const n=track.times.length-1, size=track.getValueSize(), source=track.values;
    if(n<4||(size!==3&&size!==4))continue;
    if(!track.times.every((v,i)=>Math.abs(v-i*clip.duration/n)<1e-5))continue;
    // Limit this to closed, same-hemisphere tracks. Future authored clips
    // with holds or a spinning root retain their original interpolant.
    let continuous=true,constant=true;
    for(let k=0;k<size;k++)if(Math.abs(source[k]-source[n*size+k])>1e-5)continuous=false;
    for(let i=size;i<source.length;i+=size){
      let dot=0;
      for(let k=0;k<size;k++){
        if(source[i+k]!==source[k])constant=false;
        dot+=source[i+k]*source[i+k-size];
      }
      if(size===4&&dot<0)continuous=false;
    }
    if(!continuous||constant)continue;
    const times=new Float32Array(n*factor+1),values=new Float32Array(times.length*size);
    for(let j=0;j<n*factor;j++){
      const i=Math.floor(j/factor),t=(j%factor)/factor,u=1-t;
      const a=u*u*u/6,b=(4-6*t*t+3*t*t*t)/6,d=t*t*t/6,c=1-a-b-d;
      const off=j*size;
      times[j]=j*clip.duration/(n*factor);
      for(let k=0;k<size;k++)values[off+k]=
        a*source[((i+n-1)%n)*size+k]+b*source[i*size+k]+
        c*source[((i+1)%n)*size+k]+d*source[((i+2)%n)*size+k];
      if(size===4){
        const norm=Math.hypot(values[off],values[off+1],values[off+2],values[off+3]);
        for(let k=off;k<off+4;k++)values[k]/=norm;
      }
    }
    times[n*factor]=clip.duration;
    values.set(values.subarray(0,size),n*factor*size);
    track.times=times;
    track.values=values;
  }
  return clip;
}

// On 60 Hz displays a 45 Hz cutoff skips every second frame, while 24 Hz
// only produces 20. Align full-size profiles and editors to the display.
// Ease isolated stalls over a few frames, never advance a hidden tab.
function runwayClock(cpu,thumbnail){
  const interval=1000/(cpu?(thumbnail?15:30):thumbnail?30:60);
  let debt=0;
  return (now,last)=>{
    if(!last){debt=0;return 1/60;}
    const elapsed=now-last;
    if(elapsed<interval-1)return 0;
    const seconds=Math.min(.12,elapsed*.001);
    const repay=Math.min(.2*seconds,debt);
    const dt=Math.min(.058+.5*Math.max(0,seconds-.058),seconds+repay);
    debt=Math.max(0,Math.min(.04,debt+seconds-dt));
    return dt;
  };
}

const sheetFor=num=>num>7?num-5:Math.floor((num-1)/3);
function legacyViewer(version, {preview=false,wide=false,onLandmarks} = {}) {
  const canvas = document.createElement('canvas');
  canvas.setAttribute('aria-hidden','true');
  const context = canvas.getContext('webgl2', { alpha:true, antialias:true });
  const cpu = context ? null : software(canvas,wide);
  const renderer = context && new WebGLRenderer({canvas, context, alpha:true, antialias:true});
  const h = Math.min(preview?1440:wide?1800:2304, Math.max(900, Math.round(innerHeight*Math.min(devicePixelRatio,3)*1.48/3)*3));
  let aspect=wide?.68:1/3;
  renderer?.setSize(Math.round(h*aspect),h,false);
  if(wide)canvas.classList.add('studio-action');
  const camera = new PerspectiveCamera(18.8, aspect, .02, 8);
  camera.position.set(0,.5,3.19);
  const scene = new Scene(), cache = new Map(), loader = new GLTFLoader();
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  let active, target, sequence=0, handle=0, last=0, shown=true, disposed=false;
  let moves=null;
  const lightingMix=lightBlend(lights);
  let clock=0, mode='idle', tilt=0, desired=0, walkWeight=0, manual=false;
  let suspended = false;
  let zoom=1, zoomFrom=1, zoomTarget=1, zoomStart=0, zoomHandle=0;
  function frame(id) {
    if(!wide)return;
    const to=[1,1.94,preview?3.9:3.56][id]||1;
    if(to===zoomTarget)return;
    cancelAnimationFrame(zoomHandle);
    zoomFrom=zoom;zoomTarget=to;zoomStart=performance.now();
    const animate=now=>{
      const f=reduced.matches||!visible()||!target?.classList.contains('live')?1:
        Math.min(1,Math.max(0,(now-zoomStart)/610));
      zoom=zoomFrom+(zoomTarget-zoomFrom)*(1-(1-f)**4);
      // The lens zooms into the face before rasterization. The headroom
      // remains stable and the field of view stays independent of screen width.
      camera.zoom=zoom;
      camera.position.y=.5+.516*(1-1/zoom);
      camera.updateProjectionMatrix();
      if(f===1||!handle)render();
      zoomHandle=f<1?requestAnimationFrame(animate):0;
    };
    animate(zoomStart);
  }
  function resize() {
    if(!wide || !target || !target.offsetHeight || disposed)return;
    const plane=target.parentElement;
    const next=Math.min(1.64,Math.max(.62,plane.clientWidth/target.offsetHeight+.015));
    if(Math.abs(next-aspect)<.003 && canvas.style.width)return;
    aspect=next;
    camera.aspect=aspect;
    camera.updateProjectionMatrix();
    renderer?.setSize(Math.round(h*aspect),h,false);
    cpu?.resize(aspect);
    canvas.style.width=(300*aspect)+'%';
    canvas.style.left=(50-150*aspect)+'%';
    render();
  }
  // WebKit can report width and height separately on orientation changes.
  // Defer canvas writes until layout has settled, once per frame.
  let lensFrame=0;
  const observer=new ResizeObserver(()=>{
    cancelAnimationFrame(lensFrame);
    lensFrame=requestAnimationFrame(resize);
  });
  renderer?.setClearColor(0x000000,0);
  function skin(actor,patch) {
    if(actor.patch===patch)return;
    const material=actor.mesh.material;
    if(actor.patch)material.map.dispose();
    let map=actor.original;
    if(patch) {
      const {width,height}=map.image;
      const scale=Math.min(2,Math.floor(3072/Math.max(width,height)));
      const atlas=document.createElement('canvas');
      atlas.width=width*scale;atlas.height=height*scale;
      const ctx=atlas.getContext('2d');
      ctx.scale(scale,scale);
      ctx.drawImage(map.image,0,0);
      ctx.drawImage(patch.image,patch.x,patch.y,patch.w,patch.h);
      const decorated=new CanvasTexture(atlas);
      decorated.flipY=false;decorated.colorSpace=SRGBColorSpace;
      decorated.anisotropy=map.anisotropy;
      map=decorated;
    }
    material.map=material.uniforms.atlas.value=map;
    actor.patch=patch;
  }
  const canAnimate = ()=> mode!=='still' && (manual || !reduced.matches) && !suspended;
  const visible = ()=> shown && !document.hidden && !context?.isContextLost();
  function render(dt=0) {
    if (!active || disposed || context?.isContextLost()) return;
    const {root, mesh, idle, stride, mixer, rig} = active;
    if (dt) {
      clock += dt;
      tilt += (desired-tilt)*(1-Math.exp(-6*dt));
      walkWeight += ((mode==='walk'?1:0)-walkWeight)*(1-Math.exp(-5*dt));
    }
    idle.setEffectiveWeight(1-walkWeight);
    stride.setEffectiveWeight(walkWeight);
    // Start every frame from the clip, including pointer redraws at dt = 0.
    active.presence.before?.();
    rig.before();
    mixer.update(dt);
    const gaze=rig.pose(dt,clock,tilt)+active.presence.pose(dt,clock,walkWeight,zoom,
      !reduced.matches && mode!=='still',active.motion);
    const un = mesh.material.uniforms;
    const lighting = lightingMix.sample(dt,canAnimate() && !reduced.matches);
    un.key.value.fromArray(lighting.key);
    un.key.value.x += .19*Math.sin(clock*.72);
    un.tint.value.fromArray(lighting.fill);
    un.edge.value.fromArray(lighting.edge);
    un.blink.value = active.presence.blink ?? 0;
    un.glance.value = Math.max(-1, Math.min(1, 5.3*desired - 2.6*tilt + gaze));
    moves?.apply(active,dt);
    const moving=canAnimate();
    faceFollow(active,clock,un.blink.value,moving);
    active.dynamics.apply(dt,clock,walkWeight,moving);
    followFabric(active,dt,moving);
    if (cpu) {
      root.updateMatrixWorld(true);
      mesh.skeleton.update();
      cpu(mesh,lighting,zoom,camera.position.y);
    } else renderer.render(scene,camera);
    active.presence.landmarks?.(camera);
    moves?.restore();
    target.classList.add('live');
  }
  const frameStep=runwayClock(cpu,preview&&!wide);
  function tick(now) {
    handle=0;
    if (!active || !visible() || !canAnimate() || disposed) { last=0; return; }
    const dt=frameStep(now,last);
    if(dt){
      render(dt);
      last=now;
    }
    handle=requestAnimationFrame(tick);
  }
  function sync() {
    if (active && visible() && canAnimate() && !disposed) {
      if (!handle) handle=requestAnimationFrame(tick);
    } else {
      cancelAnimationFrame(handle);
      handle=last=0;
    }
  }
  const observe = new IntersectionObserver(entries=>{
    shown=entries.at(-1).isIntersecting;
    sync();
  });
  reduced.addEventListener('change',sync);
  document.addEventListener('visibilitychange',sync);
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();target?.classList.remove('live');sync();});
  canvas.addEventListener('webglcontextrestored',()=>{render();sync();});
  function release(job) {
    job.then(models=>{
        for (const {mesh,mixer,root,original} of models.values()) {
          if(mesh.material.map!==original)original.dispose();
          mixer.stopAllAction();
          mixer.uncacheRoot(root);
          mesh.skeleton.dispose();
          mesh.userData.vest?.geometry.dispose();
          for(const garment of mesh.userData.clothes||[])garment.geometry.dispose();
          mesh.geometry.dispose();
          mesh.material.map.dispose();
          mesh.material.dispose();
        }
      }).catch(()=>{});
  }
  function load(sheet) {
    if (!cache.has(sheet)) {
      const url='/static/models/runway-'+sheet+'.glb?v='+version;
      const job = loader.loadAsync(url).then(({scene:catalog,animations})=>{
        const looks = new Map();
        for (const root of catalog.children.slice()) {
          const num=Number(root.name.slice(4));
          const mesh=root.getObjectByName('Look'+num);
          if (!mesh?.isSkinnedMesh) throw Error('Missing skeleton');
          const map=mesh.material.map;
          map.colorSpace=SRGBColorSpace;
          if (renderer) map.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());
          mesh.material.dispose();
          mesh.material=material(map,num);
          mesh.frustumCulled=false;
          fitCollar(mesh,num);
          mesh.userData.base=mesh.geometry.attributes.position.array.slice();
          zones(mesh,num);
          const mixer=new AnimationMixer(root);
          const clip=key=>mixer.clipAction(smoothRunwayLoop(animations.find(c=>c.name===key+num),num)).play();
          const idle=clip('Idle'), stride=clip('Stride');
          const rig=gestureRig(root,num);
          const dynamics=dynamicsFor(mesh,num);
          const presence=presenceFor(root,num,onLandmarks);
          looks.set(num,{root,mesh,dynamics,mixer,idle,stride,rig,presence,original:map,patch:null});
        }
        return looks;
      }).catch(e=>{cache.delete(sheet);throw e;});
      cache.set(sheet,job);
    }
    return cache.get(sheet);
  }
  return {
    async select(button,index) {
      const token=++sequence;
      observe.disconnect();
      observer.disconnect();
      cancelAnimationFrame(lensFrame);
      target?.classList.remove('live');
      if (active) {
        scene.remove(active.root);
        // Keep a single personal atlas in GPU memory across outfits.
        if(active.patch)skin(active,null);
      }
      active=null;
      sync();
      canvas.remove();
      target=button;
      const objects=await load(sheetFor(index+1));
      if (token!==sequence || disposed) return;
      // Bound the number of decoded atlases in memory on mobile.
      const current=sheetFor(index+1);
      const job=cache.get(current);
      cache.delete(current);
      cache.set(current,job);
      while(cache.size>2){
        const first=cache.keys().next().value;
        release(cache.get(first));
        cache.delete(first);
      }
      active=objects.get(index+1);
      const {root,mesh}=active;
      root.rotation.y=0;
      mesh.geometry.attributes.position.array.set(mesh.userData.base);
      mesh.geometry.attributes.position.needsUpdate=true;
      active.dynamics.capture(true);
      scene.add(root);
      button.append(canvas);
      if(wide){
        observer.observe(button.parentElement);
        resize();
      }
      observe.observe(button);
      render();
      sync();
    },
    frame,
    dispose() {
      disposed=true;
      observer.disconnect();
      cancelAnimationFrame(lensFrame);
      cancelAnimationFrame(zoomHandle);
      sequence++;
      sync();
      observe.disconnect();
      document.removeEventListener('visibilitychange',sync);
      reduced.removeEventListener('change',sync);
      for (const job of cache.values()) release(job);
      cache.clear();
      target=active=null;
      renderer?.dispose();
      canvas.remove();
    },
    turn(angle) {
      if (!active || !Number.isFinite(angle) || angle===active.root.rotation.y) return;
      if(canAnimate())active.dynamics.turn(angle-active.root.rotation.y);
      active.root.rotation.y=angle;
      render();
    },
    react(direction) {
      if(!active||reduced.matches||!canAnimate()||active.motion===5)return;
      active.tapped=clock;
      active.direction=direction;
    },
    gaze(value) { desired=Math.max(-1,Math.min(1,value))*.105; },
    pose(next,layer=null) {
      moves=layer;
      mode=next;
      if (mode==='still') {
        walkWeight=0;
        render();
      }
      manual=true;
      sync();
    },
    suspend(value) { suspended=value;sync(); },
    light(index) {
      lightingMix.set(index, !!active && visible() && canAnimate() && !reduced.matches);
      render();
    },
    snapshot() {
      if (!active) throw Error('Select a model');
      const {mesh}=active, uniforms=mesh.material.uniforms;
      const number=uniforms.modelID.value;
      const attrs=mesh.geometry.attributes, zone=attrs.portraitZones;
      const colors=new Uint8Array(zone.count*3);
      const dye=uniforms.dye.value.toArray(), hair=uniforms.hairDye.value.toArray();
      for (let i=0;i<zone.count;i++) {
        for (let k=0;k<3;k++) {
          const tint=(1+(dye[k]**2-1)*zone.getX(i))*(1+(hair[k]**2-1)*zone.getY(i));
          colors[i*3+k]=Math.round(255*Math.max(0,Math.min(1,tint)));
        }
      }
      return {number,positions:active.dynamics.rest.slice(),colors,animation:bakeGesture(active,number),
              atlas:active.patch?mesh.material.map.image:null,
              sheet:'/static/models/runway-'+sheetFor(number)+'.glb?v='+version};
    },
    portrait(settings,patch=null) {
      if (!active) return;
      active.motion=settings.motion;
      active.frames=settings.motion===5?settings.gesture:null;
      active.emotes=settings.motion===5?settings.emotes:null;
      active.rig.select(reduced.matches?0:settings.motion||0,settings.gesture,active.emotes);
      skin(active,patch?.num===settings.model?patch:null);
      sculpt(active.mesh,settings);
      dressScan(active.mesh,settings);
      active.dynamics.capture();
      render();
    },
    fit(sizes) {
      if (!active) return;
      const {mesh} = active;
      const attr=mesh.geometry.attributes.position, base=mesh.userData.base;
      if (!mesh.userData.fitted && sizes.every(s=>!s)) return;
      mesh.userData.fitted=sizes.some(s=>s!==0);
      const blend=(y,at)=>Math.min(1,Math.max(0,(y-at)*18+.5));
      for (let k=0;k<attr.count;k++) {
        const y=base[3*k+1];
        const hem=blend(y,.5), ankle=blend(y,.09);
        const gain=sizes[0]*hem*(1-blend(y,.84))+sizes[1]*(ankle-hem)+sizes[2]*(1-ankle);
        attr.setY(k,y);
        attr.setX(k,base[3*k]*(1+gain));
        attr.setZ(k,base[3*k+2]*(1+gain));
      }
      attr.needsUpdate=true;
      active.dynamics.capture();
      render();
    }
  };
}


import { dispatch } from './dispatch.js';
import { DirectionalLight } from 'three';
export { AnimationMixer };
export function viewer(version, options) {
  return dispatch(version, options, legacyViewer,
    { Scene, PerspectiveCamera, WebGLRenderer, GLTFLoader, AnimationMixer, DirectionalLight });
}

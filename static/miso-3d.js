// Grab3D Maine Coon Cat (CC0 1.0) • https://grab3d.com/models/animals/maine-coon-cat/
// Orysa mobile mesh, baked coat atlas, original skin and five motion clips.
// One renderer moves between the room and care panel. The still is the same
// model, rendered locally for loading, context loss and devices without WebGL2.
export function mountMiso({room,portrait,dialog,home,hero,nap,tip,url,t}) {
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const canvas=document.createElement('canvas');
  const view=document.createElement('div');
  const poster=new Image();
  view.className='miso-view';
  poster.src=url('/static/miso.webp');
  poster.alt='';
  poster.draggable=false;
  view.append(poster);
  room.append(view);
  let live,raf=0,last=0,visible=false,detail=false,yaw=-.65,gesture=null;
  let sleeping=false,playing=false,pose='',entered=false,feedTime=0;
  let arrival=0,cuteTime=0,angle=yaw,zoom=0,resetPose;
  const clock=()=>performance.now()/1000;
  function wake() {
    sleeping=false;
    nap.setAttribute('aria-pressed','false');
    nap.textContent=t('Спати','Sleep');
  }
  function sleep() {
    if(playing)return;
    if(sleeping)wake();
    else {
      sleeping=true;
      nap.setAttribute('aria-pressed','true');
      nap.textContent=t('Розбудити','Wake up');
      cuteTime=feedTime=0;
    }
    render();
  }
  function pet() {
    if(!live||playing)return;
    if(sleeping)wake();
    else {
      cuteTime=clock()+6.3;
      clearTimeout(resetPose);
      resetPose=setTimeout(()=>render(),6350);
    }
    render();
  }
  function turn(delta) {
    yaw+=delta;
    angle=yaw;
    render();
  }
  portrait.onpointerdown=e=>{
    if(!live||playing||!e.isPrimary||e.button!==0)return;
    portrait.setPointerCapture(e.pointerId);
    gesture={start:e.clientX,x:e.clientX,moved:false};
  };
  portrait.onpointermove=e=>{
    if(!gesture||!portrait.hasPointerCapture(e.pointerId))return;
    if(Math.abs(gesture.start-e.clientX)>5)gesture.moved=true;
    if(gesture.moved)turn((e.clientX-gesture.x)*5.4/portrait.clientWidth);
    gesture.x=e.clientX;
  };
  portrait.onpointerup=e=>{
    if(gesture&&portrait.hasPointerCapture(e.pointerId)&&!gesture.moved)pet();
    gesture=null;
  };
  portrait.onlostpointercapture=()=>{gesture=null;};
  portrait.onkeydown=e=>{
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault();turn(e.key==='ArrowLeft'?-.4:.4);
    }
  };
  portrait.onclick=e=>{if(e.detail===0)pet();};
  nap.onclick=sleep;
  wake();

  function render(now=performance.now()) {
    if(!visible||!live)return;
    const {mixer,actions,cat,camera,renderer,scene,neck,fill}=live;
    const dt=Math.min(.09,Math.max(0,(now-last)/1000));
    last=now;
    const time=now/1000;
    if(detail||reduced.matches)arrival=0;
    const coming=arrival>time;
    const motion=coming?'walk':sleeping?'sleep':playing||cuteTime>time?'act-cute':'idle';
    const changed=pose!==motion;
    if(changed) {
      const prev=actions[pose],next=actions[motion];
      next.reset().play();
      if(prev&&!reduced.matches)prev.crossFadeTo(next,.28,false);
      else if(prev)prev.stop();
      pose=canvas.dataset.motion=motion;
    }
    const blend=reduced.matches?1:1-Math.exp(-9*dt);
    const lean=motion==='act-cute'?1:0;
    zoom+=(lean-zoom)*blend;
    const target=coming?-1.47:detail?yaw:-.68;
    angle+=Math.atan2(Math.sin(target-angle),Math.cos(target-angle))*blend;
    cat.rotation.y=angle;
    const offset=Math.max(0,arrival-time)*.86;
    cat.position.x=offset-Math.sin(angle)*.055;
    cat.position.y+=((sleeping?-.032:0)-cat.position.y)*blend;
    view.style.setProperty('--step',offset*76+'%');
    camera.position.set(0,.69+.16*zoom,2.12+.68*zoom);
    camera.lookAt(0,.371+.145*zoom,0);
    const light=hero.querySelector('.pm-set:not([hidden])')?.dataset.light;
    fill.color.setHex(detail?0xfff6ec:light==='0'?0xdfeeff:light==='2'?0xffc7e7:0xffe0c0);
    if(reduced.matches) {
      if(changed)mixer.setTime(lean?1.3:.28);
    } else mixer.update(dt);
    // Apply a brief feeding nod over the animated neck and restore it
    // immediately, so no rotations accumulate across skin updates.
    const nod=feedTime-time;
    if(nod>0&&nod<1.8&&!reduced.matches) {
      live.rest.copy(neck.quaternion);
      neck.rotateX(.38*Math.sin(nod*Math.PI/1.8));
    }
    renderer.render(scene,camera);
    if(nod>0&&nod<1.8&&!reduced.matches)neck.quaternion.copy(live.rest);
  }
  function frame(now) {
    raf=0;
    if(!visible||reduced.matches||!live)return;
    if(now-last>=1000/(detail?30:arrival>clock()?24:14)-1)render(now);
    raf=requestAnimationFrame(frame);
  }
  function refresh() {
    detail=dialog.open&&!home.hidden;
    if(!detail) {
      clearTimeout(resetPose);
      nap.disabled=false;
      gesture=null;
      playing=false;
      cuteTime=0;
      yaw=-.65;
    }
    const host=detail?portrait:room;
    if(view.parentNode!==host)host.append(view);
    visible=!document.hidden&&location.hash==='#world-room'&&host.clientWidth>0&&
      (detail||!document.querySelector('dialog[open]'));
    if(raf)cancelAnimationFrame(raf);
    raf=0;
    if(!live||!visible)return;
    if(!entered) {
      entered=true;
      if(!detail&&!reduced.matches){arrival=clock()+1.26;angle=-1.47;}
    }
    const width=Math.min(detail?560:330,Math.round(host.clientWidth*Math.min(devicePixelRatio,2)));
    if(width!==canvas.width)live.renderer.setSize(width,Math.round(width*.8),false);
    render();
    if(!reduced.matches)raf=requestAnimationFrame(frame);
  }
  function fallback() {
    if(raf)cancelAnimationFrame(raf);
    live?.renderer.dispose();
    live=null;
    canvas.remove();
    view.classList.remove('live');
    nap.hidden=true;
    portrait.disabled=true;
    tip.textContent=t('Фото 3D-моделі','3D model preview');
  }
  async function init() {
    const context=canvas.getContext('webgl2',{alpha:true,antialias:true});
    if(!context)return fallback();
    const [api,response]=await Promise.all([import(url('/static/runway-3d.js')),
      fetch(url('/static/models/miso-maine-coon.glb'))]);
    if(!response.ok)throw Error('Miso');
    const {scene:cat,animations}=await new api.GLTFLoader().parseAsync(await response.arrayBuffer(),'');
    const mixer=new api.AnimationMixer(cat);
    const actions=Object.fromEntries(animations.map(clip=>[clip.name,mixer.clipAction(clip)]));
    const scene=new api.Scene(),camera=new api.PerspectiveCamera(25.5,1.25,.1,10);
    const renderer=new api.WebGLRenderer({canvas,context,alpha:true,antialias:true});
    const neck=cat.getObjectByName('neck2');
    scene.add(cat);
    function light(x,y,z,color,intensity) {
      const source=new api.DirectionalLight(color,intensity);
      source.position.set(x,y,z);
      scene.add(source);
      return source;
    }
    light(-3,5,4,0xfff4e4,2.46);
    const fill=light(4,1,3,0xfff6ec,1.48);
    light(-1,3,-5,0xffe8c8,2.2);
    light(0,-4,0,0xffeedc,1.03);
    live={cat,camera,renderer,scene,actions,mixer,neck,rest:neck.quaternion.clone(),fill};
    view.append(canvas);
    canvas.addEventListener('webglcontextlost',fallback,{once:true});
    nap.hidden=false;
    portrait.disabled=false;
    tip.textContent=t('Мейн-кун · проведи, щоб обернути','Maine Coon · swipe to rotate');
    refresh();
    view.classList.add('live');
  }
  new ResizeObserver(refresh).observe(view);
  new MutationObserver(refresh).observe(document.body,{subtree:true,attributes:true,attributeFilter:['open']});
  document.addEventListener('visibilitychange',refresh);
  window.addEventListener('pageshow',refresh);
  window.addEventListener('hashchange',refresh);
  reduced.addEventListener('change',refresh);
  init().catch(fallback);
  return {
    refresh,
    feed(){wake();feedTime=clock()+1.8;cuteTime=0;render();},
    play(active,side=0){
      playing=active;
      nap.disabled=active;
      if(active){wake();cuteTime=feedTime=0;yaw=side*.72;}
      else {yaw=-.65;cuteTime=0;}
      render();
    }
  };
}

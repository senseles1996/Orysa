// Grab3D Maine Coon Cat (CC0 1.0) • https://grab3d.com/models/animals/maine-coon-cat/
// Orysa mobile mesh, baked coat atlas, original skin and five motion clips.
// One renderer moves between the room and care panel. The still is the same
// model, rendered locally for loading, context loss and devices without WebGL2.
// A transient overlay on top of the active idle cycle. The renderer calls
// restore after every frame, including the CPU path. Never move the feet.
function ease(x) {
  x=Math.max(0,Math.min(1,x));
  return x*x*(3-2*x);
}
function beckon(start) {
  const names=['Spine','Chest','Neck','Head','Shoulder_L','Elbow_L','Wrist_L'];
  let rig,links;
  return {
    apply(actor) {
      if(rig!==actor.root){
        rig=actor.root;
        const prefix='L'+rig.name.slice(4)+'_';
        links=names.map(name=>{
          const bone=rig.getObjectByName(prefix+name);
          return bone&&{bone,saved:bone.quaternion.clone()};
        });
      }
      for(const link of links)if(link)link.saved.copy(link.bone.quaternion);
      const s=performance.now()/1000-start;
      const focus=ease(s/.64)*ease((5.2-s)/1.0);
      const bend=ease((s-.18)/.85)*ease((4.7-s)/1.06);
      const arm=ease((s-.24)/.64)*ease((2.55-s)/.72);
      const curl=arm*(.5-.5*Math.cos((s-.8)*8.2));
      const nod=ease((s-2.1)/.42)*ease((3.06-s)/.54);
      const [spine,chest,neck,head,shoulder,elbow,wrist]=links;
      spine?.bone.rotateX(.085*bend);
      chest?.bone.rotateX(.12*bend);
      chest?.bone.rotateY(.095*bend);
      neck?.bone.rotateX(.20*focus);
      head?.bone.rotateX(.27*focus+.105*nod);
      head?.bone.rotateY(.25*focus);
      shoulder?.bone.rotateZ(.18*arm);
      shoulder?.bone.rotateX(-.26*arm);
      elbow?.bone.rotateX(-.61*arm-.28*curl);
      wrist?.bone.rotateX(-.32*curl);
    },
    restore() {
      for(const link of links)if(link)link.bone.quaternion.copy(link.saved);
    }
  };
}

// Tint the lit coat in the existing material pass. Miso's fur texture,
// highlights and normal detail stay visible. No new texture or postprocess.
function coatMaterial(cat,renderer) {
  const style={value:0},phase={value:0};
  cat.traverse(obj=>{
    if(!obj.isMesh||!obj.material.map)return;
    obj.material.map.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());
    obj.material.onBeforeCompile=shader=>{
      shader.uniforms.uCoat=style;
      shader.uniforms.uWave=phase;
      shader.vertexShader='varying vec3 vFur;\n'+shader.vertexShader
        .replace('#include <project_vertex>', 'vFur=position;\n#include <project_vertex>');
      shader.fragmentShader='varying vec3 vFur; uniform float uCoat; uniform float uWave;\n'+shader.fragmentShader
        .replace('#include <color_fragment>',`#include <color_fragment>
          // Keep individual light and dark tufts visible at phone scale.
          diffuseColor.rgb=max(vec3(0.),diffuseColor.rgb*1.085-.009);
          float fur=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
          float bib=smoothstep(.38,.82,fur);
          float stripe=smoothstep(.022,.29,fur);
          if(uCoat==1.) diffuseColor.rgb=fur*mix(vec3(1.75,.53,.13),vec3(1.14,.98,.78),bib);
          if(uCoat==2.) diffuseColor.rgb=fur*mix(vec3(.47,.62,.82),vec3(1.04,1.10,1.16),stripe);
          if(uCoat==4.) diffuseColor.rgb=fur*mix(vec3(.42,.23,.22),vec3(1.19,.81,.60),stripe);
          if(uCoat==5.) diffuseColor.rgb=fur*mix(vec3(.40,.24,.80),vec3(.74,1.18,1.22),stripe);
          if(uCoat==6.) diffuseColor.rgb=fur*mix(vec3(.08,.43,.54),vec3(.77,1.31,1.14),stripe);
          if(uCoat==7.) diffuseColor.rgb=fur*mix(vec3(.93,.10,.18),vec3(1.7,.64,.22),stripe);
          if(uCoat==8.) diffuseColor.rgb=fur*mix(vec3(.23,.12,.58),vec3(.81,.56,1.36),stripe);
          if(uCoat==9.) diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.12,.74,.49),vec3(fur)*vec3(1.06,.95,.84),bib);
          float face=smoothstep(.412,.536,vFur.y)*smoothstep(.23,.39,vFur.z);
          if(uCoat==3.) diffuseColor.rgb=mix(fur*mix(vec3(.24,.17,.43),vec3(.89,.83,.99),bib),diffuseColor.rgb,face*.84);`)
        .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          float edge=1.-abs(dot(normal,normalize(vViewPosition)));
          float silk=edge*edge*(.018+.115*fur);
          if(uCoat!=3.)totalEmissiveRadiance+=vec3(1.,.87,.72)*silk;
          if(uCoat==5.)totalEmissiveRadiance+=vec3(.39,.81,1.)*edge*edge*.15;
          if(uCoat>=6.&&uCoat<=8.){
            float arc=sin(vFur.y*14.+vFur.x*5.+vFur.z*8.-uWave*.76);
            float glint=pow(.5+.5*arc,6.)*(.2+.8*stripe);
            vec3 shine=uCoat==6.?vec3(.05,.98,.92):uCoat==7.?vec3(1.,.46,.04):vec3(.76,.24,1.);
            totalEmissiveRadiance+=shine*(edge*edge*.17+glint*.12);
            if(uCoat==8.)totalEmissiveRadiance+=vec3(.24,.78,.99)*pow(.5+.5*sin(51.*vFur.x+32.*vFur.y+uWave),22.)*stripe*.31;
          }
          if(uCoat==3.){
            float flow=uWave*1.35+vFur.z*7.8+sin(vFur.y*15.+vFur.x*11.-uWave*.44);
            float band=.5+.5*sin(flow);
            vec3 ribbons=mix(vec3(.19,.045,.82),vec3(.016,.99,.78),band);
            ribbons=mix(ribbons,vec3(1.,.15,.56),.92*pow(.5+.5*cos(flow*1.5+uWave*.36),3.));
            float thread=pow(.5+.5*sin(flow*2.+.7),10.);
            float pulse=pow(.5+.5*cos(6.6*(.45-vFur.z)-uWave*1.35),7.);
            totalEmissiveRadiance+=ribbons*(1.-face*.93)*(.022+.51*fur+.36*edge*edge+.25*thread*stripe+pulse*.53*stripe);
          }
          if(uCoat==9.){
            float spark=pow(.5+.5*sin(83.*vFur.z+32.*vFur.y-uWave*1.42),9.);
            totalEmissiveRadiance+=vec3(1.,.42,.035)*spark*stripe*(.12+.39*(1.-smoothstep(-.26,.05,vFur.z)));
          }`);
    };
  });
  return {style,phase};
}

// These three meshes are authored in the bind space of the mobile Maine Coon.
// Reuse the skin, bone transforms and webgl context, including in the games.
async function fitGear(api,cat,url){
  let skin;
  cat.traverse(o=>{if(o.isSkinnedMesh)skin=o;});
  if(!skin)throw Error('missing skin');
  const res=await fetch(url('/static/miso-gear.glb'));
  if(!res.ok)throw Error('missing gear');
  const bundle=await new api.GLTFLoader().parseAsync(await res.arrayBuffer(),'');
  const outfits=new Map();
  bundle.scene.traverse(o=>{
    if(!o.isMesh)return;
    const geo=o.geometry;
    geo.computeVertexNormals();
    const material=o.material.clone();
    const piece=new skin.constructor(geo,material);
    piece.bind(skin.skeleton,skin.bindMatrix);
    piece.visible=false;
    piece.frustumCulled=false;
    piece.name='miso-'+o.name;
    const pulse={value:0};
    material.onBeforeCompile=shader=>{
      shader.uniforms.uSpark=pulse;
      shader.vertexShader='varying vec3 vPiece;\n'+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nvPiece=position;');
      shader.fragmentShader='varying vec3 vPiece;uniform float uSpark;\n'+shader.fragmentShader
        .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          float jewel=smoothstep(.486,.504,vPiece.z);
          totalEmissiveRadiance+=diffuseColor.rgb*(.11+jewel*(.18+uSpark*.69));
          totalEmissiveRadiance+=vec3(.25,.27,.32)*jewel*pow(.5+.5*sin(115.*vPiece.x-70.*vPiece.y+uSpark*7.),12.);`);
    };
    skin.parent.add(piece);
    outfits.set(o.name,{piece,pulse});
  });
  return outfits;
}

export function mountMiso({room,portrait,dialog,home,hero,nap,tip,reply,url,t}) {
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
  let closeUp=false,sleeping=false,playing=false,pose='',entered=false,feedTime=0;
  let arrival=0,cuteTime=0,angle=yaw,zoom=0,resetPose;
  const clock=()=>performance.now()/1000;
  let greeting=null,coat=0,game=null,inFrame=true;
  const chase={speed:0,jump:0,hit:0,paused:false,progress:0,look:0,riding:false};
  let outfit='natural',fitting=false;
  const motes=document.createElement('span');
  motes.className='pet-motes';
  motes.setAttribute('aria-hidden','true');
  view.append(motes);
  function dress(key){
    outfit=key;
    view.dataset.outfit=outfit;
    const count=key==='lantern'?7:key==='aurora'?12:0;
    if(motes.childElementCount!==count){
      motes.replaceChildren();
      for(let i=0;i<count;i++){
        const dot=document.createElement('i');
        dot.style.left=8+(i*43+5)%83+'%';
        dot.style.top=9+(i*29+12)%66+'%';
        dot.style.animationDelay=-i*1.23+'s';
        motes.append(dot);
      }
    }
    if(!live){
      const file=key==='natural'?'miso':'miso-'+key;
      const src=url('/static/'+file+'.webp');
      if(poster.getAttribute('src')!==src)poster.src=src;
      return;
    }
    if(live.gear){
      for(const [k,{piece}] of live.gear)piece.visible=k===key;
      view.dataset.gear=live.gear.has(key)?key:'';
    }else if(['moon','lantern','aurora'].includes(key)&&!live.loading){
      const actor=live;
      actor.loading=true;
      fitGear(actor.api,actor.cat,url).then(gear=>{
        if(live!==actor)return;
        actor.gear=gear;
        dress(outfit);
        render();
      }).catch(()=>{actor.loading=false;view.dataset.gear='unavailable';});
    }
  }
  function stopCall() {
    if(!greeting)return;
    const old=greeting;
    greeting=null;
    clearTimeout(old.timer);
    old.actor?.releaseMiso?.(old.layer);
    room.style.translate='';
    delete room.dataset.greeting;
    room.removeAttribute('aria-description');
    reply.textContent='';
  }
  function call(days) {
    stopCall();
    // A call can follow a dialog close or rotation before IntersectionObserver
    // reports the current floor bounds. Check once here, never per frame.
    const bounds=room.getBoundingClientRect();
    inFrame=bounds.bottom>0&&bounds.top<innerHeight&&bounds.right>0&&bounds.left<innerWidth;
    refresh();
    if(!visible||detail)return;
    wake();
    arrival=0;
    const actor=hero.closest('#world-room')?.roomActor;
    const start=clock();
    const layer=beckon(start);
    const shared=actor?.callMiso?.(layer);
    const move=live&&!reduced.matches;
    const message=days>=7?t('Місо муркоче поруч','Miso purrs beside you'):
      t('Місо відгукнувся','Miso answers you');
    room.dataset.greeting=shared?'together':'miso';
    room.setAttribute('aria-description',message);
    reply.textContent=message;
    greeting={start,layer,actor,days,timer:setTimeout(stopCall,move||shared?5300:2400)};
    render();
  }
  function wake() {
    sleeping=false;
    nap.setAttribute('aria-pressed','false');
    nap.textContent=t('Спати','Sleep');
  }
  function setSleep(on) {
    if(playing||sleeping===on)return;
    if(!on)wake();
    else {
      sleeping=true;
      nap.setAttribute('aria-pressed','true');
      nap.textContent=t('Розбудити','Wake up');
      cuteTime=feedTime=0;
    }
    render();
  }
  function pet() {
    if(!live||playing||sleeping||closeUp)return;
    cuteTime=clock()+6.3;
    clearTimeout(resetPose);
    resetPose=setTimeout(()=>render(),6350);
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
  wake();

  function render(now=performance.now()) {
    if(!visible||!live)return;
    const {mixer,actions,cat,camera,renderer,scene,neck,fill}=live;
    const dt=Math.min(.09,Math.max(0,(now-last)/1000));
    last=now;
    const time=now/1000;
    if(detail||reduced.matches)arrival=0;
    const s=greeting?time-greeting.start:-1;
    const approach=s>=.52&&s<1.23;
    const retreat=s>=3.83&&s<4.54;
    const together=ease((s-.52)/.71)*ease((4.54-s)/.71);
    const coming=arrival>time;
    if(greeting&&!reduced.matches){
      room.style.translate=(-15*together)+'% 0';
    }
    live.coat.phase.value=reduced.matches?0:time*1.55;
    live.coat.style.value=coat;
    const gear=live.gear?.get(outfit);
    if(gear)gear.pulse.value=reduced.matches ? .34 : .5+.5*Math.cos(time*2.0944);
    const walking=game&&!chase.riding&&Math.abs(chase.speed)>.04;
    const sprint=game&&(chase.jump>0||Math.abs(chase.speed)>(pose==='run'?.45:.78));
    const motion=game?(sprint?'run':walking?'walk':'idle'):coming||approach||retreat?'walk':sleeping?'sleep':playing||cuteTime>time?'act-cute':'idle';
    const changed=pose!==motion;
    if(changed) {
      const prev=actions[pose],next=actions[motion];
      next.reset().play();
      if(prev&&!reduced.matches)prev.crossFadeTo(next,game?.13:.28,false);
      else if(prev)prev.stop();
      pose=canvas.dataset.motion=motion;
    }
    const blend=reduced.matches?1:1-Math.exp(-9*dt);
    const lean=motion==='act-cute'?1:0;
    zoom+=(lean-zoom)*blend;
    const target=game&&chase.riding?Math.PI-.29*chase.look:game?(walking?Math.sign(chase.speed)*1.15:(chase.look||-1)*.68):coming||approach?-1.42:detail?yaw:
      s>3.42&&s<4.54?1.34:-.68-.31*together;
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
    } else {
      // One gathered-to-extended stride through the airborne part of the leap.
      if(game&&chase.jump>0){
        actions.run.time=.035+.28*chase.progress;
        mixer.update(dt*.15);
      }else mixer.update(dt*(walking&&!sprint?1.45:1));
    }
    // Apply a brief feeding nod over the animated neck and restore it
    // immediately, so no rotations accumulate across skin updates.
    const nod=feedTime-time;
    const responding=together>0&&!reduced.matches;
    if(responding){
      live.rest.copy(neck.quaternion);
      const purr=greeting.days>=7?.048*Math.sin(s*11):0;
      neck.rotateX(-together*(.42+purr));
      neck.rotateZ(.17*together*Math.sin(s*3));
    }else if(nod>0&&nod<1.8&&!reduced.matches) {
      live.rest.copy(neck.quaternion);
      neck.rotateX(.38*Math.sin(nod*Math.PI/1.8));
    }
    if(!reduced.matches&&!sleeping) {
      for(const part of live.parts)part.rest.copy(part.bone.quaternion);
      const flick=Math.pow(Math.max(0,Math.cos(time*1.18)),36)*Math.sin(23*time);
      const [left,right,tail,tip]=live.parts;
      if(game){
        live.rest.copy(neck.quaternion);
        neck.rotateX(-.34*chase.jump-.22*chase.hit);
        tail.bone.rotateX(-.31*chase.jump);
      }
      left.bone.rotateZ(.17*flick);
      right.bone.rotateZ(-.10*flick-.065*Math.sin(time*2.1)*lean);
      tail.bone.rotateY((.09+.08*lean)*Math.sin(2.35*time));
      tip.bone.rotateY((.16+.12*lean)*Math.sin(2.35*time-.7));
    }
    if(closeUp&&detail&&!playing&&!game) {
      const p=live.head.getWorldPosition(live.focus);
      camera.position.set(p.x,p.y+.12,p.z+.94);
      camera.lookAt(p.x,p.y-.014,p.z);
    }
    renderer.render(scene,camera);
    if(!reduced.matches&&!sleeping)for(const part of live.parts)part.bone.quaternion.copy(part.rest);
    if((game&&!reduced.matches)||responding||(nod>0&&nod<1.8&&!reduced.matches))neck.quaternion.copy(live.rest);
  }
  // Downshift after repeated missed frames. Keep the mesh and fur atlas
  // intact, and avoid allocating a second render surface on weaker phones.
  let slow=0,leanMode=false;
  function resizeCanvas() {
    const host=game||(detail?portrait:room);
    const cap=leanMode?(detail?384:256):(detail?600:448);
    const width=Math.min(cap,Math.round(host.clientWidth*Math.min(devicePixelRatio,leanMode?1.5:2)));
    if(width!==canvas.width)live.renderer.setSize(width,Math.round(width*.8),false);
  }
  function frame(now) {
    raf=0;
    if(!visible||reduced.matches||!live)return;
    if(!leanMode){
      slow=now-last>145?slow+1:Math.max(0,slow-1);
      if(slow>=6){leanMode=true;resizeCanvas();}
    }
    const active=game||greeting||arrival>now/1000;
    const fps=leanMode?(detail||active?18:9):detail?30:active?24:sleeping?8:14;
    if(now-last>=1000/fps-1)render(now);
    raf=requestAnimationFrame(frame);
  }
  function refresh() {
    detail=dialog.open&&(!home.hidden||fitting);
    if(!detail) {
      clearTimeout(resetPose);
      nap.disabled=false;
      gesture=null;
      playing=false;
      cuteTime=0;
      yaw=-.65;
    }
    const host=game||(detail?portrait:room);
    if(view.parentNode!==host)host.append(view);
    visible=!document.hidden&&(detail||inFrame)&&host.clientWidth>0&&
      (detail||!document.querySelector('dialog[open]'));
    if(!visible||detail)stopCall();
    if(raf)cancelAnimationFrame(raf);
    raf=0;
    if(!live||!visible)return;
    if(!entered) {
      entered=true;
      if(!detail&&!sleeping&&!reduced.matches){arrival=clock()+1.26;angle=-1.47;}
    }
    resizeCanvas();
    render();
    if(!reduced.matches&&!(game&&chase.paused))raf=requestAnimationFrame(frame);
  }
  function fallback() {
    stopCall();
    if(raf)cancelAnimationFrame(raf);
    live?.renderer.dispose();
    live=null;
    canvas.remove();
    view.classList.remove('live');
    dress(outfit);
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
    const parts=['earL','earR','tail2','tail3'].map(name=>{
      const bone=cat.getObjectByName(name);
      return {bone,rest:bone.quaternion.clone()};
    });
    live={api,cat,camera,renderer,scene,actions,mixer,neck,parts,head:cat.getObjectByName('head'),
      focus:cat.position.clone(),coat:coatMaterial(cat,renderer),rest:neck.quaternion.clone(),fill};
    view.append(canvas);
    dress(outfit);
    canvas.addEventListener('webglcontextlost',fallback,{once:true});
    portrait.disabled=false;
    tip.textContent=t('Мейн-кун · проведи, щоб обернути','Maine Coon · swipe to rotate');
    refresh();
    view.classList.add('live');
  }
  new ResizeObserver(refresh).observe(view);
  new IntersectionObserver(([entry])=>{
    inFrame=entry.isIntersecting;
    if(!detail)refresh();
  }).observe(room);
  new MutationObserver(refresh).observe(document.body,{subtree:true,attributes:true,attributeFilter:['open']});
  document.addEventListener('visibilitychange',refresh);
  window.addEventListener('pageshow',refresh);
  window.addEventListener('hashchange',refresh);
  reduced.addEventListener('change',()=>{stopCall();refresh();});
  init().catch(fallback);
  return {
    refresh,call,setSleep,
    player:{
      id:'miso',name:t('Місо','Miso'),anchor:.757,legacyKeys:{meadow:'orysa:meadow:v1:'},
      width:'var(--miso-size)',aspect:1.25,
      mount(host){
        game=host;
        chase.speed=chase.jump=chase.hit=chase.look=0;
        chase.paused=false;
        cuteTime=feedTime=arrival=0;
        refresh();
      },
      pose({speed,jump,hit,paused,progress,look,riding}){
        const update=chase.riding!==riding||chase.look!==look;
        chase.riding=riding;
        chase.look=look;
        chase.progress=progress;
        chase.speed=speed;
        chase.jump=jump;
        chase.hit=hit;
        if(chase.paused!==paused){chase.paused=paused;refresh();}
        if(reduced.matches&&game&&(update||(!riding&&Math.sign(Math.abs(speed)>.04?speed:look||-1)!==Math.sign(angle))))render();
      }
    },
    inspect(on){
      closeUp=on;
      if(on)cuteTime=0;
      yaw=angle=on?-.12:-.65;
      render();
    },
    fitting(on){
      fitting=on;
      refresh();
    },
    coat(index,key='natural'){
      coat=index;
      dress(key);
      view.dataset.coat=String(index);
      render();
    },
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

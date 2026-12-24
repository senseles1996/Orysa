// Three skinned portraits. Reuse the runway's Three instance and one drawing
// surface per viewer. The rig, facial shapes and motion live inside each GLB.
const actors = {
  15: ['marta', 1.7483], 16: ['solomiia', 1.777], 17: ['denys', 1.836]
};
const colors = {
  tone: [0, 0x201f25, 0x545663, 0xb7a7ce, 0xe9e0d6, 0x7c2540, 0x187671],
  hair: [0, 0x292324, 0x9c5031, 0xd4b07a, 0x613248],
  upper: [0, 0x42414a, 0x364879, 0x706e43],
  lower: [0, 0x42414a, 0x364879, 0x706e43]
};
const bound = (n,limit=1) => Math.max(-limit,Math.min(limit,Number(n)||0));
const smooth = x => {x=Math.max(0,Math.min(x,1));return x*x*(3-2*x);};
const backAndForth = (time,a,b) => b-Math.abs(time%(2*(b-a))-(b-a));
const expressions = ['jawOpen','mouthSmileLeft','mouthSmileRight','browInnerUp','eyeBlinkLeft','eyeBlinkRight'];

function sample(data, phase, stride, channel) {
  if(data?.length!==stride*24 || phase>=3.46)return 0;
  const p=Math.min(23,phase*8), i=Math.floor(p);
  const at=k => bound(data[Math.min(k,23)*stride+channel]/100);
  return (at(i)+(at(i+1)-at(i))*(p-i))*smooth(phase/.25)*smooth((3.46-phase)/.59);
}

// Tint the fabric after reading its albedo, leaving normal maps and highlights
// untouched. Zero selects the original texture with no colour conversion.
function fabric(mat,slot) {
  const tint={value:mat.color.clone()}, mix={value:0};
  mat.onBeforeCompile=shader=>{
    shader.uniforms.orysaTint=tint;
    shader.uniforms.orysaMix=mix;
    shader.fragmentShader='uniform vec3 orysaTint;\nuniform float orysaMix;\n'+
      shader.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n'+
        'float weave = dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));\n'+
        'diffuseColor.rgb = mix(diffuseColor.rgb,orysaTint*(.23+1.27*sqrt(weave)),orysaMix);');
  };
  return settings=>{
    const swatch=slot==='shirt' ? colors.upper[settings.upper]||colors.tone[settings.tone]||0 :
      colors[slot][settings[slot]]||0;
    mix.value=swatch ? (slot==='hair' ? .72 : .94) : 0;
    if(swatch)tint.value.setHex(swatch);
  };
}

function free(root) {
  const objects=new Set(), bitmaps=new Set();
  root.traverse(n=>{
    if(!n.isMesh)return;
    objects.add(n.geometry);
    if(n.skeleton)objects.add(n.skeleton);
    for(const m of [].concat(n.material)){
      objects.add(m);
      for(const t of Object.values(m))if(t?.isTexture){objects.add(t);bitmaps.add(t.image);}
    }
  });
  objects.forEach(o=>o.dispose());
  bitmaps.forEach(image=>image?.close?.());
}

// The 468 reference positions in face-atlas.json were detected on neutral,
// unskinned heads, rendered front-on in an 800px square covering 30 cm.
// Bind the local photo in those same coordinates before any morph or skinning.
// A second UV channel preserves the original brows, eyes and animated jaw.
function faceLayer(mesh,id){
  const mat=mesh.material, geometry=mesh.geometry, pos=geometry.attributes.position;
  const centre=id===17?1.65:1.60;
  const source={value:null};
  let current=null;
  mat.customProgramCacheKey=()=>source.value?'portrait-face-v1':'portrait-base-v1';
  mat.onBeforeCompile=shader=>{
    if(!source.value)return;
    shader.uniforms.localFace=source;
    shader.vertexShader='attribute vec3 scanCoords;\nvarying vec3 scanPoint;\n'+
      shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nscanPoint = scanCoords;');
    shader.fragmentShader='uniform sampler2D localFace;\nvarying vec3 scanPoint;\n'+
      shader.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n'+
        'vec4 localSkin=texture2D(localFace,scanPoint.xy);\n'+
        'vec3 localMean=texture2D(localFace,scanPoint.xy,4.0).rgb;\n'+
        'vec3 micro=clamp((localSkin.rgb+.045)/(localMean+.045),.35,1.90);\n'+
        'vec3 fitted=mix(diffuseColor.rgb*micro,localSkin.rgb,.29);\n'+
        'vec2 edge=min(scanPoint.xy,1.0-scanPoint.xy);\n'+
        'float mask=smoothstep(.0,.20,edge.x)*smoothstep(.0,.18,edge.y);\n'+
        'diffuseColor.rgb=mix(diffuseColor.rgb,fitted,localSkin.a*scanPoint.z*mask*.87);');
  };
  return patch=>{
    if(patch?.num!==id)patch=null;
    if(patch===current)return;
    current=patch;
    source.value?.dispose();
    source.value=null;
    if(patch?.image){
      const attribute=pos.clone();
      const scale=512/Math.max(patch.w,patch.h);
      for(let i=0;i<pos.count;i++){
        const x=(.5+pos.getX(i)/.3)*800, y=(.5+(centre-pos.getY(i))/.3)*800;
        const u=(x-patch.x)*scale/patch.image.width, v=(y-patch.y)*scale/patch.image.height;
        const front=smooth((pos.getZ(i)-.028)/.048);
        attribute.setXYZ(i,u,v,u>0&&u<1&&v>0&&v<1?front:0);
      }
      if(geometry.hasAttribute('scanCoords'))geometry.attributes.scanCoords.copyArray(attribute.array);
      else geometry.setAttribute('scanCoords',attribute);
      geometry.attributes.scanCoords.needsUpdate=true;
      const texture=new mat.map.constructor(patch.image);
      texture.flipY=false;
      texture.colorSpace=mat.map.colorSpace;
      texture.needsUpdate=true;
      source.value=texture;
    }
    mat.needsUpdate=true;
  };
}

function prepare(engine, asset, id) {
  let face;
  const root=asset.scene, clip=asset.animations[0], mixer=new engine.AnimationMixer(root);
  const bones={}, faces=[], dyes=[], cuts=[];
  const height=actors[id][1], scale=.966/height;
  root.scale.setScalar(scale);
  root.position.y=.015;
  root.traverse(n=>{
    if(n.isBone)bones[n.name]=n;
    if(!n.isMesh)return;
    n.frustumCulled=false;
    if(n.morphTargetInfluences)faces.push(n);
    const mat=n.material, name=mat.name;
    if(name==='AvatarHead')face=faceLayer(n,id);
    if(/^(haircut|Honey|Brown|Biscuit)/i.test(name))dyes.push(fabric(mat,'hair'));
    if(/^Orysa_(Oxblood|Welt)/.test(name))dyes.push(fabric(mat,'tone'));
    if(name==='outfit_top')dyes.push(fabric(mat,id===15?'upper':'shirt'));
    if(name==='outfit_bottom')dyes.push(fabric(mat,'lower'));
    const slot=name==='AvatarHead'?-1:/^(Orysa_(Oxblood|Welt|Brass)|outfit_top)/.test(name)?0:
      name==='outfit_bottom'?1:name==='outfit_shoes'?2:null;
    if(slot===null)return;
    const pos=n.geometry.getAttribute('position');
    let original,previous=0;
    cuts.push((jaw,sizes)=>{
      const k=slot<0?jaw:bound(sizes[slot],.12);
      if(k===previous)return;
      previous=k;
      if(!original)original=pos.clone();
      for(let i=0;i<pos.count;i++){
        const x=original.getX(i), y=original.getY(i)/height, z=original.getZ(i);
        if(slot<0){
          const w=smooth((y-.828)/.036)*smooth((.918-y)/.034);
          pos.setX(i,x*(1+w*.095*k));
        }else{
          // Keep seams and shoe centres stable. Never accumulate adjustments.
          const centre=slot===2?Math.sign(x)*.082:0;
          const amount=slot===0?k*.46:slot===1?k*.32:k*.35;
          pos.setX(i,x+(x-centre)*amount);
          pos.setZ(i,z*(1+amount));
        }
      }
      pos.needsUpdate=true;
    });
  });
  const action=mixer.clipAction(clip);
  action.play();
  // Fade excerpts into the first dressed pose, never the arms-out bind pose.
  const neutral=mixer.clipAction(clip.clone());
  neutral.paused=true;
  neutral.setEffectiveWeight(0).play();
  const rest=[bones.Head,bones.LeftEye,bones.RightEye,bones.Spine2];
  const rotations=rest.map(b=>b.quaternion.clone());
  const weights=faces.map(m=>m.morphTargetInfluences.slice());
  const shape=(key,value)=>{
    for(const m of faces){
      const i=m.morphTargetDictionary[key];
      if(i!=null)m.morphTargetInfluences[i]=Math.max(m.morphTargetInfluences[i],bound(value));
    }
  };
  let settings={},sizes=[],time=0,motion=0;
  function dress(){
    const body=1+.09*bound(settings.body/10);
    root.scale.x=scale*body;
    bones.Head.scale.x=(1+.065*bound(settings.face/10))/body;
    const jaw=bound(settings.jaw/10);
    dyes.forEach(fn=>fn(settings));
    cuts.forEach(fn=>fn(jaw,sizes));
  }
  function play(key){
    if(motion!==key){time=0;motion=key;}
  }
  function tick(dt,turn,gaze,reaction){
    time+=dt;
    root.rotation.y=turn;
    // Restore unmodified bone and shape values even when a paused mixer
    // skips writing an unchanged track on a drag or a lighting change.
    rest.forEach((b,i)=>b.quaternion.copy(rotations[i]));
    faces.forEach((f,i)=>{for(let j=0;j<weights[i].length;j++)f.morphTargetInfluences[j]=weights[i][j];});
    let t=time%clip.duration,weight=1;
    if(motion===1)t=backAndForth(time,9.36,11.92);
    if(motion===2)t=.12;
    if([3,4,5].includes(motion))t=backAndForth(time,0,2.5);
    if([6,7,10,11].includes(motion)){
      const [from,to]=motion===7?[2.4,5.63]:motion===11?[0,9.39]:[5.55,9.39];
      const local=time%(to-from+.45);
      t=Math.min(to,from+local);
      weight=smooth(local/.38)*smooth((to-t)/.42);
    }
    action.setEffectiveWeight(weight);
    neutral.setEffectiveWeight(1-weight);
    mixer.setTime(t);
    rest.forEach((b,i)=>rotations[i].copy(b.quaternion));
    faces.forEach((f,i)=>{for(let j=0;j<weights[i].length;j++)weights[i][j]=f.morphTargetInfluences[j];});
    const phase=time%4.35;
    const move=k=>motion===5?sample(settings.gesture,phase,4,k):0;
    const glance=motion===4 ? .37*Math.sin(time*1.26):0;
    const nod=motion===3 ? .24*Math.sin(phase*6.2)*smooth((1.75-phase)/.6):0;
    const look=gaze*.13+reaction*.15;
    bones.Head.rotateY(look+glance+.43*move(0));
    bones.Head.rotateX(nod+.237*move(1));
    bones.Head.rotateZ(.27*move(2));
    bones.Spine2.rotateZ(.112*move(3));
    for(const eye of [bones.LeftEye,bones.RightEye])eye.rotateY(look*.7+glance*.3);
    if(motion===5)expressions.forEach((key,i)=>shape(key,sample(settings.emotes,phase,6,i)));
    if(reaction)for(const side of ['Left','Right'])shape('mouthSmile'+side,Math.abs(reaction)*.65);
  }
  return {root,bones,id,tick,play,
    portrait(draft,patch){face?.(patch);settings={...draft};play(Number(draft.motion)||0);dress();},
    fit(values){sizes=values||[];dress();},
    get moving(){return motion!==2;},
    close(){face?.(null);mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();free(root);}
  };
}

export function portraitPlayer(engine,version,{preview=false,wide=false,onLandmarks}={}) {
  const canvas=document.createElement('canvas');
  canvas.setAttribute('aria-hidden','true');
  if(wide)canvas.classList.add('studio-action');
  const context=canvas.getContext('webgl2',{alpha:true,antialias:true});
  const renderer=context && new engine.WebGLRenderer({canvas,context,alpha:true,antialias:true});
  const scene=new engine.Scene(), camera=new engine.PerspectiveCamera(18.8,1/3,.02,8);
  const loader=new engine.GLTFLoader();
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  let target,actor,abort,disposed=false,sequence=0,shown=true,suspended=reduced.matches;
  let dirty=false,handle=0,last=null,turn=0,look=0,gaze=0,reaction=0,zoom=1,lens=1,aspect=1/3;
  camera.position.set(0,.5,3.19);
  renderer?.setClearColor(0x000000,0);
  function sun(color,intensity,x,y,z){
    const light=new engine.DirectionalLight(color,intensity);
    light.position.set(x,y,z);
    scene.add(light);
    return light;
  }
  const key=sun(0xfff5ef,2.5,4,6,6),fill=sun(0xecefff,1.57,-4,1,5);
  sun(0xd8e8ff,2.1,-5,3,-5);
  sun(0xffdfca,.88,1,-4,3);
  sun(0xfffaff,.82,0,5,-1);
  function resize(){
    if(!target||!renderer||disposed)return;
    aspect=wide?Math.min(1.64,Math.max(.62,target.parentElement?.clientWidth/(target.offsetHeight||1)+.015||.68)):.58;
    const h=Math.round(Math.min(preview?1300:1700,Math.max(800,(target.offsetHeight||innerHeight)*Math.min(devicePixelRatio,2.5))));
    const w=Math.round(h*aspect);
    if(canvas.width!==w||canvas.height!==h)renderer.setSize(w,h,false);
    canvas.style.width=(300*aspect)+'%';
    canvas.style.left=(50-150*aspect)+'%';
    draw();
  }
  function draw(dt=0){
    if(!actor || !renderer || disposed || context.isContextLost())return;
    let blend=1-Math.exp(-dt*11);
    if(reduced.matches||suspended)blend=1;
    zoom+=(lens-zoom)*blend;
    look+=(gaze-look)*blend;
    reaction*=Math.exp(-dt*2.5);
    camera.aspect=aspect;
    camera.zoom=zoom;
    camera.position.y=.5+.507*(1-1/zoom);
    camera.updateProjectionMatrix();
    actor.tick(suspended?0:dt,turn,look,reaction);
    renderer.render(scene,camera);
    if(onLandmarks){
      const p=camera.position.clone(), q=p.clone(), b=actor.bones;
      const spot=(a,c)=>{
        a.getWorldPosition(p);
        if(c)p.lerp(c.getWorldPosition(q),.45);
        p.project(camera);
        return [.5*p.x*aspect,.5-.5*p.y];
      };
      onLandmarks([spot(b.Spine2),spot(b.LeftUpLeg,b.LeftLeg),spot(b.RightFoot)],actor.id);
    }
  }
  // A studio update may change pose, camera, palette and rotation together.
  // Upload and draw only the final state once per display frame.
  function schedule(){
    if(handle)return;
    const playing=!suspended && (actor?.moving||Math.abs(lens-zoom)>.0001||
      Math.abs(look-gaze)>.0001||Math.abs(reaction)>.001);
    if(actor&&shown&&!disposed&&!document.hidden&&(dirty||playing))handle=requestAnimationFrame(loop);
    else last=null;
  }
  function invalidate(){dirty=true;schedule();}
  function loop(now){
    handle=0;
    if(disposed||!actor||!shown||document.hidden){last=null;return;}
    dirty=false;
    draw(last===null||suspended?0:Math.max(0,Math.min((now-last)/1000,.125)));
    last=suspended?null:now;
    schedule();
  }
  const visibility=()=>{last=null;invalidate();};
  const observer=new ResizeObserver(resize);
  const intersection=new IntersectionObserver(entries=>{
    const change=entries.find(entry=>entry.target===target);
    if(change){shown=change.isIntersecting;visibility();}
  });
  document.addEventListener('visibilitychange',visibility);
  const restore=()=>{if(actor){resize();schedule();}};
  canvas.addEventListener('webglcontextrestored',restore);
  function detach(){
    abort?.abort();
    cancelAnimationFrame(handle);
    handle=0;last=null;dirty=false;
    observer.disconnect();intersection.disconnect();
    target?.classList.remove('live');
    canvas.remove();
    actor?.close();actor=null;
  }
  return {
    async select(node,index){
      const id=index+1, [name]=actors[id];
      if(disposed)return;
      if(node===target&&actor?.id===id)return;
      const token=++sequence;
      detach();target=node;shown=true;
      if(!renderer){
        canvas.dataset.renderer='poster';
        // The existing poster belongs to the selected model and remains in place.
        return;
      }
      abort=new AbortController();
      const url='/static/models/'+name+'.glb?v='+encodeURIComponent(version);
      try{
        const res=await fetch(url,{signal:abort.signal});
        if(!res.ok)throw Error(name+' '+res.status);
        const bytes=await res.arrayBuffer();
        if(disposed||sequence!==token)return;
        const asset=await loader.parseAsync(bytes,'/static/models/');
        if(disposed||sequence!==token){free(asset.scene);return;}
        actor=prepare(engine,asset,id);
        scene.add(actor.root);
        canvas.dataset.model=String(id);
        canvas.dataset.renderer='rigged';
        node.append(canvas);
        resize();
        node.classList.add('live');
        observer.observe(node);intersection.observe(node);
        schedule();
      }catch(error){
        if(sequence!==token||disposed)return;
        detach();throw error;
      }
    },
    portrait(draft,patch){actor?.portrait(draft,patch);invalidate();},
    pose(mode){if(mode==='walk')actor?.play(1);if(mode==='still')actor?.play(2);invalidate();},
    turn(angle){turn=Number(angle)||0;invalidate();},
    gaze(value){gaze=bound(value);invalidate();},
    react(direction){if(!suspended){reaction=bound(direction)||1;schedule();}},
    frame(id){if(wide){lens=[1,1.94,3.56][id]||1;invalidate();}},
    suspend(flag){if(suspended!==!!flag){suspended=!!flag;last=null;invalidate();}},
    light(i){
      const [a,b]=[[0xfff5ef,0xecefff],[0xffdea7,0xffede3],[0xe5eaff,0xd0efff],[0xffccbe,0xc4caff]][i]||[0xfff5ef,0xecefff];
      key.color.setHex(a);fill.color.setHex(b);invalidate();
    },
    fit(sizes){actor?.fit(sizes);invalidate();},
    snapshot(){
      if(!actor)throw Error('Select a model');
      return {number:actor.id,sheet:'/static/models/'+actors[actor.id][0]+'.glb',original:true};
    },
    dispose(){
      if(disposed)return;
      disposed=true;sequence++;detach();
      document.removeEventListener('visibilitychange',visibility);
      canvas.removeEventListener('webglcontextrestored',restore);
      renderer?.dispose();
    }
  };
}

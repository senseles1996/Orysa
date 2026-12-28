import {portraitEmotions} from './portrait-emotions.js';
// MetaPerson portraits. Reuse the runway's Three instance and one drawing
// surface per viewer. Each GLB provides a rig and facial shapes for the shared motion bank.
const actors = {
  15: ['marta', 1.7483],
  16: ['solomiia', 1.777],
  17: ['denys', 1.836],
  18: ['mp03', 1.8184],
  19: ['mp05', 1.8045],
  22: ['mp08', 1.751],
  23: ['mp09', 1.7483],
  24: ['yaryna', 1.763],
  25: ['maksym', 1.8494],
  26: ['zlata', 1.777],
  27: ['taras', 1.8045]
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

// The SDK's two strip atlases have different root placement. The GLBs with
// embedded occlusion already have the right UV channel. Share one copy of
// each missing atlas per rig and dispose it with the other material textures.
const cardAtlases={15:[0,null,null,0],16:[null,0],17:[1,1,null,0],19:[1],23:[0],25:[null,1,0,0],27:[1]};
async function hairMaps(root,id,version,signal){
  const sets=new Map();
  if(!cardAtlases[id]||typeof createImageBitmap!=='function')return;
  root.traverse(n=>{
    const m=n.material;
    if(m?.name!=='haircut'||!m.normalMap||m.aoMap)return;
    const index=cardAtlases[id][n.userData.style??0];
    if(index==null)return;
    if(!sets.has(index))sets.set(index,[]);
    sets.get(index).push(m);
  });
  await Promise.all(Array.from(sets,async ([i,materials])=>{
    const request=new AbortController(),stop=()=>request.abort();
    const timer=setTimeout(stop,2200);
    signal.addEventListener('abort',stop,{once:true});
    try{
      const response=await fetch('/static/portrait-card'+i+'-ao.jpg?v='+version,{signal:request.signal});
      if(!response.ok)return;
      const image=await createImageBitmap(await response.blob(),{colorSpaceConversion:'none'});
      if(signal.aborted||request.signal.aborted){image.close();return;}
      const map=new materials[0].normalMap.constructor(image);
      map.flipY=false;map.anisotropy=4;map.needsUpdate=true;
      for(const mat of materials)mat.aoMap=map;
    }catch{
      // Offline and low-memory clients keep the original colour and normal maps.
    }finally{clearTimeout(timer);signal.removeEventListener('abort',stop);}
  }));
}

// Hair strands run along V on both MetaPerson cards. A narrow reflection
// follows the fibre and a second, wider lobe picks up its colour. Use the
// studio key and rim in view space. No extra lighting passes or draw calls.
const fibreLight=`
  #include <aomap_fragment>
  #if defined(USE_NORMALMAP_TANGENTSPACE) && NUM_DIR_LIGHTS >= 3
    vec3 fibre=tbn[1]-normal*dot(tbn[1],normal);
    float length2F=dot(fibre,fibre);
    fibre*=inversesqrt(max(1.e-6,length2F));
    vec3 Vstrand=normalize(vViewPosition);
    vec3 glint=vec3(0.0);
    vec3 pigment=sqrt(max(vec3(0.),diffuseColor.rgb));
    float density=.48+.52*smoothstep(.0,.55,weave);
    for(int k=0;k<2;k++){
      vec3 Lstrand=directionalLights[k*2].direction;
      vec3 Hstrand=normalize(Lstrand+Vstrand);
      float along=dot(fibre,Hstrand);
      float tilt=dot(normal,Hstrand);
      vec2 shift=vec2(along)+vec2(.065,-.18)*tilt;
      vec2 sheen=exp2(-vec2(93.,21.)*shift*shift);
      float wrap=clamp(.23+.77*dot(normal,Lstrand),0.,1.);
      glint+=directionalLights[k*2].color*wrap*(.014*sheen.x+.027*pigment*sheen.y);
    }
    reflectedLight.directSpecular*=.37;
    reflectedLight.directSpecular+=glint*density*smoothstep(0.,.002,length2F);
    #ifdef USE_AOMAP
      // The loft uses direct lights, so give the baked contact shadows a
      // small contribution even without an indirect environment probe.
      reflectedLight.directDiffuse*=mix(.62,1.,ambientOcclusion);
      reflectedLight.directSpecular*=mix(.44,1.,ambientOcclusion);
    #endif
  #endif
`;

// Tint the fabric after reading its albedo, leaving normal maps and highlights
// untouched. Zero selects the original texture with no colour conversion.
function fabric(mat,slot) {
  const card=slot==='hair'&&mat.alphaTest>0&&mat.map&&mat.normalMap;
  if(card){
    // The SDK HairCard textures encode partially transparent tips. Keep
    // depth testing against skin and clothing, then blend the hair ribbons.
    mat.transparent=true;mat.depthWrite=false;mat.opacity=.8784314;
    mat.alphaTest=.015;
    mat.map.anisotropy=4;mat.roughness=.625;
    mat.customProgramCacheKey=()=>'portrait-fibre-v1';
    if(mat.normalMap){mat.normalScale.multiplyScalar(1.25);mat.normalMap.anisotropy=4;}
  }
  const tint={value:mat.color.clone()}, mix={value:0};
  mat.onBeforeCompile=shader=>{
    shader.uniforms.orysaTint=tint;
    shader.uniforms.orysaMix=mix;
    shader.fragmentShader='uniform vec3 orysaTint;\nuniform float orysaMix;\n'+
      shader.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n'+
        'float weave = dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));\n'+
        'diffuseColor.rgb = mix(diffuseColor.rgb,orysaTint*(.23+1.27*sqrt(weave)),orysaMix);');
    if(card)shader.fragmentShader=shader.fragmentShader.replace('#include <aomap_fragment>',fibreLight);
  };
  return settings=>{
    const swatch=slot==='shirt' ? colors.upper[settings.upper]||colors.tone[settings.tone]||0 :
      colors[slot][settings[slot]]||0;
    mix.value=swatch ? (slot==='hair' ? .72 : .94) : 0;
    if(swatch)tint.value.setHex(swatch);
  };
}

// Local, tileable surface detail. Use existing UVs and the renderer's native
// roughness/bump channels. Authored PBR maps always take precedence.
export function wardrobeSurfaces(root, id) {
  if (id!==15 && id!==17) return;
  const pieces=[];
  let Texture;
  root.traverse(node=>{
    const mat=node.material;
    if(!node.isMesh || !mat?.isMeshStandardMaterial || !node.geometry?.attributes?.uv) return;
    Texture ||= (mat.normalMap || mat.map)?.constructor;
    const kind = {
      Orysa_Oxblood:'grain', Orysa_Welt:'grain', outfit_bottom:'twill',
      outfit_top:'knit', outfit_shoes:'canvas'
    }[mat.name];
    if(kind && !mat.roughnessMap && !mat.metalnessMap) pieces.push([mat,kind]);
  });
  if(!Texture || !pieces.length) return;
  const tiles=new Map();
  function makeTile(kind) {
    const size=128;
    const tile=document.createElement('canvas');
    tile.width=tile.height=size;
    const ctx=tile.getContext('2d');
    if(!ctx) return null;
    const pixels=ctx.createImageData(size,size);
    let seed=127;
    for(let y=0;y<size;y++) for(let x=0;x<size;x++){
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const noise=seed/4294967296-.5;
      const u=x*Math.PI/4, v=y*Math.PI/4;
      const relief=kind==='grain' ? 1.6*noise+.2*Math.sin(u+Math.cos(v)) :
        kind==='twill' ? .8*Math.sin(2*u-v)+.4*noise :
        kind==='knit' ? .8*Math.cos(2*u+Math.sin(v)) * Math.cos(v)+.4*noise :
        .8*Math.cos(2*u)*Math.cos(2*v)+.4*noise;
      const i=(y*size+x)*4;
      pixels.data[i]=128+100*relief;
      pixels.data[i+1]=218+35*relief;
      pixels.data[i+2]=0;
      pixels.data[i+3]=255;
    }
    ctx.putImageData(pixels,0,0);
    const map=new Texture(tile);
    map.name='orysa-'+kind;
    map.flipY=false;
    map.wrapS=map.wrapT=1000; // THREE.RepeatWrapping
    map.repeat.set(5,5);
    map.needsUpdate=true;
    return map;
  }
  for(const [mat,kind] of pieces){
    if(!tiles.has(kind)) tiles.set(kind,makeTile(kind));
    const tile=tiles.get(kind);
    if(!tile || mat.roughnessMap) continue;
    mat.roughnessMap=tile;
    mat.roughness=Math.min(1,mat.roughness*1.12);
    if(!mat.normalMap && !mat.bumpMap){
      mat.bumpMap=tile;
      mat.bumpScale=kind==='grain' ? .00012 : .00008;
    }
  }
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

// Sample each cheek separately, comparing the incoming patch to this head's
// unlit texture. Never infer a skin colour from the camera background.
function cheekTone(mesh,pos,coords,eye,image){
  const map=mesh.material.map,uv=mesh.geometry.attributes.uv;
  if(!map?.image||!uv)return;
  const canvas=document.createElement('canvas');
  function read(src,n){
    canvas.width=canvas.height=n;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    ctx.drawImage(src,0,0,n,n);
    const data=ctx.getImageData(0,0,n,n).data;
    const cell=x=>Math.max(0,Math.min(n-1,Math.floor(n*x)));
    return (u,v)=>{
      const i=4*(cell(v)*n+cell(u));
      return data[i+3]>220?[data[i],data[i+1],data[i+2]]:null;
    };
  }
  try{
    const scan=read(image,160),base=read(map.image,256),sides=[[],[]];
    for(let i=0;i<pos.count;i++){
      const x=pos.getX(i),dy=eye-pos.getY(i);
      if(Math.abs(x)<.02||Math.abs(x)>.053||dy<.015||dy>.039||pos.getZ(i)<.068||coords.getZ(i)<.18)continue;
      const a=scan(coords.getX(i),coords.getY(i)),b=base(uv.getX(i),map.flipY?1-uv.getY(i):uv.getY(i));
      if(!a||!b||Math.min(...a)<12||Math.max(...a)>250||Math.min(...b)<16)continue;
      const [r,g,blue]=a;
      if(blue>r+18||g>r+16||g<r*.33||blue<r*.2||blue>g+18)continue;
      sides[Number(x>0)].push([a,b]);
    }
    if(sides.some(a=>a.length<5))return;
    const linear=x=>x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4);
    const median=a=>a.sort((x,y)=>x-y)[a.length>>1]/255;
    const colour=(s,k)=>[0,1,2].map(i=>linear(median(s.map(v=>v[k][i]))));
    const [l,r]=sides.map(v=>colour(v,0)),[a,b]=sides.map(v=>colour(v,1));
    const skew=Math.abs(Math.log(l[1]/r[1]));
    if(skew>1.5)return;
    const odds=v=>Math.log(v/Math.max(.001,1-v)),factor=mesh.material.color.toArray();
    const own=a.map((v,i)=>(v+b[i])*.5*factor[i]);
    const delta=l.map((v,i)=>odds((v+r[i])*.5)-odds(own[i]));
    const brightness=v=>.2126*v[0]+.7152*v[1]+.0722*v[2];
    // Camera shadows should not be baked as pigment. Use the same neutral
    // transform below the jaw and on all visible skin, including shirt changes.
    const mean=brightness(delta),confidence=.96-.35*smooth((skew-.26)/1.24);
    return {gains:delta.map(d=>Math.exp(bound(confidence*(mean+bound(d-mean,.59)),2.08))),level:brightness(own)};
  }catch{return;}finally{canvas.width=canvas.height=0;}
}


// The mp03 atlas used for Maksym retains close-cropped roots under the
// removable locks. Tint them together, stopping before skin, ears and stubble.
function cropTint(shader,uniforms){
  Object.assign(shader.uniforms,uniforms);
  shader.vertexShader='varying float cropY;\n'+shader.vertexShader.replace(
    '#include <begin_vertex>', '#include <begin_vertex>\ncropY=position.y;');
  shader.fragmentShader='varying float cropY;uniform vec3 rootTint;uniform float rootMix;\n'+
    shader.fragmentShader.replace('#include <map_fragment>',`
      #include <map_fragment>
      vec2 atlas=vec2(min(vMapUv.x,1.-vMapUv.x),vMapUv.y)*1024.;
      float u=atlas.x;
      float hairline=mix(600.,510.,smoothstep(77.,154.,u));
      hairline=mix(hairline,354.,smoothstep(145.,225.,u));
      hairline=mix(hairline,371.,smoothstep(210.,275.,u));
      hairline=mix(hairline,226.,smoothstep(273.,323.,u));
      hairline=mix(hairline,140.,smoothstep(313.,426.,u));
      hairline=mix(hairline,119.,smoothstep(418.,502.,u));
      float roots=smoothstep(-18.,19.,hairline-atlas.y)*smoothstep(1.578,1.62,cropY);
      float lum=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
      roots*=1.-smoothstep(.155,.34,lum)*smoothstep(-25.,-4.,atlas.y-hairline);
      vec3 dyed=mix(diffuseColor.rgb,rootTint*(.23+1.27*sqrt(lum)),rootMix);
    `).replace('#include <color_fragment>',`
      diffuseColor.rgb=mix(diffuseColor.rgb,dyed,roots);
      #include <color_fragment>
    `);
}

// Heights in the same bind pose used to build face-atlas.json.
const faceHeights={15:[1.621,1.558],16:[1.619,1.556],17:[1.673,1.608],
    18:[1.673,1.608],19:[1.686,1.615],
    22:[1.619,1.557],23:[1.621,1.556],24:[1.619,1.557],25:[1.673,1.606],26:[1.621,1.556],27:[1.686,1.615]};

// Apply the normalized controls from portrait-scan.metrics in bind space.
// Keep the UVs and relative expression targets attached to the moving skin.
// Eyes, lids and lashes follow the same horizontal displacement.
function fitFace(mesh,id,height){
  const pos=mesh.geometry.attributes.position,head=mesh.material.name==='AvatarHead';
  const [eye,mouth]=faceHeights[id],scale=(eye-mouth)/.063;
  let original,previous='';
  return (jaw,sizes,{features,contour})=>{
    const controls=Array.from({length:14},(_,i)=>bound((i<8?features?.[i]:contour?.[i-8])/10));
    const key=[jaw,...controls].join(',');
    if(key===previous)return;
    previous=key;
    if(!original){
      if(!jaw&&!controls.some(Boolean))return;
      original=pos.clone();
    }
    const [length,width,spacing,lips,nostrils,depth,lower,chin,
           eyes,brows,nose,fullness,tip,cheeks]=controls;
    for(let i=0;i<pos.count;i++){
      const x=original.getX(i),y=original.getY(i),z=original.getZ(i);
      const a=Math.abs(x),side=Math.sign(x),dy=(y-eye)/scale;
      const front=smooth((z-.036)/.041);
      const socket=smooth((.029-Math.abs(a-.032))/.012)*smooth((.029-Math.abs(dy))/.014);
      const eyeShift=side*socket*front*(spacing*.0023+eyes*(a-.032)*.085);
      if(!head){pos.setX(i,x+eyeShift);continue;}
      const jawBand=smooth((y/height-.828)/.036)*smooth((.918-y/height)/.034);
      const skin=front*smooth((dy+.118)/.022)*smooth((.051-dy)/.026)*smooth((.077-a)/.019);
      // Distances are in metres. Fade to zero at the temples and below the chin.
      const spot=(cx,cy,rx,ry)=>smooth(1-Math.abs(a-cx)/rx)*smooth(1-Math.abs(dy-cy)/ry);
      const bridge=spot(0,-.036,.027,.034);
      const lip=spot(0,-.063,.046,.017);
      const pad=spot(.039,-.031,.036,.034);
      const point=spot(0,-.094,.046,.031);
      const lowerFace=smooth((-dy-.009)/.085);
      const dx=width*x*.075*pad+lips*x*.21*spot(.022,-.063,.027,.019)+
        nostrils*x*.21*spot(.013,-.039,.017,.016)+tip*x*.18*point;
      const lift=brows*.0036*spot(.03,.019,.034,.015)-nose*.003*bridge+
        fullness*(dy+.063)*.34*lip-length*.004*lowerFace-lower*.0025*lowerFace-chin*.003*point;
      const dz=depth*.005*bridge+cheeks*.004*pad+fullness*.002*lip;
      pos.setXYZ(i,x*(1+jawBand*.095*jaw)+eyeShift+skin*dx,y+skin*scale*lift,z+skin*dz);
    }
    pos.needsUpdate=true;
  };
}

// Tone both materials with a single bounded colour transform. The private
// texture is bound only to the head. Eyes, lashes and mouth remain articulated.
function faceLayer(mesh,id,root){
  const mat=mesh.material,geometry=mesh.geometry,pos=geometry.attributes.position.clone();
  const centre=[15,16,22,23,24,26].includes(id)?1.60:1.65;
  const [eye,mouth]=faceHeights[id];
  const source={value:null},gain={value:[1,1,1]},level={value:.35},confidence={value:0};
  const crop=id===25?{rootTint:{value:mat.color.clone()},rootMix:{value:0}}:null;
  let current=null,body;
  root.traverse(n=>{if(n.material?.name==='AvatarBody')body=n.material;});
  for(const m of [mat,body].filter(Boolean)){
    const head=m===mat;
    m.customProgramCacheKey=()=>'portrait-tone-v6-'+head+'-'+!!source.value+'-'+!!crop;
    m.onBeforeCompile=shader=>{
      if(!source.value){
        if(head&&crop)cropTint(shader,crop);
        return;
      }
      shader.uniforms.scanGain=gain;
      const adjust=`
        #include <map_fragment>
        vec3 skinBase=clamp(diffuseColor.rgb,0.,1.);
        vec3 corrected=skinBase*scanGain/(1.+skinBase*(scanGain-1.));
      `;
      let prefix='uniform vec3 scanGain;\n',code='diffuseColor.rgb=corrected;';
      if(head){
        Object.assign(shader.uniforms,{localFace:source,scanEye:{value:eye},skinLevel:level,scanConfidence:confidence});
        prefix+='uniform sampler2D localFace;uniform float scanConfidence;uniform float skinLevel;varying vec4 scanPoint;\n';
        shader.vertexShader='attribute vec3 scanCoords;uniform float scanEye;varying vec4 scanPoint;\n'+
          shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nscanPoint=vec4(scanCoords,smoothstep(.008,.035,position.y-scanEye));');
        code=`
          float pigment=1.-smoothstep(.12,.5,dot(skinBase,vec3(.2126,.7152,.0722))/max(.015,skinLevel));
          float coverage=1.-pigment*scanPoint.w;
          diffuseColor.rgb=mix(skinBase,corrected,coverage);
          vec4 localSkin=texture2D(localFace,scanPoint.xy);
          vec4 localMean=texture2D(localFace,scanPoint.xy,3.);
          vec3 micro=clamp((localSkin.rgb+.04)/(localMean.rgb+.04),.45,1.75);
          vec3 detail=mix(vec3(dot(micro,vec3(.2126,.7152,.0722))),micro,.55*scanConfidence);
          // A failed cheek colour estimate must not erase the portrait.
          // Use the photo across the face and native shading along the edges.
          float likeness=mix(.68,.86,scanConfidence)*smoothstep(.12,.85,scanPoint.z);
          vec3 fitted=mix(diffuseColor.rgb*detail,localSkin.rgb,
              likeness);
          vec2 edge=min(scanPoint.xy,1.-scanPoint.xy);
          float mask=smoothstep(.0,.18,edge.x)*smoothstep(.0,.16,edge.y);
          float fade=localSkin.a*smoothstep(.22,.88,localMean.a)*smoothstep(.0,1.,scanPoint.z)*coverage;
          diffuseColor.rgb=mix(diffuseColor.rgb,fitted,mask*fade);
        `;
      }
      shader.fragmentShader=prefix+shader.fragmentShader.replace('#include <map_fragment>',adjust+code);
      // Sample native root colour before the scan pass and restore it after.
      if(head&&crop)cropTint(shader,crop);
    };
  }
  return (patch,hair)=>{
    if(crop){
      const tone=colors.hair[hair];
      crop.rootMix.value=tone ? .72 : 0;
      if(tone)crop.rootTint.value.setHex(tone);
    }
    if(patch?.num!==id||!patch.image?.width||!patch.image.height||!(patch.w>0&&patch.h>0))patch=null;
    if(patch===current)return;
    current=patch;
    source.value?.dispose();
    source.value=null;gain.value=[1,1,1];level.value=.35;confidence.value=0;
    if(patch){
      const attribute=pos.clone(),scale=512/Math.max(patch.w,patch.h);
      for(let i=0;i<pos.count;i++){
        const px=pos.getX(i),py=pos.getY(i),a=Math.abs(px);
        const x=(.5+px/.3)*800,y=(.5+(centre-py)/.3)*800;
        const u=(x-patch.x)*scale/patch.image.width,v=(y-patch.y)*scale/patch.image.height;
        // In bind space the exposed neck is part of AvatarHead. A jaw
        // contour anchored to each mouth prevents photo pixels reaching it.
        const jawFeather=smooth((py-mouth+.047-.013*smooth((a-.02)/.044))/.043);
        const front=jawFeather*smooth((pos.getZ(i)-.028)/.048);
        const lid=smooth((.019-Math.abs(a-.032))/.006)*smooth((.009-Math.abs(py-eye))/.005);
        const gap=smooth((.026-a)/.010)*smooth((.0035-Math.abs(py-mouth))/.0025);
        attribute.setXYZ(i,u,v,u>0&&u<1&&v>0&&v<1?front*(1-lid)*(1-gap):0);
      }
      if(geometry.hasAttribute('scanCoords'))geometry.attributes.scanCoords.copyArray(attribute.array);
      else geometry.setAttribute('scanCoords',attribute);
      geometry.attributes.scanCoords.needsUpdate=true;
      const tone=cheekTone(mesh,pos,attribute,eye,patch.image);
      if(tone){gain.value=tone.gains;level.value=tone.level;confidence.value=1;}
      const texture=new mat.map.constructor(patch.image);
      texture.flipY=false;texture.colorSpace=mat.map.colorSpace;texture.needsUpdate=true;
      source.value=texture;
    }
    if(body)body.needsUpdate=true;
    mat.needsUpdate=true;
  };
}

// Measure the actual shirt or hood behind the tail in the bind pose. A soft
// envelope carries the lower cards around bulky collars without moving roots.
// Only the active outfit changes this fit; the animated offsets remain additive.
function fitPonytail(root,mesh){
  const p=mesh.geometry.attributes.position,base=new Float32Array(p.count);
  const near=new Float32Array(25).fill(-1),profiles=new Map();
  const row=y=>Math.max(0,Math.min(24,Math.round((y-1.10)*50)));
  for(let i=0;i<p.count;i++){
    const z=base[i]=p.getZ(i),j=row(p.getY(i));
    if(z<-.095&&p.getY(i)<1.535)near[j]=Math.max(near[j],z);
  }
  root.traverse(n=>{
    if(!n.isMesh||!/^(outfit_top|Orysa_Oxblood|Orysa_Welt)/.test(n.material.name))return;
    const tag=n.userData.orysaSlot?n.userData:n.parent.userData;
    const style=tag.orysaLook??0;
    if(!profiles.has(style))profiles.set(style,new Float32Array(25));
    const back=profiles.get(style),a=n.geometry.attributes.position;
    for(let i=0;i<a.count;i++){
      if(Math.abs(a.getX(i))>.092||a.getY(i)>1.545)continue;
      const j=row(a.getY(i));
      back[j]=Math.max(back[j],near[j]-a.getZ(i)+.012);
    }
  });
  for(const back of profiles.values()){
    // Limit slope between adjacent 2 cm slices and round the transitions.
    for(let i=1;i<25;i++)back[i]=Math.max(back[i],back[i-1]-.008);
    for(let i=23;i>=0;i--)back[i]=Math.max(back[i],back[i+1]-.008);
    const raw=back.slice();
    for(let i=1;i<24;i++)back[i]=(raw[i-1]+2*raw[i]+raw[i+1])*.25;
  }
  let last;
  return style=>{
    const back=profiles.get(style)??profiles.get(0);
    if(!back||last===back)return;
    last=back;
    for(let i=0;i<p.count;i++){
      const y=p.getY(i),z=base[i];
      if(y>1.616||z>-.078)continue;
      const f=Math.max(0,Math.min(23.999,(y-1.1)*50)),j=Math.floor(f);
      const d=back[j]+(back[j+1]-back[j])*(f-j);
      p.setZ(i,z-d*smooth((1.616-y)/.113)*smooth((-z-.078)/.022));
    }
    p.needsUpdate=true;
  };
}

// Sample motion in the model's metre-scale frame. Turning the preview, zooming
// or changing body width must not add momentum to the hair.
function hairMotion(root,head,chest,faces){
  const groups=new Map(),fits=[];
  for(const mesh of faces){
    const names=mesh.morphTargetDictionary;
    for(const prefix of ['Sweep','BobSweep','Plait']){
      let r=names[prefix+'Right'],l=names[prefix+'Left'];
      if(r==null||l==null)continue;
      // Some SDK cuts label right from the wearer's point of view, others
      // from the viewer's. Measure the signed displacement once at load.
      const delta=mesh.geometry.morphAttributes.position?.[r];
      if(!delta)continue;
      let tip=0;
      for(let i=1;i<delta.count;i++)if(Math.abs(delta.getX(i))>Math.abs(delta.getX(tip)))tip=i;
      if(delta.getX(tip)<0)[r,l]=[l,r];
      // Plait channels are shared by the back ponytail and front braids.
      const side=prefix==='Plait'?Math.sign(delta.getZ(tip)):0;
      if(side<0)fits.push(fitPonytail(root,mesh));
      const key=prefix+side;
      if(!groups.has(key)){
        const short=prefix==='Sweep';
        const rate=short?24:prefix==='BobSweep'?17:side>0?13:10;
        groups.set(key,{side,rate,z:side?side*.094:short?.045:-.054,
          gain:short?.44:side<0?1:.79,previous:head.position.clone(),
          velocity:head.position.clone(),locks:[],x:0,v:0,lift:0});
      }
      groups.get(key).locks.push({values:mesh.morphTargetInfluences,r,l});
    }
  }
  const frame=root.matrixWorld.clone(),torso=frame.clone();
  const right=head.position.clone(),forward=right.clone(),anchor=right.clone(),accel=right.clone();
  let primed=false;
  function update(dt,reset=false){
    if(!groups.size)return;
    head.updateWorldMatrix(true,false);
    frame.copy(root.matrixWorld).invert();
    torso.copy(frame).multiply(chest.matrixWorld);
    frame.multiply(head.matrixWorld);
    right.set(1,0,0).transformDirection(frame);
    forward.set(0,0,1).transformDirection(torso);
    const turn=Math.abs(right.dot(forward));
    const step=primed&&dt>0&&dt<=.125;
    for(const k of groups.values()){
      anchor.set(0,.075,k.z).applyMatrix4(frame);
      if(reset||!primed||dt>.125){
        k.x=k.v=k.lift=0;
        k.velocity.setScalar(0);
      }else if(step){
        // Low-pass the sampled velocity before differentiating. The moving
        // anchor captures both translation and rotation of the head.
        accel.subVectors(anchor,k.previous).multiplyScalar(1/dt).sub(k.velocity)
          .multiplyScalar(-Math.expm1(-dt/.06)/dt);
        k.velocity.addScaledVector(accel,dt);
        const force=.055*accel.dot(right)+.25*k.velocity.dot(right)+.72*right.y;
        const target=-Math.tanh(k.gain*force);
        // Closed-form underdamped spring, damping ratio .6. A shorter cut
        // settles sooner, without an Euler overshoot on a slow device.
        const a=.6*k.rate,w=.8*k.rate,decay=Math.exp(-a*dt);
        const c=decay*Math.cos(w*dt),s=decay*Math.sin(w*dt)/w,d=k.x-target;
        k.x=target+d*c+(k.v+a*d)*s;
        k.v=k.v*c-(k.rate*k.rate*d+a*k.v)*s;
        if(k.side){
          // Both authored channels lift the tips away from the clothing.
          // Mix that shared component on bends, shoulder turns and landings.
          const away=-k.side*(.052*accel.dot(forward)+.2*k.velocity.dot(forward));
          const lift=bound(Math.max(0,away)+.53*turn+.028*Math.max(0,-accel.y));
          k.lift+=(lift-k.lift)*(-Math.expm1(-dt*k.rate));
        }
      }
      k.previous.copy(anchor);
      const x=bound(k.x),common=.5*Math.max(0,k.lift-Math.abs(x));
      for(const lock of k.locks){
        lock.values[lock.r]=common+Math.max(0,x);
        lock.values[lock.l]=common+Math.max(0,-x);
      }
    }
    primed=!reset;
  }
  return {update,fit(style){for(const fn of fits)fn(style);}};
}

// Secondary motion runs on one continuous clock across the whole action.
// Capture the raw head and chest for the outgoing pose to prevent double
// application of their offsets when the next action starts immediately.
function secondaryMotion(root,bones,faces,id,shape){
  const head=bones.Head,chest=bones.Spine2,eyes=[bones.LeftEye,bones.RightEye];
  const rawHead=head.quaternion.clone(),rawChest=chest.quaternion.clone(),restY=chest.scale.y;
  const seed=id*.61803398875%1,sign=id%2?1:-1;
  const expression=portraitEmotions(faces,bones,id),blink=[0,0];
  const targets=[[0,0],[.063,.014],[.01,-.01],[0,0],[-.071,.024],[-.022,.003],[0,0],[.015,.02]];
  const lids=['eyeBlinkLeft','eyeBlinkRight'].map(name=>faces.flatMap(m=>{
    const i=m.morphTargetDictionary[name];
    return i==null?[]:[{values:m.morphTargetInfluences,i}];
  }));
  const hair=hairMotion(root,head,chest,faces);
  let clock=0,effort=0,phase=0,emotion=0;
  return {
    fitHair:hair.fit,
    release(){head.quaternion.copy(rawHead);chest.quaternion.copy(rawChest);},
    restore(){chest.scale.y=restY;},
    update(dt,key,time,engage,choice=0,frozen=false){
      rawHead.copy(head.quaternion);rawChest.copy(chest.quaternion);
      if(key===2){
        clock=effort=emotion=phase=0;
        hair.update(0,true);
        blink[0]=blink[1]=0;
        expression(0,key,time,choice,blink,true);
        return;
      }
      const dance=key===8||key===9||(key>=19&&key<=23),wave=key===10||key===11;
      const beat=wave?time%(key===10?6.8:6.1):time;
      const target=engage??(wave?smooth(beat/.48)*smooth((3.05-beat)/1.1):dance?.48:0);
      clock+=dt;
      emotion+=(target-emotion)*(1-Math.exp(-dt*9));
      effort+=((dance?1:0)-effort)*(1-Math.exp(-dt*1.2));
      phase+=dt*(1.49+.73*effort);
      const breath=phase+seed*6.28+.14*Math.sin(clock*.58);
      const inhale=(Math.sin(breath)+.14*Math.sin(2*breath))*(1-.37*effort);
      chest.scale.y=restY*(1+.0065*inhale);
      chest.rotateX(-.008*inhale);head.rotateX(.005*inhale);
      const rhythm=clock/(1.42+.52*seed)+.082*Math.sin(clock*1.31);
      const index=Math.floor(rhythm),u=rhythm-index;
      const a=targets[index%targets.length],b=targets[(index+1)%targets.length];
      const eye=smooth((u-.64)/.066),neck=smooth((u-.73)/.27);
      const attention=1-.68*emotion;
      const yaw=(a[0]+(b[0]-a[0])*neck)*sign*attention*.32;
      head.rotateY(yaw);
      const x=(a[0]+(b[0]-a[0])*eye)*sign*attention-yaw;
      const y=(a[1]+(b[1]-a[1])*eye)*attention;
      for(const bone of eyes){bone.rotateY(x);bone.rotateX(y);}
      blink[0]=blink[1]=0;
      if(choice||key>=8||key===3||key===4){
        for(let side=0;side<2;side++){
          const t=(clock+seed*.61+side*.006)%(14.1+2*seed);
          const since=t>=11.64?t-11.64:t>=7.22?t-7.22:t>=4.38?t-4.38:t-2.57;
          blink[side]=frozen?0:smooth(since/.077)*smooth((.228-since)/.132);
          if(key>=8||key===3||key===4)
            for(const {values,i} of lids[side])values[i]=blink[side];
        }
      }
      if(emotion>.001&&key!==5){
        const pulse=.5+.5*Math.sin(clock*2.36+id);
        const smile=emotion*(.38+.084*pulse);
        shape('mouthSmileLeft',smile*(1+sign*.07));shape('mouthSmileRight',smile*(1-sign*.07));
        shape('cheekSquintLeft',smile*.44);shape('cheekSquintRight',smile*.39);
        shape('jawOpen',smile*(.12+.10*pulse));shape('browInnerUp',smile*.34);
        shape(sign===1?'browOuterUpLeft':'browOuterUpRight',smile*.27);
        head.rotateZ(.027*sign*emotion);
      }
      expression(dt,key,time,choice,blink,frozen);
      hair.update(frozen?0:dt);
    }
  };
}

// The wardrobe and the hair packs share the original animation rig. Rebinding
// to its actual joints keeps one mixer and one head pose per character.
function attachHair(scene,pack){
  // The bun has three separately skinned primitives under one hair node.
  // Mark all of them as the native style before attaching the alternate cuts.
  let base;
  scene.traverse(n=>{
    if(!n.isSkinnedMesh||!['haircut','Honey','Biscuit','Brown'].includes(n.material.name))return;
    n.userData.style=0;
    base??=n;
  });
  if(!base)throw Error('Missing hair anchor');
  const list=[];
  pack.traverse(n=>{if(n.isSkinnedMesh&&[1,2,3].includes(n.userData.style))list.push(n);});
  if(!list.length)throw Error('Empty hair pack');
  for(const n of list){
    if(n.skeleton.bones.length!==base.skeleton.bones.length||
      n.skeleton.bones.some((b,i)=>b.name!==base.skeleton.bones[i].name))throw Error('Hair rig mismatch');
    n.bind(base.skeleton,base.bindMatrix);
    (base.parent.isBone ? base.parent : scene.getObjectByName("AvatarRoot")||base.parent).add(n);
  }
}
function prepare(engine,asset,id,movement) {
  let face,shoes;
  const root=asset.scene, clip=asset.animations[0], mixer=new engine.AnimationMixer(root);
  wardrobeSurfaces(root,id);
  const bones={}, faces=[], dyes=[], cuts=[], parts=[], garments=[], topGroups=new Map();
  // GLTFLoader may cache both geometry objects and accessors between looks.
  // Isolate mutable positions before any sizing or cloth updates, without
  // cloning the vertex buffers of garments that already own their geometry.
  const positionUses=new Map();
  root.traverse(n=>{
    const p=n.geometry?.attributes?.position;
    if(n.isMesh&&p)positionUses.set(p,(positionUses.get(p)||0)+1);
  });
  const height=actors[id][1], scale=.966/height;
  root.scale.setScalar(scale);
  root.position.y=.015;
  root.traverse(n=>{
    if(n.isBone)bones[n.name]=n;
    if(!n.isMesh)return;
    n.frustumCulled=false;
    if(n.morphTargetInfluences)faces.push(n);
    const mat=n.material, name=mat.name;
    const tag=n.userData.orysaSlot?n.userData:n.parent.userData;
    if(tag.orysaSlot){
      const key={top:'topStyle',bottom:'bottomStyle',shoes:'shoeStyle'}[tag.orysaSlot];
      parts.push({mesh:n,key,value:tag.orysaLook});
      n.visible=tag.orysaLook===0;
    }
    if(n.userData.style!=null){
      parts.push({mesh:n,key:'hairStyle',value:n.userData.style});
      n.visible=n.userData.style===0;
    }
    if(name==='outfit_shoes'&&n.visible)shoes=n;
    if(name==='AvatarHead')face=faceLayer(n,id,root);
    if(n.userData.style!=null||/^(haircut|Honey|Brown|Biscuit|Braids)/i.test(name))dyes.push(fabric(mat,'hair'));
    if(/^Orysa_(Oxblood|Welt)/.test(name))dyes.push(fabric(mat,'tone'));
    if(/^(outfit_top|outfit_top_(?:fisherman|cardigan|sport_track|business|premium))$/.test(name)){
      const layered=name==='outfit_top'&&(id===16?tag.orysaLook===1:[15,22,23,26].includes(id)&&!tag.orysaLook);
      dyes.push(fabric(mat,layered?'upper':'shirt'));
    }
    if(name==='outfit_bottom')dyes.push(fabric(mat,'lower'));
    if(/^Avatar(Head|Eyelashes|LeftEyeball|RightEyeball)$/.test(name)){
      cuts.push(fitFace(n,id,height));
      return;
    }
    const top=tag.orysaSlot==='top'&&name!=='AvatarBody'&&n.isSkinnedMesh;
    const slot=top||/^(Orysa_(Oxblood|Welt|Brass)|outfit_top)/.test(name)?0:
      name==='outfit_bottom'?1:name==='outfit_shoes'?2:null;
    if(slot===null)return;
    if(positionUses.get(n.geometry.attributes.position)>1)n.geometry=n.geometry.clone();
    if(slot===0){
      const style=tag.orysaLook??0;
      if(!topGroups.has(style))topGroups.set(style,{style,meshes:[]});
      const group=topGroups.get(style);
      group.meshes.push(n);
      const resize=movement.fitTop(n,height,group);
      garments.push(resize);
      // The authored top parts use one envelope so their sizes and flutter
      // agree even if the material splits have different spatial bounds.
      cuts.push((jaw,sizes)=>resize(bound(sizes[0],.12)));
      return;
    }
    const pos=n.geometry.getAttribute('position');
    let original,previous=0;
    cuts.push((jaw,sizes)=>{
      const k=bound(sizes[slot],.12);
      if(k===previous)return;
      previous=k;
      if(!original)original=pos.clone();
      for(let i=0;i<pos.count;i++){
        const x=original.getX(i), z=original.getZ(i);
        // Keep seams and shoe centres stable. Never accumulate adjustments.
        const centre=slot===2?Math.sign(x)*.082:0;
        const amount=slot===1?k*.32:k*.35;
        pos.setX(i,x+(x-centre)*amount);
        pos.setZ(i,z*(1+amount));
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
  mixer.setTime(.12);
  const hand=movement.portraitGesture(bones);
  const motionRig=shoes&&movement.portraitMotion(root,bones,shoes,height,movement.clipSampler,garments);
  const rest=[bones.Head,bones.LeftEye,bones.RightEye,bones.Spine2];
  const rotations=rest.map(b=>b.quaternion.clone());
  const weights=faces.map(m=>m.morphTargetInfluences.slice());
  const shape=(key,value)=>{
    for(const m of faces){
      const i=m.morphTargetDictionary[key];
      if(i!=null)m.morphTargetInfluences[i]=Math.max(m.morphTargetInfluences[i],bound(value));
    }
  };
  const life=secondaryMotion(root,bones,faces,id,shape);
  let settings={},sizes=[],time=0,motion=0,clothFit='';
  function dress(){
    const nextClothFit=[settings.topStyle??0,settings.bottomStyle??0,settings.shoeStyle??0,settings.body??0].join(':');
    if(clothFit!==nextClothFit){motionRig?.resetCloth();clothFit=nextClothFit;}
    for(const {mesh,key,value} of parts){
      mesh.visible=(settings[key]??0)===value;
      if(mesh.visible&&key==='shoeStyle'&&shoes!==mesh){
        shoes=mesh;
        motionRig?.footwear(shoes);
      }
    }
    const body=1+.09*bound(settings.body/10);
    root.scale.x=scale*body;
    bones.Head.scale.x=(1+.065*bound(settings.face/10))/body;
    const jaw=bound(settings.jaw/10);
    dyes.forEach(fn=>fn(settings));
    cuts.forEach(fn=>fn(jaw,sizes,settings));
    life.fitHair(settings.topStyle??0);
  }
  function play(key){
    if(motion===key)return;
    life.release();
    motionRig?.select(key);
    time=0;motion=key;
  }
  function tick(dt,turn,gaze,reaction,frozen=false){
    time+=dt;
    root.rotation.y=turn;
    // Restore unmodified bone and shape values even when a paused mixer
    // skips writing an unchanged track on a drag or a lighting change.
    life.restore();
    hand?.restore();
    motionRig?.restore();
    rest.forEach((b,i)=>b.quaternion.copy(rotations[i]));
    faces.forEach((f,i)=>{for(let j=0;j<weights[i].length;j++)f.morphTargetInfluences[j]=weights[i][j];});
    let t=time%clip.duration,weight=1;
    if(motion===1)t=backAndForth(time,9.36,11.92);
    if(motion===2)t=.12;
    if([3,4,5].includes(motion))t=backAndForth(time,0,2.5);
    const active=motionRig&&((motion>=8&&motion<=13)||motion===18||(motion>=19&&motion<=23));
    if(active)t=backAndForth(time,0,2.5);
    else if([6,7,10,11].includes(motion)){
      const [from,to]=motion===7?[2.4,5.63]:motion===11?[0,9.39]:[5.55,9.39];
      const local=time%(to-from+.45);
      t=Math.min(to,from+local);
      weight=smooth(local/.38)*smooth((to-t)/.42);
    }
    const gesture=hand?.sample(motion,time);
    if(gesture){t=gesture.t;weight=gesture.weight;}
    action.setEffectiveWeight(weight);
    neutral.setEffectiveWeight(1-weight);
    mixer.setTime(t);
    rest.forEach((b,i)=>rotations[i].copy(b.quaternion));
    faces.forEach((f,i)=>{for(let j=0;j<weights[i].length;j++)weights[i][j]=f.morphTargetInfluences[j];});
    motionRig?.apply(time,dt);
    hand?.apply(motion,time);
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
    life.update(dt,motion,time,gesture?.engage,settings.emotion||0,frozen);
    if(motion===5)expressions.forEach((key,i)=>shape(key,sample(settings.emotes,phase,6,i)));
    if(reaction)for(const side of ['Left','Right'])shape('mouthSmile'+side,Math.abs(reaction)*.65);
    // Sample cloth from the final dressed pose, including hand gestures,
    // expressions' postural adjustments and secondary torso motion.
    motionRig?.cloth(dt,frozen);
  }
  return {root,bones,id,tick,play,
    portrait(draft,patch){face?.(patch,draft.hair);settings={...draft};play(Number(draft.motion)||0);dress();},
    fit(values){sizes=values||[];dress();},
    get space(){return motion===8?.84:motion===9?.74:motion===18?.81:motion===19?.91:motion===20?1.18:motion===22?1.24:motion===21||motion===23?1.03:0;},
    get danceCenter(){return motion>=20&&motion<=23;},
    get moving(){return motion!==2;},
    close(){motionRig?.resetCloth();face?.(null);mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();free(root);}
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
  let target,actor,markers,abort,disposed=false,sequence=0,shown=true,suspended=reduced.matches;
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
    markers?.resize();
    draw();
  }
  function draw(dt=0){
    if(!actor || !renderer || disposed || context.isContextLost())return;
    let blend=1-Math.exp(-dt*11);
    if(reduced.matches||suspended)blend=1;
    const framed=actor.space&&lens===1?Math.min(.91,aspect/actor.space):lens;
    zoom+=(framed-zoom)*blend;
    look+=(gaze-look)*blend;
    reaction*=Math.exp(-dt*2.5);
    camera.aspect=aspect;
    camera.zoom=zoom;
    const center=actor.danceCenter&&lens===1 ? .5 : .5+(zoom<1?.482:.507)*(1-1/zoom);
    camera.position.y+=(center-camera.position.y)*blend;
    camera.updateProjectionMatrix();
    actor.tick(suspended?0:dt,turn,look,reaction,suspended);
    renderer.render(scene,camera);
    markers?.draw();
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
    markers?.remove();markers=null;
    canvas.remove();
    actor?.close();actor=null;
  }
  return {
    async select(node,index,display){
      const id=index+1, [name]=actors[id];
      // Visitors do not need the entire fitting room for the original look.
      const modular=[15,16,17,25].includes(id);
      const wardrobe=modular&&(!display||!!(display.topStyle||display.bottomStyle||display.shoeStyle));
      const locks=modular&&(!display||!!display.hairStyle);
      const variant=(wardrobe?1:0)+(locks?2:0);
      if(disposed)return;
      if(node===target&&actor?.id===id&&actor.variant===variant)return;
      const token=++sequence;
      detach();target=node;shown=true;
      if(!renderer){
        canvas.dataset.renderer='poster';
        // The existing poster belongs to the selected model and remains in place.
        return;
      }
      abort=new AbortController();
      const url=suffix=>'/static/models/'+name+suffix+'.glb?v='+encodeURIComponent(version);
      try{
        const v=encodeURIComponent(version);
        const signal=abort.signal;
        const read=async suffix=>{
          const res=await fetch(url(suffix),{signal});
          if(!res.ok)throw Error(name+suffix+' '+res.status);
          return res.arrayBuffer();
        };
        const [bytes,hairBytes,motion,bank,hands]=await Promise.all([
          read(wardrobe?'-closet':''),locks?read('-hair'):null,
          import('./portrait-motion.js?v='+v),import('./runway-moves.js?v='+v),import('./portrait-gestures.js?v='+v)
        ]);
        if(disposed||sequence!==token)return;
        const parse=file=>loader.parseAsync(file,'/static/models/');
        const [asset,hairAsset]=await Promise.all([parse(bytes),hairBytes?parse(hairBytes):null]);
        if(disposed||sequence!==token){free(asset.scene);if(hairAsset)free(hairAsset.scene);return;}
        if(hairAsset)attachHair(asset.scene,hairAsset.scene);
        await hairMaps(asset.scene,id,v,signal);
        if(disposed||sequence!==token){free(asset.scene);return;}
        actor=prepare(engine,asset,id,{fitTop:motion.fitTop,portraitMotion:motion.portraitMotion,
          clipSampler:bank.clipSampler,portraitGesture:hands.portraitGesture});
        actor.variant=variant;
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
    joints(enabled){
      if(!enabled){markers?.remove();markers=null;return;}
      if(actor&&!markers&&!disposed){markers=jointOverlay(canvas,camera,actor.bones);invalidate();}
    },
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
    async still(frame){
      const current=actor,token=sequence;
      const {portraitStill}=await import('./portrait-still.js?v='+encodeURIComponent(version));
      if(!actor||current!==actor||token!==sequence||disposed)throw Error('Changed model');
      return portraitStill({actor,scene,camera,renderer},frame);
    },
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

// Overlay for the local editor. Each point uses the actual skinned rig.
function jointOverlay(canvas,camera,bones){
  const layer=document.createElement('canvas'),ctx=layer.getContext('2d');
  if(!ctx)return;
  layer.className='pm-joint-layer';
  layer.setAttribute('aria-hidden','true');
  canvas.after(layer);
  const points=new Map(),links=[];
  function chain(names,color,radius){
    let previous;
    for(const name of names){
      const bone=bones[name];
      if(!bone){previous=null;continue;}
      if(!points.has(name))points.set(name,{bone,p:bone.position.clone(),color,radius});
      const {p}=points.get(name);
      if(previous)links.push([previous,p]);
      previous=p;
    }
  }
  chain(['Hips','Spine1','Spine2','Neck'],'#ffe3a0',2.9);
  for(const side of ['Left','Right']){
    const color=side==='Left'?'#91ffea':'#e1c3ff';
    chain([side+'Eye'],'#ffe3a0',1.9);
    chain(['Spine2',side+'Arm',side+'ForeArm',side+'Hand'],color,3.1);
    chain(['Hips',side+'UpLeg',side+'Leg',side+'Foot',side+'ToeBase'],color,3.1);
    for(const finger of ['Thumb','Index','Middle','Ring','Pinky']){
      chain([side+'Hand',...[1,2,3,4].map(i=>side+'Hand'+finger+i)],color,1.1);
    }
  }
  let scale;
  function resize(){
    layer.width=canvas.width;layer.height=canvas.height;
    layer.style.cssText=canvas.style.cssText;
    scale=layer.height/(canvas.offsetHeight||layer.height);
  }
  resize();
  return {resize,remove(){layer.remove();},draw(){
    const {width,height}=layer;
    ctx.clearRect(0,0,width,height);
    for(const {p,bone} of points.values()){
      p.setFromMatrixPosition(bone.matrixWorld).project(camera);
      p.x=(1+p.x)*width*.5;p.y=(1-p.y)*height*.5;
    }
    ctx.beginPath();
    for(const [a,b] of links){
      if(Math.abs(a.z)>1||Math.abs(b.z)>1)continue;
      ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);
    }
    ctx.lineWidth=scale*2;ctx.strokeStyle='rgba(30,17,49,.47)';ctx.stroke();
    ctx.lineWidth=scale;ctx.strokeStyle='rgba(255,255,255,.82)';ctx.stroke();
    ctx.strokeStyle='#25193e';
    for(const {p,color,radius} of points.values()){
      if(Math.abs(p.z)>1||p.x<0||p.x>width||p.y<0||p.y>height)continue;
      ctx.beginPath();ctx.arc(p.x,p.y,radius*scale*Math.sqrt(Math.max(1,camera.zoom)),0,Math.PI*2);
      ctx.fillStyle=color;ctx.fill();ctx.stroke();
    }
  }};
}

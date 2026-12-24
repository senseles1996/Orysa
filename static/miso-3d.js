// Grab3D Maine Coon Cat (CC0 1.0) • https://grab3d.com/models/animals/maine-coon-cat/
// Orysa mobile mesh, baked coat atlas, all 55 joints and five unabridged source motion clips.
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

// The lit coat and its silhouette fibres share Miso's existing atlas,
// uniforms and lighting. No additional texture or postprocessing pass.
function coatMaterial(cat,renderer) {
  let skin;
  const base={value:0};
  const style={value:0},phase={value:0},blink={value:0},alert={value:0},gaze={value:[0,0]};
  cat.traverse(obj=>{
    if(!obj.isMesh||!obj.material.map)return;
    if(obj.isSkinnedMesh)skin=obj;
    obj.material.map.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
    obj.material.onBeforeCompile=shader=>{
      shader.uniforms.uCoat=style;
      shader.uniforms.uBase=base;
      shader.uniforms.uWave=phase;
      shader.uniforms.uBlink=blink;
      shader.uniforms.uAlert=alert;
      shader.uniforms.uGaze=gaze;
      shader.vertexShader=`
        varying vec3 vFur,vRuff,vMaskNormal;
        #ifdef MISO_FIBRES
          attribute vec4 furLock;
          varying float vTip;
          uniform float uWave;
        #endif
      `+shader.vertexShader
        .replace('#include <begin_vertex>',`#include <begin_vertex>
          #ifdef MISO_FIBRES
            vTip=furLock.w==0.?1.:0.;
            vec3 sweep=furLock.xyz;
            sweep.x+=sweep.y*.092*sin(1.87*uWave+position.y*15.+position.z*11.);
            transformed+=sweep*vTip;
          #endif`)
        .replace('#include <project_vertex>', `
          vFur=position;
          // The long chest tufts are flat cards. Give them the common
          // curved normal of the ruff, transformed by the same skin.
          vec3 ruff=vec3(position.x,(position.y-.37)*.29,max(.035,position.z-.235));
          #ifdef USE_SKINNING
            ruff=mat3(skinMatrix)*ruff;
          #endif
          vRuff=normalMatrix*ruff;
          vec3 cheek=position-vec3(.018,.528,.391);
          cheek.z=max(.021,cheek.z);
          float pinna=smoothstep(.559,.591,position.y)*smoothstep(.28,.325,position.z)
                        *smoothstep(.011,.043,abs(position.x-.018));
          cheek=mix(cheek,vec3(cheek.x*.38,.01,.087),pinna);
          #ifdef USE_SKINNING
            cheek=mat3(skinMatrix)*cheek;
          #endif
          vMaskNormal=normalMatrix*cheek;
          #include <project_vertex>
          #ifdef MISO_FIBRES
            // Expand perpendicular to the projected strand. Its width
            // follows both the camera distance and companion scale.
            vec2 tangent=(normalMatrix*mat3(skinMatrix)*sweep).xy;
            vec2 wing=vec2(-tangent.y,tangent.x)/max(.00001,length(tangent));
            mvPosition.xy+=wing*furLock.w*length(modelViewMatrix[0].xyz);
            gl_Position=projectionMatrix*mvPosition;
          #endif`);
      shader.fragmentShader=`
        varying vec3 vFur,vRuff,vMaskNormal;
        uniform float uCoat,uBase,uWave,uBlink,uAlert;
        uniform vec2 uGaze;
        #ifdef MISO_FIBRES
          varying float vTip;
        #endif
        // Smooth, irregular variation across locks. The origin and flow are
        // in bind coordinates, so the coat cannot swim over a moving limb.
        float rootColour(vec2 p){
          vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
          q+=dot(q,q.yzx+33.33);
          return fract((q.x+q.y)*q.z);
        }
        float strandNoise(vec2 p){
          vec2 i=floor(p),f=fract(p);
          f=f*f*(3.-2.*f);
          return mix(mix(rootColour(i),rootColour(i+vec2(1.,0.)),f.x),
            mix(rootColour(i+vec2(0.,1.)),rootColour(i+vec2(1.)),f.x),f.y)-.5;
        }
      `+shader.fragmentShader
        .replace('#include <color_fragment>',`#include <color_fragment>
          // Keep individual light and dark tufts visible at phone scale.
          diffuseColor.rgb=max(vec3(0.),diffuseColor.rgb*1.085-.009);
          float fur=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
          float bib=smoothstep(.38,.82,fur);
          float stripe=smoothstep(.022,.29,fur);
          // Natural identities leave owned coats and their dyes untouched.
          if(uCoat==0.&&uBase==1.){
            float silver=fur*(1.04+.52*stripe);
            diffuseColor.rgb=silver*mix(vec3(.56,.66,.85),vec3(.86,.93,1.),stripe);
          }
          if(uCoat==0.&&uBase==2.){
            diffuseColor.rgb=fur*mix(vec3(2.22,.87,.225),vec3(1.13,.93,.65),bib);
          }
          if(uCoat==1.) diffuseColor.rgb=fur*mix(vec3(1.75,.53,.13),vec3(1.14,.98,.78),bib);
          if(uCoat==2.) diffuseColor.rgb=fur*mix(vec3(.47,.62,.82),vec3(1.04,1.10,1.16),stripe);
          if(uCoat==4.) diffuseColor.rgb=fur*mix(vec3(.42,.23,.22),vec3(1.19,.81,.60),stripe);
          if(uCoat==5.) diffuseColor.rgb=fur*mix(vec3(.40,.24,.80),vec3(.74,1.18,1.22),stripe);
          if(uCoat==6.) diffuseColor.rgb=fur*mix(vec3(.08,.43,.54),vec3(.77,1.31,1.14),stripe);
          if(uCoat==7.) diffuseColor.rgb=fur*mix(vec3(.93,.10,.18),vec3(1.7,.64,.22),stripe);
          if(uCoat==8.) diffuseColor.rgb=fur*mix(vec3(.23,.12,.58),vec3(.81,.56,1.36),stripe);
          if(uCoat==9.) diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.12,.74,.49),vec3(fur)*vec3(1.06,.95,.84),bib);
          float face=smoothstep(.412,.536,vFur.y)*smoothstep(.23,.39,vFur.z);
          if(uCoat==3.) diffuseColor.rgb=mix(fur*mix(vec3(.24,.17,.43),vec3(.89,.83,.99),bib),diffuseColor.rgb,face*.84);
          float ruff=smoothstep(.17,.265,vFur.z)*smoothstep(.14,.235,vFur.y)
                    *(1.-smoothstep(.415,.477,vFur.y));
          // Layer tapered wisps along the coat instead of the triangle
          // boundaries. Fade subpixel strands before they start to shimmer.
          float strand=atan(vFur.x,max(.085,vFur.z-.19))*(.88+vFur.y*.51);
          float strandFlow=strand*29.+vFur.y*13.;
          float fine=strand*343.+2.1*sin(41.*vFur.y+strand*19.)+.85*sin(strandFlow*3.);
          float detail=1.-smoothstep(.95,3.1,fwidth(fine));
          float tuft=.052*sin(strand*101.+vFur.y*21.+sin(strandFlow))+.092*detail*sin(fine);
          float roots=.78+.075*cos(21.*vFur.y+strand*4.);
          // Vary fibre length across locks. Filter the finer layer separately
          // so it fades at room scale and stays anchored during animation.
          float fibre=fine*1.73+3.2*sin(11.*strandFlow+vFur.y*23.);
          float resolved=1.-smoothstep(.65,2.7,fwidth(fibre));
          float tips=resolved*pow(.5+.5*cos(fibre),6.);
          float locks=ruff*(1.-face);
          diffuseColor.rgb*=mix(1.,roots+tuft,ruff);
          diffuseColor.rgb*=1.+locks*(.19*tips-.035*resolved);

          // Fine comb lines follow the brow, cheeks and ear tufts. Keep
          // their phase in bind space and filter them at the pixel footprint.
          float ear=smoothstep(.559,.591,vFur.y)*smoothstep(.28,.325,vFur.z)
                    *smoothstep(.011,.043,abs(vFur.x-.018));
          float head=max(ear,smoothstep(.424,.50,vFur.y)*smoothstep(.325,.403,vFur.z));
          float span=vFur.x-.018;
          float h=vFur.y-.52;
          float ridge=span/max(.76,1.+h*2.68);
          ridge+=smoothstep(.022,.073,abs(span))*sign(span)*h*.42;
          float warp=sin(182.*ridge+126.*h)+.37*sin(330.*ridge-284.*h);
          vec2 groom=vec2(ridge*995.+.36*warp,232.*vFur.y+90.*vFur.z);
          float width=fwidth(groom.x);
          float coarse=1.-smoothstep(.61,1.75,width);
          float fineScale=1.-smoothstep(.32,.79,width);
          float fibreDetail=0.;
          if(coarse*head>.01){
            float clumps=strandNoise(groom);
            float strands=strandNoise(groom*vec2(2.23,1.73)+clumps);
            fibreDetail=.43*coarse*clumps+.51*fineScale*strands;
          }
          diffuseColor.rgb*=1.+fibreDetail*head;
          // Soften the contrast of the pale inner-ear cards and preserve
          // the dark tufts at the outer tips on each natural colour.
          if(uCoat==0.){
            float inside=ear*smoothstep(.353,.387,vFur.z)*(1.-smoothstep(.625,.658,vFur.y));
            vec3 tuftColour=uBase==1.?vec3(.68,.625,.649):uBase==2.?vec3(.73,.41,.24):vec3(.52,.32,.235);
            diffuseColor.rgb=mix(diffuseColor.rgb,tuftColour*(1.+fibreDetail),.50*inside);
          }
          #ifdef MISO_FIBRES
            diffuseColor.a*=.68*(1.-smoothstep(.36,1.,vTip));
          #endif

          // The single atlas includes the eyes. Anchor the iris, silhouette and
          // catchlights to the two eye sockets in *bind* coordinates so they
          // remain aligned through head turns, the sleep clip and coat changes.
          if(vFur.z>.399 && vFur.y>.515 && vFur.y<.558){
            bool right=vFur.x>.021;
            vec2 eye=(vFur.xy-(right?vec2(.0468,.5376):vec2(-.009,.5367))) /
                     (right?vec2(.0110,.0083):vec2(.0125,.0086));
            float side=right?1.:-1.;
            eye.y-=eye.x*side*.16;
            float height=1.-uBlink*.965;
            float lid=length(vec2(eye.x,eye.y/height));
            float perimeter=length(eye);
            if(perimeter<1.48){
              // Dark lash line around a honey iris with a variable pupil.
              vec2 uv=eye-uGaze;
              float rho=length(uv);
              float spoke=sin(atan(uv.y,uv.x)*23.+3.*rho);
              vec3 iris=mix(vec3(.32,.115,.02),vec3(1.,.81,.31),clamp(.5-.6*uv.y,0.,1.));
              if(uCoat==2.||uCoat==3.||uCoat==5.||uCoat==8.)
                iris=mix(vec3(.024,.14,.27),vec3(.47,1.,.97),clamp(.5-.6*uv.y,0.,1.));
              if(uBase==1.)iris=mix(vec3(.021,.17,.142),vec3(.55,.995,.72),clamp(.55-.62*uv.y,0.,1.));
              if(uBase==2.)iris=mix(vec3(.11,.115,.018),vec3(.89,.99,.36),clamp(.51-.7*uv.y,0.,1.));
              iris*=.88+.12*spoke;
              float pupil=length(uv/vec2(.40+.11*uAlert,.75));
              iris=mix(vec3(.007,.005,.012),iris,smoothstep(.83,1.,pupil));
              iris*=1.-.72*smoothstep(.62,1.,rho);
              float glint=1.-smoothstep(.079,.203,length(uv-vec2(-.21,.31)));
              glint+=.14*(1.-smoothstep(.18,.54,length(uv-vec2(-.31,.47))));
              glint+=.57*(1.-smoothstep(.03,.125,length(uv-vec2(.30,-.38))));
              iris=mix(iris,vec3(1.9,2.,2.2),glint);
              vec3 lash=vec3(.024,.012,.008);
              vec3 skin=mix(vec3(.078,.042,.022),vec3(.28,.155,.082),clamp(.5+.5*eye.y,0.,1.));
              vec3 eyelid=mix(diffuseColor.rgb,skin,uBlink*.94);
              vec3 eyeColor=mix(lash,iris,1.-smoothstep(.76,1.015,lid));
              float openEye=1.-smoothstep(.96,1.24,length(vec2(eye.x,eye.y/(height+.065))));
              diffuseColor.rgb=mix(diffuseColor.rgb,mix(eyelid,eyeColor,openEye),1.-smoothstep(1.08,1.39,perimeter));
            }
          }`)
        .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
          #ifdef MISO_FIBRES
            normal=normalize(vNormal);
          #else
            normal=normalize(mix(normal,normalize(vRuff),ruff*.72));
            normal=normalize(mix(normal,normalize(vMaskNormal),head*(.68+.23*ear)));
          #endif`)
        .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
          float edge=1.-abs(dot(normal,normalize(vViewPosition)));
          float silk=edge*edge*(.015+.115*fur+locks*(.025+.16*tips));
          #ifdef MISO_FIBRES
            silk+=.033*(.4+stripe)*(.35+.65*vTip);
          #endif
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
            totalEmissiveRadiance+=ribbons*(1.-face*.93)*(1.-ruff*.42)*(.022+.51*fur+.36*edge*edge+.25*thread*stripe+pulse*.53*stripe);
          }
          if(uCoat==9.){
            float spark=pow(.5+.5*sin(83.*vFur.z+32.*vFur.y-uWave*1.42),9.);
            totalEmissiveRadiance+=vec3(1.,.42,.035)*spark*stripe*(.12+.39*(1.-smoothstep(-.26,.05,vFur.z)));
          }`);
    };
  });
  return {style,base,phase,blink,alert,gaze,fibres:skin&&coatFibres(skin)};
}

// Use actual bind vertices as roots so every fibre gets the exact UV, joint
// indices and skin weights of the coat. One tapered triangle per lock, one
// additional transparent draw. No extra textures, bones or per-frame uploads.
function coatFibres(skin){
  const a=skin.geometry.attributes;
  if(!a.position||!a.uv||!a.skinWeight||!a.skinIndex||!skin.geometry.index)return;
  // This pack uses normalized byte weights and 55 joints. Keep the base
  // material on any replacement GLB with an incompatible joint layout.
  if(skin.skeleton.bones.length>256||a.skinWeight.itemSize!==4||a.skinIndex.itemSize!==4)return;
  const budget=Math.min(6800,a.position.count);
  const count=budget*3,geometry=new skin.geometry.constructor();
  const Attr=skin.geometry.index.constructor;
  const position=new Float32Array(count*3),normal=new Float32Array(count*3);
  const uv=new Uint16Array(count*2),index=new Uint8Array(count*4),weights=new Uint8Array(count*4);
  const lock=new Float32Array(count*4);
  let seed=16807,n=0;
  const noise=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
  const getter=['getX','getY','getZ','getW'];
  // The source is grouped by body region. Interleave roots across the whole
  // animal so lowering the draw range preserves coverage everywhere.
  for(let k=0;k<a.position.count&&n<count;k++){
    const i=k*15589%a.position.count;
    const x=a.position.getX(i),y=a.position.getY(i),z=a.position.getZ(i);
    const ear=y>.58&&z>.32,cheek=y>.442&&z>.329;
    const bib=y<.465&&z>.205,tail=z<-.20;
    if(y<.106||(cheek&&z>.416&&Math.abs(x-.019)<.057&&y<.578))continue;
    if(!cheek&&!bib&&noise()<(tail ? .61 : .35))continue;
    const dx=x-(cheek ? .018 : tail ? .013 : 0),side=dx<0 ? -1 : 1;
    const fuzz=noise(),fluff=noise();
    // Comb the ears upward, the cheeks away from the eyes and the tail
    // toward its tip. Retain the shorter, denser coat over the legs.
    const nx=dx*(ear ? 15 : 10),ny=ear ? .52 : tail ? (y-.505)*3.2 : (y-.36)*4.5;
    const nz=ear ? .94 : cheek ? (z-.354)*11 : bib ? (z-.257)*6 : tail ? -.49 : -.14;
    const mag=Math.hypot(nx,ny,nz)||1;
    const length=(ear ? .020 : cheek ? .025 : bib ? .036 : tail ? .031 : .021)*(.36+.64*fluff);
    const vx=length*(nx/mag*.54+side*(cheek ? .35 : .09)+.35*(fuzz-.5));
    const vy=length*((ear ? .95 : tail ? .4 : cheek ? -.75 : -.88)+.26*(noise()-.5)+ny/mag*.35);
    const vz=length*(nz/mag*.41+(ear ? .06 : bib ? .09 : tail ? -.53 : -.31)+.17*(noise()-.5));
    const width=(ear ? .00086 : .00115)*(.42+.58*fuzz);
    for(let j=0;j<3;j++,n++){
      position[n*3]=x;position[n*3+1]=y;position[n*3+2]=z;
      normal[n*3]=nx/mag;normal[n*3+1]=ny/mag;normal[n*3+2]=nz/mag;
      uv[n*2]=Math.round(a.uv.getX(i)*65535);
      uv[n*2+1]=Math.round(a.uv.getY(i)*65535);
      for(let b=0;b<4;b++){
        index[n*4+b]=a.skinIndex[getter[b]](i);
        weights[n*4+b]=Math.round(a.skinWeight[getter[b]](i)*255);
      }
      lock[4*n]=vx;lock[4*n+1]=vy;lock[4*n+2]=vz;
      lock[4*n+3]=j===2?0:j===0?-width:width;
    }
  }
  geometry.setAttribute('position',new Attr(position,3));
  geometry.setAttribute('normal',new Attr(normal,3));
  geometry.setAttribute('uv',new Attr(uv,2,true));
  geometry.setAttribute('skinIndex',new Attr(index,4));
  geometry.setAttribute('skinWeight',new Attr(weights,4,true));
  geometry.setAttribute('furLock',new Attr(lock,4));
  geometry.setDrawRange(0,n);
  const mat=skin.material.clone();
  mat.defines={...mat.defines,MISO_FIBRES:1};
  mat.onBeforeCompile=skin.material.onBeforeCompile;
  mat.transparent=true;mat.depthWrite=false;mat.forceSinglePass=true;
  const fibres=new skin.constructor(geometry,mat);
  fibres.name='miso-fibres';
  fibres.bind(skin.skeleton,skin.bindMatrix);
  fibres.frustumCulled=false;
  fibres.userData.vertexCount=n;
  skin.parent.add(fibres);
  return fibres;
}

// Ten tapered whiskers in a single draw call, attached to the head joint of
// this mesh. Each strand curves away from the muzzle and down at its tip.
function whiskers(cat,head,coat){
  let skin;
  cat.traverse(o=>{if(o.isSkinnedMesh&&o.name!=='miso-fibres')skin=o;});
  const joint=skin?.skeleton.bones.indexOf(head);
  if(!(joint>=0)||!skin.geometry.index)return;
  const geometry=new skin.geometry.constructor(),Attr=skin.geometry.index.constructor;
  const xyz=[],normals=[],joints=[],weights=[],faces=[],taper=[];
  for(const side of [-1,1]){
    for(let row=0;row<5;row++){
      const first=xyz.length/3;
      const spread=(row-2)*.0155;
      const reach=.127-.009*Math.abs(row-2)+side*.003*Math.cos(row*3.6);
      const bend=.024+.004*Math.sin(row*2.9+side*.78);
      for(let i=0;i<=8;i++){
        const t=i/8;
        const x=.024+side*(.020+reach*t);
        const y=.487+(row-2)*.0024+spread*t+.009*Math.sin(t*2.85)-bend*t*t;
        const z=.473-side*.004+.041*Math.sin(t*2.48)-.007*t;
        const radius=.00049*(1-.83*t);
        for(const edge of [-1,1]){
          xyz.push(x,y+edge*radius,z);taper.push(t);
          normals.push(0,0,1);joints.push(joint,0,0,0);weights.push(1,0,0,0);
        }
        if(i){
          const k=first+2*i;
          faces.push(k-2,k-1,k,k-1,k+1,k);
        }
      }
    }
  }
  geometry.setAttribute('position',new Attr(new Float32Array(xyz),3));
  geometry.setAttribute('normal',new Attr(new Float32Array(normals),3));
  geometry.setAttribute('skinIndex',new Attr(new Uint16Array(joints),4));
  geometry.setAttribute('skinWeight',new Attr(new Float32Array(weights),4));
  geometry.setIndex(faces);
  geometry.setAttribute('taper',new Attr(new Float32Array(taper),1));
  const mat=skin.material.clone();
  mat.map=null;mat.color.setHex(0xffedd4);
  mat.transparent=true;mat.opacity=.65;mat.depthWrite=false;mat.forceSinglePass=true;
  if(coat)mat.onBeforeCompile=shader=>{
    shader.uniforms.uWave=coat.phase;
    shader.uniforms.uAlert=coat.alert;
    shader.vertexShader='attribute float taper;varying float vReach;uniform float uWave,uAlert;\n'+shader.vertexShader
      .replace('#include <begin_vertex>',`#include <begin_vertex>
        vReach=taper;
        float flex=taper*taper;
        transformed.y+=flex*(.0024*sin(uWave*2.7+position.y*37.)+.005*uAlert);
        transformed.z+=flex*.007*uAlert;`);
    shader.fragmentShader='varying float vReach;\n'+shader.fragmentShader
      .replace('#include <color_fragment>',`#include <color_fragment>
        diffuseColor.a*=.99-.5*smoothstep(.49,1.,vReach);`);
  };
  const strands=new skin.constructor(geometry,mat);
  strands.name='miso-whiskers';
  strands.bind(skin.skeleton,skin.bindMatrix);
  strands.frustumCulled=false;
  skin.parent.add(strands);
  return strands;
}

// These three meshes are authored in the bind space of the mobile Maine Coon.
// Reuse the skin, bone transforms and webgl context, including in the games.
async function fitGear(api,cat,url,signal){
  let skin;
  cat.traverse(o=>{if(o.isSkinnedMesh)skin=o;});
  if(!skin)throw Error('missing skin');
  const res=await fetch(url('/static/miso-gear.glb'),{signal});
  if(!res.ok)throw Error('missing gear');
  const bundle=await new api.GLTFLoader().parseAsync(await res.arrayBuffer(),'');
  if(signal.aborted)return;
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

export function mountMiso({room,portrait,dialog,home,hero,nap,tip,reply,url,t,onPet,onStroke}) {
  const lifetime=new AbortController();
  const {signal}=lifetime;
  let context;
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
  let arrival=0,cuteTime=0,angle=yaw,zoom=0,resting=0,resetPose;
  const clock=()=>performance.now()/1000;
  let greeting=null,coat=0,game=null,inFrame=true;
  // The short reaction lives on the same clock as the mixer. Pausing an
  // arcade game freezes the pose, and repeated pickups do not restart it.
  let reaction=0,reactionAge=1,patTime=0;
  let stroke=null,strokeTimer;
  const toy={x:0,y:0,tx:0,ty:0,swat:-1};
  const hint=t('Погладь голівку, і дивись на вушка','Stroke the head to get a purr');
  let moment=null;
  // Idle accents use the existing rig and clock. They never start a game,
  // spend a care action or put an awake pet into the server's sleep state.
  let activity='',activityAt=0;
  const accent={yaw:0,nod:0,roll:0,lids:0,paw:0,tail:0};
  function setActivity(kind){
    kind=kind||'';
    if(activity===kind)return;
    activity=kind;
    activityAt=clock();
    view.dataset.activity=kind||'idle';
  }
  function animateActivity(time,enabled,blend){
    let yaw=0,nod=0,roll=0,lids=0,paw=0,tail=0;
    const age=time-activityAt;
    const wave=Math.sin(age*1.24);
    if(enabled)switch(activity){
      case 'morning_groom':case 'groom':{
        const beat=age%8;
        const groom=ease(beat/.8)*ease((4.8-beat)/.92);
        yaw=-.29*groom;roll=-.14*groom;
        nod=(.29+.075*Math.cos(beat*5.3))*groom;
        paw=.8*groom;lids=.54*groom;
        break;
      }
      case 'play_ball':{
        const phase=age%5.2;
        yaw=.25*Math.sin(phase*2.4166);nod=.16;
        paw=ease((phase-.75)/.3)*ease((1.63-phase)/.43);
        tail=.25*Math.sin(phase*3.625);
        break;
      }
      case 'daydream':case 'window':
        yaw=.22+.11*wave;nod=-.105;roll=.067*wave;break;
      case 'stroll':
        yaw=.25*wave;nod=.062*Math.cos(age*1.8);tail=.21*wave;break;
      case 'bowl':
        nod=.15+.1*wave;roll=.075*wave;break;
      case 'dozing':case 'sun_nap':case 'night_sleep':
        nod=.16+.026*wave;roll=-.08;lids=activity==='night_sleep'?1:.7+.25*wave;break;
      case 'welcome':
        roll=.17*wave*ease((5-age)/2);tail=.28*Math.sin(age*3.7)*ease((6-age)/3);nod=-.065;break;
    }
    accent.yaw+=(yaw-accent.yaw)*blend;
    accent.nod+=(nod-accent.nod)*blend;
    accent.roll+=(roll-accent.roll)*blend;
    accent.lids+=(lids-accent.lids)*blend;
    accent.paw+=(paw-accent.paw)*blend;
    accent.tail+=(tail-accent.tail)*blend;
  }
  function express(kind){
    if(game||sleeping||playing||fitting||reduced.matches)return;
    moment={kind,start:clock()};
    render();
  }
  function react(kind){
    if(!game||reduced.matches||chase.paused)return;
    if(kind>0&&reactionAge<.43)return;
    reaction=kind;reactionAge=0;
  }
  const rooms={
    meadow:[0xe1dcff,0x8f9fff],bay:[0xc4faff,0x77e4ff],express:[0xffe6ec,0xf789ff]
  };
  let stageLight=null;
  const chase={speed:0,jump:0,hit:0,paused:false,progress:0,look:0,riding:false};
  let outfit='natural',fitting=false,companionBase=0;
  function companion(id){
    const next=id==='luna'?1:id==='leo'?2:0;
    if(next===companionBase&&view.dataset.companion)return;
    companionBase=next;
    view.dataset.companion=['miso','luna','leo'][companionBase];
    updatePoster();
    render();
  }
  function updatePoster(){
    poster.style.filter=outfit!=='natural'?'':[
      '', 'grayscale(1) brightness(1.23) sepia(.2) hue-rotate(150deg)',
      'sepia(.7) saturate(1.8) brightness(1.12)'
    ][companionBase];
  }
  const motes=document.createElement('span');
  motes.className='pet-motes';
  motes.setAttribute('aria-hidden','true');
  view.append(motes);
  function dress(key){
    outfit=key;
    updatePoster();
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
      fitGear(actor.api,actor.cat,url,signal).then(gear=>{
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
    const name=[t('Місо','Miso'),t('Луна','Luna'),t('Лео','Leo')][companionBase];
    const message=days>=7?t(name+' муркоче поруч',name+' purrs beside you'):
      t(companionBase===1?'Луна відгукнулася':name+' відгукнувся',name+' answers you');
    room.dataset.greeting=shared?'together':'miso';
    room.setAttribute('aria-description',message);
    reply.textContent=message;
    greeting={start,layer,actor,days,timer:setTimeout(stopCall,move||shared?5300:2400)};
    render();
  }
  let pair=null,pending=null;
  function paired(id){
    if(id)portrait.dataset.petWith=String(id);
    else delete portrait.dataset.petWith;
    portrait.dispatchEvent(new CustomEvent('petwithchange',{detail:id}));
  }
  function leavePair(){
    if(!pending&&!pair)return;
    pending?.abort();pending=null;
    if(pair){
      stopStroke();gesture=null;
      pair.close();pair=null;
      yaw=angle=-.65;
      cuteTime=patTime=0;
      if(live){
        live.mixer.stopAllAction();pose='';
        live.coat.gaze.value.fill(0);
        live.coat.blink.value=live.coat.alert.value=0;
      }
    }
    paired(0);
  }
  const canPair=()=>live&&detail&&dialog.open&&!home.hidden&&!fitting&&!game&&!playing&&
    !sleeping&&!closeUp&&!signal.aborted;
  async function petWith(id){
    if(id===0){leavePair();render();return true;}
    if((id!==15&&id!==17)||!canPair())return false;
    pending?.abort();
    if(pair?.id===id){pending=null;pair.pat(clock());render();return true;}
    const request=pending=new AbortController();
    try{
      const {createPetting}=await import(url('/static/miso-petting.js'));
      if(request.signal.aborted)return false;
      const next=await createPetting(live,id,url,request.signal);
      if(request.signal.aborted||!canPair()){next.close();return false;}
      stopStroke();gesture=null;moment=null;
      clearTimeout(resetPose);
      feedTime=arrival=cuteTime=patTime=zoom=resting=0;
      pair?.close();pair=next;
      live.mixer.stopAllAction();pose='';
      pair.mount(clock());
      render();
      paired(id);
      return true;
    }catch{
      if(!request.signal.aborted&&pair?.id===id){leavePair();render();}
      return false;
    }finally{
      if(pending===request)pending=null;
    }
  }
  function wake() {
    sleeping=false;
    nap.setAttribute('aria-pressed','false');
    nap.textContent=t('Спати','Sleep');
  }
  function setSleep(on) {
    if(playing||sleeping===on)return;
    if(on)leavePair();
    if(!on)wake();
    else {
      sleeping=true;
      nap.setAttribute('aria-pressed','true');
      nap.textContent=t('Розбудити','Wake up');
      patTime=cuteTime=feedTime=0;
    }
    render();
  }
  function pet() {
    if(playing||sleeping)return;
    stopStroke();
    onPet?.();
    if(pair){pair.pat(clock());render();return;}
    patTime=clock()+1.45;
    if(closeUp){render();return;}
    cuteTime=clock()+6.3;
    clearTimeout(resetPose);
    resetPose=setTimeout(()=>render(),6350);
    render();
  }
  // The sleep clip lies on the other flank. Keep the muzzle in view
  // when switching between the portrait lens and a full-body turn.
  const sleepAngle=()=>resting*(closeUp?1.07:1.57);
  function turn(delta) {
    if(pair)return;
    yaw+=delta;
    angle=yaw+sleepAngle();
    render();
  }
  // Project the head once at contact. Its position depends on the lens,
  // animation and turn angle. Avoid a mesh raycast on every touch move.
  function headSpot(e) {
    if(game||sleeping||fitting||!detail||feedTime>clock())return null;
    const rect=canvas.getBoundingClientRect();
    const {head,focus,camera}=live;
    const point=pair?focus.copy(pair.focus):head.getWorldPosition(focus);
    const radius=Math.max(32,.15*rect.height*camera.projectionMatrix.elements[5]/(2*point.distanceTo(camera.position)));
    point.project(camera);
    const x=rect.left+(1+point.x)*rect.width/2;
    const y=rect.top+(1-point.y)*rect.height/2;
    return Math.hypot(e.clientX-x,e.clientY-y)<radius?{x,y,radius}:null;
  }
  function stopStroke(){
    if(!stroke)return;
    clearTimeout(strokeTimer);
    stroke=null;
    tip.removeAttribute('data-purring');
    tip.textContent=hint;
  }
  function nuzzle(e,spot){
    if(Math.hypot(e.clientX-spot.x,e.clientY-spot.y)>spot.radius*1.4)return;
    const now=clock();
    if(!stroke){
      stroke={start:now,side:0};
      onStroke?.();
      tip.textContent=t('Мур-р-р…','Purr…');
      tip.setAttribute('data-purring','');
      patTime=0;
    }
    pair?.pat(now);
    stroke.target=Math.max(-1,Math.min(1,(e.clientX-spot.x)/spot.radius));
    stroke.last=now;
    clearTimeout(strokeTimer);
    strokeTimer=setTimeout(stopStroke,1200);
  }
  portrait.onpointerdown=e=>{
    if(!live||playing||!e.isPrimary||e.button!==0||gesture)return;
    portrait.setPointerCapture(e.pointerId);
    gesture={id:e.pointerId,start:e.clientX,x:e.clientX,y:e.clientY,spot:headSpot(e)};
  };
  portrait.onpointermove=e=>{
    if(gesture?.id!==e.pointerId||!portrait.hasPointerCapture(e.pointerId))return;
    // Lock the gesture at the first deliberate movement. A normal drag
    // turns the coat, a vertical motion leaves scrolling to the browser.
    if(!gesture.mode){
      const dx=Math.abs(gesture.start-e.clientX),dy=Math.abs(gesture.y-e.clientY);
      if(Math.max(dx,dy)<7)return;
      gesture.mode=dy>dx?'scroll':gesture.spot||pair?'stroke':'turn';
    }
    if(gesture.mode==='turn')turn((e.clientX-gesture.x)*5.4/portrait.clientWidth);
    if(gesture.mode==='stroke'&&gesture.spot)nuzzle(e,gesture.spot);
    gesture.x=e.clientX;
  };
  portrait.onpointerup=e=>{
    if(gesture?.id!==e.pointerId||!portrait.hasPointerCapture(e.pointerId))return;
    if(!gesture.mode){
      if(gesture.spot)nuzzle(e,gesture.spot);
      else pet();
    }
    gesture=null;
  };
  portrait.oncontextmenu=e=>{if(gesture?.spot&&e.pointerType!=='mouse')e.preventDefault();};
  portrait.onlostpointercapture=portrait.onpointercancel=e=>{
    if(e.pointerId===gesture?.id)gesture=null;
  };
  portrait.onkeydown=e=>{
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault();turn(e.key==='ArrowLeft'?-.4:.4);
    }
  };
  portrait.onclick=e=>{if(!live||e.detail===0)pet();};
  wake();

  function render(now=performance.now()) {
    if(!visible||!live)return;
    const {mixer,actions,cat,camera,renderer,scene,neck,head,fill}=live;
    const dt=Math.min(.09,Math.max(0,(now-last)/1000));
    last=now;
    const time=now/1000;
    if(!detail||game||fitting||sleeping||playing||feedTime>time){
      if(gesture?.spot)gesture=null;
      stopStroke();
    }
    if(stroke)stroke.side+=(stroke.target-stroke.side)*(1-Math.exp(-11*dt));
    const purr=stroke&&!reduced.matches?ease((time-stroke.start)/.26)*ease((stroke.last+1.15-time)/.84):0;
    if(moment&&(!detail||fitting||game||playing||sleeping||closeUp||reduced.matches||
       gesture||patTime>time||feedTime>time||time-moment.start>=2.85))moment=null;
    const age=moment?time-moment.start:0;
    const attention=moment?ease(age/.42)*ease((2.85-age)/.86):0;
    const gold=moment?.kind==='gold'?attention:0;
    const hello=moment?.kind==='reunion'?attention:0;
    const spark=moment?.kind==='firefly'?attention:0;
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
    live.coat.base.value=companionBase;
    const fibres=live.coat.fibres;
    if(fibres){
      const width=canvas.width;
      fibres.visible=!leanMode&&width>=320;
      if(fibres.visible){
        const count=fibres.userData.vertexCount;
        fibres.geometry.setDrawRange(0,width<640?Math.min(count,2700*3):count);
      }
    }
    const gear=live.gear?.get(outfit);
    if(gear)gear.pulse.value=reduced.matches ? .34 : .5+.5*Math.cos(time*2.0944);
    if(game&&!chase.paused)reactionAge+=dt;
    const beat=game&&!reduced.matches?ease(reactionAge/.13)*ease((.64-reactionAge)/.4):0;
    const reward=reaction>0?beat:0,flinch=reaction<0?beat:0;
    const touch=game||reduced.matches?0:ease((time+1.45-patTime)/.24)*ease((patTime-time)/.58);
    const walking=game&&!chase.riding&&Math.abs(chase.speed)>.04;
    const sprint=game&&(chase.jump>0||Math.abs(chase.speed)>(pose==='run'?.45:.78));
    const motion=pair?'idle':game?(sprint?'run':walking?'walk':'idle'):coming||approach||retreat?'walk':sleeping?'sleep':playing||cuteTime>time?'act-cute':'idle';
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
    resting+=((sleeping?1:0)-resting)*blend;
    const target=game&&chase.riding?Math.PI-.29*chase.look:game?(walking?Math.sign(chase.speed)*1.15:(chase.look||-1)*.68):coming||approach?-1.42:detail?yaw:
      s>3.42&&s<4.54?1.34:-.68-.31*together;
    const facing=target+sleepAngle();
    angle+=Math.atan2(Math.sin(facing-angle),Math.cos(facing-angle))*blend;
    cat.rotation.y=angle;
    // Face the light and counterbalance a lane change on the hoverboard.
    cat.rotation.z=game&&chase.riding&&!reduced.matches?chase.look*.048:0;
    const offset=Math.max(0,arrival-time)*.86;
    cat.position.x=offset-Math.sin(angle)*(.055+resting*.065);
    const lift=game?reward*.015-flinch*.021:sleeping?-.032:0;
    cat.position.y+=(lift-cat.position.y)*blend;
    view.style.setProperty('--step',offset*76+'%');
    camera.position.set(0,.69+.16*zoom-.1*resting,2.12+.68*zoom+.08*resting);
    camera.lookAt(0,.371+.145*zoom-(detail ? .145 : .06)*resting,0);
    const light=!detail&&hero.querySelector('.pm-set:not([hidden])')?.dataset.light;
    fill.color.setHex(stageLight?stageLight[0]:detail?0xe6efff:light==='0'?0xdfeeff:light==='2'?0xffc7e7:0xffe0c0);
    live.rim.color.setHex(stageLight?stageLight[1]:0xffe8c8);
    live.rim.intensity=stageLight?3.3:2.45+gold*(.85+.45*Math.cos(6*age));
    if(gold)live.rim.color.setHex(0xffc65e);
    if(reduced.matches) {
      if(changed)mixer.setTime(lean?1.3:.28);
    } else {
      // One gathered-to-extended stride through the airborne part of the leap.
      if(game&&chase.jump>0){
        actions.run.time=.035+.28*chase.progress;
        mixer.update(dt*.15);
      }else mixer.update(dt*(walking&&!sprint?1.45:1));
    }
    if(pair){
      live.contacts.hidden=true;
      if(live.whiskers)live.whiskers.visible=true;
      try{
        pair.draw(time,reduced.matches,stroke?stroke.side*purr:0);
        renderer.render(scene,camera);
      }finally{
        pair.restore();
        for(const {bone,rest} of live.parts)bone.quaternion.copy(rest);
      }
      return;
    }
    // Apply the secondary motions over the pose and restore the joints
    // after drawing. No rotation carries over into the next mixer step.
    const nod=feedTime-time;
    const still=reduced.matches;
    const gaze=live.coat.gaze.value;
    const focus=still||sleeping||greeting||game||playing?0:
      ease((time+6.3-cuteTime)/.42)*ease((cuteTime-time)/.7);
    const scan=still||sleeping?0:Math.sin(time*.91+.6*Math.sin(time*.55));
    // Smooth the target on the render clock. Touch events do not create
    // another frame loop, and opening a game releases the toy immediately.
    const hunting=detail&&!fitting&&!game&&!sleeping&&!still;
    toy.x+=((hunting?toy.tx:0)-toy.x)*blend;
    toy.y+=((hunting?toy.ty:0)-toy.y)*blend;
    const available=!still&&!sleeping&&!game&&!fitting&&!closeUp&&!greeting&&!coming&&
      !playing&&!moment&&!gesture&&!stroke&&motion==='idle'&&patTime<=time&&feedTime<=time&&
      !toy.tx&&!toy.ty&&time-toy.swat>.55&&!home.classList.contains('tossing');
    animateActivity(time,available,available?blend:1);
    const gazeX=game?Math.max(-1,Math.min(1,chase.look||chase.speed)):scan*.62*(1-Math.abs(toy.x))+toy.x;
    const gazeY=game ? .12+Math.max(0,chase.jump)*.09 : .085*Math.cos(time*1.8)-.12*toy.y;
    gaze[0]+=((still?0:gazeX*.125*(1-attention))-gaze[0])*blend;
    gaze[1]+=((still?0:gazeY*(1-attention)+gold*.13)-gaze[1])*blend;
    // Uneven intervals and a slower affectionate blink after a tap.
    const cycle=(time+.22*Math.sin(time*.79))%5.24;
    const blink=still?0:ease(cycle/.085)*ease((.235-cycle)/.135);
    const eyes=live.coat;
    const slowBlink=hello*ease((age-.49)/.34)*ease((1.43-age)/.49);
    eyes.blink.value=Math.max(resting,accent.lids,blink*(1-attention),slowBlink,flinch*.86,touch*.91,.98*purr);
    eyes.alert.value=Math.max(reward,focus,lean,attention);
    if(spark){gaze[0]+=.13*spark*blend;gaze[1]+=.12*spark*blend;}
    if(!still&&!sleeping){
      for(const part of live.parts)part.rest.copy(part.bone.quaternion);
      const [left,right,tail,tip]=live.parts;
      const flick=Math.pow(Math.max(0,Math.cos(time*1.18)),36)*Math.sin(23*time);
      if(game){
        neck.rotateX(-.34*chase.jump-.22*chase.hit-.13*reward+.12*flinch);
        head.rotateZ(.10*reward-.095*flinch);
        head.rotateY((chase.riding ? .28 : .13)*gazeX);
        tail.bone.rotateX(-.31*chase.jump+.14*reward);
        tip.bone.rotateY(.29*reward*Math.sin(reactionAge*12));
      }else if(together>0){
        const purr=greeting.days>=7?.048*Math.sin(s*11):0;
        neck.rotateX(-together*(.42+purr));
        neck.rotateZ(.17*together*Math.sin(s*3));
      }else if(nod>0&&nod<1.8){
        neck.rotateX(.38*Math.sin(nod*Math.PI/1.8));
      }else if(!approach&&!retreat&&!coming){
        // Let him make eye contact in the default three-quarter portrait;
        // dragging to inspect the coat still gives a full turn.
        head.rotateY(.37*toy.x+accent.yaw);
        if(available){
          head.rotateZ(accent.roll);
          neck.rotateX(accent.nod);
          tip.bone.rotateY(accent.tail);
          if(accent.paw>0){
            const [upper,elbow,wrist]=live.foreleg;
            upper.rotateX(-.48*accent.paw);
            elbow.rotateX(-.37*accent.paw);
            wrist.rotateX(.57*accent.paw);
          }
        }
        neck.rotateX(.2*toy.y);
        const turnToViewer=Math.max(0,Math.cos(angle))*(1-lean);
        const idle=1-attention;
        head.rotateY(idle*(-.32*Math.sin(angle)*turnToViewer+.074*scan)-.43*Math.sin(angle)*attention);
        head.rotateX(idle*(-.045*Math.sin(time*1.02)-.11*touch));
        head.rotateZ(idle*(.038*Math.cos(time*1.26)+.14*touch+.055*focus)+hello*.21+gold*.13*Math.sin(4.7*age));
        neck.rotateX(idle*.016*Math.sin(time*2.79)+.15*slowBlink-.09*hello-.12*gold);
        if(purr){
          // Press the cheek into the hand. The ears ease out, then the
          // tail tip curls back as the head settles and eyes open.
          const side=stroke.side,phase=time-stroke.start;
          head.rotateY(.25*side*purr);
          head.rotateZ(-.27*side*purr);
          neck.rotateX(-(.19+.025*Math.sin(phase*8))*purr);
          tail.bone.rotateX(.31*purr);
          tip.bone.rotateY(.46*Math.sin(phase*4.6-.45)*purr);
        }
        const reach=time-toy.swat;
        if(hunting&&reach>=0&&reach<.53){
          const [upper,elbow,wrist]=live.foreleg;
          const catchBeat=ease(reach/.13)*ease((.53-reach)/.36);
          upper.rotateX(-.28*catchBeat);
          elbow.rotateX(-.18*catchBeat);
          wrist.rotateX(.41*catchBeat);
          head.rotateZ(-.08*catchBeat);
        }
        if(moment){
          // On first gold the near forepaw reaches forward, curls once,
          // then settles back while the ears and tail finish the gesture.
          tail.bone.rotateX(.24*attention);
          tip.bone.rotateY(.34*attention*Math.sin(age*(gold?5.4:2.9)));
          if(spark){
            head.rotateY(.42*spark);
            neck.rotateX(-.19*spark);
            head.rotateZ(.12*spark);
          }
          const paw=(gold+spark)*ease((age-.17)/.49)*ease((1.95-age)/.62);
          if(paw){
            const [upper,elbow,wrist]=live.foreleg;
            upper.rotateX(-.54*paw);
            elbow.rotateX(-.45*paw);
            wrist.rotateX((.69-.26*Math.cos(6.5*age))*paw);
          }
        }
      }
      const perk=.12*reward-.19*flinch-.14*touch+.14*gold-.085*hello-.24*purr;
      left.bone.rotateZ(.17*flick+perk);
      right.bone.rotateZ(-.10*flick-.065*Math.sin(time*2.1)*lean-perk);
      tail.bone.rotateY((.09+.08*lean)*Math.sin(2.35*time));
      tip.bone.rotateY((.16+.12*lean)*Math.sin(2.35*time-.7));
    }
    if(closeUp&&detail&&!playing&&!game) {
      const p=live.head.getWorldPosition(live.focus);
      camera.position.set(p.x,p.y+.12,p.z+.94);
      camera.lookAt(p.x,p.y-.014,p.z);
    }
    if(live.whiskers)live.whiskers.visible=detail&&!game;
    renderer.render(scene,camera);
    // Project the four toes behind the transparent canvas. A raised paw
    // casts a softer shadow on the cushion. No extra GPU pass or RAF.
    const grounded=detail&&!sleeping&&!game&&!closeUp&&!playing&&!fitting&&motion==='idle';
    if(live.contacts.hidden===grounded)live.contacts.hidden=!grounded;
    if(grounded)for(const {bone,dot,point} of live.paws){
      point.setFromMatrixPosition(bone.matrixWorld);
      const height=point.y;
      point.y=.012;
      point.project(camera);
      dot.style.transform='translate('+((1+point.x)*500-50).toFixed(1)+'%,'+
        ((1-point.y)*1250-50).toFixed(1)+'%)';
      dot.style.opacity=String(.82*ease((.12-height)/.085));
    }
    if(!still&&!sleeping)for(const part of live.parts)part.bone.quaternion.copy(part.rest);
  }
  // Downshift after repeated missed frames. Keep the mesh and fur atlas
  // intact, and avoid allocating a second render surface on weaker phones.
  let slow=0,leanMode=false;
  function resizeCanvas() {
    const host=game||(detail?portrait:room);
    const cap=leanMode?(detail?384:256):(detail?1200:896);
    const width=Math.min(cap,Math.round(host.clientWidth*Math.min(devicePixelRatio,leanMode?1.5:3)));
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
    if(signal.aborted)return;
    detail=dialog.open&&(!home.hidden||fitting);
    if(!detail||fitting||game)leavePair();
    if(!detail||document.hidden||game){
      moment=null;
      gesture=null;
      stopStroke();
    }
    if(!detail) {
      clearTimeout(resetPose);
      nap.disabled=false;
      gesture=null;
      playing=false;
      patTime=cuteTime=0;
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
    if(signal.aborted)return;
    leavePair();
    stopStroke();
    gesture=null;
    stopCall();
    if(raf)cancelAnimationFrame(raf);
    live?.renderer.dispose();
    live=null;
    canvas.remove();
    view.classList.remove('live');
    dress(outfit);
    portrait.disabled=false;
    portrait.title=t('Погладити','Pet');
    portrait.setAttribute('aria-label',portrait.title);
    tip.textContent=t('Фото 3D-моделі','3D model preview');
  }
  async function init() {
    context=canvas.getContext('webgl2',{alpha:true,antialias:true});
    if(!context)return fallback();
    const [api,response]=await Promise.all([import(url('/static/runway-3d.js')),
      fetch(url('/static/models/miso-maine-coon.glb'),{signal})]);
    if(!response.ok)throw Error('Miso');
    const {scene:cat,animations}=await new api.GLTFLoader().parseAsync(await response.arrayBuffer(),'');
    if(signal.aborted)return;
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
    light(-3,5,4,0xfff4e4,2.52);
    const fill=light(4,1,3,0xfff6ec,1.13);
    const rim=light(-1,3,-5,0xffe8c8,2.45);
    light(0,-4,0,0xffeedc,.46);
    const parts=['earL','earR','tail2','tail3','neck2','head','frontUprL','frontLwrL','frontHorselinkL'].map(name=>{
      const bone=cat.getObjectByName(name);
      return {bone,rest:bone.quaternion.clone()};
    });
    live={api,cat,camera,renderer,scene,actions,mixer,neck,parts,foreleg:parts.slice(6).map(p=>p.bone),head:cat.getObjectByName('head'),
      focus:cat.position.clone(),coat:coatMaterial(cat,renderer),fill,rim};
    live.whiskers=whiskers(cat,live.head,live.coat);
    const contacts=document.createElement('span');
    contacts.className='miso-contacts';
    contacts.setAttribute('aria-hidden','true');
    live.contacts=contacts;
    live.paws=['frontToeL','frontToeR','rearToeL','rearToeR'].map(name=>{
      const bone=cat.getObjectByName(name),dot=document.createElement('i');
      contacts.append(dot);
      return {bone,dot,point:cat.position.clone()};
    }).filter(({bone})=>bone);
    view.append(contacts,canvas);
    dress(outfit);
    canvas.addEventListener('webglcontextlost',fallback,{once:true,signal});
    portrait.disabled=false;
    tip.textContent=hint;
    portrait.title=t('Проведи, щоб обернути. ','Swipe to rotate. ')+hint;
    refresh();
    view.classList.add('live');
  }
  const sizing=new ResizeObserver(refresh);
  sizing.observe(view);
  const visibility=new IntersectionObserver(([entry])=>{
    inFrame=entry.isIntersecting;
    if(!detail)refresh();
  });
  visibility.observe(room);
  const modals=new MutationObserver(refresh);
  modals.observe(document.body,{subtree:true,attributes:true,attributeFilter:['open']});
  document.addEventListener('visibilitychange',refresh,{signal});
  window.addEventListener('pageshow',refresh,{signal});
  window.addEventListener('hashchange',refresh,{signal});
  reduced.addEventListener('change',()=>{stopCall();refresh();},{signal});
  // Chat matches own short-lived renderers. Closing a match during a GLB
  // download must not attach the old cat or keep a context alive.
  function dispose(){
    if(signal.aborted)return;
    lifetime.abort();leavePair();
    sizing.disconnect();visibility.disconnect();modals.disconnect();
    stopCall();stopStroke();clearTimeout(resetPose);cancelAnimationFrame(raf);
    visible=false;
    portrait.onpointerdown=portrait.onpointermove=portrait.onpointerup=portrait.onpointercancel=null;
    portrait.onlostpointercapture=portrait.onkeydown=portrait.onclick=portrait.oncontextmenu=null;
    live?.mixer.stopAllAction();
    live?.renderer.dispose();
    live=null;
    context?.getExtension('WEBGL_lose_context')?.loseContext();
    context=null;
    view.remove();
  }
  init().catch(fallback);
  return {
    refresh,call,setSleep,setActivity,dispose,express,petWith,
    follow(x=0,y=0){toy.tx=x;toy.ty=y;},
    catchToy(){toy.swat=clock();},
    player:{
      id:'miso',name:t('Місо','Miso'),anchor:.757,legacyKeys:{meadow:'orysa:meadow:v1:'},
      width:'var(--miso-size)',aspect:1.25,
      celebrate(){react(1);},
      miss(){react(-1);},
      mount(host){
        game=host;
        stageLight=rooms[host?.closest('.night')?.dataset.game];
        reaction=0;reactionAge=1;
        chase.riding=false;chase.progress=0;
        chase.speed=chase.jump=chase.hit=chase.look=0;
        chase.paused=false;
        patTime=cuteTime=feedTime=arrival=0;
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
      if(on)leavePair();
      stopStroke();
      gesture=null;
      closeUp=on;
      if(on)cuteTime=0;
      yaw=on?-.12:-.65;
      angle=yaw+sleepAngle();
      render();
    },
    fitting(on){
      fitting=on;
      refresh();
    },
    companion,
    coat(index,key='natural'){
      coat=index;
      dress(key);
      view.dataset.coat=String(index);
      render();
    },
    feed(){leavePair();wake();feedTime=clock()+1.8;cuteTime=0;render();},
    play(active,side=0){
      if(active)leavePair();
      playing=active;
      nap.disabled=active;
      if(active){wake();cuteTime=feedTime=0;yaw=side*.72;}
      else {yaw=-.65;cuteTime=0;}
      render();
    }
  };
}

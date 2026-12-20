// HSRD fitted layers share the original topology, so all four joint
// influences, UV seams and captured body proportions follow every outfit.
const ease=(a,b,x)=>{const v=Math.min(1,Math.max(0,(x-a)/(b-a)));return v*v*(3-2*v);};
const mix=(a,b,t)=>a+(b-a)*t;


// Relax scan-specific seams (torn denim, jacket pockets) once, sharing
// neighbours across UV splits. The original scan stays immutable.
function lining(mesh){
  const base=mesh.userData.base,tri=mesh.geometry.index.array;
  const welded=new Map(),idx=new Uint32Array(base.length/3);
  for(let v=0;v<idx.length;v++){
    const k=3*v;
    const key=Math.round(base[k]*1e5)+Math.round(base[k+1]*1e5)*65536+
      Math.round(base[k+2]*1e5)*8589934592;
    if(!welded.has(key))welded.set(key,v);
    idx[v]=welded.get(key);
  }
  const out=base.slice(),sum=new Float32Array(base.length),count=new Uint16Array(idx.length);
  const links=new Uint32Array(tri.length);
  for(let a=0;a<tri.length;a++){
    links[a]=idx[tri[a]];
    count[links[a]]++;
  }
  for(let pass=0;pass<7;pass++){
    sum.fill(0);
    for(let i=0;i<links.length;i++){
      const a=links[i]*3,b=links[i%3===2?i-2:i+1]*3;
      sum[a]+=out[b];sum[a+1]+=out[b+1];sum[a+2]+=out[b+2];
    }
    for(let v=0;v<idx.length;v++){
      if(idx[v]!==v||!count[v])continue;
      for(let j=3*v;j<=3*v+2;j++)out[j]+=.56*(sum[j]/count[v]-out[j]);
    }
  }
  for(let v=0;v<idx.length;v++)for(let q=0;q<3;q++)
    sum[3*v+q]=out[3*idx[v]+q]-base[3*v+q];
  return sum;
}

function prepare(mesh){
  const geo=mesh.geometry, attrs=geo.attributes;
  const cloth=new attrs.position.constructor(new Float32Array(attrs.position.count*4),4);
  geo.setAttribute('scanCloth',cloth);
  const m=mesh.material;
  m.vertexShader='attribute vec4 scanCloth; varying vec4 vCloth;\n'+m.vertexShader.replace('vUV = uv;', 'vUV = uv; vCloth = scanCloth;');
  m.fragmentShader='varying vec4 vCloth;\n'+m.fragmentShader.replace('float wet =',`
    if(vCloth.a>.001) {
      vec3 fabric=vCloth.rgb*vCloth.rgb;
      float ax=abs(bindPoint.x),h=bindPoint.y;
      vec3 trim=vec3(.007,.012,.024);
      if(scanCut==2.){
        float stripe=1.-smoothstep(.012,.014,abs(h-.686-.18*ax));
        fabric=mix(fabric,trim,stripe);
      }else if(scanCut==3. && h>.565 && h<.812 && bindPoint.z>0.){
        fabric=mix(fabric,vec3(.73,.67,.55),1.-smoothstep(.001,.002,ax));
      }
      if(scanCut>0. && ax<.065) {
        float edge=.806+.021*smoothstep(.0,.049,ax);
        fabric=mix(fabric,trim,smoothstep(edge-.005,edge,h));
      }
      float weave=.974+.026*cos(bindPoint.y*2250.)*cos(bindPoint.x*1730.);
      albedo=mix(albedo,fabric*weave*mix(vec3(1.),dye*dye,vZones.x),vCloth.a);
    }
    float wet =`);
  m.uniforms.scanCut={value:0};
  m.fragmentShader='uniform float scanCut;\n'+m.fragmentShader;
  m.needsUpdate=true;
  const fingers=mesh.skeleton.bones.map(b=>/Wrist|Thumb|Index|Middle|Ring|Pinky/.test(b.name));
  const arm=mesh.skeleton.bones.map(b=>/Shoulder|Elbow|Forearm/.test(b.name));
  const rest=mesh.userData.base;
  const zones=new Float32Array(attrs.position.count*3);
  for(let i=0;i<attrs.position.count;i++){
    const h=rest[3*i+1],x=Math.abs(rest[3*i]);
    let sleeve=0,hand=0;
    for(let k=4*i;k<4*i+4;k++){
      const bone=attrs.skinIndex.array[k],weight=attrs.skinWeight.array[k];
      if(fingers[bone])hand+=weight;
      if(arm[bone])sleeve+=weight;
    }
    zones[i*3]=Math.max(ease(.08,.88,sleeve),hand*ease(.46,.49,h));
    zones[i*3+1]=1-ease(.14,.6,hand)*(1-ease(.477,.483,h));
    zones[i*3+2]=ease(.063,.085,h)*(1-ease(.826,.846,h))*(1-ease(.31,.88,attrs.portraitZones.getY(i)));
  }
  return {cloth,zones,normals:attrs.normal.array.slice()};
}

export function dressScan(mesh,s){
  const id=mesh.material.uniforms.modelID.value;
  if(id!==8&&id!==10)return;
  const state=mesh.userData.layers??=prepare(mesh);
  const {zones,cloth,normals}=state;
  const {position:p,normal:n}=mesh.geometry.attributes;
  const upper=s.upper||0,lower=s.lower||0,male=id===10;
  n.array.set(normals);
  cloth.array.fill(0);
  mesh.material.uniforms.scanCut.value=upper;
  const suit=[.21,.23,.29], slate=[.18,.225,.30], ivory=[.92,.887,.816], ink=[.085,.10,.15], wine=[.51,.115,.198];
  if(upper||lower)state.delta??=lining(mesh);
  if(upper||lower)for(let i=0;i<p.count;i++){
    const k=3*i,arm=zones[k],limit=zones[k+1]*zones[k+2];
    if(!limit)continue;
    const x=p.getX(i),y=p.getY(i),z=p.getZ(i),ax=Math.abs(x);
    const seam=.539+.004*Math.cos(24*x);
    const top=Math.max(ease(seam-.006,seam+.006,y),arm);
    const weight=limit*((upper?top:0)+(lower?1-top:0));
    if(!weight)continue;
    // The fitted underlayer removes jacket volume. Additional cuts add
    // ease at chest, cuff or thigh, leaving fingers and footwear free.
    const center=arm* Math.sign(x)*(male?.163:.134);
    const tuck=male?.17:.055;
    const offset=upper===2?.107:upper===3?.18:0;
    const width=mix(lower===3?.19:lower===2?.065:-.045,offset-tuck,top);
    const cuff=1-ease(.488,.534,y);
    const rib=Math.max(arm*cuff,top*(1-ease(seam,seam+.026,y)));
    const fold=.0021*Math.sin(164*y+23*z+11*x)*(.25+.75*rib);
    const scale=1+weight*(width*(1-.30*rib));
    const axis=mix(Math.sign(x)*.056*(1-ease(.32,.49,y)),center,top);
    p.setX(i,axis+(x-axis)*scale+fold*normals[k]*weight);
    p.setZ(i,z*scale+fold*normals[k+2]*weight);
    let color;
    if(top>.5){
      color=upper===2?ivory:upper===3?wine:suit;
      if(arm>.68&&y<.522)color=ink;
    }else{
      color=lower===2?slate:lower===3?[.56,.52,.45]:suit;
      if(y<.103)color=ink;
    }
    const relax=weight*(male?.61:.94);
    p.setXYZ(i,p.getX(i)+relax*state.delta[k],y+relax*state.delta[k+1],p.getZ(i)+relax*state.delta[k+2]);
    cloth.setXYZW(i,color[0],color[1],color[2],weight);
  }
  if(upper||lower){
    mesh.geometry.computeVertexNormals();
    for(let i=0;i<p.count;i++){
      const a=.78*cloth.getW(i);
      for(let j=3*i;j<3*i+3;j++)n.array[j]=mix(normals[j],n.array[j],a);
    }
  }
  n.needsUpdate=cloth.needsUpdate=true;
}

// The software renderer samples the same garment attributes.
export function scanPixel(buffer,sample,a,b,c,r,t){
  if(!buffer)return sample;
  const data=buffer.array,A=4*a,B=4*b,C=4*c;
  const read=j=>data[A+j]*(1-r-t)+data[B+j]*r+data[C+j]*t;
  const alpha=read(3);
  if(alpha<.001)return sample;
  let out=0;
  for(let i=0;i<3;i++)out|=Math.round(mix(sample>>(8*i)&255,255*read(i),alpha))<<(8*i);
  return out;
}

// Extra joints are children of the head and jaw. Derive their local motion
// from the live rig after the mixer, always relative to the bind rotation.
export function faceFollow(actor){
  const bones=actor.mesh.skeleton.bones;
  if(bones.length!==71)return;
  for(let i=0;i<2;i++){
    const lip=bones[58+i].quaternion.x,brow=bones[54+i].quaternion.x,lid=bones[56+i].quaternion.x;
    bones[60+i].rotation.x=lip*.94;
    bones[62+i].rotation.x=lip*.26-lid*.51;
    bones[64+i].rotation.x=brow*1.25;
    bones[66+i].rotation.y=(i?1:-1)*lip*.39;
  }
  const jaw=bones[53].quaternion.x;
  bones[68].rotation.x=(bones[58].quaternion.x+bones[59].quaternion.x)*.29;
  bones[69].rotation.x=jaw*.47;
  bones[70].rotation.x=jaw*.22;
}

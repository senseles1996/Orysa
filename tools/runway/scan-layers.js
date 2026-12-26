import {fitBody} from './body-fit.js';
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
    if(vCloth.a>1.5) {
      float seam=abs(bindPoint.x);
      float front=step(.012,bindPoint.z);
      float zip=front*(1.-smoothstep(.0006,.0016,seam));
      float tape=front*(1.-smoothstep(.003,.0045,seam));
      float pocket=front*smoothstep(.031,.04,seam)*(1.-smoothstep(.078,.086,seam))
        *(1.-smoothstep(.0014,.0028,abs(vUV.y-.029-.63*seam)));
      float band=1.-smoothstep(.003,.005,vUV.x);
      vec3 textile=vCloth.rgb*vCloth.rgb;
      vec3 trim=vec3(.012,.016,.025);
      textile=mix(textile,trim,max(max(pocket,tape),band)*.86);
      float badge=length(vec2(bindPoint.x-.043,vUV.y-.158));
      float ring=front*(1.-smoothstep(.0007,.0016,abs(badge-.007)));
      albedo=mix(textile,vec3(.74,.60,.38),max(zip,ring));
    }else if(vCloth.a>.001) {
      vec3 fabric=vCloth.rgb*vCloth.rgb;
      float ax=abs(bindPoint.x),h=bindPoint.y;
      vec3 trim=vec3(.007,.012,.024);
      if(scanCut==2.){
        float stripe=1.-smoothstep(.012,.014,abs(h-.686-.18*ax));
        fabric=mix(fabric,trim,stripe);
      }else if(scanCut==3. && h>.565 && h<.812 && bindPoint.z>0.){
        fabric=mix(fabric,vec3(.73,.67,.55),1.-smoothstep(.001,.002,ax));
      }
      if(scanCut>0. && ax<.065 && h>.806) {
        float edge=.809+.045*smoothstep(.015,.065,ax);
        fabric=mix(fabric,trim,smoothstep(edge-.005,edge,h));
      }
      float weave=.974+.026*cos(bindPoint.y*2250.)*cos(bindPoint.x*1730.);
      albedo=mix(albedo,fabric*weave*mix(vec3(1.),dye*dye,vZones.x),vCloth.a);
    }
    float wet =`);
  m.uniforms.scanCut={value:0};
  m.uniforms.smileFold={value:new Float32Array(2)};
  m.uniforms.scanLids={value:new Float32Array([-1,-1])};
  // One closure per eye on a captured smile or wink. A negative value
  // falls back to the shared idle blink for an unrecorded portrait.
  m.fragmentShader='uniform float scanCut; uniform vec2 scanLids, smileFold;\n'+m.fragmentShader
    // A shallow crease in socket space follows each side of the smile.
    // Fade it out below pixel resolution and leave the iris untouched.
    .replace('float aperture =', `
      float outer = (vUV.x < .125 ? -1. : 1.) * eye.x;
      float tension = vUV.x < .125 ? smileFold.x : smileFold.y;
      float nearEye = (1.-smoothstep(.17,.52,fwidth(eye.x)));
      float fold = exp(-22.*pow(abs(eye.y-.46-.28*(outer-1.)),2.))
        * smoothstep(.86,1.19,outer)*(1.-smoothstep(1.2,1.8,outer));
      albedo *= 1.-.075*tension*fold*nearEye;
      float aperture =`)
    .replace('float curve =', 'float recorded = vUV.x < .125 ? scanLids.x : scanLids.y; float closure = recorded < 0. ? blink : recorded; float curve =')
    .replaceAll('curve,blink)', 'curve,closure)')
    .replace('.28,blink)', '.28,closure)')
    .replace('aperture*(1.-blink)', 'aperture*(1.-closure)');
  m.needsUpdate=true;
  const fingers=mesh.skeleton.bones.map(b=>/Wrist|Thumb|Index|Middle|Ring|Pinky/.test(b.name));
  const arm=mesh.skeleton.bones.map(b=>/Shoulder|Elbow|Forearm/.test(b.name));
  const rest=mesh.userData.base;
  const id=m.uniforms.modelID.value;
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
    // Blend each collar along the actual neckline, keeping hair above the cloth.
    const collar=id===13?.809+.022*ease(.02,.062,x):id===14?.836+.009*ease(.025,.06,x):.826;
    zones[i*3+2]=ease(.063,.085,h)*(1-ease(collar,collar+.015,h))*(1-ease(.31,.88,attrs.portraitZones.getY(i)));
  }
  // This capture has short sleeves. Preserve its original pigment boundary
  // so switching back from a long-sleeved item restores bare forearms.
  const sleeveDye=id===13?attrs.portraitZones.array.slice():null;
  return {cloth,zones,sleeveDye,normals:attrs.normal.array.slice()};
}

// A separate skinned shell. Cut on the unposed torso and retain the source
// vertex for every point, including UV splits. No extra rig or atlas.
function fitVest(mesh,style,state,male){
  const prior=mesh.userData.vest;
  if(prior){
    mesh.remove(prior);
    prior.geometry.dispose();
    delete mesh.userData.vest;
  }
  if(!style)return;
  const {geometry,material}=mesh, src=geometry.attributes;
  const base=mesh.userData.base,index=(mesh.userData.fullIndex||geometry.index).array;
  const exterior=mesh.userData.exterior||src.position.array;
  const covered=new Uint8Array(index.length/3);
  const bottom=style===1?.524:.566;
  const ids=new Int32Array(src.position.count).fill(-1),sources=[],triangles=[];
  const boundary=new Float32Array(ids.length);
  for(let i=0;i<ids.length;i++){
    const k=3*i,h=exterior[k+1],x=Math.abs(base[k]);
    if(h<bottom-.04||h>.872){boundary[i]=-.04;continue;}
    const chest=ease(.683,.804,h);
    const width=male?.126:material.uniforms.modelID.value===13?.104:.095;
    const armhole=width-.017*Math.sin(Math.PI*chest)+.007*chest+.027*(1-ease(.675,.733,h));
    const neck=.808+.032*ease(.016,.072,x);
    const arm=state.zones[k];
    const edge=Math.min(h-bottom,neck-h,armhole-x,.064*(.64-arm),.08*(.4-src.portraitZones.getY(i)));
    boundary[i]=edge;
    if(edge<0)continue;
    ids[i]=sources.length;sources.push(i);
  }
  // Clip crossing triangles at the exact seam. Share interpolated joints
  // along each cut instead of dropping whole triangles at the hem.
  const cuts=new Map(),neighbors=[],fraction=[];
  function intersection(a,b){
    if(boundary[a]<0)[a,b]=[b,a];
    const key=a*ids.length+b;
    if(cuts.has(key))return cuts.get(key);
    const id=sources.length;
    sources.push(a);neighbors[id]=b;
    fraction[id]=boundary[a]/(boundary[a]-boundary[b]);
    cuts.set(key,id);
    return id;
  }
  // Mask the substrate only in the fully covered interior. Leave an
  // overlapping band at the neckline, armholes, hem and clipped polygons.
  // Collect the oriented perimeter so the lining can close the gap even
  // when looking up a lifted hem or across an armhole during a dance.
  // Ignore duplicate UV borders when finding the perimeter, preserving
  // the original indices and exact joint weights on the actual rim.
  const rim=new Map(),span=ids.length,weld=new Map();
  const point=Uint32Array.from(sources,(v,i)=>{
    const k=v*3;
    const key=Math.round(base[k]*1e5)+Math.round(base[k+1]*1e5)*65536+
      Math.round(base[k+2]*1e5)*8589934592;
    if(!weld.has(key))weld.set(key,i);
    return weld.get(key);
  });
  function edge(a,b){
    const x=point[a],y=point[b];
    if(!rim.delete(y*span+x))rim.set(x*span+y,a*span+b);
  }
  for(let i=0;i<index.length;i+=3){
    const a=ids[index[i]],b=ids[index[i+1]],c=ids[index[i+2]];
    if(a>=0&&b>=0&&c>=0){
      triangles.push(a,b,c);
      if(Math.min(boundary[sources[a]],boundary[sources[b]],boundary[sources[c]])>.007){
        covered[i/3]=1;
        edge(a,b);edge(b,c);edge(c,a);
      }
      continue;
    }
    if(a<0&&b<0&&c<0)continue;
    const polygon=[];
    for(let k=0;k<3;k++){
      const v=index[i+k],w=index[i+(k+1)%3];
      if(ids[v]>=0)polygon.push(ids[v]);
      if((ids[v]>=0)!==(ids[w]>=0))polygon.push(intersection(v,w));
    }
    for(let j=1;j<polygon.length-1;j++)triangles.push(polygon[0],polygon[j],polygon[j+1]);
  }
  const shellCount=sources.length,inner=new Map(),returns=[];
  function liningPoint(i){
    if(!inner.has(i)){
      inner.set(i,sources.length);
      sources.push(sources[i]);
    }
    return inner.get(i);
  }
  for(const key of rim.values()){
    const a=Math.floor(key/span),b=key%span;
    const pa=liningPoint(a),pb=liningPoint(b);
    returns.push(b,a,pa,b,pa,pb);
  }
  const shell=new geometry.constructor();
  shell.setIndex(triangles);
  for(const name of ['position','normal','uv','skinIndex','skinWeight','portraitZones','scanCloth']){
    const attr=src[name],size=attr.itemSize;
    const array=new attr.array.constructor(sources.length*size);
    if(name==='skinIndex'||name==='skinWeight'){
      for(let i=0;i<sources.length;i++)
        for(let j=0;j<size;j++)array[size*i+j]=attr.array[size*sources[i]+j];
    }
    shell.setAttribute(name,new attr.constructor(array,size,attr.normalized));
  }
  const {position,scanCloth,skinWeight,skinIndex,uv}=shell.attributes;
  for(const i of cuts.values()){
    const weights=new Map(),f=fraction[i];
    for(const [v,t] of [[sources[i],1-f],[neighbors[i],f]]){
      for(let j=4*v;j<4*v+4;j++){
        const b=src.skinIndex.array[j];
        weights.set(b,(weights.get(b)||0)+t*src.skinWeight.array[j]);
      }
    }
    const best=[...weights].sort((a,b)=>b[1]-a[1]).slice(0,4);
    const total=best.reduce((sum,pair)=>sum+pair[1],0);
    best.forEach(([bone,w],k)=>{
      skinWeight.array[4*i+k]=w/total;
      skinIndex.array[4*i+k]=bone;
    });
  }
  const read=(i,axis)=>mix(exterior[3*sources[i]+axis],
    exterior[3*(neighbors[i]??sources[i])+axis],fraction[i]||0);
  const liningColor=style===1?[.124,.156,.227]:[.39,.51,.433];
  const grain=new Float32Array(sources.length*4);
  for(let i=0;i<shellCount;i++){
    const v=sources[i],x=read(i,0),y=read(i,1),z=read(i,2);
    const edge=neighbors[i]==null?boundary[v]:0,taper=ease(0,.014,edge);
    uv.setXY(i,edge,y-bottom);
    const ax=Math.abs(x),linear=y-bottom-.09*ax;
    const quilt=Math.sin(linear*Math.PI/.044)**2;
    const zip=z>0?1-ease(.0005,.002,ax):0;
    const rib=1-ease(.004,.013,edge);
    const pocket=z>.012?ease(.031,.049,ax)*(1-ease(.074,.086,ax))*
      (1-ease(.001,.005,Math.abs(y-bottom-.029-.67*ax))):0;
    const bias=1-.18*(1-quilt)**6-.46*rib-.48*pocket;
    const color=liningColor.map(c=>c*bias);
    scanCloth.setXYZW(i,...color,2);
    // Use a radial normal to keep padding continuous across pocket folds.
    const shoulder=ease(.731,.831,y);
    const nx=x*(male?.8:.86),nz=z+(male?-.008:.009+.012*shoulder);
    const len=Math.max(.025,Math.hypot(nx,nz));
    const loft=.0024+taper*(.0105+.0055*quilt+.002*zip)*(1-.56*shoulder);
    // Bridge the captured cropped sweater seam instead of tracing its
    // inward-facing lip under the padding.
    const rise=male?0:1-ease(.008,.043,Math.abs(y-.632));
    const bridge=rise*Math.max(0,.067-len)*ease(.018,.04,len);
    const dx=nx/len*(loft+bridge),dz=nz/len*(loft+bridge);
    // Lift along the shoulder slope, not just away from the chest axis.
    const dy=loft*shoulder*(.36+.43*ease(.038,.086,ax));
    grain.set([dx,dy,dz,taper*(1-ease(bottom,bottom+.16,y))],4*i);
    position.setXYZ(i,x+dx,y+dy,z+dz);
  }
  // Return all the way to the substrate with its exact vertex weights.
  // Exclude hidden lining faces from the outer shading normals.
  shell.computeVertexNormals();
  for(const [i,j] of inner){
    position.setXYZ(j,read(j,0),read(j,1),read(j,2));
    shell.attributes.normal.copyAt(j,shell.attributes.normal,i);
    uv.setXY(j,0,uv.getY(i));
    scanCloth.setXYZW(j,.075,.087,.114,2);
  }
  if(returns.length)shell.setIndex(triangles.concat(returns));
  const jacket=new mesh.constructor(shell,material);
  jacket.name='OrysaVest';
  jacket.userData.covered=covered;
  jacket.frustumCulled=false;
  jacket.bind(mesh.skeleton,mesh.bindMatrix);
  mesh.add(jacket);
  mesh.userData.vest=jacket;
  const source=Uint32Array.from(sources);
  const bridges=Array.from(cuts.values(),i=>[i*3,sources[i]*3,neighbors[i]*3,fraction[i]]);
  const chest=mesh.skeleton.bones[2],last=chest.quaternion.clone(),delta=last.clone();
  let lag=0,speed=0;
  // Anchor to the current outer garment. Only the lower hem swings.
  jacket.userData.follow=(dt,running)=>{
    const q=chest.quaternion;
    if(!running){speed=lag=0;}
    else if(dt>0){
      delta.copy(last).invert().multiply(q);
      speed-=Math.max(-1.6,Math.min(1.6,6*(delta.y+.55*delta.z)*Math.sign(delta.w)));
      const steps=Math.ceil(dt*120),h=dt/steps;
      for(let i=0;i<steps;i++){
        speed-=h*(210*lag+21*speed);
        lag=Math.max(-.1,Math.min(.1,lag+h*speed));
      }
    }
    last.copy(q);
    const p=mesh.userData.exterior||src.position.array,out=position.array;
    for(let i=0;i<source.length;i++){
      const a=source[i]*3,b=i*3,c=i*4;
      // Resolve lateral inertia tangentially around the torso instead
      // of subtracting loft on one side. Both sides keep their clearance.
      const swing=grain[c+3]*lag*3;
      const dx=grain[c],dz=grain[c+2];
      out[b]=p[a]+dx+dz*swing;
      out[b+1]=p[a+1]+grain[c+1];
      out[b+2]=p[a+2]+dz-dx*swing;
    }
    for(const [b,a,d,t] of bridges){
      for(let j=0;j<3;j++)out[b+j]+=(p[d+j]-p[a+j])*t;
    }
    position.needsUpdate=true;
  };
}

// Every covered triangle has exactly one visible owner. Preserve the full
// topology for fitting and reuse the same GPU index allocation between cuts.
function maskUnderlayers(mesh,owner){
  const {geometry,userData}=mesh,index=geometry.index;
  const all=userData.fullIndex.array,hidden=userData.vest?.userData.covered;
  let count=0;
  for(let t=0;t<all.length;t+=3){
    if(hidden?.[t/3]||owner?.[t/3])continue;
    index.array[count++]=all[t];
    index.array[count++]=all[t+1];
    index.array[count++]=all[t+2];
  }
  geometry.setDrawRange(0,count);
  index.needsUpdate=true;
}

function clearClothes(mesh){
  for(const layer of mesh.userData.clothes||[]){
    mesh.remove(layer);
    layer.geometry.dispose();
  }
  mesh.userData.clothes=[];
  delete mesh.userData.exterior;
  delete mesh.userData.fabric;
}

// Compact each garment into its own skinned mesh. Copying influences keeps
// cuffs and hems coincident with the base, including during cross-fades.
function makeLayer(mesh,name,faces,colors,exterior){
  const {geometry,material}=mesh,src=geometry.attributes;
  const ids=new Int32Array(src.position.count).fill(-1),verts=[];
  for(let k=0;k<faces.length;k++){
    const v=faces[k];
    if(ids[v]===-1){ids[v]=verts.length;verts.push(v);}
    faces[k]=ids[v];
  }
  const part=new geometry.constructor();
  part.setIndex(faces);
  for(const key of ['position','normal','skinIndex','skinWeight','uv','portraitZones','scanCloth']){
    const attr=src[key],size=attr.itemSize;
    const input=key==='position'?exterior:key==='scanCloth'?colors:attr.array;
    const out=new attr.array.constructor(verts.length*size);
    for(let i=0;i<verts.length;i++){
      for(let j=0;j<size;j++)out[i*size+j]=input[verts[i]*size+j];
    }
    part.setAttribute(key,new attr.constructor(out,size,attr.normalized));
  }
  part.computeVertexNormals();
  const layer=new mesh.constructor(part,material);
  layer.name=name;
  layer.frustumCulled=false;
  layer.bind(mesh.skeleton,mesh.bindMatrix);
  mesh.add(layer);
  mesh.userData.clothes.push(layer);
  layer.userData.sources=Uint32Array.from(verts);
}

function athleticBody(mesh,state,male,s){
  const {position,normal}=mesh.geometry.attributes;
  const {zones,cloth}=state;
  const original=mesh.userData.base;
  const rest=state.athletic??=fitBody(mesh);
  // Add the neutral surface delta in the same scale as the build slider.
  // The face sculpt, personal atlas and bone hierarchy are untouched.
  const size=s.body||0;
  for(let i=0;i<rest.length;i+=3){
    const height=original[i+1];
    const blend=ease(.06,.43,height)*(1-ease(.732,.857,height));
    position.array[i]+=(rest[i]-original[i])*(1+size*.012*blend);
    position.array[i+1]+=rest[i+1]-height;
    position.array[i+2]+=(rest[i+2]-original[i+2])*(1+size*.011*blend);
  }
  position.needsUpdate=true;
  if(state.built===size)return;
  state.built=size;
  mesh.geometry.computeVertexNormals();
  const base=position.array;
  for(let i=0;i<position.count;i++){
    const k=3*i,x=Math.abs(base[k]),y=base[k+1],arm=zones[k];
    let alpha=zones[k+1]*zones[k+2];
    if(male&&y>.8)alpha=1-ease(.836,.861,y);
    if(x>(male?.133:.113)&&y>.472&&y<.5)alpha=Math.max(alpha,ease(.472,.479,y));
    for(let j=k;j<k+3;j++)normal.array[j]=mix(state.normals[j],normal.array[j],alpha);
    if(!alpha)continue;
    const top=Math.max(arm,ease(.526,.535,y));
    const side=ease(.66,.88,x/(male?.117:.09))*(1-arm);
    const panel=top*ease(.54,.73,y)*(1-ease(.762,.819,y))*(1-side);
    const stripe=top*(1-ease(.003,.008,Math.abs(y-.726-.26*x)));
    const band=1-ease(.006,.011,Math.abs(y-.526));
    const trim=Math.max(stripe,.33*arm*(1-ease(.49,.519,y)));
    const lit=(1-.38*band)*(.12+.065*top+.065*panel-.039*side);
    cloth.setXYZW(i,lit+trim*.27,lit+.027+trim*.31,lit+.08+trim*.27,alpha);
  }
  cloth.needsUpdate=normal.needsUpdate=true;
}

function tailor(mesh,state,s,male){
  const {geometry,userData}=mesh;
  const src=geometry.attributes,base=src.position.array;
  const {zones,cloth}=state,all=userData.fullIndex.array;
  const {upper,lower}=s;
  if(!(upper>1||lower>1))return;
  const count=src.position.count,top=new Float32Array(count);
  const owner=new Uint8Array(all.length/3),anchors=new Uint8Array(count);
  const outer=base.slice(),clearance=new Float32Array(count);
  const color=cloth.array.slice();
  for(let i=0;i<count;i++){
    const k=i*3;
    top[i]=Math.max(zones[k],ease(.528,.54,base[k+1]));
  }
  for(let i=0;i<all.length;i+=3){
    const a=all[i],b=all[i+1],c=all[i+2];
    const isTop=top[a]+top[b]+top[c]>1.5;
    if((isTop?upper:lower)>1 && cloth.getW(a)+cloth.getW(b)+cloth.getW(c)>2.3){
      owner[i/3]=isTop?1:2;
    }else anchors[a]=anchors[b]=anchors[c]=1;
  }
  // Offset along smooth shared normals. UV islands must never pull apart,
  // so average coincident vertices and pin both copies of a boundary.
  const normal=src.normal.array,axis=new Float32Array(base.length);
  const weld=new Map(),rep=new Int32Array(count);
  for(let i=0;i<count;i++){
    const k=i*3;
    const key=Math.round(base[k]*1e5)+Math.round(base[k+1]*1e5)*65536+
              Math.round(base[k+2]*1e5)*8589934592;
    if(!weld.has(key))weld.set(key,i);
    const r=rep[i]=weld.get(key);
    anchors[r]|=anchors[i];
    for(let j=0;j<3;j++)axis[3*r+j]+=normal[k+j];
  }
  // Average directions across adjacent triangles to keep the garment
  // from amplifying the scan's folds and noise when adding thickness.
  const accum=new Float32Array(axis.length),density=new Float32Array(count);
  for(let pass=0;pass<4;pass++){
    accum.fill(0);density.fill(0);
    for(let i=0;i<all.length;i++){
      const a=rep[all[i]],b=rep[all[i%3===2?i-2:i+1]];
      for(let j=0;j<3;j++)accum[3*a+j]+=axis[3*b+j];
      density[a]++;
    }
    for(let i=0;i<count;i++)if(density[i]){
      for(let j=i*3;j<i*3+3;j++)axis[j]=.35*axis[j]+.65*accum[j]/density[i];
    }
  }
  const ink=[.084,.102,.16],cream=[.929,.891,.807],berry=[.48,.101,.177];
  const denim=[.182,.229,.31],sand=[.592,.546,.473];
  const active=[],knees=[];
  for(let i=0;i<count;i++){
    const k=3*i,r=rep[i],a=r*3;
    const x=base[k],y=base[k+1],z=base[k+2],arm=zones[k];
    if(cloth.getW(i)<.25)continue;
    const waist=1-ease(.003,.036,Math.abs(y-.534)),cuff=arm*(1-ease(.489,.542,y));
    const rib=Math.max(waist*(1-arm),cuff,1-ease(.11,.154,y));
    const crease=Math.sin(140*y+18*x+27*z)*(.0012+.0014*rib);
    const shade=top[i]>.5?(cuff>.6||y<.515?ink:upper===3?berry:cream):
      (y<.113&&lower===2?ink:lower===3?sand:denim);
    const edge=(1-arm)*(1-ease(.005,.014,Math.abs(y-.534)));
    for(let j=0;j<3;j++)color[i*4+j]=mix(shade[j]*(1-.13*rib),ink[j],edge);
    color[4*i+3]=1;
    if(anchors[r])continue;
    const width=mix(lower===3?.012:.008,upper===3?.019:.011,top[i]);
    const spacing=(width+crease)*(1-.57*rib)*(1-.95*ease(.76,.819,y))*
      (1-.6*(1-ease(.006,.032,Math.abs(x)))*(1-ease(.407,.47,y)));
    const len=Math.hypot(axis[a],axis[a+1],axis[a+2]);
    if(len<.0001)continue;
    for(let j=0;j<3;j++)outer[k+j]+=spacing*axis[a+j]/len;
    clearance[i]=spacing;
    active.push(i);
    if(y>.194&&y<.364){
      const bend=1-((y-.279)/.085)**2;
      knees.push(i,(x>0?1:0),bend*bend*(lower===2?.16:.105)*Math.sin(259*y+21*x+34*z));
    }
  }
  userData.exterior=outer;
  userData.fabric={owner,clearance,knees:new Float32Array(knees),vertices:Uint32Array.from(active),delta:outer.map((v,k)=>v-base[k])};
  return color;
}

function mountClothes(mesh,colors){
  const {fabric,fullIndex,vest,exterior}=mesh.userData;
  const owner=fabric?.owner,all=fullIndex.array;
  if(owner){
    const covered=vest?.userData.covered,groups=[null,[],[]];
    for(let i=0;i<owner.length;i++){
      if(!owner[i]||covered?.[i])continue;
      groups[owner[i]].push(all[3*i],all[3*i+1],all[3*i+2]);
    }
    if(groups[1].length)makeLayer(mesh,'OrysaTop',groups[1],colors,exterior);
    if(groups[2].length)makeLayer(mesh,'OrysaTrousers',groups[2],colors,exterior);
  }
  maskUnderlayers(mesh,owner);
}

function settleClothes(mesh,dt,running,sleeves){
  const {fabric,exterior,clothes}=mesh.userData;
  const base=mesh.geometry.attributes.position.array;
  const {vertices,clearance,delta}=fabric;
  for(let k=0;k<base.length;k++)exterior[k]=base[k]+delta[k];
  sleeves(dt,running,exterior);
  // Bunch fabric locally as the knee bends. Use the mixed pose after
  // foot stabilization, including on a paused frame or a camera redraw.
  const bones=mesh.skeleton.bones,{knees}=fabric;
  const right=Math.min(1,3*(1-Math.abs(bones[9].quaternion.w)));
  const left=Math.min(1,3*(1-Math.abs(bones[15].quaternion.w)));
  for(let j=0;j<knees.length;j+=3){
    const k=knees[j]*3,fold=knees[j+2]*(knees[j+1]?left:right);
    for(let q=k;q<k+3;q++)exterior[q]+=fold*delta[q];
  }
  // Project inward spring displacement back outside the body. Pins have
  // zero clearance, so all pieces meet at exactly the same animated points.
  for(let j=0;j<vertices.length;j++){
    const i=vertices[j],k=3*i;
    const space=clearance[i];
    const projected=(exterior[k]-base[k])*delta[k]+(exterior[k+1]-base[k+1])*delta[k+1]+
      (exterior[k+2]-base[k+2])*delta[k+2];
    const correction=.72-projected/(space*space);
    if(correction>0)for(let q=k;q<k+3;q++)exterior[q]+=correction*delta[q];
  }
  for(const layer of clothes){
    const attr=layer.geometry.attributes.position,out=attr.array;
    const refs=layer.userData.sources;
    for(let i=0;i<refs.length;i++){
      const k=refs[i]*3;
      out[i*3]=exterior[k];out[i*3+1]=exterior[k+1];out[i*3+2]=exterior[k+2];
    }
    attr.needsUpdate=true;
  }
}

export function dressScan(mesh,s){
  const id=mesh.material.uniforms.modelID.value;
  if(![8,10,13,14].includes(id))return;
  const state=mesh.userData.layers??=prepare(mesh);
  const data=mesh.userData,geo=mesh.geometry;
  const cut=[s.base||0,s.vest||0,s.upper||0,s.lower||0,s.body||0].join('/');
  const changed=state.cut!==cut;
  if(changed){
    data.fullIndex??=geo.index.clone();
    geo.index.array.set(data.fullIndex.array);
    geo.index.needsUpdate=true;
    geo.setDrawRange(0,geo.index.count);
    clearClothes(mesh);
    data.athletic=s.base===1;
    if(state.sleeveDye){
      const dye=geo.attributes.portraitZones;
      dye.array.set(state.sleeveDye);
      if(data.athletic||s.upper){
        for(let i=0;i<dye.count;i++){
          const k=i*3;
          const cuff=ease(.477,.499,data.base[k+1]);
          dye.array[2*i]=Math.max(dye.array[2*i],cuff*state.zones[k]*state.zones[k+2]);
        }
      }
      dye.needsUpdate=true;
    }
  }
  const {zones,cloth,normals}=state;
  const {position:p,normal:n}=mesh.geometry.attributes;
  const upper=s.upper||0,lower=s.lower||0,male=id===10||id===14;
  if(data.athletic){
    mesh.material.uniforms.scanCut.value=upper||1;
    athleticBody(mesh,state,male,s);
    if(changed){
      const colors=tailor(mesh,state,s,male);
      fitVest(mesh,s.vest,state,male);
      mountClothes(mesh,colors);
      state.cut=cut;
    }
    return;
  }
  state.built=null;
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
  if(changed){
    fitVest(mesh,s.vest,state,male);
    maskUnderlayers(mesh,null);
    state.cut=cut;
  }
}

// The software renderer samples the same garment attributes.
export function scanPixel(buffer,sample,a,b,c,r,t,position,uv,cut){
  if(!buffer)return sample;
  const data=buffer.array,A=4*a,B=4*b,C=4*c;
  const read=j=>data[A+j]*(1-r-t)+data[B+j]*r+data[C+j]*t;
  const coverage=read(3),alpha=Math.min(1,coverage);
  if(alpha<.001)return sample;
  if(coverage>1.5){
    const coord=j=>position[3*a+j]*(1-r-t)+position[3*b+j]*r+position[3*c+j]*t;
    if(coord(2)>.012){
      const x=Math.abs(coord(0));
      const h=uv[2*a+1]*(1-r-t)+uv[2*b+1]*r+uv[2*c+1]*t;
      if(x<.0013||Math.abs(Math.hypot(coord(0)-.043,h-.158)-.007)<.00145)return 0x9bc5dd;
      if(x<.0036)return 0x262019;
    }
  }else if(cut&&coverage>.7){
    const x=Math.abs(position[3*a]*(1-r-t)+position[3*b]*r+position[3*c]*t);
    const y=position[3*a+1]*(1-r-t)+position[3*b+1]*r+position[3*c+1]*t;
    if(cut===2&&Math.abs(y-.686-.18*x)<.013)return 0x281c15;
    if(cut===3&&x<.0016&&y>.565&&y<.812&&position[3*a+2]>0)return 0xbfd1da;
  }
  let out=0;
  for(let i=0;i<3;i++)out|=Math.round(mix(sample>>(8*i)&255,255*read(i),alpha))<<(8*i);
  return out;
}

// Damped motion in bind space. Read the final pose (including the
// movement layer) and integrate only once per simulation step.
function sleeveSolver(mesh){
  const {position,skinWeight,skinIndex,normal}=mesh.geometry.attributes;
  const bones=mesh.skeleton.bones;
  const list=[];
  for(let i=0;i<position.count;i++){
    const x=position.getX(i),y=position.getY(i);
    if(y<.48||y>.805||Math.abs(x)<.067)continue;
    const left=x>0, shoulder=left?11:5, forearm=left?36:18;
    let sleeve=0;
    for(let k=i*4;k<i*4+4;k++){
      const id=skinIndex.array[k];
      if(id===shoulder||id===shoulder+1||id===forearm)sleeve+=skinWeight.array[k];
    }
    if(sleeve<.01)continue;
    const cubic=t=>Math.max(0,1-t*t)**2;
    list.push(i*3,left?1:0,sleeve*cubic((y-.608)/.122),
      sleeve*cubic((y-.706)/.092),Math.sin(y*265+x*23+position.getZ(i)*41));
  }
  const rows=new Float32Array(list);
  const springs=[5,11].map(index=>({
    index,prev:bones[index].quaternion.clone(),delta:bones[index].quaternion.clone(),
    last:0,lag:0,speed:0,bend:0
  }));
  let seeded=false;
  return (dt,running,outer)=>{
    if(!running){seeded=false;return;}
    for(const s of springs){
      const upper=bones[s.index].quaternion, elbow=bones[s.index+1].quaternion;
      const bend=1-Math.abs(elbow.w);
      if(!seeded){
        s.prev.copy(upper);s.last=bend;s.speed=s.lag=0;
      }
      if(dt>0){
        s.delta.copy(s.prev).invert().multiply(upper);
        const impulse=(s.delta.x+.6*s.delta.z)*Math.sign(s.delta.w)+.65*(bend-s.last);
        s.speed-=Math.max(-2.5,Math.min(2.5,impulse*8));
        const steps=Math.ceil(Math.min(.12,dt)*120),h=Math.min(.12,dt)/steps;
        for(let n=0;n<steps;n++){
          s.speed-=h*(324*s.lag+24*s.speed);
          s.lag=Math.max(-.14,Math.min(.14,s.lag+h*s.speed));
        }
        s.prev.copy(upper);s.last=bend;
      }
      s.bend=bend;
    }
    seeded=true;
    const a=outer||position.array,n=normal.array;
    for(let i=0;i<rows.length;i+=5){
      const k=rows[i],s=springs[rows[i+1]],cuff=rows[i+2],arm=rows[i+3];
      if(outer&&!mesh.userData.fabric.clearance[k/3])continue;
      const fold=rows[i+4]*cuff*(.003*s.bend+.006*Math.abs(s.lag));
      a[k]+=n[k]*fold;
      a[k+1]+=n[k+1]*fold+.009*cuff*s.lag;
      a[k+2]+=n[k+2]*fold+.018*(cuff+.47*arm)*s.lag;
    }
    position.needsUpdate=true;
  };
}

export function followFabric(actor,dt,running){
  if(actor.mesh.skeleton.bones.length!==71)return;
  actor.sleeves??=sleeveSolver(actor.mesh);
  if(actor.mesh.userData.fabric)settleClothes(actor.mesh,dt,running,actor.sleeves);
  else actor.sleeves(dt,running&&!actor.mesh.userData.athletic);
  actor.mesh.userData.vest?.userData.follow(dt,running);
}

export function faceFollow(actor,time,blink,moving){
  const bones=actor.mesh.skeleton.bones;
  if(bones.length!==71)return;
  // Keep the user's recorded expressions independent of idle motion.
  const natural=moving&&!actor.emotes;
  const dance=actor.motion===8||actor.motion===9;
  const phase=time*(dance?1.85:1.02)+actor.mesh.material.uniforms.modelID.value;
  const since=time-(actor.tapped??-10);
  const tap=natural&&since<1.85?ease(0,.29,since)*(1-ease(.4,1.85,since)):0;
  if(tap){
    bones[4].rotateX(.074*tap*Math.cos(since*4.8-1.2));
    bones[3].rotateY(.054*tap*actor.direction);
    actor.mesh.material.uniforms.glance.value=actor.direction*.63*tap;
  }
  const smile=natural?.52*tap+(dance?.56:.18)*(.5-.5*Math.cos(phase))**2:0;
  const lift=natural?.055*tap+.022*Math.max(0,Math.sin(phase*.73))**4:0;
  for(let i=0;i<2;i++){
    // gestureRig.before resets these base joints for each rendered frame.
    bones[58+i].rotateX(-smile*(i?.156:.139));
    bones[54+i].rotateX(-lift*(i?.9:1));
    if(natural)bones[56+i].rotateX(.077*blink);
    const lip=bones[58+i].quaternion.x,brow=bones[54+i].quaternion.x,lid=bones[56+i].quaternion.x;
    const folds=actor.mesh.material.uniforms.smileFold;
    if(folds)folds.value[i]=Math.min(1,Math.max(0,-lip*10));
    const lids=actor.mesh.material.uniforms.scanLids;
    if(lids)lids.value[i]=actor.emotes?Math.min(1,Math.max(0,lid*10.47)):-1;
    bones[60+i].rotation.x=lip*1.1;
    bones[62+i].rotation.x=lip*.35-lid*.55;
    bones[64+i].rotation.x=brow*1.19;
    bones[66+i].rotation.y=(i?1:-1)*lip*.32;
  }
  const jaw=bones[53].quaternion.x;
  bones[68].rotation.x=(bones[58].quaternion.x+bones[59].quaternion.x)*.29;
  bones[69].rotation.x=jaw*.47;
  bones[70].rotation.x=jaw*.22;
}

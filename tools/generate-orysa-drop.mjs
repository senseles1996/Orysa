// Original Orysa Meridian / Axis collection, derived from the project's existing
// rigged garments. Rebuilds actual skinned geometry, not a render-only prop.
// Run: node tools/generate-orysa-drop.mjs <input-models-dir> <output-models-dir>
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
await MeshoptDecoder.ready;
const input=process.argv[2],output=process.argv[3];
assert.ok(input&&output,'Provide source and output model directories');
fs.mkdirSync(output,{recursive:true});
const component={5120:[1,'getInt8',127],5121:[1,'getUint8',255],5122:[2,'getInt16',32767],5123:[2,'getUint16',65535],5125:[4,'getUint32',4294967295],5126:[4,'getFloat32',1]};
const dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
const sub=(a,b)=>a.map((v,i)=>v-b[i]),add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,k)=>a.map(v=>v*k);
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
const length=a=>Math.hypot(...a),normalize=a=>mul(a,1/(length(a)||1));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const smooth=(a,b,x)=>{x=Math.max(0,Math.min(1,(x-a)/(b-a)));return x*x*(3-2*x)};
const linear=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4;
const rgb=hex=>[1,3,5].map(i=>linear(parseInt(hex.slice(i,i+2),16)/255));
function source(name){
 const f=fs.readFileSync(path.join(input,name+'.glb')),n=f.readUInt32LE(12),j=JSON.parse(f.subarray(20,20+n)),bin=f.subarray(28+n), cache=new Map();
 function view(i){
  if(cache.has(i))return cache.get(i);
  const v=j.bufferViews[i],m=v.extensions?.EXT_meshopt_compression;let b;
  if(m){ b=new Uint8Array(m.count*m.byteStride);
    MeshoptDecoder.decodeGltfBuffer(b,m.count,m.byteStride,bin.subarray(m.byteOffset??0,(m.byteOffset??0)+m.byteLength),m.mode,m.filter??'NONE');
  }else{assert.equal(v.buffer,0);b=bin.subarray(v.byteOffset??0,(v.byteOffset??0)+v.byteLength);}
  assert.equal(b.byteLength,v.byteLength);cache.set(i,b);return b;
 }
 function read(i){
  const a=j.accessors[i],[size,method,norm]=component[a.componentType],d=dims[a.type],out=Array.from({length:a.count},()=>Array(d).fill(0));
  const dv=k=>{const v=view(k);return new DataView(v.buffer,v.byteOffset,v.byteLength);};
  const scalar=(v,o)=>{let x=v[method](o,true);return a.normalized&&a.componentType!==5126?Math.max(-1,x/norm):x};
  if(a.bufferView!==undefined){const v=dv(a.bufferView),s=j.bufferViews[a.bufferView].byteStride??d*size,o=a.byteOffset??0;
    for(let k=0;k<a.count;k++)for(let h=0;h<d;h++)out[k][h]=scalar(v,o+k*s+h*size);}
  if(a.sparse){const sp=a.sparse,[is,im]=component[sp.indices.componentType],ix=dv(sp.indices.bufferView),val=dv(sp.values.bufferView);
    for(let k=0;k<sp.count;k++){const index=ix[im]((sp.indices.byteOffset??0)+k*is,true);for(let h=0;h<d;h++)out[index][h]=scalar(val,(sp.values.byteOffset??0)+(k*d+h)*size);}}
  return out;
 }
 return {j,view,read};
}
function make(spec){
 const {j,view,read}=source(spec.base),old=j.meshes[0].primitives[0],attrs=old.attributes;
 const pos=read(attrs.POSITION),normal=read(attrs.NORMAL),uv=read(attrs.TEXCOORD_0),joint=read(attrs.JOINTS_0),weight=read(attrs.WEIGHTS_0),morph=old.targets.map(t=>read(t.POSITION));
 let idx=read(old.indices).flat(),tris=[];for(let i=0;i<idx.length;i+=3)tris.push(idx.slice(i,i+3));
 // Subdivide only designs that sculpt new folds. Interpolate skin weights
 // and all morph targets at the same barycentric locations before sculpting.
 for(let iteration=0;iteration<(spec.subdivide??0);iteration++){
   const mids=new Map(),next=[];
   function midpoint(a,b){
     const key=[a,b].sort((a,b)=>a-b).join(':');
     if(mids.has(key))return mids.get(key);
     const i=pos.length, influences=new Map();
     for(const q of [a,b])for(let k=0;k<4;k++)influences.set(joint[q][k],(influences.get(joint[q][k])??0)+weight[q][k]*.5);
     const pairs=[...influences].sort((x,y)=>y[1]-x[1]).slice(0,4);
     while(pairs.length<4)pairs.push([0,0]);
     const sum=pairs.reduce((n,p)=>n+p[1],0);
     pos.push(mix(pos[a],pos[b],.5));normal.push(normalize(mix(normal[a],normal[b],.5)));
     uv.push(mix(uv[a],uv[b],.5));joint.push(pairs.map(p=>p[0]));weight.push(pairs.map(p=>p[1]/sum));
     for(const m of morph)m.push(mix(m[a],m[b],.5));
     mids.set(key,i);return i;
   }
   for(const [a,b,c] of tris){const ab=midpoint(a,b),bc=midpoint(b,c),ca=midpoint(c,a);next.push([a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]);}
   tris=next;idx=tris.flat();
 }
 const transform=spec.sculpt;
 const transformed=pos.map(p=>transform(p)),normals=pos.map(()=>[0,0,0]);
 for(const [a,b,c] of tris){let n=cross(sub(transformed[b],transformed[a]),sub(transformed[c],transformed[a]));for(const i of [a,b,c])normals[i]=add(normals[i],n);}
 const ns=normals.map((n,i)=>length(n)>.00000001?normalize(n):normal[i]);
 // Carry the same local design deformation through every body-fit shape.
 const verts=transformed.map((p,i)=>({p,n:ns[i],uv:uv[i],j:joint[i],w:weight[i],m:morph.map(m=>sub(transform(add(pos[i],m[i])),p))}));
 function blend(a,b,t,offset=0){
   const influences=new Map();for(let i=0;i<4;i++){influences.set(a.j[i],(influences.get(a.j[i])??0)+a.w[i]*(1-t));influences.set(b.j[i],(influences.get(b.j[i])??0)+b.w[i]*t);}
   let pairs=[...influences].sort((x,y)=>y[1]-x[1]).slice(0,4);while(pairs.length<4)pairs.push([0,0]);
   const sum=pairs.reduce((n,p)=>n+p[1],0),n=normalize(mix(a.n,b.n,t));
   return {p:add(mix(a.p,b.p,t),mul(n,offset)),n,uv:mix(a.uv,b.uv,t),j:pairs.map(p=>p[0]),w:pairs.map(p=>p[1]/sum),m:a.m.map((p,i)=>mix(p,b.m[i],t))};
 }
 const lifted=(v,h)=>({...v,p:add(v.p,mul(spec.lift ? spec.lift(v) : [0,0,1],h))});
 const meshParts=[];
 const originalMat=j.materials[0],baseTint=spec.palette[0];
 const material=(name,color,fixed,rough,metal=0,textured=true)=>({
   ...originalMat,name,extras:{tint:{default:baseTint,gain:2},orysaFixedAccent:fixed,orysaCollection:spec.id},
   pbrMetallicRoughness:{baseColorFactor:[...rgb(color).map(v=>textured?Math.min(1,v*2):v),1],roughnessFactor:rough,metallicFactor:metal,
     ...(textured?{baseColorTexture:originalMat.pbrMetallicRoughness.baseColorTexture}:{})},
   ...(textured?{}:{normalTexture:undefined})
 });
 j.materials=[material('Cloth_'+spec.id+'_base',baseTint,false,spec.baseRoughness??.76),material('Cloth_'+spec.id+'_panels',spec.palette[1],true,spec.panelRoughness??.62,0,false),material('Cloth_'+spec.id+'_piping',spec.palette[2],true,spec.trimRoughness??.34,spec.trimMetalness??.48,false)];
 // Clip a designed panel contour against actual garment triangles. This makes
 // smooth continuous straight seams rather than jagged whole-triangle edges.
 meshParts.push({v:verts,indices:idx,mat:0});
 const edges=new Map(),panel={v:[],indices:[],mat:1},piping={v:[],indices:[],mat:2};
 const key=v=>v.p.map(n=>Math.round(n*100000)).join(':');
 function clip(poly,plane){
   const out=[];
   for(let i=0;i<poly.length;i++){
     const a=poly[i],b=poly[(i+1)%poly.length],da=plane(a.p),db=plane(b.p);
     if(da>=0)out.push(a);
     if((da>=0)!==(db>=0))out.push(blend(a,b,da/(da-db)));
   }
   return out.filter((v,i)=>key(v)!==key(out[(i+out.length-1)%out.length]));
 }
 let selected=0;
 for(const contour of spec.contours)for(const tri of tris){
   let poly=tri.map(i=>verts[i]);for(const plane of contour){poly=clip(poly,plane);if(poly.length<3)break;}
   if(poly.length<3)continue;
   const i=panel.v.length;panel.v.push(...poly.map(v=>lifted(v,spec.panelHeight)));
   for(let k=1;k+1<poly.length;k++){panel.indices.push(i,i+k,i+k+1);selected++;}
   const c=poly.reduce((a,b,i)=>i?blend(a,b,1/(i+1)):b,null);
   for(let k=0;k<poly.length;k++){
     const a=poly[k],b=poly[(k+1)%poly.length];if(length(sub(a.p,b.p))<.00002)continue;
     const id=[key(a),key(b)].sort().join('|');
     if(edges.has(id))edges.get(id).count++;else edges.set(id,{a,b,c,count:1});
   }
 }
 assert.ok(selected>8,'panel selection too small');
 const quad=(part,vs)=>{const i=part.v.length;part.v.push(...vs);part.indices.push(i,i+1,i+2,i,i+2,i+3)};
 // Add the physically raised border and slim metallic trim only on the
 // perimeter of the clipped panels, retaining skin weights at each endpoint.
 for(const e of edges.values())if(e.count===1){
   const {a,b,c}=e,ha=lifted(a,spec.panelHeight),hb=lifted(b,spec.panelHeight);
   quad(panel,[a,b,hb,ha]);
   const width=spec.trimWidth??.0018,ta=Math.min(.35,width/Math.max(.002,length(sub(c.p,a.p)))),tb=Math.min(.35,width/Math.max(.002,length(sub(c.p,b.p))));
   const ac=lifted(blend(a,c,ta),spec.panelHeight+.0006),bc=lifted(blend(b,c,tb),spec.panelHeight+.0006);
   quad(piping,[lifted(a,spec.panelHeight+.0006),lifted(b,spec.panelHeight+.0006),bc,ac]);
 }
 meshParts.push(panel,piping);
 const oldViews=j.bufferViews.map((v,i)=>({v,data:Buffer.from(view(i))}));
 const accs=j.accessors; let buffers=[],offset=0;
 j.bufferViews=[];
 function bufferView(data,stride,target){
  const pad=(4-offset%4)%4;if(pad){buffers.push(Buffer.alloc(pad));offset+=pad;}
  const i=j.bufferViews.length,v={buffer:0,byteOffset:offset,byteLength:data.length};
  if(stride)v.byteStride=stride;if(target)v.target=target;
  j.bufferViews.push(v);buffers.push(data);offset+=data.length;return i;
 }
 // Keep original texture and inverse-bind views intact, but remove the
 // meshopt wrappers. No dependency on compression extensions at runtime.
 for(const {v,data} of oldViews)bufferView(data,v.byteStride,v.target);
 function accessor(rows,type,componentType=5126,target=34962,withBounds=false){
   const n=dims[type],typed=componentType===5126?Float32Array:componentType===5123?Uint16Array:Uint32Array;
   const a=typed.from(rows.flat()),data=Buffer.from(a.buffer),view=bufferView(data,undefined,target);
   const ac={bufferView:view,componentType,count:rows.length,type};
   if(withBounds){ac.min=Array.from({length:n},(_,i)=>Math.min(...rows.map(r=>r[i])));ac.max=Array.from({length:n},(_,i)=>Math.max(...rows.map(r=>r[i])));}
   if(withBounds&&componentType===5126){ac.min=ac.min.map(Math.fround);ac.max=ac.max.map(Math.fround);}
   const index=accs.length;accs.push(ac);return index;
 }
 j.meshes[0].primitives=meshParts.map(part=>{
   const v=part.v,attribute={POSITION:accessor(v.map(x=>x.p),'VEC3',5126,34962,true),NORMAL:accessor(v.map(x=>x.n),'VEC3'),TEXCOORD_0:accessor(v.map(x=>x.uv),'VEC2'),JOINTS_0:accessor(v.map(x=>x.j),'VEC4',5123),WEIGHTS_0:accessor(v.map(x=>x.w),'VEC4')};
   const targets=morph.map((_,k)=>({POSITION:accessor(v.map(x=>x.m[k]),'VEC3',5126,34962,true)}));
   return {attributes:attribute,indices:accessor(part.indices.map(i=>[i]),'SCALAR',5123,34963),material:part.mat,mode:4,targets};
 });
 j.meshes[0].name='Cloth_'+spec.id;
 j.nodes.find(n=>n.mesh===0).name='Cloth_'+spec.id;
 // Drop unused original geometry accessors/bufferViews is optional; keeping
 // them avoids changing existing skin accessor IDs and texture references.
 j.extensionsUsed=j.extensionsUsed?.filter(x=>x!=='EXT_meshopt_compression');
 j.extensionsRequired=j.extensionsRequired?.filter(x=>x!=='EXT_meshopt_compression');
 if(!j.extensionsRequired?.length)delete j.extensionsRequired;
 let bin=Buffer.concat(buffers);if(bin.length%4)bin=Buffer.concat([bin,Buffer.alloc(4-bin.length%4)]);j.buffers=[{byteLength:bin.length}];
 let json=Buffer.from(JSON.stringify(j));if(json.length%4)json=Buffer.concat([json,Buffer.alloc(4-json.length%4,0x20)]);
 const glb=Buffer.alloc(12+8+json.length+8+bin.length);glb.writeUInt32LE(0x46546c67,0);glb.writeUInt32LE(2,4);glb.writeUInt32LE(glb.length,8);glb.writeUInt32LE(json.length,12);glb.writeUInt32LE(0x4e4f534a,16);json.copy(glb,20);glb.writeUInt32LE(bin.length,20+json.length);glb.writeUInt32LE(0x004e4942,24+json.length);bin.copy(glb,28+json.length);
 fs.writeFileSync(path.join(output,spec.file+'.glb'),glb);
 console.log(spec.id,'base triangles',tris.length,'raised panel triangles',selected,'edge strips',piping.indices.length/6,'final triangles',meshParts.reduce((n,p)=>n+p.indices.length/3,0),'bytes',glb.length);
}
make({id:'orysa_meridian',base:'top-jacket',file:'top-orysa-meridian',palette:['#343b48','#747d8d','#d0ac76','#20242e'],panelHeight:.009,
 sculpt:([x,y,z])=>{
   const torso=(1-smooth(.20,.36,Math.abs(x)))*smooth(.80,.94,y)*(1-smooth(1.34,1.47,y));
   const shoulder=smooth(.14,.25,Math.abs(x))*(1-smooth(.31,.43,Math.abs(x)))*smooth(1.20,1.35,y);
   return [x*(1+.035*torso)+Math.sign(x)*.010*shoulder,y+.012*shoulder,z*(1+.055*torso)];
 },
 contours:[
   [p=>p[2]-.065,p=>p[0]-.035,p=>.205-p[0],p=>p[1]-1.105-.64*p[0],p=>1.245+.64*p[0]-p[1]],
   [p=>p[2]-.065,p=>-p[0]-.058,p=>p[0]+.185,p=>p[1]-1.045-.64*p[0],p=>1.165+.64*p[0]-p[1]]
 ]
});
make({id:'orysa_axis',base:'bottoms-jeans',file:'bottoms-orysa-axis',palette:['#303d39','#65766a','#b9ad89','#252d2b'],panelHeight:.012,
 sculpt:([x,y,z])=>{
  const leg=smooth(.08,.25,y)*(1-smooth(.75,.92,y)),outer=smooth(.055,.16,Math.abs(x));
  return [x+Math.sign(x)*.019*leg*outer,y,z*(1+.065*leg)];
 },
 contours:[
   [p=>p[2]+.015,p=>p[0]-.098,p=>.245-p[0],p=>p[1]-.45-.35*(p[0]-.10),p=>.76-.5*(p[0]-.10)-p[1]],
   [p=>p[2]+.015,p=>-p[0]-.098,p=>p[0]+.245,p=>p[1]-.45-.35*(-p[0]-.10),p=>.76-.5*(-p[0]-.10)-p[1]]
 ]
});

// Layered shell with three-dimensional shoulders and separate geometric
// guard panels. The sculpt is propagated to all original fit morphs.
make({id:'orysa_strata',base:'top-hoodie',file:'top-orysa-strata',palette:['#4a464b','#28292e','#c2a18a'],panelHeight:.009,trimWidth:.0025,
 sculpt:([x,y,z])=>{
   const torso=(1-smooth(.19,.36,Math.abs(x)))*smooth(.83,.99,y)*(1-smooth(1.31,1.46,y));
   const shoulder=smooth(.15,.23,Math.abs(x))*(1-smooth(.32,.44,Math.abs(x)))*smooth(1.19,1.36,y);
   const hem=(1-smooth(.85,1.0,y))*(1-smooth(.19,.33,Math.abs(x)));
   return [x*(1+.045*torso)+Math.sign(x)*.012*shoulder,y+.015*shoulder-.013*hem,.027+(z-.027)*(1+.075*torso+.03*hem)];
 },
 lift:v=>normalize([.24*Math.sign(v.p[0]),.08,1]),
 contours:[
   ...[-1,1].map(side=>[p=>p[2]-.073,p=>side*p[0]-.017,p=>.143-side*p[0],p=>p[1]-1.001-.65*side*p[0],p=>1.172+.27*side*p[0]-p[1]]),
   ...[-1,1].map(side=>[p=>p[2]-.023,p=>side*p[0]-.101,p=>.297-side*p[0],p=>p[1]-1.22-.18*(side*p[0]-.10),p=>1.365-p[1]]),
   ...[-1,1].map(side=>[p=>p[2]-.035,p=>side*p[0]-.10,p=>.213-side*p[0],p=>p[1]-.89-.22*(side*p[0]-.1),p=>.965-.22*(side*p[0]-.1)-p[1]])
 ]
});
// Widen the low outsole while preserving the ankle and upper fit. The
// sidewall is a separate sculpted surface with directional rubber accents.
make({id:'orysa_flux',base:'shoes',file:'shoes-orysa-flux',palette:['#313b42','#857f75','#e9b17b'],panelHeight:.003,trimWidth:.002,trimRoughness:.78,trimMetalness:0,
 sculpt:([x,y,z])=>{
   const center=Math.sign(x)*.165;
   const sole=1-smooth(.035,.075,y),toe=smooth(.09,.19,z)*(1-smooth(.105,.16,y));
   const waist=smooth(.015,.035,y)*(1-smooth(.045,.075,y));
   return [center+(x-center)*(1+.32*sole-.075*waist+.08*toe),y+.009*sole*(smooth(.14,.21,z)),.065+(z-.065)*(1+.12*sole+.035*toe)];
 },
 lift:v=>normalize([v.p[0]-Math.sign(v.p[0])*.164,.008,(v.p[2]-.065)*.4]),
 contours:[
   ...[-1,1].map(side=>[p=>side*p[0]-.162,p=>p[1]-.008,p=>.036+.025*(p[2]-.05)-p[1],p=>p[2]+.046,p=>.223-p[2]]),
   ...[-1,1].map(side=>[p=>side*p[0]-.19,p=>p[1]-.060-.25*(p[2]-.03),p=>.081-.25*(p[2]-.03)-p[1],p=>p[2]+.015,p=>.125-p[2]])
 ]
});

// Soft sculptural blouse, cut as a gently draped wrap from a compatible
// skinned shirt. Folds are geometry, not a printed pattern.
make({id:'orysa_luma',base:'top-shirt',file:'top-orysa-luma',palette:['#ab8d7b','#66534d','#d7bfa6'],subdivide:1,baseRoughness:.48,panelRoughness:.54,panelHeight:.006,trimWidth:.0015,
 sculpt:([x,y,z])=>{
   const t=(1-smooth(.20,.31,Math.abs(x)))*smooth(.87,.98,y)*(1-smooth(1.34,1.45,y));
   const wrap=.5+.5*Math.cos(34*(y-.49*x));
   const front=smooth(.055,.13,z);
   const sleeve=smooth(.26,.36,Math.abs(x))*(1-smooth(.42,.48,Math.abs(x)));
   const shoulder=smooth(.16,.26,Math.abs(x))*(1-smooth(.32,.43,Math.abs(x)))*smooth(1.20,1.37,y);
   return [x*(1+.045*t)+Math.sign(x)*.010*sleeve,y+.014*shoulder,.025+(z-.025)*(1+.045*t+.09*sleeve)+.010*wrap*t*front];
 },
 contours:[
   [p=>p[2]-.052,p=>p[0]+.215,p=>.215-p[0],p=>p[1]-1.006-.35*p[0],p=>1.075+.42*p[0]-p[1]],
   ...[-1,1].map(side=>[p=>side*p[0]-.405,p=>.445-side*p[0]])
 ],
 lift:v=>Math.abs(v.p[0])>.36?v.n:normalize([.35*Math.sign(v.p[0]),.02,1])
});
// Pleated skirt with a gently asymmetric hem. Radial pleats are actual
// surface deformation, tapering smoothly into the unchanged waist seam.
make({id:'orysa_aura',base:'bottoms-skirt',file:'bottoms-orysa-aura',palette:['#333249','#746a91','#d1b7a1'],subdivide:2,baseRoughness:.63,panelRoughness:.58,panelHeight:.005,trimWidth:.0013,
 sculpt:([x,y,z])=>{
   const t=1-smooth(.56,.92,y),theta=Math.atan2(z-.023,x);
   const wave=.5+.5*Math.cos(9*theta+.40*(1-t));
   const f=1+.17*t+.22*t*wave;
   const asym=.5+.5*Math.sin(theta+.4);
   return [x*f,y-(.045+.036*asym)*t,.023+(z-.023)*f];
 },
 contours:[
   [p=>p[1]-.891,p=>.932-p[1]]
 ],
 lift:v=>normalize([v.p[0],.005,(v.p[2]-.023)*1.30])
});

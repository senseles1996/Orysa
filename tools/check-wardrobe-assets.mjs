// Audit the shipped GLB wardrobe without a browser or changes to production.
// Run from repository root: node tools/check-wardrobe-assets.mjs
// Requires the same three package as tools/build-avatar3d.sh.
// This checks asset integrity, not visual fit or WebGL rendering.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';
await MeshoptDecoder.ready;
const packagedRoot = new URL('../assets-b64/static/models/', import.meta.url);
const decodedRoot = new URL('../static/models/', import.meta.url);
const files=['body-male','body-female','top-tshirt','top-shirt','top-hoodie','bottoms-jeans','bottoms-shorts','bottoms-skirt','shoes','shoes-boots','top-jacket','top-orysa-meridian','bottoms-orysa-axis','top-orysa-strata','shoes-orysa-flux','top-orysa-luma','bottoms-orysa-aura'];
const components={5120:[1,'getInt8',127],5121:[1,'getUint8',255],5122:[2,'getInt16',32767],5123:[2,'getUint16',65535],5125:[4,'getUint32',4294967295],5126:[4,'getFloat32',1]};
const dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
const hashes=new Set();
let referenceJointNames;
for(const name of files){
 const f=Buffer.from(fs.readFileSync(new URL(name+'.glb.b64',packagedRoot),'utf8'),'base64');
 assert.equal(f.readUInt32LE(0),0x46546c67);assert.equal(f.readUInt32LE(4),2);assert.equal(f.readUInt32LE(8),f.length);
 const decodedFile=new URL(name+'.glb',decodedRoot);
 if(fs.existsSync(decodedFile))assert.deepEqual(fs.readFileSync(decodedFile),f,'decoded GLB/base64 mismatch: '+name);
 const l=f.readUInt32LE(12),j=JSON.parse(f.subarray(20,20+l));
 assert.equal(f.readUInt32LE(16),0x4e4f534a,'missing JSON chunk: '+name);
 assert.equal(f.readUInt32LE(24+l),0x004e4942,'missing BIN chunk: '+name);
 const bin=f.subarray(28+l), cache=new Map();
 assert.equal(f.readUInt32LE(20+l),bin.length,'invalid BIN length: '+name);
 function view(i){
   if(cache.has(i))return cache.get(i);
   const b=j.bufferViews[i],c=b.extensions?.EXT_meshopt_compression; let bytes;
   if(c){
     bytes=new Uint8Array(c.count*c.byteStride);
     MeshoptDecoder.decodeGltfBuffer(bytes,c.count,c.byteStride,bin.subarray(c.byteOffset??0,(c.byteOffset??0)+c.byteLength),c.mode,c.filter??'NONE');
   } else {
     assert.equal(b.buffer,0);bytes=bin.subarray(b.byteOffset??0,(b.byteOffset??0)+b.byteLength);
   }
   assert.equal(bytes.byteLength,b.byteLength);cache.set(i,bytes);return bytes;
 }
 function read(i){
  const a=j.accessors[i],[size,method,norm]=components[a.componentType],n=dims[a.type];let out=Array(a.count*n).fill(0);
  const scalar=(d,offset)=>{let x=d[method](offset,true);assert.ok(Number.isFinite(x),'nonfinite '+name);return a.normalized&&a.componentType!==5126?Math.max(-1,x/norm):x;};
  const dv=i=>{const v=view(i);return new DataView(v.buffer,v.byteOffset,v.byteLength);};
  if(a.bufferView!==undefined){
    const b=j.bufferViews[a.bufferView],d=dv(a.bufferView),stride=b.byteStride??size*n,offset=a.byteOffset??0;
    for(let k=0;k<a.count;k++)for(let h=0;h<n;h++)out[k*n+h]=scalar(d,offset+k*stride+h*size);
  }
  if(a.sparse){
    const sp=a.sparse,[is,im]=components[sp.indices.componentType],ix=dv(sp.indices.bufferView),value=dv(sp.values.bufferView);let prev=-1;
    for(let k=0;k<sp.count;k++){
      const index=ix[im]((sp.indices.byteOffset??0)+k*is,true);assert.ok(index>prev&&index<a.count,'invalid sparse index');
      for(let h=0;h<n;h++)out[index*n+h]=scalar(value,(sp.values.byteOffset??0)+(k*n+h)*size);
      prev=index;
    }
  }
  return {out,count:a.count,n};
 }
 for(const skin of j.skins??[]){
  const matrices=read(skin.inverseBindMatrices);assert.equal(matrices.count,skin.joints.length);assert.equal(matrices.n,16);
  assert.ok(skin.joints.every(x=>Number.isInteger(x)&&x>=0&&x<j.nodes.length));
  const jointNames=skin.joints.map(x=>j.nodes[x].name);
  assert.ok(jointNames.every(n=>typeof n==='string'&&n.length>0)&&new Set(jointNames).size===jointNames.length,'invalid named rig: '+name);
  referenceJointNames??=jointNames;
  assert.deepEqual(jointNames,referenceJointNames,'incompatible skeleton or joint order: '+name);
 }
 for(const image of j.images??[]){
  const bytes=Buffer.from(view(image.bufferView));
  assert.equal(image.mimeType,'image/webp','unexpected packed image format: '+name);
  assert.equal(bytes.toString('ascii',0,4),'RIFF');assert.equal(bytes.toString('ascii',8,12),'WEBP');
  assert.equal(bytes.readUInt32LE(4)+8,bytes.length,'invalid WebP length: '+name);
 }
 for(const texture of j.textures??[]){
  const source=texture.extensions?.EXT_texture_webp?.source??texture.source;
  assert.ok(Number.isInteger(source)&&source>=0&&source<j.images.length,'invalid texture source: '+name);
 }
 assert.ok(j.materials.some(m=>m.pbrMetallicRoughness?.baseColorTexture!==undefined),'missing base colour texture: '+name);
 let vertices=0,triangles=0,morphs=0,worstWeightError=0,skinCount=0;const geo=crypto.createHash('sha256');
 for(const node of j.nodes.filter(n=>n.mesh!==undefined)){
  const mesh=j.meshes[node.mesh];
  const targetNames=mesh.extras?.targetNames??[];
  assert.ok(targetNames.includes('gender_female')&&targetNames.includes('gender_male'),'missing body-fit morphs: '+name);
  assert.equal(new Set(targetNames).size,targetNames.length,'duplicate morph names: '+name);
  for(const prim of mesh.primitives){
   assert.equal((prim.targets??[]).length,targetNames.length,'morph names/targets mismatch: '+name);
   const pos=read(prim.attributes.POSITION),idx=read(prim.indices);
   assert.ok(Number.isInteger(prim.material)&&prim.material>=0&&prim.material<j.materials.length);assert.equal(pos.n,3);assert.equal(idx.out.length%3,0);assert.ok(idx.out.every(x=>Number.isInteger(x)&&x>=0&&x<pos.count),'invalid triangle index');
   vertices+=pos.count;triangles+=idx.out.length/3;geo.update(Buffer.from(Float64Array.from(pos.out).buffer));
   const joints=read(prim.attributes.JOINTS_0),weights=read(prim.attributes.WEIGHTS_0);
   assert.equal(joints.count,pos.count);assert.equal(weights.count,pos.count);assert.equal(joints.n,4);assert.equal(weights.n,4);
   const bones=j.skins[node.skin].joints.length;assert.ok(bones>0);skinCount++;
   for(let i=0;i<weights.out.length;i+=4){let w=weights.out.slice(i,i+4);assert.ok(w.every(x=>x>=0&&x<=1.001));
     let err=Math.abs(w.reduce((a,b)=>a+b,0)-1);worstWeightError=Math.max(worstWeightError,err);assert.ok(err<.02,'invalid skin weight '+name+' '+err);
     for(let k=0;k<4;k++)assert.ok(joints.out[i+k]>=0&&joints.out[i+k]<bones,'invalid joint index');}
   for(const target of prim.targets??[]){if(target.POSITION!==undefined){let m=read(target.POSITION);assert.equal(m.count,pos.count);assert.equal(m.n,3);morphs++;}}
  }
 }
 assert.ok(vertices>0&&triangles>0&&skinCount>0);
 const h=geo.digest('hex');assert.ok(!hashes.has(h),'duplicate geometry '+name);hashes.add(h);
 console.log(name, 'vertices='+vertices,'triangles='+triangles,'morphs='+morphs,'textures='+j.textures.length,'weight_error='+worstWeightError.toExponential(2));
}
console.log('PASS: '+files.length+' GLB meshes, decoded geometry, shared named rig, skin weights, inverse bind matrices, morph names/sizes and embedded textures');

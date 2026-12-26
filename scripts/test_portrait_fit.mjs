// Run with Node 22+ from the project root. No camera, user data or network.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as engine from '../static/runway-3d.js';
import * as motion from '../static/portrait-motion.js';
import * as gestures from '../static/portrait-gestures.js';
import * as moves from '../static/runway-moves.js';
import {faceLayout,openPatch} from '../static/portrait-scan.js';

// Exercise the same rig preparation as the viewer without creating a renderer.
const code=readFileSync('static/portrait-player.js','utf8')
  .replace('./portrait-emotions.js',new URL('../static/portrait-emotions.js',import.meta.url).href);
const {prepare}=await import('data:text/javascript;base64,'+Buffer.from(code+'\nexport {prepare};').toString('base64'));
globalThis.self=globalThis;
globalThis.ProgressEvent=class {};
globalThis.createImageBitmap=async()=>({width:256,height:256,close(){}});
const glb=readFileSync('static/models/marta.glb');
const asset=await new engine.GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset,glb.byteOffset+glb.length),'');
const actor=prepare(engine,asset,15,{...motion,...gestures,...moves});
const mesh=name=>{
  let result;
  actor.root.traverse(n=>{if(n.material?.name===name)result=n;});
  return result;
};
const head=mesh('AvatarHead'),eye=mesh('AvatarLeftEyeball'),lash=mesh('AvatarEyelashes');
const pos=head.geometry.attributes.position;
const rest=pos.array.slice(),eyes=eye.geometry.attributes.position.array.slice(),lashes=lash.geometry.attributes.position.array.slice();
const shape=controls=>({motion:2,features:controls.slice(0,8),contour:controls.slice(8)});
for(let i=0;i<14;i++){
  const controls=new Array(14).fill(0);
  controls[i]=10;
  actor.portrait(shape(controls));
  assert.ok(rest.some((v,j)=>Math.abs(v-pos.array[j])>.00025),'inactive scan control '+i);
}
const settings=shape(new Array(14).fill(10));
actor.portrait(settings);
actor.tick(0,0,0,0);
const fitted=pos.array.slice();
assert.notDeepEqual(eye.geometry.attributes.position.array,eyes);
assert.notDeepEqual(lash.geometry.attributes.position.array,lashes);
for(let i=0;i<rest.length;i+=3){
  const delta=Math.hypot(...[0,1,2].map(j=>fitted[i+j]-rest[i+j]));
  assert.ok(delta<.013,'extreme displacement');
  if(rest[i+1]<1.50||rest[i+2]<.03)assert.equal(delta,0,'neck or back of head moved');
}

const {refs}=JSON.parse(readFileSync('static/face-atlas.json'));
const {x,y,w,h,width,height}=faceLayout(refs[14]);
const record={num:15,x,y,w,h,blob:new Blob(['synthetic'])};
globalThis.createImageBitmap=async blob=>{
  assert.equal(blob,record.blob);
  return {width,height,close(){}};
};
// Simulate a browser that cannot read back cheek colours for calibration.
globalThis.document={createElement:()=>({getContext(){throw Error('blocked');}})};
function uniforms(mesh){
  const shader={uniforms:{},vertexShader:'#include <begin_vertex>',fragmentShader:'#include <map_fragment>'};
  mesh.material.onBeforeCompile(shader);
  return shader.uniforms;
}
for(let attempt=0;attempt<2;attempt++){
  const patch=await openPatch(record);
  actor.portrait(settings,patch);
  const local=uniforms(head);
  assert.equal(local.localFace.value.image,patch.image);
  assert.equal(local.scanConfidence.value,0);
  assert.equal(uniforms(mesh('AvatarBody')).localFace,undefined);
  const uv=head.geometry.attributes.scanCoords;
  let covered=0;
  for(let i=0;i<uv.count;i++){
    if(rest[3*i+1]<1.511)assert.equal(uv.getZ(i),0);
    if(uv.getZ(i)>.8)covered++;
  }
  assert.ok(covered>100,'missing face coverage');
  actor.portrait(settings,null);
  assert.equal(local.localFace.value,null);
  assert.equal(uniforms(head).localFace,undefined);
  assert.deepEqual(pos.array,fitted,'visitor proportions or restored face drifted');
  patch.image.close();
}
actor.portrait({motion:2});
assert.deepEqual(pos.array,rest);
assert.deepEqual(eye.geometry.attributes.position.array,eyes);
assert.deepEqual(lash.geometry.attributes.position.array,lashes);
actor.close();
console.log('PASS avatar geometry, 14 scan controls, private texture, reopen, visitor view and reset');

import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const src=await readFile(new URL('../static/runway-moves.js',import.meta.url),'utf8');
const {clipSampler}=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
const read=clipSampler();
const starts=new Set();
for(const key of [20,21,22,23]){
  let last,travel=0;
  for(let i=0;i<1500;i++){
    const pose=read(key,i/30);
    assert.equal(pose.q.length,21);
    assert.ok([pose.p.x,pose.p.y,pose.p.z].every(Number.isFinite));
    const frame=pose.q.map(({x,y,z,w})=>{
      assert.ok(Math.abs(Math.hypot(x,y,z,w)-1)<1e-5);
      return [x,y,z,w];
    });
    if(!last)starts.add(JSON.stringify(frame));
    else for(let j=0;j<21;j++){
      const dot=frame[j].reduce((s,v,k)=>s+v*last[j][k],0);
      travel+=1-Math.abs(dot);
      assert.ok(Math.abs(dot)>.8,'abrupt joint change '+key+' at '+i);
    }
    last=frame;
  }
  assert.ok(travel>1);
}
assert.equal(starts.size,4);
console.log('4 distinct dances, 6000 poses, normalized joints and continuous loops');

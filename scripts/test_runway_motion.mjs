// Run from the project root with node scripts/test_runway_motion.mjs.
// Exercise the actual packed animations, with no browser or npm dependency.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

async function helpers(src,names) {
  return import('data:text/javascript;base64,'+
    Buffer.from(src+'\nexport {'+names+'};').toString('base64'));
}
const {decode,sample,bank}=await helpers(readFileSync('static/runway-moves.js','utf8'),'decode,sample,bank');
const src=readFileSync('tools/runway/viewer.js','utf8');
const core=src.slice(src.indexOf('function smoothRunwayLoop'),src.indexOf('const sheetFor='));
const {runwayClock,smoothRunwayLoop}=await helpers(core,'runwayClock,smoothRunwayLoop');
const sum=(a,b)=>a+b;
function pose(clip,f){
  const vector=()=>({
    set(...v){this.v=v;return this;},
    normalize(){
      const m=Math.hypot(...this.v);
      assert.ok(Number.isFinite(m)&&m>.8&&m<1.001);
      this.v=this.v.map(x=>x/m);
    }
  });
  const out={p:vector(),q:bank.joints.map(vector)};
  sample(out,clip,(f+clip.period)%clip.period);
  return [[out.p.x,out.p.z],...out.q.map(q=>q.v)];
}
function diff(a,b){
  // q and -q encode the same joint rotation.
  const s=a.length===4&&a.map((x,i)=>x*b[i]).reduce(sum)<0?-1:1;
  return a.map((x,i)=>x-s*b[i]);
}
for(const name of Object.keys(bank.clips)){
  const clip=decode(name);
  assert.equal(decode(name),clip);
  const bytes=Buffer.from(bank.clips[name],'base64');
  const stride=bank.joints.length*4+3;
  assert.equal(clip.period,bytes.length/stride-1);
  assert.deepEqual(bytes.subarray(0,stride),bytes.subarray(-stride));
  for(let f=0;f<clip.period;f++){
    const a=pose(clip,f-.001),b=pose(clip,f),c=pose(clip,f+.001);
    for(let i=0;i<b.length;i++){
      const before=diff(b[i],a[i]),after=diff(b[i],c[i]);
      assert.ok(Math.hypot(...before)<.001);
      assert.ok(Math.hypot(...before.map((x,k)=>x+after[k]))<.000002,
        name+' discontinuity at key '+f+' joint '+i);
    }
  }
}
assert.throws(()=>decode('__proto__'));
for(const [cpu,thumb,rate] of [[false,false,60],[false,true,30],[true,false,30],[true,true,15]]){
  for(const hz of [60,120]){
    const dt=runwayClock(cpu,thumb);
    let last=0,count=0;
    for(let i=0;i<hz;i++){
      const now=1000+1000*i/hz,step=dt(now,last);
      if(step){last=now;count++;}
    }
    assert.equal(count,rate);
    assert.ok(dt(last+820,last)<.1);
    assert.equal(dt(last+1000,0),1/60);
  }
}
const times=new Float32Array([0,1,2,3,4]);
const track={times,getValueSize:()=>3,values:new Float32Array([0,0,0,1,2,3,0,0,0,-1,-2,-3,0,0,0])};
smoothRunwayLoop({tracks:[track],name:'Idle8',duration:4},8);
assert.equal(track.times.length,41);
assert.equal(track.times.at(-1),4);
assert.deepEqual(track.values.slice(0,3),track.values.slice(-3));
assert.ok(track.values.every(Number.isFinite));
console.log('PASS periodic position, joint velocity, loop endpoints, frame pacing and restart');

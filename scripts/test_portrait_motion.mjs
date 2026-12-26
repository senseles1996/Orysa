import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const src=readFileSync('static/portrait-scan.js','utf8');
const {recordedMotion} = await import('data:text/javascript;base64,'+Buffer.from(src+'\nexport {recordedMotion}').toString('base64'));
const clip=()=>Array.from({length:24},(_,i)=>({
  angles:[i%2?.001:-.001,i%2?.37:.368,i%2?.001:-.001,0],
  shape:[0,i%2?.01:.02,.02,0,i%2?.14:.15,i%2?.12:.11]}));
const raw=clip(),rest=recordedMotion(raw);
assert.ok(rest.emotes.every(v=>!v)&&rest.gesture.every(v=>!v));
for(const k of [4,5]){
 const wink=clip();wink[10].shape[k]=.98;
 const seq=recordedMotion(wink);
 assert.equal(seq.emotes[10*6+k],100);
 assert.equal(seq.emotes.filter(Boolean).length,1);
 for(const at of [11,12,13,14])wink[at]=null;
 assert.equal(recordedMotion(wink).emotes.filter(Boolean).length,1);
}
const held=clip();for(const frame of held){frame.shape[4]=.96;frame.shape[1]=.92;frame.shape[2]=.84}
const s=recordedMotion(held);
assert.equal(s.emotes[4],100);
assert.ok(s.emotes[1]>s.emotes[2]&&s.emotes[2]>=80);
const jaw=clip();jaw[10].shape[0]=.94;
assert.ok(recordedMotion(jaw).emotes[60]>80);
for(const at of [0,11,23]) {
 const jump=clip();jump[at].angles=[.6,.51,-.43,0];
 assert.ok(recordedMotion(jump).gesture.every(v=>!v));
}
const missing=clip();missing[0]=missing[1]=null;missing[2].angles[0]=.69;assert.ok(recordedMotion(missing).gesture.every(v=>!v));
const ramp=clip();ramp.forEach((s,i)=>s.angles=[.013*i,.37-.007*i,-.009*i,0]);
for(const i of [3,4,5,10,11])ramp[i]=null;
const ang=recordedMotion(ramp).gesture;
for(let i=1;i<24;i++) {
  assert.ok(ang[i*4]>ang[(i-1)*4]);
  assert.ok(ang[i*4+1]<ang[(i-1)*4+1]);
  assert.ok(ang[i*4+2]>ang[(i-1)*4+2]);
}
console.log('PASS neutral noise, winks, skipped detections, smile, jaw and head turns');

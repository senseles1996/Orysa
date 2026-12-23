import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=file=>readFileSync(file,'utf8');
const runtime=read('static/runway-3d.js');
function helper(src,name){
  const start=src.indexOf('function '+name+'(');
  assert.ok(start>=0);
  return src.slice(start,src.indexOf('\n}',start)+2);
}
const crown=helper(runtime,'crownHeight');
assert.equal(crown,helper(read('tools/runway/portrait.js'),'crownHeight'));
const height=Function('return '+crown)();
for(let x=-.05;x<.055;x+=.003){
  let last=.974;
  for(let y=.9741;y<.984;y+=.0001){
    const h=height(x,y,.024);
    assert.ok(h>last && Math.abs(y-h)<.00431);
    if(y<=.975)assert.equal(h,y);
    last=h;
  }
}
function eyeSource(s){
  const start=s.indexOf('function eyePixel(');
  assert.ok(start>=0);
  return s.slice(start,s.indexOf('\n  }',start)+4);
}
const source=eyeSource(runtime);
assert.equal(source,eyeSource(read('tools/runway/software.js')));
const texture=new Uint32Array(2048*2560).fill(0x606060);
const eye=Function('texture','return '+source)(texture);
const u={leftSocket:{value:[210,220,10,0]},rightSocket:{value:[320,220,10,0]},
  scanLids:{value:[-1,-1]},blink:{value:0},glance:{value:0}};
const sample=x=>eye(x,2265,u,0x606060);
assert.ok(sample(205)>0x606060);
u.scanLids.value[0]=1;
assert.ok(sample(205)<=0x606060);
assert.ok(sample(315)>0x606060);
u.blink.value=1;
assert.ok(sample(315)<=0x606060);
assert.equal(sample(156),0x606060);
console.log('PASS crown ordering, bilateral blinks, recorded wink, source and bundle parity');

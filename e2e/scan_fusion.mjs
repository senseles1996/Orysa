// Run with node e2e/scan_fusion.mjs. Synthetic light and patterns only.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const asset=file=>readFileSync(new URL('../static/'+file,import.meta.url));
const code=Buffer.from(asset('portrait-scan.js').toString()+'\nexport {metrics}').toString('base64');
const {faceLayout,faceTriangles,transferFace,metrics}=await import('data:text/javascript;base64,'+code);
const {refs,triangles}=JSON.parse(asset('face-atlas.json'));

// A curved source, two opposing head rotations, and a line-pair pattern
// only visible from the sides. Centre lighting must come from the front.
const points=faceLayout(refs[2]).uv.map(([x,y,z])=>[x+100,y+160,z*.16]);
function frame(cast,lines=0) {
  const width=720,height=900,data=new Uint8ClampedArray(width*height*4);
  for(let i=0;i<data.length;i+=4) {
    const shade=Math.round(lines*Math.sin((i/4%width)*.8));
    data[i]=147+cast+shade;
    data[i+1]=110+cast+shade;
    data[i+2]=97+cast+shade;
    data[i+3]=255;
  }
  return {data,width,height};
}
const front=frame(0);
const sides=[-1,1].map(dir=>({
  frame:frame(dir*20,13),
  points:points.map(([x,y,z])=>[360+.94*(x-360)+dir*.34*z,y,z])
}));
function fit(layout,views=[]) {
  const {width,height,uv}=layout;
  const pixels={width,height,data:new Uint8ClampedArray(4*width*height)};
  transferFace(pixels,front,faceTriangles(points,uv,triangles),views);
  return pixels.data;
}
for(const ref of refs) {
  const layout=faceLayout(ref),{width,uv}=layout;
  const base=fit(layout),fused=fit(layout,sides);
  let left=0,right=0,delta=0;
  for(let i=0;i<base.length;i+=4) {
    assert.equal(fused[i+3],base[i+3],'alpha or contour changed');
    if(!base[i+3])continue;
    const diff=fused[i]-base[i];
    if(!diff)continue;
    if(i/4%width<uv[1][0])left++;else right++;
    assert.ok(Math.abs(diff)<=15,'misaligned side clipped poorly');
    delta+=diff;
  }
  assert.ok(left>2000&&right>2000,'both cheeks should gain detail');
  assert.ok(Math.abs(delta/(left+right))<.1,'exposure transfer');
  // The corners and centres of the eyes and mouth, nose, and jaw are stable.
  for(const k of [33,263,133,362,61,291,1,13,14,17,152]) {
    const [x,y]=uv[k].map(Math.round);
    for(let j=y-1;j<=y+1;j++) {
      const start=(j*width+x-1)*4;
      assert.deepEqual(fused.subarray(start,start+12),base.subarray(start,start+12));
    }
  }
}
const layout=faceLayout(refs[2]),base=fit(layout);
assert.deepEqual(fit(layout,[{points,frame:sides[0].frame}]),base,'no additional resolution');
assert.deepEqual(fit(layout,sides.map(v=>({...v,frame:frame(25)}))),base,'uniform cast');
assert.deepEqual(fit(layout,sides.map(v=>({...v,frame:frame(100,9)}))),base,'obscured');
const flipped=points.map(([x,y,z])=>[720-x,y,z]);
assert.deepEqual(fit(layout,[{points:flipped,frame:sides[0].frame}]),base,'occluded mesh');
console.log('Checked cheek detail, feature stability and lighting for '+refs.length+' avatar layouts.');

// Atlas positions are in tenths of a pixel. The active neutral portraits
// must not saturate the new controls or change with capture resolution.
for(const id of [8,9,10,13,14]){
  const raw=refs[id-1].map(([x,y,z])=>({x:x/4096,y:y/4096,z:z/4096}));
  const {contour}=metrics(raw,4096,4096);
  assert.equal(contour.length,6);
  assert.ok(contour.every(n=>Number.isInteger(n)&&Math.abs(n)<10),'clipped portrait '+id);
  assert.deepEqual(contour,metrics(raw,2048,2048).contour);
}

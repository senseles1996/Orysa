const assert=require('node:assert/strict');
const {course,count}=require('../static/chat-catapult.js');
let hits=0;
for(let i=0;i<count;i++){
  const game=course(i);
  const snapshot=JSON.stringify(game.all,(k,v)=>k==='sleeping'?undefined:v);
  for(const angle of [.17,.43,.83,1.15]){
    const dots=game.preview(510*Math.cos(angle),-510*Math.sin(angle));
    assert.ok(dots.length);
    assert.ok(dots.every(({x,y})=>Number.isFinite(x+y)));
    assert.ok(dots.slice(0,-1).every(p=>!p.hit));
    if(dots.at(-1).hit)hits++;
  }
  assert.equal(JSON.stringify(game.all,(k,v)=>k==='sleeping'?undefined:v),snapshot);
}
assert.ok(hits>0);
console.log('Preview contacts',hits);
// Run the actual CPU triangle rasterizer without a browser or GPU.
global.window={devicePixelRatio:3};
global.ResizeObserver=class{observe(){}};
global.document={createElement:()=>({
  setAttribute(){},clientWidth:96,clientHeight:96,
  getContext(){return {
    createImageData:(width,height)=>({width,height,data:new Uint8ClampedArray(width*height*4)}),
    putImageData:image=>this.pixels=image.data
  }}
})};
require('../static/chat-table.js');
for(const key of 'pool hockey tennis tower sky penalty puzzle sketch fleet durak deberts race detective'.split(' ')){
  let canvas;
  window.Orysa3D.miniature({replaceChildren:c=>canvas=c},key);
  assert.ok(canvas.paintBoard(),key);
  const coverage=canvas.pixels.filter((v,i)=>i%4===3&&v).length;
  assert.ok(coverage>500,key);
  console.log(key,coverage);
}

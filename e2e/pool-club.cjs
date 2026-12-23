// Smoke-test table construction, numbered balls and replay interpolation.
// Uses actual server break snapshots and CPU mesh rasterization. Canvas
// drawing calls are stubs, so device screenshots are still needed.
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const boards=JSON.parse(execFileSync('python3',['-c',`
import chat_pool,json
boards=[]
for mode in ('quick','eight','nine','pyramid','free'):
    s=chat_pool.new('pool',mode)
    chat_pool.move('pool',s,1,dict(angle=0,power=90))
    boards.append(s)
print(json.dumps(boards))
`],{cwd:__dirname+'/..'}));
let width,height,frame,drawn;
const noop=()=>{};
const context=new Proxy({
  createImageData:(w,h)=>({width:w,height:h,data:new Uint8ClampedArray(w*h*4)}),
  createLinearGradient:()=>({addColorStop:noop}),
  createRadialGradient:()=>({addColorStop:noop}),
  drawImage(image,...args){
    assert.ok(args.every(Number.isFinite));
    if(image.width===72)drawn++;
  }
},{get:(obj,k)=>obj[k]??noop});
function node(){
  return {clientWidth:width,clientHeight:height,isConnected:true,
    contains:()=>true,append:noop,setAttribute:noop,getContext:()=>context,
    style:{setProperty:noop},classList:{add:noop,toggle:noop}};
}
global.document={createElement:node};
global.window={OrysaBoards:{}};
global.matchMedia=()=>({matches:false});
global.ResizeObserver=class {observe(){} disconnect(){}};
global.requestAnimationFrame=f=>{frame=f;return 1};
global.cancelAnimationFrame=noop;
require('../static/chat-table.js');
require('../static/chat-pool.js');
let id=0;
for(const board of boards)for([width,height] of [[390,844],[844,390]]){
  const start=performance.now();
  window.OrysaBoards.pool(node(),{board,id:++id,revision:1,me:0,status:'active'},noop,(uk,en)=>en);
  drawn=0;
  frame(start+10);
  assert.equal(drawn,board.balls.length);
  frame(performance.now()+440);
  frame(performance.now()+5200);
}
console.log('Five tables in both orientations passed the replay smoke test');

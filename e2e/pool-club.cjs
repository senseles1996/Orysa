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
// Exercise the real pointer handlers in table coordinates, including a
// retreat into the dead zone and an interrupted gesture.
for([width,height] of [[390,844],[844,390]]){
  const elements=[],sent=[],labels=[];
  document.createElement=()=>{const n=node();elements.push(n);return n;};
  context.fillText=t=>labels.push(t);
  const board={mode:'quick',turn:1,balls:[[120,315],[120,124]]};
  window.OrysaBoards.pool(node(),{board,id:++id,revision:1,me:1,status:'active'},
    m=>sent.push(m),(uk,en)=>en);
  const c=elements.find(n=>n.className==='pool-canvas'),wide=width>height;
  c.setPointerCapture=noop;
  c.getBoundingClientRect=()=>({left:0,top:0,width:c.width/2,height:c.height/2});
  const a=70*Math.PI/180;
  const at=d=>({pointerId:1,isPrimary:true,button:0,
    clientX:c.width/4-(wide?105+d:0),
    clientY:c.height/4+(wide?0:105+d)*Math.sin(a)-9.4*Math.cos(a)});
  c.onpointerdown(at(0));c.onpointermove(at(54));
  assert.equal(labels.at(-1),'65%');
  c.onpointermove(at(2));assert.equal(labels.at(-1),'×');
  c.onpointerup(at(2));
  c.onpointerdown(at(0));c.onpointermove(at(54));c.onpointercancel(at(54));
  assert.equal(sent.length,0);
  c.onpointerdown(at(0));c.onpointermove(at(54));c.onpointerup(at(54));
  c.onlostpointercapture(at(54));
  assert.deepEqual(sent,[{angle:0,power:65}]);
}
console.log('Pull feedback, cancellation and single release passed in both orientations');

// The guide and the replay must agree on the side of the rebound. Use the
// headless maths exports against genuine cloth/cushion server snapshots.
delete global.window;
delete require.cache[require.resolve('../static/chat-pool.js')];
const {bankGuide,bankContacts,decode,trace}=require('../static/chat-pool.js');
const results=JSON.parse(execFileSync('python3',['-c',`
import chat_pool,json
results=[]
for angle in (0,900,1800,2700):
    for side in (-90,0,90):
        b=[[120,160]]
        end,_,frames=chat_pool._simulate(b,angle,55,side=side)
        results.append([angle,side,frames])
print(json.dumps(results))
`],{cwd:__dirname+'/..'}));
for(const [angle,side,raw] of results){
  const balls=[[120,160]],rad=angle*Math.PI/1800,dx=Math.sin(rad),dy=-Math.cos(rad);
  const shot=trace(balls,dx,dy,14);
  const guide=bankGuide(balls,dx,dy,shot,55,side,0,14);
  const frames=decode(raw,1),hits=bankContacts(frames);
  assert.ok(hits.length>0);
  const at=frames.findIndex(f=>f.time===hits[0].time);
  const [x,z]=frames[at].balls[0],[x2,z2]=frames[at+1].balls[0];
  const ax=guide.x-shot.x,az=guide.y-shot.y;
  const cos=(ax*(x2-x)+az*(z2-z))/(Math.hypot(ax,az)*Math.hypot(x2-x,z2-z));
  assert.ok(cos>.999,[angle,side,cos]);
  assert.ok(bankGuide(balls,dx,dy,shot,1,side,0,14).short<10);
}
console.log('Twelve direct banks agree with server snapshots and short shots stop on the cloth');

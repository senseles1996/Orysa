// Run the actual stage event handlers with simulated screen coordinates.
// A phone/browser pass is still required for native touch handling and CSS.
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
function server(source,data){
  return JSON.parse(execFileSync('python3',['-c',
    'import json,sys,chat_pool_drills as club\n'+source],{
      cwd:__dirname+'/..',input:JSON.stringify(data||{})
    }));
}
const [first,follow]=server('print(json.dumps([club.new(1),club.new(11)]))');
let width,height,items,owner='a',moves=[],observed;
const noop=()=>{};
const graphics=new Proxy({
  createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
  createLinearGradient:()=>({addColorStop:noop}),
  createRadialGradient:()=>({addColorStop:noop})
},{get:(o,k)=>o[k]??noop});
function node(){
  const element={children:[],append(item){this.children.push(item)},isConnected:true,
    get clientWidth(){return width},get clientHeight(){return height},contains:()=>true,
    getContext:()=>graphics,setAttribute:noop,setPointerCapture:noop,focus:noop,
    classList:{add:noop,toggle:noop},style:{setProperty:noop},
    getBoundingClientRect(){return {
      left:19,top:73,width:parseFloat(this.style.width)||100,height:parseFloat(this.style.height)||100
    }}
  };
  items.push(element);
  return element;
}
const element=(name,n=0)=>items.filter(x=>x.className?.split(' ').includes(name))[n];
global.window={OrysaBoards:{}};
global.document={createElement:node,querySelector:()=>({dataset:{catUser:owner}})};
global.matchMedia=()=>({matches:true});
global.ResizeObserver=class{constructor(fn){observed=fn}observe(){}disconnect(){}};
const storage=new Map();
global.localStorage={setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k)};
require('../static/chat-table.js');
require('../static/chat-pool.js');
const games=window.OrysaBoards;
function mount(board,attempt){
  items=[];
  const root=node();
  root.attempt=attempt;
  games.pool(root,{id:-5,revision:0,board,me:0,status:board.done?'complete':'active'},
      shot=>moves.push(shot),(uk,en)=>en);
  return root;
}
const pointer=(clientX,clientY)=>({pointerId:13,isPrimary:true,button:0,clientX,clientY,preventDefault:noop});
function project(canvas,angle,d){
  const [cx,cz]=first.balls[0],x=cx-120+d,z=cz-210;
  const [u,v]=width>height?[-z,x]:[x,z];
  const rad=Math.PI*angle/180;
  const r=canvas.getBoundingClientRect();
  return pointer(r.left+r.width*(.5+2*u/canvas.width),
    r.top+r.height*(.5+2*(v*Math.sin(rad)-9.4*Math.cos(rad))/canvas.height));
}
for([width,height] of [[390,844],[844,390],[320,568],[667,375]]){
  for(const elevation of [70,46]){
    const root=mount(first),camera=element('pc-camera'),canvas=element('pool-canvas');
    if(camera.textContent!==elevation+'°')camera.onclick();
    const at=d=>project(canvas,elevation,d);
    moves=[];
    element('pool-nudge').onclick();
    assert.equal(element('pool-angle').textContent,'269.9°');
    element('pool-nudge',1).onclick();
    for(const reason of ['onpointercancel','onlostpointercapture','onpointerup','rotate']){
      canvas.onpointerdown(at(0));canvas.onpointermove(at(44));
      assert.equal(+element('pool-power').value,52);
      if(reason==='rotate'){
        [width,height]=[height,width];observed();
        canvas.onpointerup(at(44));[width,height]=[height,width];observed();
      }else canvas[reason](at(0));
      assert.equal(+element('pool-power').value,60);
      assert.equal(moves.length,0);
    }
    canvas.onpointerdown(at(0));canvas.onpointermove(at(40));canvas.onpointerup(at(44));
    canvas.onlostpointercapture(at(44));
    assert.deepEqual(moves,[{angle:2700,power:52}]);
    const result=server('b=club.new(1);club.move(b,json.load(sys.stdin));print(json.dumps(b))',moves[0]);
    let level;
    const end=mount(result);
    end.startDrill=n=>{level=n};
    assert.equal(element('pc-stars').textContent,'★★★');
    assert.equal(element('pc-camera').textContent,elevation+'°');
    element('pc-retry').onclick();assert.equal(level,1);
    element('pc-next').onclick();assert.equal(level,2);
    mount(first,result.last);
    const bar=element('pool-power');
    assert.equal(+bar.value,52);
    moves=[];
    bar.onpointerdown(pointer(69,103));
    bar.onpointermove(pointer(69,43));
    bar.onpointercancel(pointer(69,43));
    bar.onpointerup(pointer(69,43));
    assert.equal(+bar.value,52);
    bar.onpointerdown(pointer(69,103));
    bar.onpointerup(pointer(69,103));
    assert.equal(+bar.value,51);
    assert.deepEqual(moves,[]);
    bar.onpointerdown(pointer(69,103));
    bar.onpointerup(pointer(69,43));
    bar.onlostpointercapture(pointer(69,43));
    assert.deepEqual(moves,[{angle:2700,power:53}]);
  }
}
moves=[];
mount(follow);
element('pool-tip').onclick();
const pad=element('pc-pad');
pad.onpointerdown(pointer(119,73));pad.onpointercancel(pointer(119,73));
assert.equal(element('pc-vector').textContent,'Centre hit');
pad.onpointerdown(pointer(69,87));pad.onpointerup(pointer(69,87));
element('pc-accept').onclick();
element('pool-power').value=90;
element('pool-shoot').onclick();
assert.deepEqual(moves,[{angle:900,power:90,side:0,top:90}]);
assert.equal(server('b=club.new(11);club.move(b,json.load(sys.stdin));print(b["drill"]["stars"])',moves[0]),3);
const record=(level,stars)=>games.poolClub.record({level,stars});
for(let n=1;n<=30;n++){
  assert.equal(record(n,3),[5,15,30].includes(n));
  assert.equal(record(n,1),false);
}
const progress=()=>JSON.parse(storage.get('orysa:pool:academy:1:'+owner));
assert.equal(progress().cue,3);
assert.equal(progress().stars.reduce((s,n)=>s+n,0),90);
owner='b';record(1,2);assert.equal(progress().cue,0);
owner='a';record(1,1);assert.equal(progress().stars[0],3);
console.log('Pool gestures, rotation, tip, retries, 3-star server results and cue rewards passed');
// In free pyramid only the replay puts the chosen ball at index zero.
// Exercise the tap, release, selection change and interrupted gesture.
const free=server(`
import chat_pool
s=chat_pool.new("pool","free")
chat_pool.move("pool",s,1,dict(angle=0,power=80))
s.update(scores=[7,6],turn=0,balls=[[180,210],None,[50,75],[120,210]]+[None]*12)
print(json.dumps(s))
`);
const original=JSON.stringify(free);
for([width,height] of [[390,844],[844,390]]){
  for(const elevation of [70,46]){
    mount(free);moves=[];
    const board=element('pool-canvas'),camera=element('pc-camera');
    if(camera.textContent!==elevation+'°')camera.onclick();
    const at=(x,z)=>{
      const r=board.getBoundingClientRect(),a=elevation*Math.PI/180;
      const [u,v]=width>height?[210-z,x-120]:[x-120,z-210];
      return pointer(r.left+r.width*(.5+2*u/board.width),
        r.top+r.height*(.5+2*(v*Math.sin(a)-9.4*Math.cos(a))/board.height));
    };
    const tap=at(120,210);
    board.onpointerdown(tap);board.onpointerup(tap);
    assert.equal(element('pool-angle').textContent,'90.0°');
    board.onpointerdown(at(50,75));board.onpointercancel(at(50,75));
    assert.equal(element('pool-angle').textContent,'90.0°');
    assert.deepEqual(moves,[]);
    board.onpointerdown(tap);board.onpointerup(at(76,210));
    assert.deepEqual(moves,[{angle:900,power:52,cue:3}]);
    assert.equal(JSON.stringify(free),original);
    const result=server('import chat_pool;b,shot=json.load(sys.stdin);chat_pool.move("pool",b,0,shot);print(json.dumps(b))',[free,moves[0]]);
    assert.equal(result.winner,0);
    assert.deepEqual(result.scores,[8,6]);
    assert.deepEqual(result.last.frames[0].slice(1,4),[0,1200,2100]);
    assert.equal(result.last.cue,3);
    mount(free);moves=[];
    board.onlostpointercapture(tap);
    element('pool-canvas').onkeydown({key:'c',preventDefault:noop});
    element('pool-shoot').onclick();
    assert.equal(moves[0].cue,2);
  }
}
console.log('Free pyramid selection, cancellation, keyboard, winning pot and replay passed');

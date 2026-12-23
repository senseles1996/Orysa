// Real Python snapshots and CPU-rendered frames on a deterministic replay clock.
const assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const boards=JSON.parse(execFileSync("python3",["-c",`
import chat_tower as game, json
boards=[]
for seed, phase, lower in [(0,4023,False),(0,1024,False),(1,1024,False),(1,3072,False),(0,230,True)]:
    b=game.new("tower")
    b.update(turn=0,quick=True,seed=seed,count=int(lower),levels=[[1.07,0,1]] if lower else [])
    game.move("tower",b,0,dict(phase=phase))
    boards.append(b)
print(json.dumps(boards))
`],{cwd:__dirname+"/.."}));
let clock=0, frame, reduced=false;
const noop=()=>{};
const context=new Proxy({
  createImageData:(width,height)=>({width,height,data:new Uint8ClampedArray(width*height*4)}),
  createLinearGradient:()=>({addColorStop:noop}),createRadialGradient:()=>({addColorStop:noop}),
  putImageData:image=>{context.pixels=image.data;}
},{get:(obj,k)=>obj[k]??noop});
const elements={};
function node(){
  return {clientWidth:240,clientHeight:330,isConnected:true,style:{},classList:{add:noop},
    append:item=>{elements[item.className]=item;},setAttribute:noop,setPointerCapture:noop,
    getContext:()=>context};
}
global.window={OrysaBoards:{}};
global.document={createElement:node};
global.performance={now:()=>clock};
global.devicePixelRatio=1;
global.requestAnimationFrame=callback=>{frame=callback;return 1;};
global.cancelAnimationFrame=()=>{frame=null;};
global.matchMedia=()=>({matches:reduced});
global.ResizeObserver=class {observe(){} disconnect(){}};
require("../static/chat-table.js");
const scene=window.Orysa3D.scene;
let shapes=[];
window.Orysa3D.scene=(canvas,options)=>{
  const view=scene(canvas,options);
  if(canvas.className==="tw-moving"){
    for(const type of ["box","cylinder"]){
      const render=view[type];
      view[type]=(...args)=>{
        assert.ok(args.filter(a=>typeof a==="number").every(Number.isFinite));
        shapes.push({type,args});
        render(...args);
      };
    }
  }
  return view;
};
require("../static/chat-tower.js");
const sounds=[],sent=[];
function start(board,reduce=false){
  clock=0;frame=null;shapes=[];sounds.length=sent.length=0;reduced=reduce;
  const root=node();
  root.sound=kind=>sounds.push(kind);
  window.OrysaBoards.tower(root,{board,me:0},data=>sent.push(data),(uk,en)=>en);
}
function tick(ms){
  clock=ms;shapes=[];
  const next=frame;
  frame=null;next(clock);
  return shapes.filter(s=>s.type==="box"&&s.args[3]===2.32).map(s=>s.args);
}
start(boards[0]);
const [bounce]=tick(445);
assert.ok(bounce[1]>.46);
assert.ok(shapes.some(s=>s.args[6]==="#ffb143"));
assert.ok(context.pixels.some(v=>v));
tick(640);
assert.equal(frame,null);
assert.deepEqual(sounds,["goal"]);
assert.match(elements["tw-result"].textContent,/Perfect.*100%/);

for(const b of boards.slice(1)){
  start(b);
  const first=tick(455);
  const later=tick(715);
  assert.equal(later.length,b.last.lost.length);
  const axis=b.last.axis,dir=Math.sign(b.last.lost.at(-1)[axis]);
  const block=later.at(-1);
  assert.ok(dir*(block[2*axis]-first.at(-1)[2*axis])>0);
  assert.ok(block[1]<first.at(-1)[1]);
  assert.equal(block[2-2*axis],0);
  assert.ok(Math.abs(block[7][axis?"rx":"rz"])>1);
  tick(950);
  assert.deepEqual(sounds,["miss"]);
  assert.match(elements["tw-result"].textContent,/Collapse.*joint 1/);
  elements["tw-replay"].onclick();
  assert.deepEqual(tick(950+715),later,"a skipped frame changed the motion");
  start(b,true);
  assert.equal(frame,null);
  assert.deepEqual(sounds,[]);
  assert.match(elements["tw-result"].textContent,/Collapse/);
}

// An otherwise stable new floor can overload the lower joint.
start({...boards[4],levels:[[1.07,0,1]],count:1,last:null,turn:0});
const surface=elements["tw-frame"];
const input={isPrimary:true,pointerId:7,clientX:90,button:0};
tick(158); // Forecast must be available before a finger even touches the game.
assert.match(elements["tw-hint"].textContent,/Collapse risk.*joint 1/);
assert.ok(shapes.some(s=>s.type==="cylinder"&&s.args[5]==="#ff5965"));
elements["tw-push"].onclick(); // Last arrow is the right nudge.
assert.equal(elements["tw-force"].textContent,"→ 25%");
surface.onpointerdown(input);
surface.onpointermove({...input,clientX:12});
surface.onpointercancel(input);
assert.equal(elements["tw-force"].textContent,"→ 25%");
assert.deepEqual(sent,[]);
assert.equal(elements["tw-drop"].disabled,false);
surface.onpointerdown(input);
surface.onpointerup(input);
elements["tw-drop"].onclick();
assert.equal(sent.length,1);
assert.equal(sent[0].nudge,25);
// Lift delay must not move the landing on a quick tap. A cancelled
// contact sends nothing and leaves the crane running normally.
const preview={...boards[0],levels:[],count:0,last:null,turn:0,seed:0};
function dropAt(delay){
  start(preview);
  tick(185);
  const f=elements["tw-frame"];
  f.onpointerdown(input);
  if(delay)tick(185+delay);
  f.onpointerup(input);
  assert.equal(sent.length,1);
  return sent[0].phase;
}
const instant=dropAt(0);
assert.equal(dropAt(92),instant);
assert.notEqual(dropAt(250),instant);
console.log("Tower impact, X/Z tipping, multi-storey stability, retry, tap latency and reduced motion passed");

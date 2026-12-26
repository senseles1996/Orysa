// Run with node e2e/puzzle-touch.cjs. Exercise the real puzzle gesture handlers
// against a deterministic grid, without a browser, network or photo fixture.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const path=require("node:path");
const games={},frames=new Map();
let serial=0,reduced=false,target,resized;
class Element {
  constructor(){
    this.style={setProperty(k,v){this[k]=v;},removeProperty(k){delete this[k];}};
    this.dataset={};this.children=[];this.isConnected=true;
    this.clientWidth=320;this.clientHeight=400;this.offsetWidth=320;this.offsetHeight=400;
    this.scrollTop=this.scrollLeft=0;
    const set=new Set();
    this.classList={add:k=>set.add(k),remove:k=>set.delete(k),contains:k=>set.has(k),
      toggle:(k,enabled)=>enabled?set.add(k):set.delete(k)};
  }
  get firstChild(){return this.children[0];}
  get lastChild(){return this.children.at(-1);}
  append(el){el.parentElement=this;this.children.push(el);}
  getContext(){return {drawImage(){}};}
  setAttribute(k,v){this[k]=v;}
  closest(){return this.disabled?null:this;}
  setPointerCapture(id){assert.equal(id,3);}
  scrollBy(x,y){this.scrollLeft+=x;this.scrollTop+=y;}
  getBoundingClientRect(){
    const i=+this.dataset.slot||0;
    return {left:i%5*46,top:Math.floor(i/5)*32,width:46,height:32,right:320,bottom:400};
  }
}
const env=vm.createContext({
  window:{OrysaBoards:games,addEventListener(){}},
  document:{createElement:()=>new Element(),addEventListener(){},querySelector(){},elementFromPoint:()=>target},
  Image:class {naturalWidth=300;naturalHeight=500;decode(){}},
  ResizeObserver:class {constructor(cb){resized=cb;} observe(){}},
  matchMedia:()=>({matches:reduced}),
  requestAnimationFrame:fn=>{frames.set(++serial,fn);return serial;},
  cancelAnimationFrame:id=>frames.delete(id)
});
vm.runInContext(fs.readFileSync(path.join(__dirname,"../static/chat-puzzle.js"),"utf8"),env);
function tick(){
  const pending=[...frames.values()];frames.clear();
  pending.forEach(fn=>fn(100));
}
async function check(size){
  const root=new Element(),moves=[];
  const tiles=Array.from({length:size},(_,i)=>i);
  [tiles[0],tiles[1],tiles[2]]=[1,2,0];
  const board={tiles,size,cols:5,rows:size/5,image:"sample",scores:[size-3,0]};
  games.photoPuzzle(root,{id:size,revision:1,board,status:"active"},data=>moves.push(JSON.stringify(data)),(uk,en)=>en,()=>"sample");
  await new Promise(resolve=>setImmediate(resolve));tick();
  const [view,tools]=root.children,grid=view.firstChild.firstChild;
  assert.ok(grid.classList.contains("pz-loaded"));
  const [a,b,c,locked]=grid.children;
  const event=x=>({pointerId:3,target:a,isPrimary:true,button:0,clientX:x,clientY:16,pointerType:"touch"});
  const start=(over=b,x=71)=>{
    target=over;grid.onpointerdown(event(23));grid.onpointermove(event(x));
    assert.ok(a.classList.contains("pz-drag"));
  };
  const tap=cell=>cell.onclick({detail:1});
  for(const type of ["onpointercancel","onlostpointercapture"]){
    c.onclick({detail:0}); // Keyboard selection must survive cancellation.
    start();
    assert.equal(a.style["--dx"],"46px","magnet holds near the centre");
    assert.ok(b.classList.contains("pz-target"));
    assert.ok(a.lastChild.style.transform.includes("46px"));
    if(reduced)assert.ok(a.firstChild.style.transform.includes("scale(1)"));
    grid[type](event(71));grid.onpointerup(event(71));tap(a);
    a.onclick({detail:0,pointerType:"touch"});
    assert.equal(moves.length,0);
    assert.equal(c["aria-pressed"],"true");
    assert.equal(a.firstChild.style.transform,"");
    assert.ok(!b.classList.contains("pz-target"));
    c.onclick({detail:0});
  }
  start();grid.onpointerdown({...event(112),isPrimary:false,pointerId:4});
  grid.onpointerup(event(71));tap(a);tap(b);assert.equal(moves.length,0);
  for(const over of [locked,null,a]){
    start(over);grid.onpointerup(event(71));tap(a);
    assert.equal(moves.length,0);
  }
  // Scroll the zoomed board, then cancel without another frame.
  tools.children[1].children[1].onclick();tick();
  start(b,316);tick();
  assert.ok(view.scrollLeft>0);
  grid.onpointercancel(event(316));assert.equal(frames.size,0);
  start(b,316);const before=view.scrollLeft;
  target=c;grid.onpointerup(event(115));tap(a);
  assert.equal(view.scrollLeft,before);
  assert.equal(frames.size,0);
  assert.deepEqual(moves,['{"a":0,"b":2,"expect":[1,0]}']);
  assert.equal(Boolean(c.firstChild.style.transform),!reduced);
  await Promise.resolve();
  assert.ok(!c.firstChild.style.transform);
  // Touching the first piece again works even without a UA-generated click.
  target=a;grid.onpointerdown(event(23));grid.onpointerup(event(23));
  assert.equal(a["aria-pressed"],"true");
  // The old portrait centre can put the selected slot outside the
  // landscape viewport. A resize must not change selection or send a move.
  root.clientWidth=658;root.clientHeight=320;
  view.clientWidth=440;view.clientHeight=218;
  view.firstChild.offsetHeight=1120;
  view.scrollTop=410;
  resized();tick();
  assert.ok(Math.abs(view.scrollTop-(1120*.5/board.rows-109))<1e-6);
  assert.equal(a["aria-pressed"],"true");
  assert.equal(moves.length,1);
  target=b;
  const second={...event(71),target:b};
  grid.onpointerdown(second);grid.onpointerup(second);tap(b);
  assert.equal(moves.length,2);
  assert.equal(moves[1],'{"a":0,"b":1,"expect":[1,2]}');
  assert.deepEqual(tiles.slice(0,3),[1,2,0]);
}
(async()=>{await check(30);reduced=true;await check(50);console.log("Puzzle gestures passed (30/50, including reduced motion)");})();

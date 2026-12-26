// Real 3-D rasterizer, small DOM harness, deterministic animation clock.
// Run with node e2e/fleet-sea.cjs. No external modules or live account needed.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

class Element {
  constructor() {
    this.clientWidth = 196;
    this.clientHeight = 175;
    this.isConnected = true;
    this.style = {};
    this.children = [];
    this.attrs = {};
    this.dataset = {};
    this.classList = {add(){},remove(){},toggle(){}};
  }
  setAttribute(key, value){ this.attrs[key] = value; }
  append(node){ this.children.push(node); }
  replaceChildren(){ this.children = []; }
  getContext(){
    return {
      createImageData:(width,height)=>({width,height,data:new Uint8ClampedArray(width*height*4)}),
      putImageData:image=>{ this.image = image; }
    };
  }
}
const motion={matches:false}, frames=new Map();
let serial=0, now=0;
const boards={touchTrack:()=>()=>{}};
const env=vm.createContext({
  window:{OrysaBoards:boards,devicePixelRatio:3},
  document:{createElement:()=>new Element(),hidden:false},
  performance:{now:()=>now},
  requestAnimationFrame:fn=>{ frames.set(++serial,fn);return serial; },
  cancelAnimationFrame:key=>frames.delete(key),
  matchMedia:query=>query.includes('reduced-motion')?motion:{matches:false}
});
for(const file of ['chat-table.js','chat-fleet.js']){
  const source=fs.readFileSync(path.join(__dirname,'../static',file),'utf8');
  vm.runInContext(source,env);
}
const tick=ms=>{
  now+=ms;
  const batch=Array.from(frames.values());
  frames.clear();
  for(const fn of batch)fn(now);
};
const cells=marks=>Object.assign(Array(36).fill('-'),marks).join('');
const own=cells({2:'s',3:'s',4:'s',13:'s',19:'s',23:'s',29:'s',33:'s'});
function mount(target,turn=true,last=[0,14],mine=own){
  assert.equal(frames.size,0);
  const root=new Element(), fired=[];
  const board={target,mine,last,turn,winner:null,enemyLeft:4,ownLeft:4};
  boards.fleet(root,{board,me:0,status:'active'},m=>fired.push(m.cell),(uk,en)=>en);
  const [tabs,area]=root.children[0].children;
  const [grid,canvas]=area.children;
  const [aim,fleet]=tabs.children;
  assert.ok(canvas.image?.data.some(Boolean),'3D board was not rendered');
  return {aim,fleet,grid,canvas,area,fired};
}
const pixels=m=>Buffer.from(m.canvas.image.data);
const shot=mount(cells({14:'h'}));
tick(180);
const hit=pixels(shot);
assert.equal(shot.grid.children[14].disabled,true);
shot.grid.children[13].onclick();
assert.deepEqual(shot.fired,[13]);
tick(750);
// Even malformed enemy data cannot leak hull size, direction or coordinates
// into the target geometry, enabled cells or screen reader labels.
for(const hidden of [{13:'s',15:'s'},{8:'s',20:'s'}]){
  const same=mount(cells({14:'h',...hidden}));
  tick(180);
  assert.ok(pixels(same).equals(hit));
  for(const index of Object.keys(hidden)){
    const cell=same.grid.children[index];
    assert.equal(cell.dataset.mark,'-');
    assert.equal(cell.disabled,false);
    assert.match(cell.attrs['aria-label'],/Unknown/);
  }
  tick(750);
}
// Each exposed hull sinks in either orientation. The resting view is
// identical to the reduced-motion pose, even when there are old wrecks.
for(const hull of [[14],[13,14,15],[8,14,20]]){
  const marks={0:'x'};
  for(const index of hull)marks[index]='x';
  const target=cells(marks),sea=mount(target);
  const start=pixels(sea);
  tick(430);
  assert.ok(!pixels(sea).equals(start));
  tick(900);
  assert.equal(frames.size,0);
  motion.matches=true;
  const still=mount(target);
  assert.ok(pixels(sea).equals(pixels(still)));
  assert.equal(frames.size,0);
  motion.matches=false;
}
const miss=cells({14:'o'});
const outgoing=mount(miss,false);
assert.equal(outgoing.aim.attrs['aria-pressed'],'true');
assert.ok(outgoing.grid.children.every(c=>c.disabled));
tick(750);
assert.equal(outgoing.fleet.attrs['aria-pressed'],'true');
const manual=mount(miss,false);
manual.aim.onclick();
assert.equal(frames.size,0);
tick(800);
assert.equal(manual.aim.attrs['aria-pressed'],'true');
const incoming=mount(cells({}),true,[1,14],miss);
assert.equal(incoming.aim.attrs['aria-pressed'],'true');
assert.ok(incoming.grid.children.every(c=>!c.disabled));
const interrupted=mount(miss,false);
motion.matches=true;
tick(20);
assert.equal(frames.size,0);
assert.equal(interrupted.fleet.attrs['aria-pressed'],'true');
motion.matches=false;
const detached=mount(cells({14:'x'}));
detached.area.isConnected=false;
tick(16);
assert.equal(frames.size,0);
console.log('Fleet privacy, sinks, splash, manual controls, accessibility and cleanup passed');

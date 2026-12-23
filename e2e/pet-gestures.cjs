// Deterministic gesture timings, separate from browser rendering latency.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const noop=()=>{};
function context(){
  const gradient=()=>({addColorStop:noop});
  return new Proxy({createLinearGradient:gradient,createRadialGradient:gradient},{get:(target,k)=>target[k]??noop});
}
global.Path2D=class{constructor(){return context();}};
async function test(name){
  const src=fs.readFileSync(__dirname+'/../static/'+name+'.js');
  const {create}=await import('data:text/javascript;base64,'+src.toString('base64'));
  let pose;
  const events=[];
  const game=create({mode:'run',size:138,t:(uk,en)=>en,sky:context(),ctx:context(),status:noop,
    announce:noop,save:noop,collect:noop,place(...args){pose=args;},effect(k){events.push(k);},rank:1,reduced:false});
  game.layout(390,844);game.reset();game.start(false);
  function advance(ticks){for(let i=0;i<ticks;i++)game.step(1/120);game.paint();}
  const point={x:.75,y:.52};
  game.down({x:.5,y:.66});game.move(point);
  advance(12);
  assert.ok(pose[0]>195&&pose[3]>0,name+' must turn and jump before release');
  for(let i=0;i<24;i++){game.move(point);advance(4);}
  game.up(point);advance(8);
  assert.equal(events.filter(k=>k==='jump').length,1,name+' repeated the jump');
  assert.equal(events.filter(k=>k==='land').length,1,name+' failed to land');
  const tap={x:.2,y:.74};
  game.down(tap);game.up(tap);advance(54);
  assert.ok(pose[0]<195,name+' left tap missed');
  console.log(name+': immediate turn + jump, single landing, lane tap OK');
}
async function preview(){
  const src=fs.readFileSync(__dirname+'/../static/pet-bay.js');
  const {create}=await import('data:text/javascript;base64,'+src.toString('base64'));
  function shot(guide){
    const events=[];
    let sent;
    const game=create({mode:'run',size:138,t:(uk,en)=>en,sky:context(),ctx:context(),status:noop,
      announce:noop,place:noop,effect(k){events.push(k);},rank:1,reduced:false,
      duel:{reef:0,shots:[],onShot(value){sent=value;}}});
    game.layout(390,844);game.reset();game.start(false);
    game.keyDown({key:'Enter'});
    for(let i=0;i<16;i++)game.step(1/120);
    if(guide){
      game.down({x:.3,y:.6});
      for(let i=0;i<10;i++){game.move({x:i/10,y:.5});game.paint();}
      game.cancel();
    }
    for(let i=0;i<4000&&!sent;i++)game.step(1/120);
    assert.deepEqual(sent,[0]);
    assert.ok(events.includes('fire')&&!events.includes('push'));
    return {events,state:game.duelState()};
  }
  assert.deepEqual(shot(true),shot(false));
  console.log('pet-bay: preview + cancel preserved score, input and audio events');
}
test('pet-express').then(()=>test('miso-night')).then(preview).catch(e=>{console.error(e.message,e.stack.split('\n')[1].slice(-120));process.exitCode=1;});

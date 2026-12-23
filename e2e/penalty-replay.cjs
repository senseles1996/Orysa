// Follow real server kicks through the contact and rebound without a browser.
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {netImpact,flight,path,flex}=require('../static/chat-penalty.js');
const shots=JSON.parse(execFileSync('python3',['-c',`
import chat_penalty as game, json
shots=[]
for x,y,power,spin,gx,gy in [
    (84,64,66,37,17,46), (90,68,64,-16,90,75), (99,75,76,-4,9,65),
    (78,91,70,9,14,50), (87,28,84,67,7,44), (13,28,84,-67,93,44),
    (100,100,100,100,10,60), (34,30,29,43,89,60)
]:
    shots.append(game._kick(dict(x=x,y=y,power=power,spin=spin),dict(x=gx,y=gy)))
print(json.dumps(shots))
`],{cwd:__dirname+'/..'}));
const normal=[];
for(const shot of shots){
  const t=shot.seconds;
  const impact=shot.result==='goal'?netImpact(shot):null;
  assert.deepEqual(path(shot,t,impact),flight(shot,t));
  if(impact){
    normal.push(impact.normal);
    assert.ok(impact.time>t);
    const f=impact.time;
    assert.deepEqual(path(shot,f,impact),flight(shot,f));
    assert.equal(flex(impact,0),0);
    assert.equal(flex(impact,.04,1),0);
    assert.ok(flex(impact,.055)>0&&flex(impact,.17)<0);
    assert.ok(Math.abs(flex(impact,.5))<.03);
    const displaced=path(shot,f+.055,impact);
    const axis=impact.normal.findIndex(n=>n);
    assert.ok((displaced[axis]-impact.point[axis])*impact.normal[axis]>.2);
  }else if(shot.result!=='miss'){
    assert.ok(path(shot,t+.2,impact)[2]>flight(shot,t)[2]);
  }
  for(let i=0;i<80;i++){
    const p=path(shot,t+i/120,impact);
    assert.ok(p.every(Number.isFinite)&&p[1]>=.11-1e-7);
  }
}
assert.deepEqual(normal.slice(0,4),[[0,0,-1],[0,1,0],[1,0,0],[-1,0,0]]);
const legacy=shots.at(-1);
delete legacy.ax; delete legacy.spin;
assert.ok(path(legacy,legacy.seconds+.24,netImpact(legacy)).every(Number.isFinite));
console.log('Penalty replay passed for rear, roof, both sides, save, post, miss and legacy shots');

// Inside/outside hits on each upright should not all bounce towards centre.
for(const side of [-1,1])for(const x of [3.59,3.84]){
  const t=.5,shot={result:'post',seconds:t,velocity:[side*x/t,4,-22]};
  const [px,py,pz]=path(shot,t+.02,null);
  assert.equal(Math.sign(px*side-x),Math.sign(x-3.72));
  assert.ok(py>=.11&&pz>0);
}
console.log('Both faces of both goal posts deflect in the expected direction');

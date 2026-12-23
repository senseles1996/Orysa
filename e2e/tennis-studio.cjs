// Usage: node e2e/tennis-studio.cjs
// Compare the actual hint function with rounded 120 Hz server snapshots.
// Expose it in the test realm only, without adding to the public browser API.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {execFileSync}=require('node:child_process');
const cwd=path.resolve(__dirname,'..'),context={window:{}};
const source=fs.readFileSync(path.join(cwd,'static/chat-rally.js'),'utf8');
vm.runInNewContext(source.replace('window.OrysaRally={surface};',
  'window.OrysaRally={surface,landing};'),context);
const {landing}=context.window.OrysaRally;

const trials=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',String.raw`
import itertools
import json
import random
import chat_live_physics as court

cases = []

def observe(s, hitter, offset):
    court._return_ball(s, hitter, offset)
    court.step(s, 10/court.HZ, [None, None])
    prev = court.view(s)['ball']
    court.step(s, 2/court.HZ, [None, None])
    current = court.view(s)['ball']
    if s['event']['kind'] != 'strike':
        return
    for _ in range(140):
        court.step(s, 1/court.HZ, [None, None])
        if s['event']['kind'] != 'strike':
            break
    assert s['event']['kind'] in ('goal', 'bump'), s
    cases.append([2*hitter-1, prev, current, s['event']])

# Mirrored drives, blocks and lateral cuts from both ends.
for hitter, x, cut, drive in itertools.product((0, 1), (-1., 0., 1.), (-8., 0., 8.), (-3., 0., 4.)):
    s = court.new('tennis')
    side = 2*hitter-1
    s.update(countdown=0., launch=False)
    s['ball'].update(x=x, y=.87, z=-4.3*side, vz=-8.*side)
    s['players'][hitter].update(x=x, vx=cut, vz=drive*side)
    observe(s, hitter, 0.)
assert len(cases)==54 and all(c[-1]['kind']=='bump' for c in cases)

# Explore off-centre hits and inherited spin with reproducible inputs.
rng = random.Random(0)
for trial in range(4000):
    hitter = rng.randrange(2)
    s = court.new('tennis')
    side = 2*hitter-1
    s.update(countdown=0., launch=False, rally=rng.randrange(32))
    y = rng.uniform(.18, 1.5)
    x = rng.uniform(-2.74, 2.74)
    offset = rng.uniform(-1, 1)*(.737**2-(y-.87)**2)**.5
    z = rng.uniform(3.31, 5.10)
    s['ball'].update(x=x+offset, y=y, z=-z*side, vz=-rng.uniform(6, 12)*side,
                     vx=rng.uniform(-8,8), spin=rng.uniform(-9,9))
    if abs(x+offset)>3.1:
        continue
    s['players'][hitter].update(x=x, vx=rng.uniform(-16,16), vz=rng.uniform(-16,16))
    observe(s, hitter, offset)
print(json.dumps(cases))
`],{cwd,encoding:'utf8',maxBuffer:4*1024*1024}));
assert.ok(trials.length>3900);
let maxError=0,faults=0;
for(const [side,prev,current,bump] of trials){
  const motion={vx:prev.vx*side,vy:prev.vy,vz:prev.vz*side,spin:prev.spin*side,dt:2/120};
  const ball=[side*current.x,side*current.z,current.y];
  const predicted=landing(ball,motion);
  if(bump.kind==='goal'){
    assert.equal(predicted,null,JSON.stringify({motion,ball,predicted,bump}));
    faults++;
    continue;
  }
  assert.ok(predicted);
  const error=Math.hypot(predicted[0]-side*bump.x,predicted[1]-side*bump.z);
  maxError=Math.max(maxError,error);
  assert.ok(error<.001,JSON.stringify({motion,ball,predicted,bump}));
  assert.equal(landing(ball,{...motion,landed:true}),null);
  assert.equal(landing(ball,{...motion,vz:-motion.vz}),null);
}
const flat={vx:0,vy:0,vz:10,spin:0,dt:0};
assert.equal(landing([0,-.4,.55],flat),null,'net fault');
assert.equal(landing([0,-4,.86],flat),null,'first serve bounce');
assert.equal(landing([2.9,.4,.9],{...flat,vx:4}),null,'wide');
assert.equal(landing([2.98,-2.4,1.87],{...flat,vx:2.25,spin:-9,vy:2.56}),null,'wide before turn');
assert.equal(landing([0,4.8,1.1],flat),null,'long');
assert.equal(landing([0,.2,1.1],null),null,'replay');
assert.ok(faults>0);
console.log('Tennis cue matched',trials.length-faults,'returns and',faults,'faults. Max error',maxError.toFixed(6));

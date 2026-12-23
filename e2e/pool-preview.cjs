// Compare the first-contact preview with authoritative 144 Hz shots, without
// committing predicted positions to the board or using the training answers.
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {trace,splitGuide}=require('../static/chat-pool.js');
const reference=JSON.parse(execFileSync('python3',['-c',`
import chat_pool,json
rows=[]
for gap in (-12,-7,0,7,12):
    for top in (-85,0,85):
        for power in (15,32,36,41):
            layout=[[115,270],[115+gap,200]]
            final,_,_=chat_pool._simulate(layout,0,power,top=top,side=30)
            rows.append([layout,top,power,final])
print(json.dumps(rows))
`],{cwd:__dirname+'/..'}));
for(const [balls,top,power,final] of reference){
  const source=JSON.stringify(balls);
  const shot=trace(balls,0,-1,14);
  const paths=splitGuide(balls,0,-1,shot,power,30,top,14);
  if(paths.short!=null){
    assert.ok(Math.abs(balls[0][1]-paths.short-final[0][1])<.001);
    assert.deepEqual(final[1],balls[1]);
    continue;
  }
  for(const [i,p] of [paths.cue,paths.object].entries()){
    assert.ok(p.stopped,[balls,top,power,i,JSON.stringify(p)]);
    const [x,y]=final[i];
    assert.ok(Math.hypot(x-p.x,y-p.y)<.001,[balls,top,power,i,x,y,p.x,p.y]);
  }
  assert.equal(JSON.stringify(balls),source);
}
const drill=[[47,210],[150,210]];
const aim=trace(drill,1,0,14);
const follow=splitGuide(drill,1,0,aim,90,0,90,14);
assert.ok(follow.cue.stopped&&Math.abs(follow.cue.x-181.341)<.001);
assert.deepEqual(follow.object.pocket,[240,210]);
const soft=splitGuide(drill,1,0,aim,25,0,0,14);
assert.ok(soft.object.stopped&&!soft.object.pocket);
const combination=[...drill,[200,210]];
const blocked=splitGuide(combination,1,0,aim,75,0,0,14);
assert.ok(blocked.object.x<=184&&!blocked.object.stopped&&!blocked.object.pocket);
console.log('Pool preview matches 60 direct/cut shots. Follow, short pot and blocker passed.');

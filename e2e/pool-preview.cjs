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

// Exercise actual saved Academy inputs through the physics layer and match
// the bounce markers against server frames, not just the final coordinates.
// The last chapter is deliberately partial: the next contact clips the guide.
const banks=JSON.parse(execFileSync('python3',['-c',`
import json,sys,chat_pool,chat_pool_drills
sys.path.insert(0,'tests')
from test_pool_drills import SOLUTIONS
rows=[]
def run(layout,angle,power,side=0,top=0,mouth=14,level=0):
    events=[]
    end,pots,frames=chat_pool._simulate(layout,angle,power,pocket=mouth,
                                      events=events,side=side,top=top)
    rails=[]
    for frame in frames[1:]:
        for i in range(1,len(frame),3):
            index,x,y=frame[i:i+3]
            if x in (80,2320) or y in (80,4120):
                rails.append([index,x/10,y/10])
    rows.append([layout,angle,power,side,top,mouth,level,end,events,rails])
for n,solution in enumerate(SOLUTIONS,1):
    run(chat_pool_drills.new(n)['balls'],*solution,level=n)
for level,angle,power in [(17,270,90),(19,1453,75),(20,1520,90),(21,302,100),(22,2117,100)]:
    run(chat_pool_drills.new(level)['balls'],angle,power,level=level)
for mouth in (12.5,14):
    for y in (220,221,222,225,228):
        run([[120,y]],900,42,mouth=mouth)
    for angle in (107,351,574,845,1062,1418,1713,2042,2367,2698,3050,3380):
        for side,top in [(-95,0),(-70,65),(0,0),(70,-65),(95,0)]:
            run([[103,141],None],angle,78,side,top,mouth)
print(json.dumps(rows))
`],{cwd:__dirname+'/..'}));
let stops=0,twoRails=0,markers=0;
for(const [balls,angle,power,side,top,mouth,level,end,events,rails] of banks){
  const a=angle*Math.PI/1800,dx=Math.sin(a),dy=-Math.cos(a);
  const source=JSON.stringify(balls);
  const paths=splitGuide(balls,dx,dy,trace(balls,dx,dy,mouth),power,side,top,mouth);
  assert.equal(JSON.stringify(balls),source);
  const context=JSON.stringify({level,angle,power,side,top,mouth,events});
  const hit=events.find(e=>e[0]==='hit');
  if(hit)assert.equal(paths.hit,balls[hit[2]],context);
  else assert.equal(paths.hit,undefined,context);
  if(level>25){
    assert.ok(!paths.object.pocket&&!paths.object.stopped,context);
    continue;
  }
  const cue=paths.cue||paths.incoming;
  for(const [i,p] of [cue,paths.object].entries()){
    if(!p)continue;
    const count=events.filter(e=>e[0]==='rail'&&e[1]===i).length;
    const pocket=events.find(e=>e[0]==='pot'&&e[1]===i);
    if(count>2)assert.ok(!p.pocket&&!p.stopped,context);
    else if(pocket)assert.deepEqual(p.pocket,pocket.slice(2),context);
    else {
      assert.ok(p.stopped,context);
      assert.ok(Math.hypot(p.x-end[i][0],p.y-end[i][1])<.001,context);
      stops++;
    }
    const reflected=i||!paths.cue?p.banks:paths.incoming.banks.concat(p.banks);
    assert.equal(reflected.length,Math.min(2,count),context);
    if(reflected.length===2)twoRails++;
    for(const [x,y] of reflected){
      assert.ok(rails.some(([k,u,v])=>i===k&&Math.abs(u-x)<=.051&&Math.abs(v-y)<=.051),context);
      markers++;
    }
  }
}
assert.ok(twoRails>=6);
console.log('Academy and rail previews', {shots:banks.length,stops,twoRails,markers});

// A third cushion returns the cue to a seemingly stationary ball. The
// limited guide must not draw the temporary rest as its final position.
const kiss=[[179,22],[50.181,29.735],[161.111,54.929],[26.194,342.153]];
const dx=Math.sin(702*Math.PI/1800),dy=-Math.cos(702*Math.PI/1800);
const clipped=splitGuide(kiss,dx,dy,trace(kiss,dx,dy,12.5),97,32,38,12.5);
assert.equal(clipped.hit,kiss[2]);
assert.equal(clipped.incoming.banks.length+clipped.cue.banks.length,2);
assert.ok(!clipped.cue.stopped&&!clipped.object.stopped);

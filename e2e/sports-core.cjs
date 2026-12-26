/* Run with node e2e/sports-core.cjs, no browser globals needed. */
const assert = require('node:assert/strict');
global.window = {};
require('../static/sports-core.js');
const {clock, recording, audio} = window.OrysaSports;

const pace = clock(100);
assert.equal(pace.elapsed(300), 200);
pace.set(340, .5);
assert.equal(pace.elapsed(341), 240.5);
assert.equal(pace.elapsed(330), 240.5);
pace.set(400, 1);
assert.equal(pace.elapsed(430), 300);
pace.seek(500, 0);
assert.equal(pace.elapsed(530), 30);

const tape = recording();
function sample(x, twist) {
  return {ball:[x,1,.1], players:[[3,x],[4,-x]], twist, scores:[2,1], privateData:42};
}
tape.record(100, sample(0, Math.PI-.1));
tape.record(103, sample(120, 7));  // too soon
tape.record(80, sample(-1, 8));   // stale
tape.record(120, sample(6, -Math.PI+.1));
assert.equal(tape.duration(), 20);
assert.equal(tape.read(10).ball[0], 3);
assert.equal(tape.read(10).players[1][1], -3);
assert.equal(tape.read(10).privateData, undefined);
assert.ok(Math.abs(tape.read(10).twist-Math.PI)<1e-8);
tape.finish(130, [8,0,1], [3,1]);
assert.deepEqual(tape.read(500).scores, [3,1]);
assert.deepEqual(tape.read(-1).scores, [2,1]);
tape.finish(950, [9,0,0], [5,2]); // interrupted, no invented path
assert.equal(tape.read(10), null);
for(let i=0;i<1800;i++) tape.record(i*12, sample(i,0));
assert.ok(tape.duration()<=5400);
assert.ok(tape.read(0).ball[0]>1300);
tape.clear();
assert.equal(tape.duration(), 0);

const pan=[], sounds = audio();
let allocations=0;
const endpoint={connect(target){ return target; }};
const ctx={
  currentTime:0,sampleRate:24000,destination:{},
  createBuffer(n,len){ allocations++;return {getChannelData(){return new Float32Array(len);}}; },
  createBufferSource(){return {...endpoint,playbackRate:{},start(){}};},
  createGain(){return {...endpoint,gain:{}};},
  createStereoPanner(){return {pan:{},connect(){pan.push(this.pan.value);}};}
};
sounds.play(ctx,'pool','rail',1,-2);
sounds.play(ctx,'pool','rail',1,2); // contact debounced
ctx.currentTime+=.04;
sounds.play(ctx,'pool','rail',1,2);
assert.deepEqual(pan,[-.72,.72]);
assert.equal(allocations,1);
delete ctx.createStereoPanner;
ctx.currentTime+=.04;
sounds.play(ctx,'pool','rail',1,1); // mono path
sounds.reset();
sounds.play(ctx,'pool','rail',1,1);
assert.equal(allocations,2);
console.log('Sports clock, bounded recording, stereo, mono and caching passed.');

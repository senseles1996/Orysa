"""Duel rules and agreement between live, restored and server-side play."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from duel_physics import replay  # noqa: E402


class DuelPhysicsTest(unittest.TestCase):
    def test_reef_and_shell_scoring(self):
        self.assertEqual(replay(0, []), dict(used=0, score=0, pearls=0, done=False))
        # A center shot hits a pearl and a pin, then lands in the shell.
        self.assertEqual(replay(0, [[0]]), dict(used=1, score=85, pearls=1, done=False))
        self.assertEqual(replay(0, [[0, 12, 65]]), dict(used=1, score=65, pearls=1, done=False))
        self.assertEqual(replay(0, [[-1070]]), dict(used=1, score=640, pearls=3, done=True))
        for reef, score in ((0, 115), (1, 130), (4, 385)):
            result = replay(reef, [[0]] * 6)
            self.assertTrue(result["done"])
            self.assertEqual((result["used"], result["score"]), (6, score))

    def test_invalid_inputs(self):
        for reef in [None, False, True, 0.0, -1, 2, 5, "0", []]:
            with self.subTest(reef=reef), self.assertRaises(ValueError):
                replay(reef, [])
        for shots in [None, "[]", {}, [0], [[]], [[0, 12]], [[False]], [[0.0]],
                      [[10**90]], [[-1321]], [[1321]], [[0, 9, 180]], [[0, True, 0]],
                      [[0, 12, False]], [[0, 12, 361]], [[0, 12, -1]], [[0, 1199, 1]],
                      [[0, 1200, 1]], [[0, 12, 180, 16, 80]], [[-1070], [0]], [[0]] * 7]:
            with self.subTest(shots=shots), self.assertRaises(ValueError):
                replay(0, shots)

    @unittest.skipUnless(shutil.which("node"), "Node needed for JavaScript parity")
    def test_gameplay_and_reconnect(self):
        # Use the actual game module and pointer controls. No solo rewards or
        # saves are provided, so either leaking into a duel would fail here.
        script = r"""
import fs from 'node:fs';
import assert from 'node:assert/strict';
const source = fs.readFileSync('static/pet-bay.js');
const {create} = await import('data:text/javascript;base64,' + source.toString('base64'));
const sky = new Proxy({}, {get(_, k) {
  return k.includes('Gradient') ? () => ({addColorStop(){}}) : () => {};
}});
// Holding a pointer in flight cannot slow time or perform a nudge.
// A release after the shot ends cannot spend another turn.
function duration(hold){
  const shots = [];
  const duel = {reef:0, shots, onShot(shot){ shots.push(shot); }};
  const game = create({duel,sky,rank:1,t:a=>a,size:156,status(){},announce(){}});
  game.layout(390,844);
  game.reset();
  game.start(false);
  const point = {x:.5,y:.5};
  game.down({x:.5,y:.4});
  game.up(point); // a flick launches in one motion
  let ticks=0;
  while(!shots.length&&ticks<1200){
    if(hold&&ticks===12)game.down(point);
    game.step(1/120);
    ticks++;
  }
  game.resumeDuel();
  if(hold)game.up({x:.9,y:.5});
  game.step(11);
  assert.deepEqual(shots,[[0]]);
  return ticks;
}
assert.equal(duration(true),duration(false));
const scenarios = [[0,12,65],[-960],[153,24,360],[1217,18,0],[-1320],[0]];
for (const reef of [0,1,4]) for (const fps of [30,60,120,144]) {
  const shots = [];
  const duel = {reef, shots, onShot(shot){ shots.push(shot); }};
  const game = create({duel, sky, rank:fps===30?1:13, t:a=>a, size:156, status(){}, announce(){}});
  const w = fps===30 ? 320 : 390, h = 844, scale = (w-26)/360;
  const top = 108+(h-108-156*.69-55-433*scale)/2;
  game.layout(w,h);
  game.reset();
  game.start(false);
  for (const [i,input] of scenarios.entries()) {
    const [a,tick,x] = input;
    const p = {x:.5+142*scale*Math.sin(a/1000)/w, y:(top+(32+142*Math.cos(a/1000))*scale)/h};
    game.down(p); game.up(p);
    game.step(.18);
    assert.equal(shots.length,i);
    // The aim stays put on cancellation and spends no shot.
    game.down({x:.15,y:.45}); game.move({x:.7,y:.61}); game.cancel();
    game.keyDown({key:'Enter'});
    if (tick) {
      for (let j=0;j<tick;j++) game.step(1/120);
      const to = {x:.5+(x-180)*scale/w, y:.65};
      game.down(to); game.up(to);
    }
    game.layout(h,w);
    for (let k=0;k<fps*11 && shots.length===i;k++) game.step(1/fps);
    game.layout(w,h);
    assert.deepEqual(shots[i],input);
    const state = game.duelState();
    // Retapping before the server acknowledges must not spend another shot.
    game.keyDown({key:'Enter'});
    game.step(5);
    assert.equal(shots.length,i+1);
    game.resumeDuel();
    if (fps===144) game.reset();
    assert.deepEqual(game.duelState(),state);
    console.log(JSON.stringify([reef,shots,state]));
    if (state.done) break;
  }
  assert.ok(game.duelState().done);
  game.resumeDuel(); game.keyDown({key:'Enter'}); game.step(5);
  assert.equal(game.duelState().used,shots.length);
}
"""
        run = subprocess.run(["node", "--input-type=module", "-e", script],
                             cwd=ROOT, capture_output=True, text=True, timeout=20)
        self.assertEqual(run.returncode, 0, run.stderr[-1800:])
        for line in run.stdout.splitlines():
            reef, shots, client = json.loads(line)
            self.assertEqual(client, replay(reef, shots), (reef, shots))


if __name__ == "__main__":
    unittest.main()

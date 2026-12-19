import shutil
import subprocess
import unittest


class CallClockTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_connected_time_only(self):
        subprocess.run(["node", "-e", r"""
          const assert=require('node:assert/strict'), vm=require('node:vm');
          const src=require('fs').readFileSync('static/calls.js','utf8');
          let now=0, node, count=0, tick;
          const ctx={performance:{now:()=>now},document:{createElement:()=>({setAttribute(){}})},
            statusEl:{after(el){node=el;count++}},
            setInterval(fn){assert.equal(tick,undefined);tick=fn;return 1},
            clearInterval(){tick=undefined}};
          vm.runInNewContext(src.slice(src.indexOf('var clock,'),src.indexOf('function say(')),ctx);
          const update=ctx.updateClock;
          update(false); assert.equal(count,0);
          now=8000;update(true);assert.equal(node.textContent,'00:00');
          now+=61000;tick();assert.equal(node.textContent,'01:01');
          update(true);update(false);assert(node.hidden);assert.equal(tick,undefined);
          now+=90000;update(true);assert.equal(node.textContent,'01:01');
          now+=3600000;tick();assert.equal(node.textContent,'1:01:01');
          update(false,true);assert.equal(tick,undefined);
          update(true);assert.equal(node.textContent,'00:00');assert.equal(count,1);
        """], check=True)

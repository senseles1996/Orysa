"""Studio springs and bind-space corrections on synthetic surfaces."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalDynamicsTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_turn_flex_and_rest(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code=fs.readFileSync('static/personal-dynamics.js');
            const {dynamicsFor}=await import('data:text/javascript;base64,'+code.toString('base64'));
            const part=(tag,...v)=>({tag,xyz:new Float32Array(v)});
            const tee=part('Tee',.07,.48,.05,.07,.48,.05,.05,.69,.03);
            const bun=part('Bun',0,.99,-.03);
            const arm=part('Arm.R',-.16,.697,.02);
            const leg=part('Leg.R',-.08,.18,.04);
            const foot=part('Foot.R',-.08,0,.05);
            const parts=[tee,bun,arm,leg,foot],rest=parts.map(p=>p.xyz.slice());
            const rig={names:['lowerarm_r','calf_r']};
            const simulation=dynamicsFor({height:1,lo:[-.2,0,-.2],parts,rig});
            const bent=[1,0,0,0,0,0,1,0,0,-1,0,0,0,0,0,1];
            const pose=[...bent,...bent];
            const tick=()=>simulation.apply(1/30,1,1,0,null,null,pose);
            tick();
            for(const [i,p] of parts.entries()){
              if(p===foot)assert.deepEqual(p.xyz,rest[i]);
              else assert.notDeepEqual(p.xyz,rest[i]);
            }
            const baseline=bun.xyz.slice();
            simulation.apply(0,0,2);
            parts.forEach((p,i)=>assert.deepEqual(p.xyz,rest[i]));
            simulation.turn(.7);
            tick();
            assert.notDeepEqual(bun.xyz,baseline);
            for(let i=0;i<100;i++){
              simulation.turn(2*Math.PI-.2);
              tick();
              assert.deepEqual(tee.xyz.slice(0,3),tee.xyz.slice(3,6));
              for(const [j,p] of parts.entries())
                p.xyz.forEach((x,k)=>assert.ok(Math.abs(x-rest[j][k])<.02));
            }
            simulation.apply(0,0,2);
            tick();
            assert.deepEqual(bun.xyz,baseline);
        """],check=True,timeout=15,cwd=Path(__file__).resolve().parents[1])

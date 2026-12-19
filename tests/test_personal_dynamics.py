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

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_skirt_tracks_hips_and_settles_after_turn(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code=fs.readFileSync('static/personal-dynamics.js').toString('base64');
            const {dynamicsFor}=await import('data:text/javascript;base64,'+code);
            const rig={names:['thigh_r','head','thigh_l','pelvis']};
            const pose=new Float32Array(64);
            for(let i=0;i<64;i+=16)pose[i]=pose[i+5]=pose[i+10]=pose[i+15]=1;
            const rest=Float32Array.of(0,.9,.1, 0,.7,.12, 0,.5,.15, 0,.5,-.15, 0,.5,-.15);
            const skirt={tag:'Skirt',xyz:rest.slice(),uv:Float32Array.of(.5,0,.5,.5,.5,1,0,1,1,1)};
            const simulation=dynamicsFor({height:1.82,lo:[-.3,0,-.2],parts:[skirt],rig});
            assert.ok(simulation.changed.has(skirt));
            function tick(mode=0,dt=1/30){
              simulation.apply(dt,0,mode,0,null,null,pose);
              const a=skirt.xyz;
              assert.deepEqual(a.slice(0,6),rest.slice(0,6)); // waistband and upper panel
              assert.deepEqual(a.slice(9,12),a.slice(12));   // duplicate seam
              assert.ok(a.every((v,i)=>Math.abs(v-rest[i])<.02));
              return a[6];
            }
            tick();
            pose[16+8]=.43; // looking away alone leaves the hem still
            assert.equal(tick(),0);
            pose[32+6]=-.38;
            assert.ok(tick(1)>.001);
            pose[32+6]=0;
            for(let i=0;i<70;i++)tick();
            assert.ok(Math.abs(tick())<1e-6);
            tick(2);
            assert.deepEqual(skirt.xyz,rest);
            simulation.turn(.3);
            const once=tick(0,1/30);
            assert.ok(once<-.001);
            tick(2);
            simulation.turn(.3-2*Math.PI);
            tick(0,1/60);
            assert.equal(tick(0,1/60),once);
            for(let i=0;i<90;i++){
              simulation.turn(i%18<9?.7:-.7);
              tick(1,.1);
            }
            tick(2);
            tick();
            assert.deepEqual(skirt.xyz,rest);
        """],check=True,timeout=15,cwd=Path(__file__).resolve().parents[1])

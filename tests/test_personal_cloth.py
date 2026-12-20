"""Runway-style spring response and fitted panel containment."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class PersonalClothTests(unittest.TestCase):
    def test_flex_pin_contact_and_return(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const mod=name=>import('data:text/javascript;base64,'+
              fs.readFileSync('static/personal-'+name+'.js').toString('base64'));
            const {clothFor}=await mod('cloth'), {dynamicsFor}=await mod('dynamics');
            const rig={names:['upperarm_l','lowerarm_l','thigh_l','calf_l']};
            const M=new Float32Array(64);
            function turn(joint,angle) {
              const k=16*joint;
              M[k]=M[k+15]=1;
              M[k+5]=M[k+10]=Math.cos(angle);
              M[k+6]=Math.sin(angle); M[k+9]=-Math.sin(angle);
            }
            for(let j=0;j<4;j++)turn(j,0);
            const f=(...values)=>Float32Array.of(...values);
            const panel=(arm,index,y)=>({
              tag:arm?'Arm.L':'Leg.L',image:{},
              xyz:f(.2,y,.05, .2,y,.05, .2,y,.05),
              norm:f(0,0,1, 0,0,1, 0,0,1),uv:f(.5,.5,.5,0,.5,.5),
              weights:f(1,0,0,0, 1,0,0,0, 1,0,0,0),
              joints:Uint8Array.of(index,0,0,0,index,0,0,0,index,0,0,0)
            });
            const base={height:1,lo:[0,0,0],rig,parts:[panel(true,0,.608),panel(false,2,.279)]};
            const parts=base.parts.map(p=>({...p,xyz:p.xyz.slice(),image:{}}));
            for(const p of parts){p.xyz[2]+=.001;p.xyz[5]+=.001;}
            const rest=parts.map(p=>p.xyz.slice()), m={...base,parts};
            const cloth=clothFor(m,base),d=dynamicsFor(m);
            function tick(mode=1,dt=1/30) {
              const args=[dt,0,mode,0,null,null,M];
              d.apply(...args);
              const before=parts.map(p=>p.xyz.slice());
              cloth(...args);
              const delta=parts.map((p,i)=>p.xyz.map((v,k)=>v-before[i][k]));
              for(const p of delta) {
                assert.ok(p.every(Number.isFinite));
                assert.ok(p[2]>=-.0002801,'retain 72% of initial layer clearance');
                assert.deepEqual(p.slice(6),new Float32Array(3),'exposed skin stays pinned');
              }
              assert.deepEqual(delta[0].slice(3),new Float32Array(6),'pinned shoulder');
              return delta;
            }
            tick();
            turn(0,1);turn(1,1);turn(3,1);
            const frame=tick();
            assert.ok(Math.abs(frame[0][1])>.00001,'sleeve follows arm acceleration');
            assert.ok(Math.abs(frame[1][2])>.000001,'knee bends fabric');
            assert.deepEqual(frame,tick(1,0),'paused redraw does not accumulate offsets');
            for(let i=0;i<60;i++)tick();
            assert.ok(Math.abs(tick()[0][1])<1e-6,'motion settles');
            tick(2);
            parts.forEach((p,i)=>assert.deepEqual(p.xyz,rest[i]));
            clothFor({parts:[]})(0,0,2);
        """], cwd=Path(__file__).resolve().parents[1],check=True,timeout=15)

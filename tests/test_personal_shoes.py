"""Skeletal shoes must follow the ankle, toe and calf of the same foot."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalShoesTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_shoe_fit_and_weights(self):
        subprocess.run(['node', '--input-type=module', '-e', """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const data=fs.readFileSync('static/personal-shoes.js').toString('base64');
            const {footwear}=await import('data:text/javascript;base64,'+data);
            const model={lo:[-.27,0,-.09],rig:{names:[],inverse:[]},parts:[]};
            for(const sign of [1,-1]) {
              const x=.145*sign;
              const tag=sign>0?'Foot.L':'Foot.R';
              const xyz=[x,0,-.09, x,.205,-.04, x,.02,.18, x-.046,.02,.11, x+.046,.02,.11];
              model.parts.push({tag,xyz:new Float32Array(xyz)});
              for(const [joint,y,z] of [['calf',.5,0],['foot',.14,-.03],['ball',.04,.11]]) {
                model.rig.names.push(joint+(sign>0?'_l':'_r'));
                model.rig.inverse.push(1,0,0,0,0,1,0,0,0,0,1,0,-x,-y,-z,1);
              }
            }
            assert.deepEqual(footwear(model,0),[]);
            assert.deepEqual(footwear({...model,parts:model.parts.slice(1)},1),[]);
            for(const look of [1,2,3]) {
              const pair=footwear(model,look);
              assert.equal(pair.length,2);
              for(const [side,p] of pair.entries()) {
                const n=p.xyz.length/3, used=new Set();
                assert.equal(p.weights.length,4*n);
                assert.equal(p.colors.length,3*n);
                assert(p.index.length>0 && p.index.length%3===0 && p.index.every(i=>i<n));
                assert(p.colors.every(v=>v>=0 && v<=1));
                assert(p.xyz.every(Number.isFinite));
                assert.equal(Math.min(...p.xyz.filter((v,i)=>i%3===1)),0);
                for(let i=0;i<n;i++) {
                  assert(p.xyz[3*i]*(side?-1:1)>0);
                  assert(Math.abs(Math.hypot(...p.norm.subarray(3*i,3*i+3))-1)<1e-5);
                  let sum=0;
                  for(let j=4*i;j<4*i+4;j++){
                    assert(p.weights[j]>=0);
                    if(p.weights[j]>0)used.add(p.joints[j]);
                    sum+=p.weights[j];
                  }
                  assert(Math.abs(sum-1)<1e-5);
                }
                assert.deepEqual([...used].sort(),side?[3,4,5]:[0,1,2]);
              }
            }
        """], check=True, timeout=15, cwd=Path(__file__).resolve().parents[1])

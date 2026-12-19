"""Fit the catalogue cuts without committing personal models or textures."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalFootwearTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_catalogue_cuts_skin_and_dye(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const data=fs.readFileSync('static/personal-shoes.js').toString('base64');
            const {footwear}=await import('data:text/javascript;base64,'+data);

            function fixture(scale) {
              const floor=.125;
              const model={lo:[0,floor,0],rig:{names:[],inverse:[]},parts:[]};
              for(const side of [1,-1]) {
                const x=.146*side;
                const xyz=[];
                for(const [z,h,r] of [[-.09,.06,.03],[-.03,.22,.035],[.045,.085,.043],
                                        [.079,.062,.046],[.11,.048,.05],[.185,.024,.02]]) {
                  for(const dx of [-r,0,r])xyz.push(x+dx*scale,floor+h*scale,z*scale);
                  xyz.push(x,floor,z*scale);
                }
                model.parts.push({tag:side>0?'Foot.L':'Foot.R',xyz:Float32Array.from(xyz),image:{}});
                for(const [bone,y,z] of [['calf',.5,0],['foot',.135,-.03],['ball',.04,.11]]) {
                  model.rig.names.push(bone+(side>0?'_l':'_r'));
                  model.rig.inverse.push(1,0,0,0,0,1,0,0,0,0,1,0,-x,-floor-y*scale,-z*scale,1);
                }
              }
              return model;
            }

            for(const scale of [.86,1]) {
              const model=fixture(scale), original=structuredClone(model);
              assert.deepEqual(footwear(model,0),[]);
              assert.deepEqual(footwear(model,0,{shoes:'unknown'}),[]);
              assert.deepEqual(footwear({...model,parts:model.parts.slice(1)},0,{shoes:'boots'}),[]);
              const shapes=[];
              for(const shoes of ['sneakers','boots','shoes','sandals','platform']) {
                const blue=footwear(model,0,{shoes,shoe_color:'#3b6fd4'});
                const red=footwear(model,2,{shoes,shoe_color:'#d64545'});
                const style=blue.filter(p=>!p.tag.startsWith('Foot.'));
                assert.equal(style.length,2);
                for(const prev of shapes)assert.notDeepEqual(style[0].xyz,prev);
                shapes.push(style[0].xyz);
                for(const [side,p] of style.entries()) {
                  const other=red.find(q=>q.tag===p.tag);
                  assert.deepEqual(p.xyz,other.xyz);
                  assert.notDeepEqual(p.colors,other.colors);
                  assert(p.colors.every(c=>c>=0 && c<=1));
                  assert(p.xyz.every(Number.isFinite) && p.norm.every(Number.isFinite));
                  assert.equal(Math.min(...p.xyz.filter((_,i)=>i%3===1)),model.lo[1]);
                  assert(p.index.length%3===0 && p.index.every(k=>k<p.xyz.length/3));
                  const used=new Set();
                  for(let i=0;i<p.weights.length;i+=4) {
                    let sum=0;
                    for(let j=i;j<i+4;j++) {
                      if(p.weights[j])used.add(p.joints[j]);
                      assert(p.weights[j]>=0);
                      sum+=p.weights[j];
                    }
                    assert(Math.abs(sum-1)<1e-5);
                  }
                  const base=side*3;
                  assert(used.has(base+1)&&used.has(base+2));
                  assert([...used].every(j=>j>=base&&j<base+3));
                  if(shoes!=='sandals')assert(used.has(base));
                }
                assert.equal(blue.length,shoes==='sandals'?4:2);
                if(shoes==='sandals')for(const bare of model.parts) {
                  const skin=blue.find(p=>p.tag===bare.tag);
                  assert.equal(skin.image,bare.image);
                  assert.notEqual(skin.xyz.buffer,bare.xyz.buffer);
                  assert.equal(skin.xyz[13],bare.xyz[13]); // shin seam
                  assert(Math.min(...skin.xyz.filter((_,i)=>i%3===1))>model.lo[1]);
                }
              }
              assert.deepEqual(model,original);

              // Match the two studio shin/foot overlaps. Neither a strip
              // of sock nor a change to the outsole should result from a
              // different trouser hem. Check both sides in calf space as
              // the foot rolls from heel strike through toe-off.
              const cuff=.22*scale, length=.275*1.095*scale, floor=model.lo[1];
              let previous;
              for(const ratio of [.82,.855]) {
                const hem=floor+cuff*ratio;
                const legs=['L','R'].map((side,i)=>({
                  tag:'Leg.'+side,
                  xyz:[0,floor+.5*scale,0,.146*(i?-1:1),hem,-.03*scale]
                }));
                const pair=footwear({...model,parts:[...model.parts,...legs]},2,{shoes:'boots'});
                for(const [i,p] of pair.entries()) {
                  const ankle=floor+.135*scale, x=.146*(i?-1:1);
                  const rim=[];
                  for(let k=0,j=0;k<p.xyz.length;k+=3,j+=4) {
                    const y=p.xyz[k+1], z=p.xyz[k+2]+.03*scale;
                    if(previous && y<floor+.2*length)assert.deepEqual(
                      p.xyz.subarray(k,k+3),previous[i].xyz.subarray(k,k+3));
                    if(Math.abs(p.xyz[k]-x)>.14*length && Math.abs(z)<.01*length)
                      rim.push({y,z,calf:p.weights[j]});
                  }
                  for(const pitch of [-.45,0,.53]) {
                    const height=Math.max(...rim.map(({y,z,calf})=>
                      y+(1-calf)*((y-ankle)*(Math.cos(pitch)-1)-z*Math.sin(pitch))));
                    assert(height>hem+.02*cuff && height<hem+.065*cuff);
                  }
                }
                previous=pair;
              }
            }
        """], check=True, timeout=15, cwd=Path(__file__).resolve().parents[1])

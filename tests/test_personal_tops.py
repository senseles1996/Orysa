"""Catalogue motifs, sleeve cuts and garment fit on the two studio body sizes."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalTopTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_catalogue_cuts_and_dyes(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const code=fs.readFileSync('static/personal-tops.js');
            const {top}=await import('data:text/javascript;base64,'+code.toString('base64'));
            globalThis.Path2D=class {constructor(d){this.d=d;}};
            globalThis.document={createElement:()=>({
              getContext(){
                const canvas=this;
                canvas.print=[];
                return {
                  scale(){},translate(){},save(){},restore(){},setLineDash(){},beginPath(){},
                  moveTo(){},lineTo(){},closePath(){},clip(){},
                  drawImage(im){canvas.skin=im;},
                  createLinearGradient:()=>({addColorStop(){}}),
                  fillRect(...xy){canvas.print.push([this.fillStyle,...xy]);},
                  fill(path){canvas.print.push([this.fillStyle,path.d]);},
                  stroke(path){canvas.print.push([this.strokeStyle,path.d]);}
                };
              }
            })};
            const keys=['tshirt','hoodie','shirt','jacket','blazer','sweater','orysa_loop',
              'orysa_pulse','orysa_grid','sofia_biker','sofia_bomber','sofia_lilac','sofia_trench'];
            function panel(tag) {
              return {tag,image:{tag},xyz:Float32Array.of(0,1.4,.08,.1,1.16,.11,.16,.89,.1),
                norm:Float32Array.of(0,0,1,0,0,1,1,0,0),
                uv:Float32Array.of(.5,.1,.5,.56,.75,.99)};
            }
            for(const wide of [false,true]) {
              const prints=new Set();
              for(const key of keys)for(const tag of ['Tee','Arm.L','Arm.R']) {
                const p=panel(tag),before=p.xyz.slice(),texture=p.image;
                assert.equal(top(p,{top:key},wide),true);
                assert.notDeepEqual(p.xyz,before);
                assert.ok(p.xyz.every(Number.isFinite)&&p.colors.every(Number.isFinite));
                const dye=panel(tag);
                top(dye,{top:key,top_color:'#3b6fd4'},wide);
                assert.equal(dye.image.print[0][0],'#3b6fd4');
                assert.deepEqual(dye.xyz,p.xyz,'dye preserves cut');
                if(tag==='Tee'){
                  prints.add(JSON.stringify(p.image.print));
                  if(key==='sofia_trench')assert.ok(p.xyz[7]<before[7]-.06,'long hem');
                } else if(key==='tshirt'||key==='orysa_loop') {
                  assert.equal(p.image.skin,texture);
                  assert.deepEqual(p.xyz.slice(3),before.slice(3));
                  assert.deepEqual([...p.colors.slice(3)],Array(6).fill(1));
                  assert.ok(p.sleeveEnd<.36);
                } else {
                  assert.equal(p.image.skin,undefined);
                  assert.ok(p.sleeveEnd>.94);
                }
              }
              assert.equal(prints.size,keys.length,'distinct catalogue materials');
            }
            const back=panel('Tee');
            back.uv.set([.0014,.99,.9986,.99]);
            back.xyz.set([0,.9,-.13],0);back.xyz.set([0,.9,-.13],3);
            top(back,{top:'sofia_trench',bottoms:'skirt'},false);
            assert.deepEqual(back.xyz.slice(0,3),back.xyz.slice(3,6),'seam stays closed');
            const coat=panel('Tee');
            const rig={names:['pelvis','thigh_l','thigh_r']};
            const joints=coat.joints=new Uint8Array(12);
            const weights=coat.weights=Float32Array.of(1,0,0,0,1,0,0,0,1,0,0,0);
            top(coat,{top:'sofia_trench',bottoms:'cargo'},true,rig);
            assert.equal(weights[8],1);assert.equal(joints[10],0);
            assert.equal(coat.joints[10],1);
            assert.ok(coat.weights[10]>.4,'hem follows lifted thigh');
            assert.ok(Math.abs(coat.weights.slice(8).reduce((a,b)=>a+b)-1)<1e-6);
            assert.deepEqual(coat.weights.slice(0,8),weights.slice(0,8));
            const rejected=panel('Tee');
            assert.equal(top(rejected,{top:'constructor'},false),false);
            assert.deepEqual(rejected,panel('Tee'));
        """],check=True,timeout=15,cwd=Path(__file__).resolve().parents[1])

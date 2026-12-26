"""The studio outfits reshape cloth only and leave the imported rig intact."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalFashionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_change_outfits_without_mutating_the_import(self):
        subprocess.run(['node', '--input-type=module', '-e', r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const source=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
            const code=fs.readFileSync('static/personal-fashion.js','utf8')
              .replaceAll(/\.\/(personal-[a-z]+\.js)\?v=\d+/g,(_,file)=>source(fs.readFileSync('static/'+file)));
            const {dress}=await import(source(code));
            // Record which skin maps are retained below the short hems.
            globalThis.Path2D=class {};
            globalThis.document={createElement:()=>({
              getContext(){
                return {
                  scale(){}, translate(){}, beginPath(){}, closePath(){}, clip(){},
                  lineTo(){}, moveTo(){}, save(){}, restore(){}, setLineDash(){},
                  fillRect(){}, fill(){}, stroke(){},
                  createRadialGradient:()=>({addColorStop(){}}),
                  createLinearGradient:()=>({addColorStop(){}}),
                  drawImage:source=>this.skin=source
                };
              }
            })};
            const tags=['Tee','Arm.L','Arm.R','Leg.L','Leg.R','Foot.L','Foot.R','Portrait','Neck','Hand.L'];
            const model={height:1.8,parts:tags.map(tag=>({
              tag, image:{tag}, xyz:Float32Array.of(-.22,.9,0, .22,.45,0, .10,.15,0),
              uv:Float32Array.of(.5,.2, .5,.6, .75,.97),
              norm:Float32Array.of(0,0,1, 0,0,1, 1,0,0),
              index:Uint16Array.of(0,1,2), joints:new Uint8Array(12), weights:new Float32Array(12)
            }))};
            const saved=model.parts.map(p=>p.xyz.slice());
            for(const look of [1,3,2,0]) {
              const dressed=dress(model,look);
              for(const [i,p] of model.parts.entries()) {
                assert.deepEqual(p.xyz,saved[i]);
                const q=dressed.find(part=>part.tag===p.tag);
                if(look && p.tag.startsWith('Foot.')){assert.equal(q,undefined);continue;}
                assert.notEqual(p.xyz.buffer,q.xyz.buffer);
                for(const key of ['joints','weights','index','uv'])assert.equal(p[key],q[key]);
                if(!look||i>4) {
                  assert.deepEqual(p.xyz,q.xyz);
                  assert.equal(p.image,q.image);
                  continue;
                }
                assert.notDeepEqual(p.xyz,q.xyz);
                assert.equal(q.colors.length,q.xyz.length);
                assert(q.colors.every(Number.isFinite) && q.xyz.every(Number.isFinite));
                if((i===1||i===2) && look!==1 || (i===3||i===4) && look===3) {
                  assert.equal(q.image.skin,p.image);
                  assert.deepEqual(q.xyz.slice(3),p.xyz.slice(3));
                } else assert.equal(q.image.skin,undefined);
              }
            }
            // Changing one piece must leave both unrelated slots alone.
            const tee=dress(model,0,{top:'tshirt'});
            assert.notDeepEqual(tee[0].xyz,saved[0]);
            assert.deepEqual(tee.slice(3),model.parts.slice(3));
            const jeans=dress(model,0,{bottoms:'jeans'});
            assert.notDeepEqual(jeans[3].xyz,saved[3]);
            assert.deepEqual(jeans.slice(0,3),model.parts.slice(0,3));
            assert.deepEqual(jeans.slice(5),model.parts.slice(5));
            const shoes=dress(model,0,{shoes:'boots'});
            assert.deepEqual(shoes,model.parts.filter(p=>!p.tag.startsWith('Foot.')));
            const preset=dress(model,1);
            const mixed=dress(model,1,{top:'tshirt'});
            assert.deepEqual(mixed[1].xyz,tee[1].xyz);
            assert.equal(mixed[1].image.skin,model.parts[1].image);
            assert.deepEqual(mixed[3].xyz,preset[3].xyz);
            assert.ok(!mixed.some(p=>p.tag.startsWith('Foot.')));
            assert.deepEqual(dress(model,0,{top:'unknown'}),model.parts);
            // Other imported avatars can lack UV clothing panels.
            const unknown={...model,parts:model.parts.slice(1)};
            assert.deepEqual(dress(unknown,1),unknown.parts);
            const duplicate={...model,parts:[...model.parts,model.parts[0]]};
            assert.deepEqual(dress(duplicate,2),duplicate.parts);
        """], check=True, timeout=15, cwd=Path(__file__).resolve().parents[1])

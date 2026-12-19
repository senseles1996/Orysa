"""Exercise catalog cuts on both leg panels, including the shared skirt."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalBottomsTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_tailoring_preserves_skin_and_rig(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from "node:assert/strict";
            import fs from "node:fs";
            const code=fs.readFileSync("static/personal-bottoms.js").toString("base64");
            const {bottoms}=await import("data:text/javascript;base64,"+code);
            globalThis.Path2D=class {};
            globalThis.document={createElement:()=>({
              fills:[],getContext(){
                const canvas=this;
                return {
                  scale(){},translate(){},setLineDash(){},stroke(){},
                  drawImage:source=>canvas.skin=source,
                  fillRect(){canvas.fills.push(this.fillStyle);},
                  createRadialGradient:()=>({addColorStop(){}})
                };
              }
            })};
            // Small bilateral fixture. Upper rows carry the pelvis, followed
            // by thigh and calf rows. Rig order is deliberately arbitrary.
            function leg(side){
              const xyz=[],uv=[],joints=[],weights=[];
              for(const v of [.002,.24,.55,.98])for(const u of [.5,.75]){
                xyz.push(side*(u===.5?.10:.17),.91-.76*v,u===.5?.09:-.02);
                uv.push(u,v);
                joints.push(0,v<.1?3:v<.5?side>0?12:7:9,0,0);
                weights.push(0,1,0,0);
              }
              return {tag:side>0?'Leg.L':'Leg.R',image:{side},xyz:new Float32Array(xyz),
                uv:new Float32Array(uv),joints:new Uint8Array(joints),weights:new Float32Array(weights),
                index:Uint16Array.of(0,2,1, 2,3,1, 2,4,3, 4,5,3, 4,6,5, 6,7,5)};
            }
            const originals=[leg(-1),leg(1)];
            const fresh=()=>originals.map(p=>({...p,xyz:p.xyz.slice()}));
            for(const wide of [true,false]){
              const cuts=new Set();
              for(const key of ['jeans','trousers','shorts','cargo']){
                const parts=fresh();
                for(const [i,p] of parts.entries()){
                  const base=originals[i];
                  assert.ok(bottoms(p,{bottoms:key,bottom_color:'#22252a'},wide,parts));
                  assert.equal(p.image.fills[0],'#22252a');
                  for(const property of ['weights','joints','uv','index'])assert.equal(p[property],base[property]);
                  assert.ok(p.xyz.every(Number.isFinite)&&p.colors.every(Number.isFinite));
                  assert.notDeepEqual(p.xyz,base.xyz);
                  if(key==='shorts'){
                    assert.equal(p.image.skin,base.image);
                    assert.deepEqual(p.xyz.slice(12),base.xyz.slice(12));
                    assert.ok(p.colors.slice(12).every(c=>c===1));
                  } else assert.equal(p.image.skin,undefined);
                }
                cuts.add(parts[0].xyz.join(','));
              }
              assert.equal(cuts.size,4);
            }
            const seam=leg(1);
            seam.xyz.set(seam.xyz.slice(-6,-3),seam.xyz.length-3);
            seam.uv.set([.00256,.98,.99744,.98],seam.uv.length-4);
            bottoms(seam,{bottoms:'cargo'},true);
            assert.deepEqual(seam.xyz.slice(-6,-3),seam.xyz.slice(-3));
            const parts=fresh();
            for(const p of parts.slice())assert.ok(bottoms(p,{bottoms:'skirt',bottom_color:'#6b7280'},false,parts));
            assert.equal(parts.length,3);
            const panel=parts[2],n=panel.xyz.length/3;
            assert.equal(panel.image.fills[0],'#6b7280');
            assert.equal(panel.tag,'Skirt');
            assert.ok(panel.index.every(i=>i<n)&&panel.index.length%3===0);
            assert.equal(panel.joints.length,4*n);
            assert.equal(panel.weights.length,4*n);
            for(const key of ['xyz','norm','uv','colors','weights'])assert.ok(panel[key].every(Number.isFinite));
            const active=new Set();
            for(let i=0;i<n;i++){
              let total=0;
              for(let k=i*4;k<i*4+4;k++){
                const w=panel.weights[k];
                assert.ok(w>=0&&w<=1);
                if(w)active.add(panel.joints[k]);
                total+=w;
              }
              assert.ok(Math.abs(total-1)<1e-6);
            }
            assert.deepEqual(active,new Set([3,7,12]));
            // The front follows the advancing leg. The rear stays closer
            // to the pelvis and both edges of the back seam move together.
            const column=u=>Array.from({length:n},(_,i)=>i).filter(i=>panel.uv[2*i]===u);
            const pelvis=i=>panel.weights[4*i+2];
            const front=column(.5),back=column(0),edge=column(1);
            assert.equal(pelvis(front[0]),1);
            assert.ok(pelvis(front.at(-1))<.1&&pelvis(back.at(-1))>.5);
            for(const [row,i] of back.entries()){
              assert.equal(pelvis(i),pelvis(edge[row]));
              if(row)assert.ok(Math.abs(pelvis(front[row])-pelvis(front[row-1]))<.15);
            }
            assert.deepEqual(originals,[leg(-1),leg(1)]);
            // No half-skirt or hidden triangles when rig detection fails.
            const missing=fresh();
            missing[1].weights=new Float32Array(missing[1].weights.length);
            for(const p of missing){
              assert.equal(bottoms(p,{bottoms:'skirt'},false,missing),false);
              assert.equal(bottoms(p,{bottoms:'unknown'},false,missing),false);
              assert.equal(p.index.length,18);
            }
            assert.equal(missing.length,2);
        """], check=True, timeout=15, cwd=Path(__file__).resolve().parents[1])

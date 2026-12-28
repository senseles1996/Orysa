"""Translation-only spring regression; real skinned meshes are covered in e2e."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PortraitClothTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_pose_driven_springs(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const source=fs.readFileSync('static/portrait-motion.js');
            const {poseCloth}=await import('data:text/javascript;base64,'+source.toString('base64'));
            class V{
              constructor(x=0,y=0,z=0){this.set(x,y,z)}
              set(x,y,z){this.x=x;this.y=y;this.z=z;return this}
              setScalar(s){return this.set(s,s,s)}
              clone(){return new V(this.x,this.y,this.z)}
              copy(v){return this.set(v.x,v.y,v.z)}
              subVectors(a,b){return this.set(a.x-b.x,a.y-b.y,a.z-b.z)}
              multiplyScalar(s){return this.set(this.x*s,this.y*s,this.z*s)}
              divideScalar(s){return this.multiplyScalar(1/s)}
              addScaledVector(a,s){return this.set(this.x+a.x*s,this.y+a.y*s,this.z+a.z*s)}
              dot(v){return this.x*v.x+this.y*v.y+this.z*v.z}
              lengthSq(){return this.dot(this)}
              clampLength(min,max){
                const d=Math.sqrt(this.lengthSq());
                return d>0?this.multiplyScalar(Math.min(max,Math.max(min,d))/d):this;
              }
              lerp(v,t){return this.multiplyScalar(1-t).addScaledVector(v,t)}
              applyQuaternion(){return this}
              applyMatrix4(m){return this.addScaledVector(m.p,1)}
            }
            class M {
              constructor(p=new V()){this.p=p}
              clone(){return new M(this.p.clone())}
              copy(m){this.p.copy(m.p);return this}
              invert(){this.p.multiplyScalar(-1);return this}
              multiplyMatrices(a,b){this.p.copy(a.p).addScaledVector(b.p,1);return this}
            }
            class Q {
              clone(){return new Q()}
              invert(){return this}
              setFromRotationMatrix(){return this}
              normalize(){return this}
              premultiply(){return this}
            }
            const names=['Spine','Spine2','LeftArm','LeftForeArm','LeftHand','RightArm','RightForeArm','RightHand'];
            function make(){
              const root={position:new V(),matrixWorld:new M(),updateWorldMatrix(){}};
              const bones={},bind=new Map();
              for(const [i,name] of names.entries()){
                const x=name.startsWith('Left')?i*.08:name.startsWith('Right')?(2-i)*.08:0;
                const rest={p:new V(x,1.1+.05*i,0),q:new Q()};
                const bone={quaternion:rest.q,matrixWorld:new M(),pose:rest.p.clone(),
                  updateWorldMatrix(){this.matrixWorld.p.copy(root.matrixWorld.p).addScaledVector(this.pose,1)}};
                bones[name]=bone;bind.set(bone,rest);
              }
              let active=true,forces=null;
              const garment={active:()=>active,drape:load=>{
                forces=load?.map(v=>[v.x,v.y,v.z])??null;
              }};
              const rig=poseCloth(root,bones,bind,[garment]),limits=[.012,.007,.008,.008,.008,.008];
              function step(t,dt,mode=17,frozen=false,move=true){
                // Viewer translation is independent of actual anchor movement.
                root.matrixWorld.p.set(2*Math.sin(t*7),.2*t,-.1*t*t);
                bones.LeftArm.pose.copy(bind.get(bones.LeftArm).p);
                bones.Spine.pose.copy(bind.get(bones.Spine).p);
                if(move){
                  bones.LeftArm.pose.z+=.18*Math.sin(18*t);
                  bones.Spine.pose.x+=.14*Math.sin(13*t);
                }
                rig.step(mode,dt,frozen);
                if(forces)forces.forEach((v,i)=>{
                  assert.ok(Number.isFinite(v[0]+v[1]+v[2]));
                  assert.ok(Math.hypot(...v)<=limits[i]+1e-9,'hard travel limit');
                });
                return forces;
              }
              return {rig,step,hide(){active=false},show(){active=true}};
            }
            // Camera/viewer motion alone must never excite cloth.
            let simulation=make();
            for(let i=0;i<100;i++)assert.equal(simulation.step(i/60,1/60,17,false,false),null);
            // Real gestures must excite cloth, remain bounded and settle
            // immediately on a static/reduced or invalid long frame.
            for(let i=0;i<30;i++)simulation.step(i/60,1/60);
            assert.ok(simulation.step(.5,1/60));
            assert.equal(simulation.step(.51,1/60,2),null);
            for(let i=0;i<30;i++)simulation.step(i/60,1/60);
            assert.equal(simulation.step(.5,1/60,17,true),null);
            for(let i=0;i<30;i++)simulation.step(i/60,1/60);
            assert.equal(simulation.step(.8,.3),null);
            for(let i=0;i<30;i++)simulation.step(i/60,1/60);
            simulation.hide();
            assert.equal(simulation.step(.5,1/60),null);
            simulation.show();
            assert.equal(simulation.step(.51,1/60),null);
            function sequence(dt){
              const sim=make(),frames=[];
              for(let i=0;i<=Math.round(2/dt);i++)frames.push(sim.step(i*dt,dt));
              return frames;
            }
            const fast=sequence(1/60),slow=sequence(1/30);
            assert.deepEqual(fast,sequence(1/60));
            const peak=frames=>Math.max(0,...frames.flatMap(row=>row?.map(v=>Math.hypot(...v))??[]));
            assert.ok(peak(fast)>.001&&peak(slow)>.001);
            assert.ok(Math.abs(peak(fast)-peak(slow))<.002,'large frame-rate sensitivity');
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=20)

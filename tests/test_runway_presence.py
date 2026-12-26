"""The idle layer shares the gesture rig reset and the actual runway camera."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class RunwayPresenceTests(unittest.TestCase):
    def test_rig_and_projection(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const moduleURL = body => 'data:text/javascript;base64,' + Buffer.from(body).toString('base64');
            const fileURL = p => moduleURL(fs.readFileSync(p));
            const {presenceFor,lightBlend} = await import(fileURL('static/runway-presence.js'));
            const presets = [0,1,2].map(v=>({key:[v,0,1], fill:[0,v,1], edge:[1,0,v]}));
            const light=lightBlend(presets);
            light.set(1,true);
            assert.deepEqual(light.sample(0,true),presets[1]);
            light.set(0,true);
            assert.equal(light.sample(.28,true).edge[2],.5);
            light.set(2,true);
            assert.equal(light.sample(0,true).fill[1],.5);
            assert.equal(light.sample(.28,true).key[0],1.25);
            assert.deepEqual(light.sample(0,false),presets[2]);
            light.set(0,false);
            assert.deepEqual(light.sample(0,true),presets[0]);
            assert.equal(presets[1].edge[2],1);
            const {gestureRig} = await import(fileURL('tools/runway/gesture.js'));
            const bundle=fs.readFileSync('static/runway-3d.js','utf8')
              .replace(/[.]\/runway-collar[.]js(?:[?]v=[0-9]+)?/,fileURL('static/runway-collar.js'))
              .replace(/[.]\/runway-presence[.]js(?:[?]v=[0-9]+)?/,fileURL('static/runway-presence.js'));
            const {viewer} = await import(moduleURL(bundle));
            assert.equal(typeof viewer, 'function');
            class Rotation {
              constructor(){this.x=this.y=this.z=0}
              identity(){this.x=this.y=this.z=0;return this}
              copy(q){Object.assign(this,q);return this}
              clone(){return new Rotation().copy(this)}
            }
            const camera = {position:{x:0,y:.5,z:3.19},projectionMatrix:{elements:[0,0,0,0,0,6.04]}};
            const tilts = new Set();
            for(let id=1;id<=12;id++) {
              const joints = {};
              function bone(name,x=0,y=0,z=0) {
                joints['L'+id+'_'+name] = {
                  quaternion:new Rotation(),
                  rotateX(v){this.quaternion.x+=v},
                  rotateY(v){this.quaternion.y+=v},
                  rotateZ(v){this.quaternion.z+=v},
                  matrixWorld:{elements:[1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]}
                };
                return joints['L'+id+'_'+name];
              }
              const chest=bone('Chest',0,.692), head=bone('Head'), neck=bone('Neck');
              const lip=bone('Lip_L');
              for(const name of ['Lip_R','Brow_L','Brow_R','Lid_L','Lid_R','Jaw'])bone(name);
              const hip=bone('Hip_L',.053,.471), knee=bone('Knee_L',.056,.257);
              const foot=bone('Foot_R',-.059,.05), toe=bone('Toe_R',-.06,.024,.058);
              const root={rotation:{y:0},getObjectByName:key=>joints[key]};
              const rig=gestureRig(root,id);
              let points;
              const actor=presenceFor(root,id,(next,num)=>{assert.equal(num,id);points=next});
              assert.equal(presenceFor(root,id).landmarks,undefined);
              actor.landmarks(camera);
              assert.equal(points.length,3);
              const [[tx,ty],[mx,my],[sx,sy]]=points;
              assert.ok(tx<0 && ty>.26 && ty<.32);
              assert.ok(mx>0 && my>.58 && my<.65);
              assert.ok(sx<0 && sy>.91 && sy<.96);
              foot.matrixWorld.elements[13]+=.05;
              toe.matrixWorld.elements[13]+=.05;
              const previous=points;
              actor.landmarks(camera);
              assert.equal(points,previous);
              assert.ok(points[2][1]<sy-.04);
              assert.equal(points[0][0],tx);
              assert.equal(points[1][1],my);
              const pose=(dt,t,walk,zoom,enabled=true)=>{
                rig.before();
                rig.pose(dt,t,0);
                return actor.pose(dt,t,walk,zoom,enabled);
              };
              const state=()=>JSON.stringify(joints);
              const curve=[];
              for(let i=0;i<=120;i++){
                pose(.1,i*.1,0,1);
                curve.push(chest.quaternion.x+head.quaternion.y);
              }
              tilts.add(JSON.stringify(curve));
              for(let i=1;i<=30;i++)pose(1/60,12+i/60,0,2);
              assert.ok(lip.quaternion.x<-.04);
              const control=presenceFor({...root,rotation:{y:0}},id);
              // The gaze returned by pose is independent of bone resets.
              for(let i=0;i<=120;i++)control.pose(.1,i*.1,0,1,true);
              for(let i=1;i<=30;i++)control.pose(1/60,12+i/60,0,2,true);
              const compareTurn=dt=>control.pose(dt,12.5,0,2,true)-pose(dt,12.5,0,2);
              root.rotation.y=2*Math.PI-.02;
              assert.ok(Math.abs(compareTurn(1/60))<.01);
              root.rotation.y=.4;
              const lag=compareTurn(1/60);
              assert.ok(lag<-.05 && lag>-.1);
              assert.equal(compareTurn(0),lag);
              for(let i=0;i<60;i++)compareTurn(1/60);
              assert.ok(Math.abs(compareTurn(0))<.0001);
              const before=state();
              for(let i=0;i<25;i++)pose(0,12.5,0,2);
              assert.equal(state(),before,'camera-only redraws must not compound transforms');
              for(const b of [hip,knee,foot,toe])assert.deepEqual(b.quaternion,new Rotation());
              assert.equal(pose(.01,12.51,0,2,false),0);
              const off=state();
              assert.equal(pose(0,12.51,1,2),0);
              assert.equal(state(),off);
              for(let i=1;i<=180;i++)pose(1/60,12.51+i/60,0,2);
              // The idle expression may overlap the end of the camera smile.
              assert.ok(Math.abs(lip.quaternion.x)<=.081*.24);
              for(let i=181;i<=360 && lip.quaternion.x!==0;i++)pose(1/60,12.51+i/60,0,2);
              assert.equal(lip.quaternion.x,0,'close-up smile must settle');
            }
            assert.equal(tilts.size,12);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=20)

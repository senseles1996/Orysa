"""Skeletal motion on synthetic GLB joints and weighted soles."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalMotionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_walk_gestures_and_fallback(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            const source=fs.readFileSync('static/personal-motion.js');
            const {motionFor}=await import('data:text/javascript;base64,'+source.toString('base64'));
            const names=[],parents=[],positions=[],translations=[],inverse=[],rotations=[];
            function add(name,parent,x,y,z) {
              const i=names.length;
              names.push(name); parents.push(parent); positions.push([x,y,z]);
              translations.push(...positions[i].map((v,k)=>v-(positions[parent]?.[k]||0)));
              rotations.push(0,0,0,1);
              inverse.push(1,0,0,0,0,1,0,0,0,0,1,0,-x,-y,-z,1);
              return i;
            }
            add('Root',-1,0,0,0); add('pelvis',0,0,.91,0);
            ['spine_01','spine_02','spine_03','neck_01','head'].forEach(
              (key,i)=>add(key,1+i,0,1+i*.15,0));
            const xyz=[],joints=[],weights=[];
            for(const side of [1,-1]) {
              const s=side>0?'_l':'_r',x=.1*side;
              const shoulder=add('clavicle'+s,4,x,1.34,0);
              const arm=add('upperarm'+s,shoulder,2*x,1.37,0);
              const elbow=add('lowerarm'+s,arm,3*x,1.10,0);
              const hand=add('hand'+s,elbow,4*x,.86,.04);
              for(const digit of ['thumb','index','middle','ring','pinky']) {
                let joint=hand;
                for(let i=1;i<=3;i++)joint=add(digit+'_0'+i+s,joint,4*x,.8-.03*i,.04);
              }
              const thigh=add('thigh'+s,1,x,.89,0);
              const calf=add('calf'+s,thigh,x,.5,.02);
              const foot=add('foot'+s,calf,x,.11,0);
              const ball=add('ball'+s,foot,x,.04,.13);
              for(const [z,w] of [[-.06,0],[.05,0],[.13,.5],[.2,1]]) {
                xyz.push(x,0,z); weights.push(1-w,w,0,0); joints.push(foot,ball,0,0);
              }
            }
            function build(labels) {
              return motionFor({height:1.8,lo:[-.5,0,-.1],parts:[{xyz,joints,weights}],
                rig:{parents,names:labels,translations:new Float32Array(translations),
                  rotations:new Float32Array(rotations),inverse:new Float32Array(inverse),
                  tracks:[],duration:0}});
            }
            function point(m,i,[x,y,z]) {
              return [0,1,2].map(k=>m[i*16+k]*x+m[i*16+k+4]*y+m[i*16+k+8]*z+m[i*16+k+12]);
            }
            function checkMotion(pose) {
              const peaks=[0,0];
              for(let f=0;f<=120;f++) {
                const m=pose(1.18*f/120,1);
                const levels=Array.from({length:8},(_,i)=>{
                  const p=xyz.slice(i*3,i*3+3);
                  return [4*i,4*i+1].reduce((y,j)=>y+point(m,joints[j],p)[1]*weights[j],0);
                });
                assert.ok(Math.abs(Math.min(...levels))<1e-5,'one planted sole');
                for(const i of [0,1])peaks[i]=Math.max(peaks[i],Math.min(...levels.slice(i*4,i*4+4)));
                for(let j=2;j<parents.length;j++) {
                  const a=point(m,j,positions[j]),b=point(m,parents[j],positions[j]);
                  assert.ok(Math.hypot(...a.map((v,k)=>v-b[k]))<1e-5,names[j]);
                }
              }
              assert.ok(peaks.every(h=>h>.05),'both feet swing');
              const hand=names.indexOf('hand_l');
              assert.ok(point(pose(1.5,6),hand,positions[hand])[1]>1.20,'wave');
              for(let mode=0;mode<8;mode++) {
                const m=pose(1,mode,.12,Array(96).fill(40),Array(144).fill(25));
                assert.equal(m.length,names.length*16);
                assert.ok(m.every(Number.isFinite));
              }
              pose(1,2).forEach((v,i)=>assert.ok(Math.abs(v-(i%16%5===0?1:0))<1e-5));
            }
            assert.equal(names.length,53);
            checkMotion(build(names));
            add('Forearm_L',names.indexOf('lowerarm_l'),.35,.96,.02);
            add('Forearm_R',names.indexOf('lowerarm_r'),-.35,.96,.02);
            for(const key of ['Jaw','Lip_L','Lip_R','Brow_L','Brow_R','Lid_L','Lid_R'])
              add(key,6,0,1.67,.07);
            checkMotion(build(names));
            const fallback=build([]);
            assert.deepEqual(fallback(1,1).slice(),fallback(1,2));
        """],cwd=Path(__file__).resolve().parents[1],check=True,timeout=15)

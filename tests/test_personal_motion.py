"""Skeletal motion on synthetic GLB joints and studio camera controls."""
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
            const {motionFor,presenceAt}=await import('data:text/javascript;base64,'+source.toString('base64'));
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
            function build(labels,partnerSide=0) {
              return motionFor({partnerSide,height:1.8,lo:[-.5,0,-.1],parts:[{xyz,joints,weights}],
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
            // In a pair, the right actor responds a little later. Track
            // actual joint matrices through a full attention/idle cycle.
            const soles=['foot_l','ball_l','foot_r','ball_r'].map(key=>names.indexOf(key));
            const head=16*names.indexOf('head');
            for(const side of [1,-1]) {
              const pose=build(names,side);
              let peak=0,previous=0;
              for(let frame=0;frame<600;frame++) {
                const m=pose(frame/30);
                const yaw=Math.atan2(m[head+8],m[head+10]);
                assert.ok(Math.abs(yaw-previous)<.03,'smooth head motion');
                previous=yaw;
                peak=Math.max(peak,side*yaw);
                for(const joint of soles)for(let k=0;k<16;k++)
                  assert.ok(Math.abs(m[joint*16+k]-(k%5===0?1:0))<1e-5,'planted foot');
              }
              assert.ok(peak>.16&&peak<.21,'looks toward partner');
              assert.equal(Math.abs(presenceAt(2,0,side,.11).yaw),0,'pointer overrides glance');
              assert.equal(presenceAt(2,5,side).yaw,0,'preserve recorded gaze');
            }
            assert.ok(presenceAt(1.8,0,1).yaw>.15);
            assert.ok(Math.abs(presenceAt(1.8,0,-1).yaw)<.01);
            assert.notEqual(presenceAt(0,0,1).breath,presenceAt(0,0,-1).breath);
            const fallback=build([]);
            assert.deepEqual(fallback(1,1).slice(),fallback(1,2));
        """],cwd=Path(__file__).resolve().parents[1],check=True,timeout=15)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_camera_retarget_pause_and_accessibility(self):
        """Drive the viewer's public controls with a virtual clock and a mock GPU."""
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import vm from 'node:vm';
            const source=fs.readFileSync('static/personal-viewer.js','utf8')
              .replace(/^import .*/gm,'').replaceAll('export function','function');
            const media=new EventTarget(),doc=new EventTarget(),pending=new Map();
            const model={height:2,width:1,center:[0,0],head:[0,0],lo:[0,0],hi:[0,2],parts:[]};
            const fig={clientWidth:500,clientHeight:600,append(){},classList:{add(){},remove(){}},
              style:{setProperty(){},removeProperty(){}}};
            class Observer { observe(){} disconnect(){} }
            let now=10,next=0,zoom,top,time,motion;
            const ctx={
              matchMedia:()=>media,document:doc,devicePixelRatio:1,performance:{now:()=>now},
              requestAnimationFrame:f=>{pending.set(++next,f);return next;},
              cancelAnimationFrame:id=>pending.delete(id),
              ResizeObserver:Observer,IntersectionObserver:Observer,
              decodeAvatar:x=>x,extendRig:x=>x,dress:x=>x.parts,presenceAt:()=>({}),
              dynamicsFor:()=>({apply(){}}),motionFor:()=>(t,m)=>{time=t;motion=m;}
            };
            vm.runInNewContext(source,ctx);
            ctx.surface=()=>Object.assign(new EventTarget(),{getContext:()=>({}),remove(){}});
            ctx.gpu=()=>({animated:true,dispose(){},draw(center,pixels){
              zoom=pixels;top=300-(2-center[1])*pixels;
            }});
            function tick(ms) {
              now+=ms;
              const queue=[...pending.values()];
              pending.clear();
              for(const callback of queue)callback(now);
              assert.ok(top>=23.99,'keep head in frame');
            }
            const view=ctx.viewer();
            await view.select(fig,model);
            tick(40);tick(40);
            const full=zoom;
            view.suspend(true);
            tick(40);
            const pausedAt=time;
            view.frame(2);tick(150);
            const partial=zoom;
            assert.ok(partial>full&&partial<1008);
            view.frame(0);tick(40);
            assert.ok(zoom>full&&zoom<partial,'reverse from current projection');
            view.frame(0);tick(550);
            assert.equal(zoom,full,'same target does not restart transition');
            assert.equal(time,pausedAt);
            assert.equal(pending.size,0);
            view.suspend(false);tick(20000);
            assert.equal(time,pausedAt,'resume without a time jump');
            view.frame(2);tick(80);
            media.matches=true;media.dispatchEvent(new Event('change'));tick(40);
            assert.equal(zoom,1008);assert.equal(motion,2);assert.equal(pending.size,0);
            view.frame(0);tick(40);
            assert.equal(zoom,full);assert.equal(pending.size,0);
            media.matches=false;media.dispatchEvent(new Event('change'));tick(40);
            view.frame(1);tick(80);
            const beforeHide=time;
            doc.hidden=true;doc.dispatchEvent(new Event('visibilitychange'));
            assert.equal(pending.size,0,'hidden renderer stops');
            doc.hidden=false;doc.dispatchEvent(new Event('visibilitychange'));tick(10000);
            assert.equal(time,beforeHide);
            assert.ok(Math.abs(zoom-558.72)<1e-6,'resume at requested framing');
            view.frame(0);tick(50);
            view.dispose();
            doc.dispatchEvent(new Event('visibilitychange'));
            assert.equal(pending.size,0);
        """],cwd=Path(__file__).resolve().parents[1],check=True,timeout=15)

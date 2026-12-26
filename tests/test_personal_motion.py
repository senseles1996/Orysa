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
            function build(labels,partnerSide=0,readClip) {
              return motionFor({partnerSide,height:1.8,lo:[-.5,0,-.1],parts:[{xyz,joints,weights}],
                rig:{parents,names:labels,translations:new Float32Array(translations),
                  rotations:new Float32Array(rotations),inverse:new Float32Array(inverse),
                  tracks:[],duration:0}},readClip);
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
            const standing=build(names);
            const hand=names.indexOf('hand_l'),pelvis=names.indexOf('pelvis');
            const hipX=m=>point(m,pelvis,positions[pelvis])[0];
            const idle=standing(0).slice(),settled=standing(6).slice();
            assert.ok(hipX(idle)-hipX(settled)>.04,'transfer support between planted feet');
            const wrist=point(idle,hand,positions[hand]);
            assert.ok(wrist[0]>.23&&wrist[0]<.32,'relaxed wrist beside thigh');
            const ankleZ=key=>point(idle,names.indexOf(key),positions[names.indexOf(key)])[2];
            assert.ok(ankleZ('foot_r')-ankleZ('foot_l')>.05,'staggered stance');
            const pinky=names.indexOf('pinky_03_l');
            assert.ok(point(idle,pinky,positions[pinky])[0]<wrist[0],'curl toward palm');
            const wave=standing(1.35,6).slice();
            assert.ok(wave[hand*16+2]<-.85,'open palm faces viewer');
            const first=standing(0,0,0,null,null,presenceAt(0));
            assert.ok(first.every((x,i)=>Math.abs(x-wave[i])<1e-5),'continuous return from wave');
            let before=standing(1).slice();
            for(const mode of [1,0,1,6]) {
              const start=standing(0,mode,0,null,null,presenceAt(0,mode));
              assert.ok(start.every((x,i)=>Math.abs(x-before[i])<1e-5),'no jump on fast reversal');
              before=standing(.19,mode,0,null,null,presenceAt(.19,mode)).slice();
            }
            // In a pair, the right actor responds a little later. Track
            // actual joint matrices through a full attention/idle cycle.
            const soles=['foot_l','ball_l','foot_r','ball_r'].map(key=>names.indexOf(key));
            const {clipSampler}=await import('data:text/javascript;base64,'+
              fs.readFileSync('static/runway-moves.js').toString('base64'));
            assert.equal(build([],0,clipSampler()).canPerform,false);
            const dance=build(names,0,clipSampler());
            assert.equal(dance.canPerform,true);
            const run=(mode,t)=>dance(t,mode,0,null,null,presenceAt(t,mode)).slice();
            function checkFloor(m,mode) {
              const ys=weights.filter((_,j)=>j%4===0).map((_,i)=>{
                const p=xyz.slice(i*3,i*3+3);
                return [4*i,4*i+1].reduce((v,j)=>v+weights[j]*point(m,joints[j],p)[1],0);
              });
              assert.ok(Math.abs(Math.min(...ys))<1e-5,'ground contact on '+mode);
            }
            run(0,1);
            for(let frame=0;frame<=60;frame++){
              const m=run(14,frame/30);
              checkFloor(m,14);
              const hip=point(m,1,positions[1]);
              if(frame===60){
                assert.ok(Math.abs(hip[2]-dance.seat.z)<1e-5);
                assert.ok(Math.abs(hip[1]-dance.seat.top-.057*1.8)<1e-5);
              }
            }
            for(const mode of [1,9,14,0]){
              for(let frame=0;frame<=36;frame++)checkFloor(run(mode,frame/30),mode);
            }
            assert.equal(dance.seated,false);
            for(const mode of [8,9,10,11,12,13]){
              const start=run(mode,0);
              let peak=0;
              for(let i=1;i<80;i++){
                const m=run(mode,i/30);
                assert.ok(m.every(Number.isFinite));
                checkFloor(m,mode);
                peak=Math.max(peak,...m.map((x,j)=>Math.abs(start[j]-x)));
              }
              assert.ok(peak>.01,'catalogue clip '+mode);
              run(mode,mode===8?13.15:1.15);
              for(let i=0;i<=30;i++)checkFloor(run(0,i/60),'exit from '+mode);
            }
            // Interrupt a half-turn where the old and new ankle axes oppose.
            for(const interrupt of [1.674,1.70,1.75]) {
              let last=run(9,interrupt);
              for(let i=0;i<32;i++) {
                const m=run(0,i/60);
                checkFloor(m,'interrupted turn');
                for(const side of ['l','r']) {
                  const a=16*names.indexOf('thigh_'+side),b=16*names.indexOf('calf_'+side);
                  const alignment=m[a]*m[b]+m[a+1]*m[b+1]+m[a+2]*m[b+2];
                  assert.ok(alignment>.5,'shin follows thigh through a cancelled turn');
                }
                if(!i)assert.ok(m.every((x,k)=>Math.abs(x-last[k])<1e-5));
                for(const j of soles) {
                  const prev=point(last,j,positions[j]),next=point(m,j,positions[j]);
                  assert.ok(Math.hypot(...next.map((x,k)=>x-prev[k]))<.18,'smooth exit from spin');
                }
                last=m;
              }
            }
            const head=16*names.indexOf('head');
            for(const side of [1,-1]) {
              const pose=build(names,side);
              const planted=pose(0).slice();
              let peak=0,previous=0;
              for(let frame=0;frame<600;frame++) {
                const m=pose(frame/30);
                const yaw=Math.atan2(m[head+8],m[head+10]);
                assert.ok(Math.abs(yaw-previous)<.03,'smooth head motion');
                previous=yaw;
                peak=Math.max(peak,side*yaw);
                for(const joint of soles) {
                  assert.ok(Math.abs(m[joint*16+13])<1e-5,'foot stays on floor');
                  for(let k=0;k<16;k++)
                    assert.ok(Math.abs(m[joint*16+k]-planted[joint*16+k])<1e-5,'planted foot');
                }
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
              dynamicsFor:()=>({apply(){}}),clothFor:()=>()=>{},clipSampler:()=>null,
              motionFor:()=>(t,m)=>{time=t;motion=m;}
            };
            vm.runInNewContext(source,ctx);
            ctx.surface=()=>Object.assign(new EventTarget(),{style:{},getContext:()=>({}),remove(){}});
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
            // The floor recedes during a dance. A fixed-size shadow under
            // the figure must not remain behind when both shoes move.
            let footprint,canvas;
            fig.style.setProperty=(k,v)=>{if(k==='--footprint')footprint=v;};
            fig.append=c=>{canvas=c;};
            const feet=new Float32Array(64);
            for(let i=0;i<16;i+=5)
              for(let k=0;k<64;k+=16)feet[k+i]=1;
            ctx.motionFor=()=>Object.assign(()=>feet,{canPerform:true});
            const dancer=ctx.viewer();
            await dancer.select(fig,model);
            assert.ok(parseFloat(footprint)>0,'keep fallback for unmarked imports');
            await dancer.select(fig,{...model,rig:{names:['foot_r','ball_r','foot_l','ball_l']},
              pads:[[-.15,0,.1,.27],[.15,0,.1,.27]]});
            assert.equal(footprint,'0px','no duplicate shadow');
            const centers=()=>[...canvas.style.backgroundImage.matchAll(/at ([0-9]+)px ([0-9]+)px/g)]
              .map(([,x,y])=>[Number(x),Number(y)]);
            const before=centers();
            assert.equal(before.length,5);
            for(let k=0;k<64;k+=16){feet[k+12]=.18;feet[k+14]=-.33;}
            dancer.pose(9);tick(50);tick(50);
            assert.ok(centers().every(([x,y],i)=>x>before[i][0]&&y<before[i][1]));
            dancer.dispose();
        """],cwd=Path(__file__).resolve().parents[1],check=True,timeout=15)

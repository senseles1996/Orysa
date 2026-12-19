"""The fitting marker must use the visible actor's skinned garment."""
from pathlib import Path
import shutil
import subprocess
import unittest


class PersonalPinTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_duo_projection_rotation_and_still_clock(self):
        subprocess.run(["node", "--input-type=module", "-e", """
            import assert from 'node:assert/strict';
            import fs from 'node:fs';
            import vm from 'node:vm';
            const source=fs.readFileSync('static/personal-viewer.js','utf8')
              .replace(/^import .*/gm,'').replaceAll('export function','function');
            const media=new EventTarget(),doc=new EventTarget(),pending=new Map(),slots=[];
            const fig=()=>({clientWidth:400,clientHeight:500,append(){},remove(){},
              classList:{add(){},remove(){}},style:{setProperty(){},removeProperty(){}}});
            doc.createElement=()=>{const el=fig();slots.push(el);return el;};
            class Observer { observe(){} disconnect(){} }
            const part=(tag,x,y,z)=>({tag,xyz:[x,y,z],joints:[0,1,0,0],weights:[.25,.75,0,0]});
            const avatar=x=>({height:2,width:1,center:[0,0],head:[0,0],lo:[0,0],hi:[0,2],
              parts:[part('Tee',0,1.4,0),part('Leg.R',x,.76,.05),part('Foot.R',x,.05,.02)]});
            let now=10,next=0,lift=0,cloth=0;
            const ctx={
              matchMedia:()=>media,document:doc,devicePixelRatio:1,
              requestAnimationFrame:f=>{pending.set(++next,f);return next;},
              cancelAnimationFrame:id=>pending.delete(id),
              ResizeObserver:Observer,IntersectionObserver:Observer,
              decodeAvatar:x=>x,extendRig:x=>x,presenceAt:()=>({}),
              dress:(m,look)=>look?[...m.parts,part('Boot.R',-.11,.07,.1),part('Skirt',0,.78,.04)]:m.parts,
              dynamicsFor:m=>({turn(){},apply(){m.parts[0].xyz[0]=cloth;}}),
              motionFor:()=>()=>[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1,
                                 1,0,0,0,0,1,0,0,0,0,1,0,0,lift,.12,1]
            };
            vm.runInNewContext(source,ctx);
            ctx.surface=()=>Object.assign(new EventTarget(),{getContext:()=>({}),remove(){}});
            ctx.gpu=()=>({animated:true,dispose(){},draw(){}});
            const duo=ctx.duoViewer();
            await duo.select(fig(),avatar(-.14),avatar(-.16));
            let count=0,point;
            const follow=p=>{count++;point=p;return false;};
            function tick(x,y) {
              const before=count,queue=[...pending.values()];
              pending.clear();now+=80;
              for(const callback of queue)callback(now);
              assert.equal(count,before+1,'only the selected actor may move the marker');
              assert.ok(Math.abs(point.x-x)<.001,'horizontal projection '+point.x+' vs '+x);
              assert.ok(Math.abs(point.y-y)<.001,'vertical projection '+point.y+' vs '+y);
            }
            // Shared fit of 230 px / metre. The changing joint has 75% influence.
            duo.track('shoes',follow,0);
            tick(200-.14*230,480-.05*230);
            duo.turn(Math.PI/2);lift=.1;
            tick(200+(.02+.09)*230,480-(.05+.075)*230);
            duo.track('shoes',follow,1);duo.turn(Math.PI);
            tick(200+.16*230,480-(.05+.075)*230);
            duo.wear(0,1);duo.turn(Math.PI/2);
            tick(200+(.1+.09)*230,480-(.07+.075)*230);
            duo.turn(0);lift=0;
            duo.track('bottoms',follow,1);
            tick(200,480-.78*230);
            duo.track('bottoms',follow,0);
            tick(200-.14*230,480-.76*230);
            duo.track('top',follow,1);cloth=.06;
            tick(200+.06*230,480-1.4*230);
            slots[1].clientHeight=250;
            media.matches=true;media.dispatchEvent(new Event('change'));
            tick(200+.06*115,240-1.4*115);
            assert.equal(pending.size,0,'reduced motion stops the clock');
            let passes=0;
            duo.track('top',p=>{follow(p);return ++passes===1;},1);
            tick(200+.06*115,240-1.4*115);
            tick(200+.06*115,240-1.4*115);
            assert.equal(pending.size,0,'a still camera finishes without an extra loop');
            duo.dispose();
            assert.equal(pending.size,0);
        """], cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)

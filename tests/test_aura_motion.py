"""Deterministic Aura orbit, light and lifetime regressions (no GPU required)."""
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class AuraMotionTests(unittest.TestCase):
    def test_easing_interruptions_and_idle(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
          import assert from 'node:assert/strict';
          import fs from 'node:fs';
          const src=fs.readFileSync('static/aura-room.js').toString('base64');
          const {auraTrack}=await import('data:text/javascript;base64,'+src);
          const a=auraTrack(0);
          a.aim(Math.PI/3,0,200);
          assert.equal(a.sample(0).value,0);
          assert(a.sample(50).value>0 && a.sample(50).active);
          const midpoint=a.sample(100).value;
          a.aim(Math.PI/3,100,200);
          assert.equal(a.sample(200).value,Math.PI/3);
          assert.equal(a.sample(200).active,false);
          a.aim(Math.PI,300,200);
          const interruption=a.sample(350).value;
          a.aim(interruption,350);
          assert.equal(a.sample(400).value,interruption);
          assert.equal(a.sample(400).active,false);
          assert(midpoint<interruption);
          const l=auraTrack(1);
          l.aim(0,0,220);
          assert(l.sample(100).value<1 && l.sample(100).value>0);
          const before=l.sample(110).value;
          l.aim(1,110,220);
          assert.equal(l.sample(110).value,before);
          l.finish();
          assert.deepEqual(l.sample(111),{value:1,active:false});
        """], check=True)

    def test_renderer_on_demand_and_resource_lifetime(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
          import assert from 'node:assert/strict';
          import fs from 'node:fs';
          const src=fs.readFileSync('static/aura-room.js').toString('base64');
          const {renderer,releaseModel}=await import('data:text/javascript;base64,'+src);
          let now=0, next=0, reduced=false, resizeClosed=0, frames=new Map(),
              engineDisposed=0, contextLost=0, sizes=[], draws=[], disposed=[];
          Object.defineProperty(globalThis,'performance',{value:{now:()=>now}});
          globalThis.requestAnimationFrame=fn=>{frames.set(++next,fn);return next};
          globalThis.cancelAnimationFrame=id=>frames.delete(id);
          globalThis.matchMedia=()=>({get matches(){return reduced}});
          globalThis.devicePixelRatio=3;
          globalThis.ResizeObserver=class {observe(){} disconnect(){resizeClosed++}};
          const context={getExtension:()=>({loseContext:()=>contextLost++})};
          const canvas={width:0,height:0,isConnected:false,
            getContext:()=>context,addEventListener(){},removeEventListener(){},remove(){this.isConnected=false}};
          globalThis.document={createElement:()=>canvas};
          const host={clientWidth:400,append(c){c.isConnected=true}};
          const resource=name=>({dispose(){disposed.push(name)}});
          const shared=resource('geometry'),texture={...resource('texture'),isTexture:true};
          const material={...resource('material'),map:texture,metalness:1};
          const second={...resource('second'),map:texture};
          const glow={visible:true},bulb={isPointLight:true,visible:true,intensity:2.25};
          const mesh={isMesh:true,geometry:shared,material:[material,second]};
          const model={rotation:{y:0},getObjectByName:n=>n==='Aura_glow'?glow:bulb,
            traverse:fn=>[mesh,{isMesh:true,geometry:shared,material}].forEach(fn)};
          const api={
            WebGLRenderer:class {
              setSize(w,h){canvas.width=w;canvas.height=h;sizes.push(w)}
              render(){draws.push([model.rotation.y,bulb.intensity])}
              dispose(){engineDisposed++} forceContextLoss(){contextLost++}
            },
            Scene:class{add(){}},PerspectiveCamera:class{position={set(){}};lookAt(){}},
            DirectionalLight:class{position={set(){}}}
          };
          function flush(at){now=at;const batch=[...frames];frames.clear();for(const [,fn] of batch)fn(at)}
          let fallback=0;
          const view=renderer(api,model,host,()=>fallback++,true);
          view.draw(0,true);flush(0);
          assert.equal(sizes.at(-1),1200);assert.equal(frames.size,0);
          view.draw(1,true,{animateAngle:true});flush(100);
          assert(draws.at(-1)[0]>0 && draws.at(-1)[0]<1);
          assert.equal(sizes.at(-1),600);assert.equal(frames.size,1);
          // A light change during a button rotation must not restart the angle.
          view.draw(1,false,{animateLight:true});flush(200);
          assert.equal(draws.at(-1)[0],1);
          assert(draws.at(-1)[1]>0 && draws.at(-1)[1]<2.25);
          flush(320);assert.equal(draws.at(-1)[1],0);
          assert.equal(sizes.at(-1),1200);assert.equal(frames.size,0);
          // Finger motion interrupts at the rendered angle, even between frames.
          view.draw(2,false,{animateAngle:true});flush(370);
          const rendered=view.angle();
          now=390;view.draw(rendered,false);flush(400);
          assert.equal(draws.at(-1)[0],rendered);assert.equal(frames.size,0);
          reduced=true;view.draw(3,true,{animateAngle:true,animateLight:true});flush(401);
          assert.deepEqual(draws.at(-1),[3,2.25]);assert.equal(frames.size,0);
          reduced=false;view.draw(4,false,{animateAngle:true,animateLight:true});
          assert.equal(frames.size,1);
          view.dispose();view.dispose();
          assert.equal(frames.size,0);assert.equal(canvas.isConnected,false);
          assert.equal(engineDisposed,1);assert.equal(contextLost,1);assert.equal(resizeClosed,1);
          assert.deepEqual(disposed.sort(),['geometry','material','second','texture']);
          assert.equal(fallback,0);
          // An abandoned parse also releases shared resources, with no renderer.
          disposed=[];releaseModel(model);
          assert.deepEqual(disposed.sort(),['geometry','material','second','texture']);
        """], check=True)


if __name__ == "__main__":
    unittest.main()

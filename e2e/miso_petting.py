"""Probe Marta and Denys petting Miso, including a ray test against the skinned palms."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import LocalFiles, ROOT


from miso_activity import SETUP


CHECK = """async () => {
  const {live,portrait}=probe,{renderer,scene,cat:miso}=live;
  const check=(ok,msg)=>{if(!ok)throw Error(msg);};
  const paint=renderer.render.bind(renderer);
  const scale=miso.scale.clone(),events=[],results=[];
  portrait.addEventListener('petwithchange',e=>events.push(e.detail));
  let tail=0,raise=0,paintFrame=false;
  renderer.render=(s,c)=>{
    scene.updateMatrixWorld(true);
    if(probe.pair){
      const tip=live.parts[3];
      tail=Math.max(tail,tip.bone.quaternion.angleTo(tip.rest));
      raise=Math.max(raise,live.neck.position.y);
    }
    if(paintFrame)paint(s,c);
  };
  const neutral=()=>!probe.pair&&!portrait.dataset.petWith&&miso.scale.equals(scale);
  const stale=cat.petWith(15);
  await cat.petWith(0);
  check(!await stale&&neutral(),'cancel');
  let previous;
  for(const id of [15,17]){
    window.testTime=id*10;
    check(await cat.petWith(id),'missing actor '+id);
    check(events.at(-1)===id&&portrait.dataset.petWith===String(id),'selection');
    const {actor,point,normal}=probe.pair;
    check(actor.root.parent===scene&&miso.parent===scene&&!previous?.parent,'shared scene');
    previous=actor.root;
    // Cast from the animated crown along the normal. Use actual triangles
    // on the dressed actor, independently of the wrist or IK calibration.
    const body=actor.root.getObjectByName('AvatarBody');
    const {attributes,index}=body.geometry;
    const x=point.clone(),y=point.clone(),v=point.clone();
    const coords=Array.from({length:attributes.position.count},()=>v.clone());
    function gap(){
      x.set(0,0,1).cross(normal).normalize();
      y.crossVectors(normal,x);
      for(let i=0;i<coords.length;i++){
        body.getVertexPosition(i,v).applyMatrix4(body.matrixWorld).sub(point);
        coords[i].set(v.dot(x),v.dot(y),v.dot(normal));
      }
      let hit=Infinity;
      for(let i=0;i<index.count;i+=3){
        const a=coords[index.getX(i)],b=coords[index.getX(i+1)],c=coords[index.getX(i+2)];
        if(Math.abs(a.z)>.13)continue;
        const d=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);
        if(Math.abs(d)<1e-10)continue;
        const u=((b.y-c.y)*-c.x+(c.x-b.x)*-c.y)/d;
        const w=((c.y-a.y)*-c.x+(a.x-c.x)*-c.y)/d;
        if(Math.min(u,w,1-u-w)<0)continue;
        hit=Math.min(hit,u*a.z+w*b.z+(1-u-w)*c.z);
      }
      return 1000*hit;
    }
    const start=window.testTime,poses=[],hand=actor.bones.LeftHand;
    tail=raise=0;
    let blink=0,travel=0,last=null,step=0,neck=0,hold;
    for(let i=0;i<160;i++){
      window.testTime=start+i/30;
      paintFrame=i===21;
      probe.draw(window.testTime*1000);
      const gapMm=gap();
      const wrist=hand.getWorldPosition(v);
      if(last)step=Math.max(step,last.distanceTo(wrist));
      if(!i){
        check(gapMm>35,'initial reach');
        neck=live.neck.position.y;
        last=wrist.clone();
      }
      last.copy(wrist);
      if(i>=18)poses.push(gapMm);
      if(i===28)hold=wrist.clone();
      if(i===56)travel=wrist.distanceTo(hold)*1000;
      blink=Math.max(blink,live.coat.blink.value);
      check(live.parts.every(p=>p.bone.quaternion.equals(p.rest)),'joint restore');
    }
    check(poses.every(x=>x>=-1&&x<3),'palm gap '+Math.min(...poses)+' / '+Math.max(...poses));
    check(travel>27&&step<.018,'stroke '+travel+' step '+step);
    check(blink>.95&&tail>.15&&raise>neck+.01,'cat response');
    check(renderer.getContext().getError()===0,'WebGL');
    portrait.click();
    probe.draw((window.testTime+.96)*1000);
    check(live.coat.blink.value>.95,'replay via keyboard');
    cat.coat(2,'silver');
    check(live.coat.style.value===2&&probe.pair.actor===actor,'coat switch');
    results.push({id,frames:poses.length,strokeMm:+travel.toFixed(2),
      minGapMm:+Math.min(...poses).toFixed(2),maxGapMm:+Math.max(...poses).toFixed(2)});
  }
  cat.feed();
  check(neutral()&&events.at(-1)===0&&!previous.parent,'feed');
  await cat.petWith(15);
  document.querySelector('dialog').close();cat.refresh();
  check(neutral(),'closed panel');
  renderer.render=paint;
  cat.dispose();
  return results;
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page(reduced_motion="no-preference")
            src = (ROOT / "static/miso-3d.js").read_text().replace(
                "view.classList.add('live');", """view.classList.add('live');
                window.probe={live,portrait,get pair(){return pair;},
                  draw(s){last=s-1000/30;render(s);}};""").replace(
                    "const clock=()=>performance.now()/1000;",
                    "const clock=()=>window.testTime??performance.now()/1000;")
            page.route("**/static/miso-3d.js", lambda r: r.fulfill(body=src, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            page.wait_for_selector(".miso-view.live", state="attached", timeout=30000)
            print(page.evaluate(CHECK))
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

"""Offline gesture and palm-contact regression. Only the test page exposes the actor."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class LocalFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


SETUP = """async()=>{
  const engine=await import('/static/runway-3d.js');
  const {portraitPlayer}=await import('/static/portrait-player.js');
  window.requestAnimationFrame=()=>0;
  window.player=portraitPlayer(engine,'qa',{wide:true});
}"""


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {bones:b,root}=actor;
  const check=(ok,label)=>{if(!ok)throw Error(id+' '+label);};
  const step=dt=>{actor.tick(dt,.7,0,0);root.updateMatrixWorld(true);};
  const arm=side=>['Arm','ForeArm','Hand','HandIndex1','HandMiddle2','HandPinky1','HandThumb1']
    .map(name=>b[side+name]);
  const joints=[...arm('Left'),...arm('Right')];
  const previous=joints.map(bone=>bone.quaternion.clone());
  let peak=0;
  const signs=[];
  for(const mode of [14,15,16,17]){
    actor.play(2);step(0);
    actor.play(mode);
    for(let i=0;i<=339;i++){
      step(i?1/60:0);
      joints.forEach((bone,j)=>{
        const q=bone.quaternion.clone().normalize();
        if(i)peak=Math.max(peak,previous[j].angleTo(q)*180/Math.PI);
        previous[j].copy(q);
      });
      if(i===86)signs.push(b.RightHandIndex1.quaternion.clone());
    }
  }
  check(peak>1&&peak<7,'arm movement per frame '+peak);
  check(signs[0].angleTo(signs[1])>.45&&signs[1].angleTo(signs[2])>.45,'finger poses');

  let skin;
  root.traverse(o=>{if(o.material?.name==='AvatarBody')skin=o;});
  const index=skin.geometry.index.array,attr=skin.geometry.attributes;
  const side=new Map(),points=new Map(),hands=[[],[]],faces=[];
  for(let i=0;i<attr.position.count;i++){
    const name=skin.skeleton.bones[attr.skinIndex.getX(i)].name;
    if(!name.includes('Hand'))continue;
    const s=Number(name.startsWith('Left')),p=b.Hips.position.clone();
    side.set(i,s);points.set(i,p);hands[s].push(p);
  }
  for(let i=0;i<index.length;i+=3){
    const s=side.get(index[i]);
    if(s==null||side.get(index[i+1])!==s||side.get(index[i+2])!==s)continue;
    faces.push([s,points.get(index[i]),points.get(index[i+1]),points.get(index[i+2])]);
  }
  // Project onto the chest YZ plane. For each opposing vertex inside a
  // triangle's projection, interpolate the actual skin depth along X.
  function separation(){
    const inv=b.Spine2.matrixWorld.clone().invert();
    for(const [i,p] of points)skin.getVertexPosition(i,p).applyMatrix4(skin.matrixWorld).applyMatrix4(inv);
    let gap=Infinity;
    for(const [s,a,b,c] of faces){
      const by=b.y-a.y,bz=b.z-a.z,cy=c.y-a.y,cz=c.z-a.z;
      const det=by*cz-bz*cy;
      if(Math.abs(det)<1e-10)continue;
      const ymin=Math.min(a.y,b.y,c.y),ymax=Math.max(a.y,b.y,c.y);
      for(const p of hands[1-s]){
        if(p.y<ymin||p.y>ymax)continue;
        const dy=p.y-a.y,dz=p.z-a.z,u=(dy*cz-dz*cy)/det,v=(by*dz-bz*dy)/det;
        if(u<0||v<0||u+v>1)continue;
        const depth=a.x*(1-u-v)+b.x*u+c.x*v-p.x;
        gap=Math.min(gap,s?depth:-depth);
      }
    }
    return gap*1000;
  }
  actor.play(9);step(1.8);
  const wrist=b.RightHand.position.clone().setFromMatrixPosition(b.RightHand.matrixWorld);
  actor.play(17);step(0);
  check(wrist.distanceTo(b.RightHand.position.clone().setFromMatrixPosition(b.RightHand.matrixWorld))<.001,
        'wrist jump when leaving salsa');
  const contacts=[];
  let before=0;
  // Test the actual captured rhythm, including both sides of a loop seam.
  for(const frame of [0,4,8,13,18,22,26,31,35,43,53,61,70,78,88]){
    const t=.9+frame/30;
    while(before+1/60<t){step(1/60);before+=1/60;}
    step(t-before);before=t;
    const gap=separation();
    if([4,13,22,31].includes(frame)){
      check(Number.isFinite(gap)&&gap>60,'hands stay together at frame '+frame+' '+gap);
    }else {
      check(gap>=-.5&&gap<2,'palm contact at '+t+' s, gap '+gap+' mm');
      contacts.push(gap);
    }
  }
  return {id,peakDegrees:peak,contactsMm:contacts};
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page()
            source = (ROOT / "static/portrait-player.js").read_text().replace(
                "scene.add(actor.root);", "window.actor=actor;scene.add(actor.root);")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(
                body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for character in (15, 16, 17, 18, 19, 22, 23, 24, 25, 26, 27):
                print(page.evaluate(CHECK, character), flush=True)
            page.evaluate("player.dispose()")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

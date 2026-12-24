"""Check contact, gait and interrupted gesture transitions on the actual WebGL player."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {bones:b,root}=actor;
  const step=dt=>{actor.tick(dt,0,0,0);root.updateMatrixWorld(true);};
  const check=(ok,msg)=>{if(!ok)throw Error(id+' '+msg);};
  let shoe;
  root.traverseVisible(n=>{if(n.material?.name==='outfit_shoes')shoe=n;});
  // These are skinned shoe vertices, sampled independently of the planner.
  const unit=1000/root.scale.y,points=[],report={id};
  const {position}=shoe.geometry.attributes;
  for(let i=0;i<position.count;i+=4){
    if(position.getY(i)>.08)continue;
    points.push({i,p:b.Hips.position.clone(),last:b.Hips.position.clone()});
  }
  check(points.length>10,'no sole points');
  const arms=[b.LeftHand,b.RightHand,b.Hips],before=arms.map(bone=>bone.position.clone());
  const v=before[0].clone();
  let peak=0;
  function select(key){
    arms.forEach((bone,i)=>bone.getWorldPosition(before[i]));
    actor.play(key);step(0);
    arms.forEach((bone,i)=>{
      const delta=bone.getWorldPosition(v).distanceTo(before[i])*unit;
      peak=Math.max(peak,delta);
      check(delta<.5,'joint jump '+key+' '+bone.name+' '+delta+' mm');
    });
  }
  step(0);
  for(const key of [9,8,10,11,12,13,17,18,19]){
    select(key);
    let old=Infinity,slip=0,frames=0,maxFloor=0,flexion=0,twist=0,tread=0,tread2=0;
    let digit,forearm;
    for(let frame=0;frame<(key===19?680:400);frame++){
      step(1/30);
      if(frame<19)continue;
      if(frame===19){
        digit=b.RightHandIndex1.quaternion.clone();
        forearm=b.RightForeArm2.quaternion.clone();
      }
      twist=Math.max(twist,forearm.angleTo(b.RightForeArm2.quaternion));
      flexion=Math.max(flexion,digit.angleTo(b.RightHandIndex1.quaternion));
      let low=Infinity;
      for(const {i,p,last} of points){
        last.copy(p);
        shoe.getVertexPosition(i,p).applyMatrix4(shoe.matrixWorld);
        low=Math.min(low,p.y);
      }
      maxFloor=Math.max(maxFloor,Math.abs(low-root.position.y)*unit);
      if(frame===19){old=low;continue;}
      let weight=0,dx=0,dz=0;
      for(const {p,last} of points){
        const w=Math.max(0,1-Math.max(p.y-low,last.y-old)/.008);
        weight+=w;dx+=w*(p.x-last.x);dz+=w*(p.z-last.z);
      }
      old=low;
      if(!weight)continue;
      frames++;
      slip+=unit*Math.hypot(dx,dz)/weight;
      const shift=unit*dz/weight;
      tread+=shift;tread2+=shift*shift;
    }
    check(frames>(key===19?620:355)&&maxFloor<12,'support lost '+key+' '+maxFloor);
    check(flexion>.009&&twist>.002,'frozen digits or forearm '+key);
    if(key===8||key===9||key===19){
      report[key===8?'hipHopMm':key===9?'salsaMm':'sambaMm']=slip/frames;
      check(slip/frames<3,'foot drift '+key+' '+slip/frames);
    }
    if(key===17||key===18){
      check(slip/frames<2.3,'gesture drift '+key+' '+slip/frames);
      report[key===17?'clapMm':'talkMm']=slip/frames;
    }
    if(key===13){
      const sigma=Math.sqrt(Math.max(0,tread2/frames-(tread/frames)**2));
      check(tread/frames< -26&&sigma<6,'uneven stride '+sigma);
      report.walkStdDevMm=sigma;
    }
  }
  // Leave gestures while fingers are posed, spins at different yaw angles,
  // and some transitions before the preceding blend has settled.
  for(let i=0;i<4;i++)for(const [key,n] of [[9,71+9*i],[17,71],[8,34],[14,82],[9,12],[15,85],[16,19],[18,146],[19,87+i*7],[12,7]]){
    select(key);
    for(let j=0;j<n;j++)step(1/60);
  }
  report.maxSwitchMm=peak;
  return report;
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

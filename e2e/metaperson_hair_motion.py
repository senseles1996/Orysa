"""Check skinned hair displacement, pause, rest and camera independence during dances."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {root}=actor,mm=1000/root.scale.y;
  const check=(ok,msg)=>{if(!ok)throw Error(id+' '+msg);};
  const styles={15:[1,2,3],16:[2,3,1],17:[0,1,3],25:[3,2,1]}[id];
  const clips=[8,9,19],v=root.position.clone(),rest=v.clone(),results=[];
  renderer.setSize(240,320,false);
  for(const [index,style] of styles.entries()){
    const mode=clips[index];
    actor.portrait({motion:2,hairStyle:style,topStyle:index});
    const locks=[];
    root.traverseVisible(mesh=>{
      if(mesh.userData.style!==style||!mesh.morphTargetDictionary)return;
      const names=mesh.morphTargetDictionary;
      for(const p of ['Sweep','BobSweep','Plait']){
        const r=names[p+'Right'],l=names[p+'Left'];
        if(r==null||l==null)continue;
        const delta=mesh.geometry.morphAttributes.position[r];
        let tip=0;
        for(let i=1;i<delta.count;i++)if(Math.abs(delta.getX(i))>Math.abs(delta.getX(tip)))tip=i;
        locks.push({mesh,r,l,tip,p,values:mesh.morphTargetInfluences});
      }
    });
    check(locks.length,'no active locks '+style);
    for(const {mesh,p,r,tip} of locks){
      const geom=mesh.geometry;
      if(p!=='Plait'||geom.morphAttributes.position[r].getZ(tip)>=0)continue;
      const pos=geom.attributes.position,base=pos.clone();
      let change=0;
      for(const topStyle of [0,1,2,index]){
        actor.portrait({motion:2,hairStyle:style,topStyle});
        for(let i=0;i<base.count;i++){
          const dz=Math.abs(pos.getZ(i)-base.getZ(i));
          if(topStyle===index||base.getY(i)>1.616)check(!dz,'ponytail attachment drift');
          change=Math.max(change,dz);
        }
      }
      check(change>.01&&change<.12,'missing or excessive collar clearance '+change);
    }
    let peak=0,drift=0,lift=0;
    const history=[];
    const weights=()=>locks.flatMap(({values,r,l})=>[values[r],values[l]]);
    for(const rotate of [false,true]){
      actor.play(2);actor.tick(0,0,0,0);
      check(weights().every(x=>x===0),'residual motion');
      actor.play(mode);
      for(let i=0;i<150;i++){
        const turn=rotate?2.7*Math.sin(.17*i):0;
        actor.tick(i?1/30:0,turn,0,0);
        const current=weights();
        if(rotate){
          current.forEach((x,j)=>{drift=Math.max(drift,Math.abs(x-history[i][j]));});
          continue;
        }
        history.push(current);
        root.updateMatrixWorld(true);
        for(const {mesh,r,l,tip,p,values} of locks){
          const a=values[r],b=values[l];
          check(a>=0&&b>=0&&a+b<=1.00001,'invalid morph '+style);
          if(p==='Plait')lift=Math.max(lift,Math.min(a,b));
          mesh.getVertexPosition(tip,v).applyMatrix4(mesh.matrixWorld);
          values[r]=values[l]=0;
          mesh.getVertexPosition(tip,rest).applyMatrix4(mesh.matrixWorld);
          values[r]=a;values[l]=b;
          peak=Math.max(peak,v.distanceTo(rest)*mm);
        }
        if(i===98){
          renderer.render(scene,camera);
          check(renderer.getContext().getError()===0,'WebGL');
        }
      }
      const hold=weights();
      actor.tick(0,1.83,0,0,true);
      check(weights().every((x,j)=>x===hold[j]),'pause');
    }
    actor.play(2);actor.tick(0,.8,0,0);
    check(weights().every(x=>x===0),'stop');
    check(peak>.1&&peak<56,'tip displacement '+peak);
    check(drift<.0001,'view rotation changed dynamics '+drift);
    if(locks.some(k=>k.p==='Plait'))check(lift>.01,'missing outward lift');
    results.push({style,mode,peakMm:+peak.toFixed(2),drift:+drift.toPrecision(3)});
  }
  return {id,results};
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
                "scene.add(actor.root);", "Object.assign(window,{actor,renderer,camera,scene});scene.add(actor.root);")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(
                body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for character in (15, 16, 17, 25):
                print(page.evaluate(CHECK, character), flush=True)
            page.evaluate("player.dispose()")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

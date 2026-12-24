"""Exercise the runway size selector on the skinned starter tops during dances."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {root,bones}=actor,unit=1000/root.scale.y;
  const check=(ok,msg)=>{if(!ok)throw Error(id+' '+msg);};
  const v=bones.Hips.position.clone(),posed=(n,i,p)=>n.getVertexPosition(i,p).applyMatrix4(n.matrixWorld);
  let peak=0,probes=0;
  for(let style=0;style<3;style++){
    actor.portrait({topStyle:style,motion:[8,9,19][style]});
    actor.tick(1.73,0,0,0);
    root.updateMatrixWorld(true);
    const tops=[];
    root.traverseVisible(n=>{
      if(!['outfit_top','Orysa_Oxblood','Orysa_Welt','Orysa_Brass'].includes(n.material?.name))return;
      const p=n.geometry.attributes.position,locked=[];
      let edge=0;
      for(let i=0;i<p.count;i++)edge=Math.max(edge,Math.abs(p.getX(i)));
      for(let i=0;i<p.count;i++){
        const r=Math.abs(p.getX(i)),y=p.getY(i);
        const cuff=edge>.30&&r>edge-.015;
        const collar=r<.10&&y>(id<=16?1.415:1.455);
        if(cuff||collar||y<1.08)locked.push([i,posed(n,i,v.clone())]);
      }
      probes+=locked.length;
      tops.push({n,p,rest:p.clone(),locked,edge});
    });
    check(tops.some(t=>t.edge>.30&&t.locked.length),'missing sleeve '+style);
    for(const size of [.11,-.055,.055,0]){
      actor.fit([size,0,0]);
      let change=0;
      for(const {n,p,rest,locked} of tops){
        for(const [i,before] of locked){
          const mm=posed(n,i,v).distanceTo(before)*unit;
          peak=Math.max(peak,mm);
        }
        for(let i=0;i<p.array.length;i++)change=Math.max(change,Math.abs(p.array[i]-rest.array[i]));
      }
      check(size?change>.001&&change<.016:change===0,'wrong size response '+size+' '+change);
    }
  }
  check(peak<.01,'displaced cuff, neck or hem '+peak+' mm');
  return {id,probes,maxShiftMm:peak};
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
            for character in (15, 16, 17, 25):
                print(page.evaluate(CHECK, character), flush=True)
            page.evaluate("player.dispose()")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

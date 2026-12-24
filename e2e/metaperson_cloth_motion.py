"""Verify dance inertia and sizing on the four starters and all three tops."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {root}=actor;
  const check=(ok,msg)=>{if(!ok)throw Error(id+' '+msg);};
  const current=tops=>tops.map(({p})=>p.array.slice());
  const matches=(tops,before)=>tops.every(({p},k)=>p.array.every((v,i)=>v===before[k][i]));
  const modes=[8,9,19],results=[],size=[0,.11,-.055];
  let pins=0,maxAnchor=0,sleevePeak=0;
  for(let style=0;style<3;style++){
    actor.portrait({topStyle:style,motion:2});
    actor.fit([size[style],0,0]);
    actor.tick(0,0,0,0);
    const tops=[];
    root.traverseVisible(n=>{
      if(!['outfit_top','Orysa_Oxblood','Orysa_Welt','Orysa_Brass'].includes(n.material?.name))return;
      const p=n.geometry.attributes.position,locked=new Uint8Array(p.count);
      let edge=0;
      for(let i=0;i<p.count;i++)edge=Math.max(edge,Math.abs(p.getX(i)));
      for(let i=0;i<p.count;i++){
        const r=Math.abs(p.getX(i)),y=p.getY(i);
        if((edge>.30&&r>edge-.015)||(r<.10&&y>(id<=16?1.415:1.455))||y<1.08){
          locked[i]=1;pins++;
        }
      }
      tops.push({p,locked});
    });
    check(tops.length,'missing tops '+style);
    const base=current(tops);
    for(const mode of modes){
      actor.play(mode);
      let peak=0,torso=0;
      for(let frame=0;frame<72;frame++){
        actor.tick(style===2?[1/60,1/30,1/20][frame%3]:1/30,.018*frame,0,0);
        if(frame%7)continue;
        tops.forEach(({p,locked},k)=>{
          const a=p.array,b=base[k];
          for(let j=0;j<a.length;j+=3){
            const dx=a[j]-b[j],dy=a[j+1]-b[j+1],dz=a[j+2]-b[j+2];
            const d=1000*Math.sqrt(dx*dx+dy*dy+dz*dz);
            peak=Math.max(peak,d);
            if(locked[j/3])maxAnchor=Math.max(maxAnchor,d);
            if(Math.abs(b[j])<.11){
              check(dx*b[j]+dz*b[j+2]>=-1e-8,'inward pressure');
              torso=Math.max(torso,d);
            }
            if(Math.abs(b[j])>.32){
              check(dx===0,'changed arm length');
              sleevePeak=Math.max(sleevePeak,d);
            }
          }
        });
      }
      check(peak>.1&&peak<=13.01,'displacement mm '+peak+' style '+style+' motion '+mode);
      check(torso>.1,'inactive torso '+style+' motion '+mode);
      results.push(+peak.toFixed(2));
      const posed=current(tops);
      actor.tick(0,2.1,0,0,true);
      check(matches(tops,posed),'pause changed cloth');
      actor.fit([.055,0,0]);actor.fit([size[style],0,0]);
      check(matches(tops,posed),'sizing drift');
      if(mode===modes[style]){
        actor.portrait({topStyle:(style+1)%3,motion:mode});
        actor.tick(0,2.1,0,0,true);
        check(matches(tops,base),'hidden garment kept deforming');
        actor.portrait({topStyle:style,motion:mode});
        actor.tick(0,2.1,0,0,true);
        check(matches(tops,posed),'lost pose on garment change');
        renderer.render(scene,camera);
        check(renderer.getContext().getError()===0,'WebGL draw error');
      }
      actor.play(mode===9?0:2);
      for(let f=0;f<(mode===9?50:1);f++)actor.tick(1/30,0,0,0);
      check(matches(tops,base),'residual displacement');
    }
  }
  check(pins>0&&maxAnchor<.01,'moved a lock '+maxAnchor);
  check(sleevePeak>.1&&sleevePeak<=7.01,'sleeve peak '+sleevePeak);
  return {id,pins,maxAnchorMm:maxAnchor,peakMm:results,sleeveMm:+sleevePeak.toFixed(2)};
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page(viewport={"width": 240, "height": 320})
            source = (ROOT / "static/portrait-player.js").read_text().replace(
                "scene.add(actor.root);", "Object.assign(window,{actor,renderer,scene,camera});scene.add(actor.root);")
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

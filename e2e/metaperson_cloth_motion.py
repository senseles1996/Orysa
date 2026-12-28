"""Verify final-pose cloth inertia, sizing and trim coherence on all shared tops."""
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
  const tag=n=>n.userData.orysaSlot?n.userData:n.parent.userData;
  const allTops=[];
  root.traverse(n=>{
    if(n.isSkinnedMesh&&tag(n).orysaSlot==='top'&&n.material.name!=='AvatarBody')
      allTops.push({p:n.geometry.attributes.position,style:tag(n).orysaLook});
  });
  check(new Set(allTops.map(({p})=>p.array.buffer)).size===allTops.length,'shared mutable top buffers');
  const modes=[8,9,19,1,17],results=[],sizes=[0,.11,-.055];
  let pins=0,maxAnchor=0,sleevePeak=0,seamPairs=0,maxSeam=0;
  for(let style=0;style<8;style++){
    const size=sizes[style%3];
    actor.portrait({topStyle:style,motion:2});
    actor.fit([size,0,0]);
    actor.tick(0,0,0,0);
    const tops=[];
    let body,hem=Infinity;
    root.traverseVisible(n=>{
      if(!n.isSkinnedMesh||tag(n).orysaSlot!=='top'||tag(n).orysaLook!==style)return;
      if(n.material.name==='AvatarBody'){body=n.geometry.attributes.position;return;}
      const p=n.geometry.attributes.position;
      for(let i=0;i<p.count;i++)hem=Math.min(hem,p.getY(i));
      tops.push({p,mesh:n,locked:new Uint8Array(p.count)});
    });
    check(tops.length&&body,'missing top/body '+style);
    const bodyBase=body.array.slice(),hidden=allTops.filter(t=>t.style!==style);
    const hiddenBase=current(hidden);
    const height={15:1.7483,16:1.777,17:1.836,25:1.8494}[id];
    const {bones,boneInverses}=tops[0].mesh.skeleton;
    const bind=name=>root.position.clone().setFromMatrixPosition(
      boneInverses[bones.findIndex(b=>b.name===name)].clone().invert());
    const neck=bind('Neck'),hips=bind('Hips');
    const base=current(tops),seen=new Map(),paired=[];
    tops.forEach(({p,locked},k)=>{
      for(let i=0;i<p.count;i++){
        const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
        if((Math.abs(x)<.10&&y>=neck.y-height*.055+.001)||Math.abs(y-hem)<1e-7){
          locked[i]=1;pins++;
        }
        // Duplicate positions across material boundaries must receive the
        // same displacement, independent of their primitive index/order.
        const key=[x,y,z].map(v=>v.toFixed(6)).join(':');
        const other=seen.get(key);
        if(other&&other[0]!==k)paired.push([other[0],other[1],k,i*3]);
        else if(!other)seen.set(key,[k,i*3]);
      }
    });
    seamPairs+=paired.length;
    let maxDance=0,maxGesture=0,maxWalk=0,stylePeaks=[];
    for(const mode of modes){
      actor.play(mode);
      let peak=0;
      for(let frame=0;frame<72;frame++){
        actor.tick(style%3===2?[1/60,1/30,1/20][frame%3]:1/30,.018*frame,0,0);
        if(frame%7)continue;
        tops.forEach(({p,locked},k)=>{
          const a=p.array,b=base[k];
          for(let j=0;j<a.length;j+=3){
            const dx=a[j]-b[j],dy=a[j+1]-b[j+1],dz=a[j+2]-b[j+2];
            const d=1000*Math.hypot(dx,dy,dz);
            check(Number.isFinite(d),'nonfinite cloth');
            peak=Math.max(peak,d);
            if(locked[j/3])maxAnchor=Math.max(maxAnchor,d);
            if(Math.abs(b[j])<.11){
              const v=Math.max(0,Math.min(1,(b[j+1]-hips.y)/(neck.y-hips.y)));
              const u=v*v*(3-2*v);
              check(dx*(b[j]-hips.x)+dz*(b[j+2]-hips.z-u*(neck.z-hips.z))>=-1e-7,
                'inward trunk pressure '+style+'/'+mode);
            }
            if(Math.abs(b[j])>.32){
              check(dx===0,'changed arm length');
              sleevePeak=Math.max(sleevePeak,d);
            }
          }
        });
        for(const [a,i,b,j] of paired){
          const va=tops[a].p.array,vb=tops[b].p.array;
          const mm=1000*Math.hypot(va[i]-base[a][i]-(vb[j]-base[b][j]),
            va[i+1]-base[a][i+1]-(vb[j+1]-base[b][j+1]),va[i+2]-base[a][i+2]-(vb[j+2]-base[b][j+2]));
          maxSeam=Math.max(maxSeam,mm);
        }
      }
      check(peak<=12.01,'displacement mm '+peak+' style '+style+' mode '+mode);
      if(mode===17)maxGesture=Math.max(maxGesture,peak);
      else if(mode===1)maxWalk=Math.max(maxWalk,peak);
      else maxDance=Math.max(maxDance,peak);
      stylePeaks.push(+peak.toFixed(2));
      check(body.array.every((v,i)=>v===bodyBase[i]),'body moved with cloth');
      check(matches(hidden,hiddenBase),'active motion changed a hidden look');

      // Resize round trip is exact even while cloth is responding.
      const posed=current(tops);
      actor.fit([.055,0,0]);actor.fit([size,0,0]);
      check(matches(tops,posed),'sizing drift');
      if(mode===9){
        actor.portrait({topStyle:(style+1)%8,motion:mode});
        check(matches(tops,base),'hidden garment retained deformation');
        actor.portrait({topStyle:style,motion:mode});
        check(matches(tops,base),'stale cloth after switching tops');
        renderer.render(scene,camera);
        check(renderer.getContext().getError()===0,'WebGL draw error');
      }else if(mode===17){
        actor.tick(1/30,2.1,0,0,true);
        check(matches(tops,base),'reduced motion did not reset cloth');
      }else{
        actor.tick(.3,2.1,0,0);
        check(matches(tops,base),'long frame retained displacement');
      }
      actor.play(2);
      for(let f=0;f<4;f++)actor.tick(1/30,.5*f,0,0);
      check(matches(tops,base),'camera or static pose moved cloth');
    }
    check(maxDance>.05,'inactive cloth during dance '+style);
    check(maxGesture>.01,'inactive cloth during gesture '+style);
    check(maxWalk>.01,'inactive cloth during walk '+style);
    results.push(stylePeaks);
  }
  check(pins>0&&maxAnchor<.01,'moved a lock '+maxAnchor);
  check(sleevePeak>.05&&sleevePeak<=8.01,'sleeve peak '+sleevePeak);
  check(maxSeam<.01,'material boundary drift '+maxSeam);
  return {id,pins,maxAnchorMm:maxAnchor,peakMm:results,sleeveMm:+sleevePeak.toFixed(3),
    seamPairs,maxSeamMm:+maxSeam.toFixed(4)};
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

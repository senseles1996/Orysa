"""Real WebGL checks for local scan fitting, gain selection and removal.

All test colours are synthetic. No camera access, recording or saved image.
"""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import LocalFiles, ROOT, SETUP


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {retarget,faceLayout}=await import('/static/portrait-scan.js');
  const {refs}=await (await fetch('/static/face-atlas.json')).json();
  const layout=faceLayout(refs[14]), image=document.createElement('canvas');
  image.width=layout.width;image.height=layout.height;
  const ctx=image.getContext('2d');
  const fit=async colour=>{
    ctx.fillStyle=colour;ctx.fillRect(0,0,image.width,image.height);
    return retarget({num:15,image,...layout},id,s=>s);
  };
  const still=(patch,hair=0)=>{
    actor.portrait({motion:2,hair},patch);
    actor.tick(0,0,0,0);
    return capture();
  };
  const base=still(null),patch=await fit('#844732'),patch2=await fit('#deb79c');
  try{
    const dark=still(patch),low=window.measuredTone;
    const light=still(patch2),high=window.measuredTone;
    if([15,16,17,25].includes(id)){
      let head;
      const materials=new Set();
      actor.root.traverse(n=>{
        if(n.material?.name==='AvatarHead')head=n;
        if(n.material?.name==='AvatarBody')materials.add(n.material);
      });
      if(materials.size!==1)throw Error('Outfits must share the skin correction '+id);
      const {position:p,scanCoords:uv}=head.geometry.attributes;
      const neck=({15:1.511,16:1.509,17:1.556,25:1.559})[id];
      let count=0,blended=0;
      for(let i=0;i<p.count;i++){
        const y=p.getY(i);
        if(y<neck){
          count++;
          if(uv.getZ(i)!==0)throw Error('Photo reached the neck on '+id);
        } else if(y<neck+.04&&uv.getZ(i)>.01&&uv.getZ(i)<.99)blended++;
      }
      if(count<10||blended<10)throw Error('Missing jaw fade on '+id);
    }
    if(id===25){
      let head,crop;
      actor.root.traverseVisible(n=>{
        if(n.material?.name==='AvatarHead')head=n;
        if(n.material?.name==='haircut')crop=n;
      });
      if(!crop||crop.material.map.image!==head.material.map.image)
        throw Error('Maksym crop must share native scalp colour');
      // An unrelated tall quiff used to protrude 31mm above the skull.
      const highest=o=>{
        const a=o.geometry.attributes.position;
        let max=-Infinity;
        for(let i=0;i<a.count;i++)max=Math.max(max,a.getY(i));
        return max;
      };
      const lift=highest(crop)-highest(head);
      if(!(lift>0&&lift<.009))throw Error('Crop height '+lift);
      if(still(patch2,3)===light||still(patch2)!==light||still(null,3)===base)
        throw Error('Root colour failed to update or restore');
    }
    const restored=still(null);
    if(dark===light||dark===base||light===base||restored!==base)
      throw Error('scan rendering or reset failed on '+id);
    if(!low||!high||!low.gains.every((x,i)=>x>0&&x<high.gains[i]&&Number.isFinite(high.gains[i])))
      throw Error('cheek calibration failed on '+id);
    return {id,dark:low.gains,light:high.gains};
  }finally{
    patch.image.close();patch2.image.close();
  }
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
                "scene.add(actor.root);", """
                window.actor=actor;
                window.capture=()=>{
                  renderer.setSize(240,265,false);
                  camera.position.set(0,.86,3.19);
                  camera.aspect=240/265;camera.zoom=3.72;camera.updateProjectionMatrix();
                  renderer.render(scene,camera);
                  return renderer.domElement.toDataURL();
                };
                scene.add(actor.root);""").replace(
                "if(tone){gain.value=", "window.measuredTone=tone;if(tone){gain.value=")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(
                body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for character in (15, 16, 17, 18, 19, 22, 23, 24, 25, 26, 27):
                print(page.evaluate(CHECK, character), flush=True)
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

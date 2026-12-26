"""Verify actual WebGL hair materials and the missing-map fallback on a local server."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async ([id,missing])=>{
  const check=(ok,msg)=>{if(!ok)throw Error(id+' '+msg)};
  await player.select(document.body,id-1);
  const mapped=[];
  const seen=new Set();
  renderer.setSize(196,336,false);
  const styles=[15,16,17,25].includes(id)?4:1;
  for(let hairStyle=0;hairStyle<styles;hairStyle++){
    actor.portrait({hairStyle,motion:2,hair:hairStyle});
    actor.tick(0,.7,0,0);
    renderer.render(scene,camera);
    actor.root.traverseVisible(o=>{
      const m=o.material;
      if(!m||m.name!=='haircut'||!m.normalMap)return;
      check(m.depthTest&&!m.depthWrite&&m.transparent,'hair alpha');
      const code=renderer.properties.get(m).currentProgram.fragmentShader;
      const gl=renderer.getContext();
      check(gl.getShaderSource(code).includes('float along=dot(fibre,Hstrand)'),'missing strand shader');
      if(!missing){
        const map=m.aoMap;
        check(map&&!map.flipY,'missing texture '+hairStyle);
        check(map.image.width===1024&&map.image.height===1024,'wrong resolution');
        mapped.push(hairStyle);
        seen.add(map);
      }else check(!m.aoMap,'unexpected AO on fallback');
    });
    check(renderer.getContext().getError()===0,'GL error');
  }
  return {id,mapped,textures:seen.size};
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("console", lambda msg: errors.append(msg.text) if "Shader Error" in msg.text else None)
            source = (ROOT / "static/portrait-player.js").read_text().replace(
                "scene.add(actor.root);", "Object.assign(window,{actor,scene,camera,renderer});scene.add(actor.root);")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for actor, styles in {15:[0,1,3],16:[1,3],17:[0,1,3],25:[1,2,3],
                                  19:[0],22:[0],23:[0],27:[0]}.items():
                rec = page.evaluate(CHECK, [actor, False])
                assert rec["mapped"] == styles and rec["textures"] <= 2, rec
                print(rec, flush=True)
            page.route("**/portrait-card*-ao.jpg*", lambda r: r.fulfill(status=404,body=""))
            page.evaluate(CHECK, [17, True])
            page.evaluate("player.dispose()")
            assert not errors, errors
            print("Matched 15 materials and verified offline fallback.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

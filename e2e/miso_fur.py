"""Exercise the real WebGL coat, shared wardrobe, skin weights and poster fallback."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import LocalFiles, ROOT
from miso_activity import SETUP


CHECK = """async () => {
  const ok=(value,reason)=>{if(!value)throw Error(reason)};
  const {live,draw,quality}=window.probe;
  const {cat:root,renderer,coat,whiskers}=live;
  const {fibres}=coat;
  const skin=root.getObjectByName('maine-coon-cat');
  ok(skin && fibres && whiskers,'live skinned coat');
  ok(coat.base.value===1,'choice during load');
  ok(skin.material.map===fibres.material.map,'one source atlas');
  ok(skin.skeleton===fibres.skeleton && skin.skeleton===whiskers.skeleton,'one rig');
  // Match each generated root to a source vertex including its UV island.
  const key=(a,i)=>[a.position.getX(i),a.position.getY(i),a.position.getZ(i),
    a.uv.getX(i),a.uv.getY(i),a.skinIndex.getX(i),a.skinWeight.getX(i)].join('/');
  const orig=skin.geometry.attributes,extra=fibres.geometry.attributes;
  const roots=new Set();
  for(let i=0;i<orig.position.count;i++)roots.add(key(orig,i));
  for(let i=0;i<fibres.userData.vertexCount;i+=3){
    ok(roots.has(key(extra,i)),'unbound root '+i);
    for(let k=0;k<4;k++){
      const offset=i*4+k;
      ok(extra.skinIndex.array[offset]<skin.skeleton.bones.length,'bone range');
      ok(extra.skinIndex.array[offset]===extra.skinIndex.array[offset+8] &&
         extra.skinWeight.array[offset]===extra.skinWeight.array[offset+8],'detached tip');
    }
  }
  const resize=w=>{renderer.setSize(w,Math.round(w*.8),false);draw()};
  resize(704);
  ok(fibres.visible && fibres.geometry.drawRange.count===6800*3,'full coat');
  const {calls,triangles}=renderer.info.render;
  ok(calls<=3 && triangles<39000,'full draw budget');
  resize(400);
  ok(fibres.visible && fibres.geometry.drawRange.count===2700*3,'mobile coat');
  quality(true);ok(!fibres.visible,'slow device');
  quality(false);resize(280);ok(!fibres.visible,'room thumbnail');
  resize(400);cat.inspect(true);
  const gl=renderer.getContext();
  const chroma=id=>{
    cat.companion(id);
    const w=gl.drawingBufferWidth,h=gl.drawingBufferHeight,p=new Uint8Array(w*h*4);
    gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,p);
    let n=0,redBlue=0;
    for(let i=0;i<p.length;i+=4)if(p[i+3]>230){n++;redBlue+=p[i]-p[i+2]}
    ok(n>2000,'blank frame');
    return Math.round(redBlue/n);
  };
  const colours=['luna','miso','leo'].map(chroma);
  ok(colours[0]+10<colours[1] && colours[1]+8<colours[2],'natural colours '+colours);
  cat.fitting(true);
  cat.coat(2,'moon');
  for(let i=0;i<100&&!live.gear;i++)await new Promise(r=>setTimeout(r,50));
  ok(live.gear?.size===3,'gear loaded');
  for(const [id,dye,gear] of [['luna',2,'moon'],['leo',9,'lantern'],['miso',3,'aurora']]){
    cat.coat(dye,gear);
    cat.companion(id);
    ok(coat.style.value===dye,'equipped dye after companion change');
    for(const [key,{piece}] of live.gear){
      ok(piece.skeleton===skin.skeleton && piece.visible===(gear===key),'same wardrobe '+gear);
    }
  }
  cat.coat(0);cat.companion('invalid');
  ok(!coat.style.value&&!coat.base.value,'reset to Miso');
  cat.fitting(false);cat.inspect(false);cat.setSleep(true);cat.setSleep(false);
  const game=document.createElement('div');
  game.style.width='368px';
  document.body.append(game);
  cat.companion('leo');
  cat.player.mount(game);
  cat.player.pose({speed:1,jump:0,hit:0,paused:false,progress:0,look:1,riding:false});
  draw();
  ok(renderer.domElement.dataset.motion==='run'&&fibres.visible&&!whiskers.visible,'running');
  ok(coat.base.value===2 && renderer.info.render.calls===2,'identity in game');
  cat.player.mount(null);
  ok(whiskers.visible && renderer.domElement.dataset.motion==='idle','back to care');
  ok(gl.getError()===0 && renderer.info.memory.textures===2,'WebGL and texture budget');
  cat.dispose();
  return {calls,triangles,colours,roots:fibres.userData.vertexCount/3};
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page(reduced_motion="reduce")
            errors = []
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            src = (ROOT / "static/miso-3d.js").read_text().replace(
                "view.classList.add('live');", """view.classList.add('live');
                window.probe={live,draw:render,quality(value){leanMode=value;render();}};""")
            page.route("**/static/miso-3d.js", lambda r: r.fulfill(body=src, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP.replace("cat.setActivity('window')", "cat.companion('luna')"))
            page.wait_for_selector(".miso-view.live", state="attached", timeout=30000)
            print(page.evaluate(CHECK))
            page.evaluate("HTMLCanvasElement.prototype.getContext=()=>null")
            page.evaluate(SETUP)
            page.evaluate("""()=>{
              cat.companion('leo');
              const img=document.querySelector('.miso-view img');
              if(!img.style.filter)throw Error('base poster');
              cat.coat(2,'moon');
              if(img.style.filter||!img.src.endsWith('miso-moon.webp'))throw Error('outfit poster');
              cat.dispose();
            }""")
            assert not errors, errors
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()

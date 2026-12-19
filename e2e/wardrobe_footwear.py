"""Check real shoe GLBs, fit invariance and switching across avatar body types."""
from os import environ
from pathlib import Path
from shutil import which
from threading import Thread
from playwright.sync_api import sync_playwright
import wardrobe_body_fit as fit

def main():
    server = fit.ThreadingHTTPServer(("127.0.0.1",0), fit.Fixture)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=environ.get("CHROME_PATH") or which("chromium"),
                args=["--no-sandbox"] + (["--enable-unsafe-swiftshader","--use-angle=swiftshader"]
                      if environ.get("ORYSA_WEBGL") else ["--disable-webgl"]))
            page = browser.new_page(viewport={"width":390,"height":650}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/fit")
            page.evaluate("async () => {await mount()}")
            page.evaluate("""() => {
              window.footwear = () => {
                const part = view.group.children.find(p=>['shoes','shoes-boots'].includes(p.userData.file));
                const mesh = part.getObjectByProperty('isSkinnedMesh',true);
                const p = view.group.position.clone(), bounds=[Infinity,Infinity,Infinity,-Infinity,-Infinity,-Infinity];
                let finite=true;
                view.group.updateMatrixWorld(true);
                for(let i=0;i<mesh.geometry.attributes.position.count;i++){
                  mesh.getVertexPosition(i,p).applyMatrix4(mesh.matrixWorld);
                  p.toArray().forEach((v,k)=>{
                    finite &&= Number.isFinite(v);
                    bounds[k]=Math.min(bounds[k],v);
                    bounds[k+3]=Math.max(bounds[k+3],v);
                  });
                }
                return {file:part.userData.file,points:Array.from(mesh.geometry.attributes.position.array),
                  morph:mesh.geometry.morphAttributes.position.map(m=>Array.from(m.array)),
                  influences:mesh.morphTargetInfluences.slice(),bounds,finite};
              };
              window.checkFeet = () => {
                const f=footwear(), [x0,y0,z0,x1,y1,z1]=f.bounds;
                return f.finite && x0<-.04 && x1>.04 && y0>-.12 && y1<.6 &&
                       z0>-.5 && z1<.5 && y1-y0>.05;
              };
            }""")
            for body in ("male","female"):
                for shoes,asset,color in (("sneakers","shoes","#ffffff"),("boots","shoes-boots","#8a5a2b")):
                    page.evaluate("async c=>{await view.setConfig(c)}",{"body":body,"shoes":shoes,"shoe_color":color,"bottoms":"shorts","build":1})
                    assert page.evaluate("footwear().file")==asset
                    page.evaluate("window.footBase=footwear()")
                    assert page.evaluate("checkFeet()")
                    for bottoms in ("shorts","jeans"):
                        for build in (.9,1.1):
                            page.evaluate("async c=>{await view.setConfig(c)}",{"bottoms":bottoms,"build":build})
                            assert page.evaluate("checkFeet() && fitBounds()"), (body,shoes,bottoms,build)
                            assert page.evaluate("""() => {
                              const f=footwear(), b=footBase;
                              return f.file===b.file && JSON.stringify(f.points)===JSON.stringify(b.points)
                                && JSON.stringify(f.morph)===JSON.stringify(b.morph)
                                && JSON.stringify(f.influences)===JSON.stringify(b.influences)
                                && f.bounds.every((v,i)=>Math.abs(v-b.bounds[i])<.0001);
                            }"""), (body,shoes,bottoms,build,"footwear distorted by outfit")
                            if environ.get("ORYSA_SCREENSHOTS"):
                                path=Path(environ["ORYSA_SCREENSHOTS"]);path.mkdir(parents=True,exist_ok=True)
                                page.wait_for_timeout(180)
                                page.locator("canvas").screenshot(path=str(path/f"{body}-{shoes}-{bottoms}-{build}.png"))
                            print(body,shoes,bottoms,build,"PASS",flush=True)
                    page.evaluate("async other=>{await view.setConfig({shoes:other});}", "boots" if shoes=="sneakers" else "sneakers")
                    page.evaluate("async c=>{await view.setConfig(c)}",{"shoes":shoes,"bottoms":"shorts","build":1})
                    assert page.evaluate("JSON.stringify(footwear())===JSON.stringify(footBase)"), (body,shoes,"roundtrip changed fit")
            page.evaluate("view.stop()")
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=="__main__":
    main()

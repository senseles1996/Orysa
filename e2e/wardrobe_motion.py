"""Live WebGL pose transitions using the real body and garment GLBs."""
from os import environ
from threading import Thread
from shutil import which
from playwright.sync_api import sync_playwright
import wardrobe_body_fit as fit

def main():
    fit.HTML = fit.HTML.replace("poster:true", "poster:false")
    server = fit.ThreadingHTTPServer(("127.0.0.1", 0), fit.Fixture)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=environ.get("CHROME_PATH") or which("chromium"),
                args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
            page = browser.new_page(viewport={"width":390,"height":650}, reduced_motion="no-preference")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/fit")
            page.evaluate("async () => {await mount()}")
            page.evaluate("""() => {
              window.motion = () => {
                const body = view.group.children.find(p=>p.userData.file?.startsWith('body-'));
                const layerParts = view.group.children.filter(p=>p.userData.file?.startsWith('top-'));
                const names = ['upperarm_r','lowerarm_r','upperarm_l','spine_03'];
                const rot = part=>names.map(n=>part.getObjectByName(n).rotation.toArray().slice(0,3));
                view.group.updateMatrixWorld(true);
                const pos = n=>view.group.worldToLocal(body.getObjectByName(n)
                  .getWorldPosition(view.group.position.clone())).toArray();
                return {body:rot(body),layers:Object.fromEntries(layerParts.map(p=>[p.userData.file,rot(p)])), shoulder:pos('upperarm_r'),
                  elbow:pos('lowerarm_r'),hand:pos('hand_r')};
              };
              window.geometry = () => JSON.stringify(Object.fromEntries(Object.entries(fitSnapshot())
                .map(([key,v])=>[key,[v.points,v.morph]])));
              window.transition = async pose => {
                const start = motion(), samples = [start];
                await view.setConfig({pose});
                samples.push(motion());
                for(let i=0;i<50;i++){
                  await new Promise(resolve=>requestAnimationFrame(resolve));
                  samples.push(motion());
                  if(i>10 && pose==='wave' && samples.at(-1).body[0][2]<start.body[0][2]-.88) break;
                  if(i>10 && pose==='idle' && samples.at(-1).body[0][2]>start.body[0][2]+.80) break;
                }
                return samples;
              };
            }""")
            outfits=(("jacket",1.1),("sofia_trench",.9)) if environ.get("ORYSA_LAYER_MOTION") else (("tshirt",1.1),("hoodie",.9),("shirt",1.1))
            for body in ("male","female"):
                for top, build in outfits:
                    page.evaluate("async c=>{await view.setConfig(c)}", {"body":body,"top":top,"build":build,"pose":"idle"})
                    page.wait_for_function("Math.abs(motion().hand[0]-motion().shoulder[0])<.22",timeout=15000)
                    page.evaluate("window.originalGeometry=geometry()")
                    wave = page.evaluate("transition('wave')")
                    first,last = wave[0],wave[-1]
                    assert len(last["layers"])==(2 if environ.get("ORYSA_LAYER_MOTION") else 1), (body,top,"wrong layer count")
                    assert page.evaluate("fitBounds()"), (body,top,"wave bounds")
                    assert last["body"][0][2] < first["body"][0][2]-.87, (body,top,"no outward wave")
                    assert last["hand"][0] < last["shoulder"][0]-.08 and last["hand"][1]>last["elbow"][1]+.08, (body,top,last)
                    for samples in (wave, page.evaluate("transition('idle')")):
                        for previous,current in zip(samples,samples[1:]):
                            assert abs(current["body"][0][2]-previous["body"][0][2])<.43, (body,top,"abrupt rotation")
                            for i in range(4):
                                for j in range(3):
                                    for layer, rotations in current["layers"].items():
                                        assert abs((current["body"][i][j]-samples[0]["body"][i][j])-
                                                   (rotations[i][j]-samples[0]["layers"][layer][i][j]))<.015, (body,top,layer,"rig mismatch")
                    assert page.evaluate("originalGeometry===geometry() && fitBounds()"), (body,top,"geometry changed")
                    print(body,top,build,"motion PASS",flush=True)
            page.evaluate("view.stop()")
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()

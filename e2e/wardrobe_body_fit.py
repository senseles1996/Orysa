"""Check real GLB body and garment fit across avatar types and build values."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
from os import environ
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = """<!doctype html><html lang="uk"><meta name="viewport" content="width=device-width">
<body style="margin:0;background:#181423"><canvas data-avatar-editor style="width:260px;height:430px"></canvas>
<script src="/static/avatar3d.js"></script><script>
const canvas = document.querySelector("canvas");
window.mount = () => OrysaAvatar3D.mountAvatar3D(canvas, {
  poster:true, body:"male", hair_style:"short", top:"tshirt", bottoms:"jeans",
  shoes:"sneakers", build:1, top_color:"#ffffff", bottom_color:"#2e4a7a",
  shoe_color:"#fff"
}).then(view => window.view=view);
window.fitBounds = () => {
  view.group.updateMatrixWorld(true);
  const p = view.group.position.clone();
  let finite = true, min = [Infinity,Infinity,Infinity], max = [-Infinity,-Infinity,-Infinity];
  view.group.traverse(mesh => {
    if (!mesh.isSkinnedMesh) return;
    for (let i=0; i<mesh.geometry.attributes.position.count; i++) {
      mesh.getVertexPosition(i,p).applyMatrix4(mesh.matrixWorld);
      for (const [k,value] of p.toArray().entries()) {
        finite &&= Number.isFinite(value);
        min[k]=Math.min(min[k],value); max[k]=Math.max(max[k],value);
      }
    }
  });
  return finite && min[0]>-0.9 && max[0]<0.9 && min[1]>-0.2 && max[1]<2.2 &&
    min[2]>-0.8 && max[2]<0.8 && max[1]-min[1]>1.4;
};
window.fitSnapshot = () => {
  const items = {};
  for (const part of view.group.children) {
    const file = part.userData.file;
    if (!file || !/^(body-|top-|bottoms-)/.test(file)) continue;
    const mesh = part.getObjectByProperty("isSkinnedMesh",true);
    if (!mesh) throw new Error("Missing mesh: "+file);
    const attr = mesh.geometry.attributes.position;
    items[file] = {
      points: Array.from(attr.array),
      morph: Array.from(mesh.geometry.morphAttributes.position[0].array),
      influences: mesh.morphTargetInfluences.slice(),
      name:mesh.name
    };
  }
  // Garment swaps change scene child order, not the fitted geometry.
  return Object.fromEntries(Object.entries(items).sort(([a],[b])=>a.localeCompare(b)));
};
</script></body></html>"""

class Fixture(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)
    def do_GET(self):
        if self.path == "/fit":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode())
        else:
            super().do_GET()

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=environ.get("CHROME_PATH") or which("chromium"),
                args=["--no-sandbox"] + (["--enable-unsafe-swiftshader", "--use-angle=swiftshader"]
                      if environ.get("ORYSA_WEBGL") else ["--disable-webgl"]))
            page = browser.new_page(viewport={"width":390,"height":650}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type=="error" and "THREE." in m.text else None)
            page.goto(f"http://127.0.0.1:{server.server_port}/fit")
            page.evaluate("async () => { await mount(); }")
            print("Mounted", flush=True)
            for body in ("male","female"):
                for top, bottoms in (("tshirt","jeans"),("shirt","jeans"),("hoodie","jeans"),
                                     ("tshirt","shorts"),("tshirt","skirt")):
                    page.evaluate("async args => { await view.setConfig(args) }", {"body":body,"top":top,"bottoms":bottoms,"build":1})
                    page.evaluate("window.base = fitSnapshot()")
                    previous_frame = None
                    for build in (.9,1.1):
                        page.evaluate("async build => { await view.setConfig({build}) }", build)
                        result = page.evaluate("""() => {
                          const fitted = fitSnapshot(), results = {};
                          for (const [file, original] of Object.entries(base)) {
                            const altered = fitted[file];
                            const changed = original.points.some((v,i) => Math.abs(v-altered.points[i])>.0001);
                            const extremes = original.points.every((v,i) => {
                              const y = original.points[Math.floor(i/3)*3+1];
                              return (y < 1.48 && y > .45) || v===altered.points[i];
                            });
                            results[file] = changed && extremes &&
                              JSON.stringify(original.influences)===JSON.stringify(altered.influences);
                          }
                          return results;
                        }""")
                        assert len(result) == 3 and all(result.values()), (body,top,bottoms,build,result)
                        assert page.evaluate("fitBounds()"), (body,top,bottoms,build,"invalid skinned bounds")
                        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                        page.wait_for_timeout(160)
                        frame = page.locator("canvas").screenshot(timeout=15000)
                        if previous_frame is not None:
                            assert frame != previous_frame, (body,top,bottoms,"render did not change")
                        previous_frame = frame
                        if environ.get("ORYSA_SCREENSHOTS"):
                            path = Path(environ["ORYSA_SCREENSHOTS"]);path.mkdir(parents=True,exist_ok=True)
                            (path / f"{body}-{top}-{bottoms}-{build}.png").write_bytes(frame)
                        print(body, top, bottoms, build, "PASS", flush=True)
                    page.evaluate("async () => { await view.setConfig({build:1}) }")
                    assert page.evaluate("JSON.stringify(fitSnapshot()) === JSON.stringify(base)"), (body,top,bottoms,"not reversible")
                # Same mesh with a branded print / trousers alias, then a
                # different top and back, must not accumulate hem deformation.
                page.evaluate("async () => { await view.setConfig({top:'tshirt',bottoms:'jeans',build:1}); window.hemBase=fitSnapshot(); }")
                page.evaluate("async () => { await view.setConfig({top:'orysa_loop',bottoms:'trousers',top_color:'#e2d2cf'}); }")
                assert page.evaluate("JSON.stringify(fitSnapshot()) === JSON.stringify(hemBase)"), (body,"alias fit changed")
                page.evaluate("async () => { await view.setConfig({top:'hoodie'}); await view.setConfig({top:'tshirt',bottoms:'jeans',top_color:'#ffffff'}); }")
                assert page.evaluate("JSON.stringify(fitSnapshot()) === JSON.stringify(hemBase)"), (body,"hem accumulated on outfit change")
                for bottoms in ("shorts","skirt"):
                    page.evaluate("async bottoms => { await view.setConfig({bottoms}); window.newBottomBase=fitSnapshot(); }", bottoms)
                    page.evaluate("async () => { await view.setConfig({bottoms:'jeans'}); }")
                    assert page.evaluate("JSON.stringify(fitSnapshot()) === JSON.stringify(hemBase)"), (body,bottoms,"denim return changed")
                    page.evaluate("async bottoms => { await view.setConfig({bottoms}); }", bottoms)
                    assert page.evaluate("JSON.stringify(fitSnapshot()) === JSON.stringify(newBottomBase)"), (body,bottoms,"new bottoms return changed")
                print(body, "hem aliases and outfit roundtrip PASS", flush=True)
            page.evaluate("view.stop()")
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
if __name__ == "__main__":
    main()

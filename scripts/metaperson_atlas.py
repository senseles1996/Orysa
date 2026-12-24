"""Measure MetaPerson reference layouts on the same detector used in the app.

Run from the project root with the local vision assets decoded. Writes a
separate object keyed by ID for review, never overwrites the production atlas.
Example: CHROMIUM=/path/to/chromium python scripts/metaperson_atlas.py /tmp/layouts.json
"""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parents[1] / "static"
BODIES = {15: "marta", 16: "solomiia", 17: "denys", 18: "mp03", 19: "mp05",
          22: "mp08", 23: "mp09", 24: "yaryna", 25: "maksym", 26: "zlata", 27: "taras"}
FEMALE = {15, 16, 22, 23, 24, 26}


class StaticFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def translate_path(self, path):
        return super().translate_path(path.removeprefix("/static"))


SETUP = """async()=>{
  await import('/static/mediapipe-face.js');
  const e=await import('/static/runway-3d.js');
  const renderer=new e.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(800,800);
  renderer.setClearColor(0xb0b0b0);
  const camera=new e.PerspectiveCamera(20,1,.02,5);
  camera.projectionMatrix.makeOrthographic(-.15,.15,.15,-.15,.02,5);
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  const loader=new e.GLTFLoader();
  window.measureFace=async ([name,y])=>{
    const scene=new e.Scene();
    const add=(x,h,z,i)=>{
      const sun=new e.DirectionalLight(0xffffff,i);
      sun.position.set(x,h,z);scene.add(sun);
    };
    add(3,5,6,2.15);add(-4,1,5,1.55);add(1,-4,3,.85);add(0,6,-1,.72);
    const asset=await loader.loadAsync('/static/models/'+name+'.glb');
    const parts=[];
    asset.scene.traverse(o=>{
      if(o.isMesh&&/^Avatar(Head|Eyelashes|LeftEyeball|RightEyeball|TeethLower|TeethUpper)$/.test(o.material.name))
        parts.push(o);
    });
    // Geometry is already in the same metre bind space used by the scan UVs.
    // No body animation, hairstyle, eyeglasses, scan, or personal photo.
    if(!parts.some(o=>o.material.name==='AvatarHead'))throw Error('Missing head');
    for(const mesh of parts){
      mesh.isSkinnedMesh=false;
      mesh.position.setScalar(0);mesh.quaternion.identity();mesh.scale.setScalar(1);
      mesh.morphTargetInfluences?.fill(0);
      mesh.frustumCulled=false;scene.add(mesh);
    }
    camera.position.set(0,y,2);
    renderer.render(scene,camera);
    const points=await OrysaFaceLandmarker.detect(renderer.domElement);
    for(const group of [scene,asset.scene])group.traverse(o=>{
      if(!o.isMesh)return;
      o.geometry.dispose();
      for(const t of Object.values(o.material))if(t?.isTexture){t.dispose();t.image?.close?.();}
      o.material.dispose();
    });
    if(points.length<468)throw Error('Incomplete reference');
    return points.slice(0,468).map(({x,y,z})=>[x,y,z].map(v=>Math.round(v*8000)));
  };
}"""


def generate(chromium, ids):
    layouts = {}
    control = json.loads((STATIC / "face-atlas.json").read_text())["refs"][14]
    handler = partial(StaticFiles, directory=STATIC)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=chromium, args=[
            "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"])
        try:
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for number in dict.fromkeys([15, *ids]):
                name = BODIES[number]
                coords = page.evaluate("args=>measureFace(args)", [name, 1.60 if number in FEMALE else 1.65])
                if not all(0 < x < 8000 and 0 < y < 8000 and abs(z) < 8000 for x,y,z in coords):
                    raise ValueError(f"{name} has invalid landmarks")
                if number == 15:
                    mean = sum(math.dist(a[:2], b[:2]) for a,b in zip(control, coords)) / 4680
                    print(f"Marta mean XY difference from reference: {mean:.2f} px", flush=True)
                    if mean > 8:
                        raise ValueError("Control error exceeds 1% of frame width")
                if number in ids:
                    layouts[number] = coords
                    print(number, name, len(coords), "points", flush=True)
        finally:
            browser.close()
            server.shutdown()
    return layouts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("ids", type=int, nargs="*")
    args = cli.parse_args()
    ids = args.ids or [i for i, name in BODIES.items() if i > 17 and (STATIC / "models" / f"{name}.glb").exists()]
    data = generate(os.environ.get("CHROMIUM") or which("chromium"), ids)
    with args.output.open("x") as stream:
        json.dump(data, stream, separators=(",", ":"))
        stream.write("\n")

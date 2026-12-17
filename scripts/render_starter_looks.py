"""Render the four free looks with Orysa's own GLBs after decode_assets.py."""
import base64
from pathlib import Path
from shutil import which
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import STARTER_LOOKS


def local(route):
    name = Path(urlsplit(route.request.url).path).name
    if name.endswith(".glb"):
        route.fulfill(path=ROOT / "static/models" / name, content_type="model/gltf-binary")
    else:
        route.fulfill(content_type="text/html", body='<canvas width="432" height="540"></canvas>')


def render():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(reduced_motion="reduce")
        page.route("**/*", local)
        for key, look in STARTER_LOOKS.items():
            page.goto("http://localhost/")
            for script in ("avatar3d.js", "face-morphs.js"):
                page.add_script_tag(path=ROOT / "static" / script)
            data = page.evaluate("""async cfg => {
              const canvas = document.querySelector("canvas");
              const viewer = await OrysaAvatar3D.mountAvatar3D(canvas, {...cfg, poster:true});
              await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
              OrysaApplyFaceShape(viewer, cfg);
              const {renderer, scene, camera, group} = viewer;
              scene.traverse(node => { if (node.isPoints) node.visible = false; });
              group.rotation.y = cfg.body === "female" ? -0.13 : -0.35;
              renderer.setPixelRatio(1);
              renderer.setSize(432, 540, false);
              camera.aspect = 432 / 540;
              camera.position.set(0, 1.55, 1.33);
              camera.lookAt(0, cfg.body === 'female' ? 1.34 : 1.44, 0);
              camera.updateProjectionMatrix();
              renderer.render(scene, camera);
              const frame = canvas.toDataURL("image/webp", 0.87).split(",")[1];
              viewer.stop();
              return frame;
            }""", look)
            target = ROOT / "assets-b64/static" / f"starter-{key}.webp.b64"
            target.write_bytes(base64.encodebytes(base64.b64decode(data)))
        browser.close()


if __name__ == "__main__":
    render()

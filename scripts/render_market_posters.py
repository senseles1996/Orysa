"""Render the catalogue's GLBs with the shipped renderer after decode_assets.py."""
import base64
from pathlib import Path
from shutil import which
import sys

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import BASIC_3D_ITEMS, BASIC_3D_FINISH


def local(route):
    if route.request.url.endswith(".glb"):
        route.fulfill(path=ROOT / "static/models" / Path(route.request.url).name,
                      content_type="model/gltf-binary")
    else:
        route.fulfill(content_type="text/html", body='<canvas style="width:192px;height:192px"></canvas>')


def render():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(reduced_motion="reduce")
        page.route("**/*", local)
        for key, _, _, filename, color, rim in BASIC_3D_ITEMS:
            accent, finish = BASIC_3D_FINISH[key]
            page.goto("http://localhost/")
            page.add_script_tag(path=ROOT / "static/avatar3d.js")
            data = page.evaluate("""async opts => {
              const canvas = document.querySelector("canvas");
              canvas.getContext("webgl2", {alpha:true, antialias:true, preserveDrawingBuffer:true});
              const viewer = await OrysaAvatar3D.mountItem3D(canvas, opts);
              await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
              const png = canvas.toDataURL("image/png").split(",")[1];
              viewer.stop();
              return png;
            }""", dict(src="/" + filename, color=color, rim=rim, accent=accent, finish=finish))
            target = ROOT / "assets-b64/static" / f"item-{key}.png.b64"
            target.write_bytes(base64.encodebytes(base64.b64decode(data)))
        browser.close()


if __name__ == "__main__":
    render()

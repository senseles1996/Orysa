"""Render the shipped cloth meshes with Chromium WebGL after decode_assets.py."""
from io import BytesIO
from pathlib import Path
from shutil import which

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [
    ("jacket", "#5a6b8c", "#8b6ff0", "#2e3a52"),
    ("dress", "#c96f8a", "#ff9e7a", "#8e445e"),
]


def local(route):
    for key, *_ in ITEMS:
        name = f"item-{key}.glb"
        if route.request.url.endswith("/" + name):
            route.fulfill(path=ROOT / "static/models" / name, content_type="model/gltf-binary")
            return
    route.fulfill(content_type="text/html", body="""
      <style>body{margin:0;background:#30204b}canvas{width:330px;height:330px}</style>
      <canvas></canvas><canvas></canvas>""")


def frame(page):
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    return Image.open(BytesIO(page.screenshot())).convert("RGB")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 660, "height": 330}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.route("**/*", local)
    page.goto("http://localhost/")
    page.add_script_tag(path=ROOT / "static/avatar3d.js")
    page.evaluate("""async items => {
      await Promise.all(items.map(([key,color,rim,accent],i) =>
        OrysaAvatar3D.mountItem3D(document.querySelectorAll('canvas')[i], {
          src:'/item-'+key+'.glb', finish:'fabric', color, rim, accent, yaw:.24
        })));
    }""", ITEMS)
    front = frame(page)
    # Sample only the central continuous fabric, away from cuffs and necklines.
    # The old renderer had 2–3% abnormally dark samples in these regions.
    for rect in [(124, 105, 195, 226), (460, 105, 520, 240)]:
        red = sorted(front.crop(rect).getchannel("R").tobytes())
        median = red[len(red)//2]
        assert median > 80, "Missing model"
        assert sum(v < median * .72 for v in red) < .015 * len(red), rect
    for x in (55, 385):
        page.mouse.move(x, 150)
        page.mouse.down()
        page.mouse.move(x+205, 150, steps=5)
        page.mouse.up()
    back = frame(page)
    for x in (0, 330):
        rect = (x+100, 95, x+220, 225)
        assert front.crop(rect).tobytes() != back.crop(rect).tobytes()
        assert back.crop(rect).getchannel("R").getextrema()[1] > 80
    assert not errors, errors
    browser.close()

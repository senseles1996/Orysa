"""Run after scripts/decode_assets.py. Test the shipped 3D bundle without a database."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                reduced_motion="reduce")
        page.route("https://orysa.test/", lambda r: r.fulfill(content_type="text/html", body="""
            <body style="height:2200px"><canvas tabindex="0" style="width:260px;height:320px"></canvas>
            <script src="/static/avatar3d.js"></script></body>"""))
        page.route("**/static/avatar3d.js", lambda r: r.fulfill(path=ROOT / "static/avatar3d.js"))
        page.route("**/models/*.glb", lambda r: r.fulfill(
            path=ROOT / "static/models" / Path(r.request.url).name, content_type="model/gltf-binary"))
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("https://orysa.test/")
        page.evaluate("""async () => {
            window.c = document.querySelector("canvas");
            window.viewer = await OrysaAvatar3D.mountAvatar3D(c, {body:'female', hair_style:'long'});
            window.start = viewer.group.rotation.y;
            window.send = (type, x, y, id=1) => c.dispatchEvent(new PointerEvent(type, {
              pointerId:id, isPrimary:id===1, clientX:x, clientY:y, bubbles:true
            }));
        }""")
        page.evaluate("""() => {
            send('pointerdown', 10, 10);
            send('pointermove', 14, 13);
            send('pointermove', 19, 50);
            send('pointermove', 95, 60);
            send('pointerup', 95, 60);
        }""")
        page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        assert page.evaluate("viewer.group.rotation.y === start")
        page.evaluate("""() => {
            send('pointerdown', 10, 10);
            send('pointermove', 30, 10);
            send('pointerdown', 180, 10, 2);
            send('pointermove', 240, 10, 2);
            send('pointerup', 240, 10, 2);
            send('pointermove', 60, 10);
            send('pointercancel', 60, 10);
            send('pointermove', 150, 10);
        }""")
        page.wait_for_function("Math.abs(viewer.group.rotation.y-start-0.6)<1e-6")
        page.mouse.move(120, 180)
        page.mouse.down()
        page.mouse.move(320, 180, steps=3)
        page.mouse.up()
        page.wait_for_function("Math.abs(viewer.group.rotation.y-start-3)<1e-6")
        page.locator("canvas").press("ArrowLeft")
        page.wait_for_function("Math.abs(viewer.group.rotation.y-start-2.65)<1e-6")
        session = page.context.new_cdp_session(page)
        def touch(kind, y):
            session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints":
                         [{"x": 120, "y": y}] if y else []})
        touch("touchStart", 280)
        for y in (260, 220, 160, 100):
            touch("touchMove", y)
        touch("touchEnd", None)
        page.wait_for_function("scrollY > 50")
        assert page.evaluate("Math.abs(viewer.group.rotation.y-start-2.65)<1e-6")
        page.evaluate("viewer.stop()")
        page.goto("https://orysa.test/")
        page.evaluate("""async () => {
            window.item = await OrysaAvatar3D.mountItem3D(document.querySelector('canvas'),
                {src:'/static/models/item-jacket.glb', yaw:0});
        }""")
        canvas = page.locator("canvas")
        before = canvas.screenshot()
        page.mouse.move(100, 160)
        page.mouse.down()
        page.mouse.move(220, 160, steps=4)
        page.mouse.up()
        after = canvas.screenshot()
        assert before != after and canvas.screenshot() == after
        page.evaluate("item.stop()")
        assert not errors, errors
        browser.close()
        print("PASS avatar rotation, cancellation, capture, keyboard and native scroll")


if __name__ == "__main__":
    run()

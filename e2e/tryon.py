"""AR fitting on a temporary server, with generated pixels and Chromium fake media."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_tryon(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "fit_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                has_touch=True, service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        page.add_init_script("""window.FaceDetector = class {
          constructor() { window.detectors = (window.detectors || 0) + 1; }
          async detect(v) {
            window.detectCount = (window.detectCount || 0) + 1;
            const sample = window.samples?.shift();
            if (window.missing && !sample) return [];
            if (sample === "first") return [];
            if (sample === "second") {
              window.afterMiss = document.querySelector("#tryon-status").textContent;
              return [];
            }
            if (sample === "error") {
              window.failedOnce = true;
              throw new Error("temporary camera error");
            }
            const w=v.videoWidth, h=v.videoHeight;
            return [{boundingBox:{x:w*.3,y:h*.25,width:w*.2,height:h*.5}}];
          }
        }""")
        page.goto(url + "/tryon")
        stage = page.locator("#tryon-overlay")
        start, stop = page.locator("#tryon-start"), page.locator("#tryon-stop")
        expect(stop).to_be_hidden()
        for width in (320, 390):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        stage.scroll_into_view_if_needed()
        rect = stage.bounding_box()
        x, y = rect["x"] + rect["width"]/2, rect["y"] + rect["height"]/2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x+40, y-30, steps=4)
        page.mouse.up()
        assert abs(int(page.input_value("#tryon-x")) - 40*720/rect["width"]) <= 1
        assert int(page.input_value("#tryon-y")) < 0
        cdp = page.context.new_cdp_session(page)
        for kind, gap in [("touchStart", 40), ("touchMove", 56), ("touchEnd", 0)]:
            pts = [{"x": x+sign*gap, "y": y, "id": i} for i, sign in enumerate([-1, 1])] if gap else []
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": pts})
        expect(page.locator("#tryon-scale")).to_have_value("140")
        page.click("#tryon-reset")
        assert [page.input_value("#tryon-"+key) for key in ("x","y","yaw","scale")] == ["0","0","0","100"]
        await_frame = "() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))"
        page.evaluate(await_frame)
        source = page.evaluate("""async () => {
          const canvas = document.createElement('canvas');
          canvas.width=120; canvas.height=160;
          const ctx=canvas.getContext('2d');
          ctx.fillStyle='#fff'; ctx.fillRect(0,0,120,160);
          const blob=await new Promise(done=>canvas.toBlob(done));
          return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        upload = page.locator("#tryon-file")
        file = {"name":"local.png","mimeType":"image/png","buffer":bytes(source)}
        split = page.locator("#tryon-compare")
        expect(split).to_be_hidden()
        upload.set_input_files(file)
        expect(split).to_have_value("100")
        expect(page.locator("#tryon-clear")).to_be_visible()
        assert not upload.input_value()
        align = page.locator("#tryon-align")
        roll = page.locator("#tryon-roll")
        align.tap()
        expect(page.locator("#tryon-photo")).to_be_disabled()
        expect(split).to_be_hidden()
        stage.tap(position={"x": 140, "y": 120})
        stage.tap(position={"x": 140, "y": 120})
        expect(page.locator(".tryon-guide")).to_contain_text("Уточніть")
        expect(page.locator(".tryon-guide")).to_be_in_viewport(ratio=.99)
        stage.tap(position={"x": 80, "y": 100})
        expect(roll).to_have_value("18")
        expect(page.locator("#tryon-photo")).to_be_enabled()
        page.evaluate(await_frame)
        aligned = stage.evaluate("c => c.toDataURL()")
        page.locator(".tryon-comparison button").first.tap()
        expect(split).to_have_value("0")
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.getContext('2d').getImageData(0,0,720,960).data.every(v=>v===255)")
        split.press("ArrowRight")
        expect(split).to_have_value("1")
        split.fill("50")
        expect(page.locator(".tryon-divider")).to_be_visible()
        page.evaluate(await_frame)
        assert stage.evaluate("""c => {
          const ctx = c.getContext('2d');
          return ctx.getImageData(0,0,360,960).data.some(v=>v!==255) &&
                 ctx.getImageData(360,0,360,960).data.every(v=>v===255);
        }""")
        handle = page.locator(".tryon-grip").bounding_box()
        x, y = handle["x"] + handle["width"]/2, handle["y"] + handle["height"]/2
        # Move across several rendered frames, settling before lifting the finger.
        for delta in (0, 10, 20, 30, 35, None):
            kind = "touchEnd" if delta is None else "touchMove" if delta else "touchStart"
            page.evaluate(await_frame)
            points = [] if delta is None else [{"x": x + delta, "y": y}]
            cdp.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
        assert 60 <= int(split.input_value()) <= 68
        page.evaluate(await_frame)
        page.locator(".tryon-comparison button").last.tap()
        expect(split).to_have_value("100")
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == aligned
        # Failed replacements preserve the existing local pixels and comparison.
        split.fill("50")
        page.evaluate(await_frame)
        before = stage.evaluate("c => c.toDataURL()")
        page.evaluate("""() => {
          const devices = navigator.mediaDevices;
          window.getMedia = devices.getUserMedia.bind(devices);
          devices.getUserMedia = () => Promise.reject(new DOMException('Denied','NotAllowedError'));
        }""")
        start.click()
        error = page.locator(".tryon-frame #tryon-status")
        expect(error).to_contain_text("Дозвольте")
        page.set_viewport_size({"width":320, "height":730})
        expect(error).to_be_in_viewport(ratio=.99)
        expect(page.locator(".tryon-notice")).to_be_hidden()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":390, "height":844})
        expect(stop).to_be_hidden()
        expect(page.locator("#tryon-photo")).to_be_enabled()
        page.evaluate("() => { navigator.mediaDevices.getUserMedia = window.getMedia; }")
        upload.set_input_files({**file, "buffer": b"invalid"})
        expect(page.locator("#tryon-status")).to_contain_text("Не вдалося відкрити")
        expect(split).to_have_value("50")
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == before
        split.fill("100")
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == aligned
        align.tap()
        stage.tap(position={"x": 95, "y": 100})
        align.tap()
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == aligned
        for kind in ("jacket", "hoodie", "dress"):
            page.click(f'.tryon-choices button[value="{kind}"]')
            expect(align).to_have_text("За плечима")
            expect(roll).to_have_value("0")
            align.tap()
            stage.tap(position={"x":60, "y":110})
            stage.tap(position={"x":160, "y":100})
            expect(roll).to_have_value("-6")
            expect(page.locator("#tryon-photo")).to_be_enabled()
        brush = page.locator("#tryon-brush")
        palette = page.locator(".tryon-palette")
        brush.tap()
        page.evaluate(await_frame)
        unpainted = stage.evaluate("c => c.toDataURL()")
        # Exercise a real touch stream, including an interrupted stroke.
        touch = page.context.new_cdp_session(page)
        rect = stage.bounding_box()
        def finger(event, fraction=None):
            points = [] if fraction is None else [
                {"x":rect["x"] + rect["width"]*fraction, "y":rect["y"] + rect["height"]*.55}]
            touch.send("Input.dispatchTouchEvent", {"type":event, "touchPoints":points})
        loupe = page.locator(".tryon-loupe")
        finger("touchStart", .2)
        expect(loupe).to_be_visible()
        assert loupe.bounding_box()["x"] > rect["x"] + rect["width"]*.2
        finger("touchMove", .8)
        expect(page.locator(".tryon-loupe.left")).to_be_visible()
        finger("touchCancel")
        expect(loupe).to_be_hidden()
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == unpainted
        stage.tap(position={"x":110, "y":150})
        page.evaluate(await_frame)
        painted = stage.evaluate("c => c.toDataURL()")
        assert painted != unpainted
        palette.get_by_role("button", name="Готово").tap()
        page.click('.tryon-choices button[value="sneakers"]')
        expect(brush).to_be_hidden()
        expect(align).to_be_hidden()
        page.click('.tryon-choices button[value="dress"]')
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == painted
        brush.tap()
        palette.get_by_role("button", name="Скасувати мазок").tap()
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == unpainted
        palette.get_by_role("button", name="Готово").tap()
        page.click('.tryon-choices button[value="glasses"]')
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") == aligned
        page.click("#tryon-reset")
        expect(roll).to_have_value("0")
        page.evaluate(await_frame)
        assert stage.evaluate("c => c.toDataURL()") != aligned
        page.click(".tryon-adjust summary")
        expect(page.locator("#tryon-y")).to_be_visible()
        page.locator("#tryon-y").fill("200")
        page.evaluate(await_frame)
        assert stage.evaluate("c=>c.getContext('2d').getImageData(360,554,1,1).data[0] < 100")
        with page.expect_download() as result:
            page.click("#tryon-photo")
        assert result.value.path().read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        roll.fill("-15")
        split.fill("25")
        upload.set_input_files(file)
        expect(align).to_be_visible()
        expect(split).to_have_value("100")
        expect(roll).to_have_value("0")
        page.click("#tryon-clear")
        expect(page.locator("#tryon-photo")).to_be_hidden()
        expect(align).to_be_hidden()
        page.evaluate("""() => {
          const devices = navigator.mediaDevices;
          window.getMedia=devices.getUserMedia.bind(devices);
          devices.getUserMedia=()=>Promise.reject(new DOMException('Denied','NotAllowedError'));
        }""")
        start.click()
        expect(stop).to_be_hidden()
        expect(page.locator("#tryon-status")).not_to_be_empty()
        assert page.evaluate("!window.detectors")
        page.evaluate("() => { navigator.mediaDevices.getUserMedia=window.getMedia; }")
        start.click()
        expect(page.locator("#tryon-photo")).to_be_visible(timeout=12000)
        expect(page.locator("#tryon-status")).to_contain_text("відстежується")
        assert page.evaluate("window.detectors === 1")
        status = page.locator("#tryon-status")
        page.evaluate("window.missing = true; window.samples = ['first', 'second']")
        expect(status).to_contain_text("вручну")
        assert page.evaluate("window.afterMiss.includes('відстежується')")
        page.evaluate("window.missing = false; window.samples = ['error']")
        expect(status).to_contain_text("відстежується")
        assert page.evaluate("window.failedOnce")
        expect(split).to_be_hidden()
        page.evaluate(await_frame)
        page.click('.tryon-choices button[value="sneakers"]')
        expect(page.locator("#tryon-status")).to_contain_text("вручну")
        detections = page.evaluate("window.detectCount")
        page.wait_for_timeout(450)
        assert page.evaluate("window.detectCount") == detections
        page.click('.tryon-choices button[value="glasses"]')
        expect(page.locator("#tryon-status")).to_contain_text("відстежується")
        assert page.evaluate("window.detectCount") > detections
        page.evaluate("window.track=document.querySelector('video#tryon-video').srcObject.getVideoTracks()[0]")
        upload.set_input_files(file)
        expect(page.locator("#tryon-clear")).to_be_visible()
        assert page.evaluate("track.readyState==='ended'")
        page.evaluate("""() => { navigator.mediaDevices.getUserMedia = () =>
          new Promise(resolve => window.finish = resolve); }""")
        start.click()
        expect(stop).to_have_text("Скасувати")
        stop.click()
        page.evaluate("""async () => {
          const media = await getMedia({video:true,audio:false});
          window.late = media.getVideoTracks()[0];
          finish(media);
        }""")
        assert page.evaluate("late.readyState==='ended'")
        expect(page.locator("#tryon-photo")).to_be_visible()
        expect(split).to_be_visible()
        page.evaluate("() => { navigator.mediaDevices.getUserMedia = window.getMedia; }")
        start.click()
        expect(split).to_be_hidden()
        expect(stop).to_have_text("Вимкнути камеру")
        expect(page.locator("#tryon-photo")).to_be_visible()
        page.evaluate("""() => {
          window.active = document.querySelector('#tryon-video').srcObject.getVideoTracks()[0];
          window.dispatchEvent(new Event('pagehide'));
          document.documentElement.dataset.theme='light';
        }""")
        assert page.evaluate("active.readyState==='ended'")
        expect(stop).to_be_hidden()
        expect(start).to_be_visible()
        assert not errors and not writes, (errors, writes)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_tryon(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

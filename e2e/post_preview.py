"""Check local feed/group attachments against a temporary Orysa instance."""
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(tmp, port):
    clip = tmp / "sample.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=12:duration=4", "-c:v", "libx264",
                    "-threads", "1", str(clip)], check=True)
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "preview_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    user.post_json("/groups", {"name": "Студія образів", "slug": "looks"})
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
        errors, posts = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: posts.append(r) if r.method == "POST" else None)
        page.add_init_script("""Object.defineProperty(navigator,'connection',{value:{saveData:true}});
          window.released = [];
          const release = URL.revokeObjectURL.bind(URL);
          URL.revokeObjectURL = url => { released.push(url); release(url); };""")
        def open_post():
            page.locator(".fluid-plus").click()
            page.locator('#fluid-create [data-create="post"]').click()

        for path in ("/", "/groups/looks"):
            page.goto(url + path)
            if path == "/":
                open_post()
            form = page.locator(".composer-form")
            upload = form.locator('input[name="image"]')
            text = form.locator('textarea[name="body"]')
            text.fill("Мій перший образ")
            box = form.locator(".attachment-preview")
            upload.set_input_files(clip)
            video = box.locator("video")
            expect(video).to_have_js_property("duration", 4)
            assert video.evaluate("v => v.paused && v.controls && v.playsInline")
            source = video.evaluate("v => v.src")
            if path == "/":
                expect(form.locator('[name=image_alt]')).to_be_hidden()
                assert page.locator(".composer").evaluate("e=>parseFloat(getComputedStyle(e).borderRadius)<40")
                video.evaluate("async v => {v.muted = true; await v.play()}")
                page.locator(".composer-open").click()
                expect(video).to_have_js_property("paused", True)
                open_post()
            upload.set_input_files({"name": "x"*125+".png", "mimeType": "image/png",
                                    "buffer": (ROOT / "static/icon-192.png").read_bytes()})
            expect(box.locator("img")).to_have_js_property("naturalWidth", 192)
            if path == "/":
                expect(form.locator('[name=image_alt]')).to_be_visible()
                expect(form.locator('[name=image_alt]')).to_be_enabled()
            assert page.evaluate("url=>released.includes(url)", source)
            for width in (320, 390, 768):
                page.set_viewport_size({"width":width, "height":844})
                assert box.evaluate("b=>b.getBoundingClientRect().right <= innerWidth")
            page.set_viewport_size({"width":390, "height":844})
            upload.set_input_files({"name":"large.png", "mimeType":"image/png",
                                    "buffer": bytes(5*1024*1024+1)})
            expect(box.locator("small")).to_contain_text("5 МБ")
            assert not form.evaluate("f=>f.checkValidity()")
            box.locator("button").click()
            expect(box).to_be_hidden()
            expect(text).to_have_value("Мій перший образ")
            assert form.evaluate("f=>f.checkValidity() && !f.elements.image.files.length")
            upload.set_input_files({"name":"empty.png", "mimeType":"image/png", "buffer":b""})
            assert not form.evaluate("f=>f.checkValidity()")
            upload.set_input_files(clip)
            assert form.evaluate("f=>f.checkValidity()")
            form.evaluate("f=>f.reset()")
            expect(box).to_be_hidden()
            if path == "/":
                expect(form.locator('[name=image_alt]')).to_be_hidden()
                expect(form.locator('[name=image_alt]')).to_be_disabled()
            assert not posts, posts
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(tmp / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(tmp, server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""Verify wardrobe captures open a local story draft and restore the editor."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_story(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "camera_3d", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/avatar", wait_until="domcontentloaded", timeout=90000)
        buttons = page.locator(".wardrobe-camera button")
        expect(buttons).to_have_count(4, timeout=120000)
        posts = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
        capture = page.locator("#look-story")
        dialog = page.locator(".story-review")
        image = dialog.locator("img")
        for width in (320, 390, 640, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width": 390, "height": 844})
        for level in (1, 2):
            page.locator(".studio-zoom").click()
            buttons.nth(level - 1).click()
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            before = page.evaluate("[editorViewer.renderer.domElement.width, editorViewer.renderer.domElement.height, editorViewer.camera.position.z, JSON.stringify(editorConfig)]")
            capture.click()
            expect(dialog).to_be_visible(timeout=20000)
            expect(image).to_have_js_property("naturalWidth", 900)
            assert page.evaluate("[editorViewer.renderer.domElement.width, editorViewer.renderer.domElement.height, editorViewer.camera.position.z, JSON.stringify(editorConfig)]") == before
            if level == 1:
                page.keyboard.press("Escape")
                expect(dialog).to_be_hidden()
                expect(capture).to_be_focused()
        assert not posts, posts
        dialog.locator("textarea").fill("Новий образ")
        dialog.locator("select").select_option("close")
        dialog.locator("button[type=submit]").click()
        page.wait_for_url(url + "/stories/camera_3d")
        expect(page.locator(".story-card img")).to_have_js_property("naturalWidth", 900)
        expect(page.locator(".story-card")).to_contain_text("Новий образ")
        assert posts == [url + "/stories"], posts
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_story(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

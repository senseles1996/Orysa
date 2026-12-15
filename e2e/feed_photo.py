"""Check full-frame photo viewing against a temporary Orysa instance."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(tmp, port):
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "preview_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    assert user.post_multipart("/posts", fields={"body": "Фото", "image_alt": "Orysa"},
                               file_field="image", filename="logo.png",
                               file_bytes=(ROOT / "static/icon-192.png").read_bytes())[0] == 201
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", has_touch=True)
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/")
        photo = page.locator("article.post > img.post-image").first
        photo.evaluate("p=>p.scrollIntoView({block:'center',behavior:'instant'})")
        before = page.evaluate("scrollY")
        viewer = page.locator(".post-viewer")
        photo.tap()
        expect(viewer.locator("img")).to_have_js_property("naturalWidth", 192)
        expect(viewer.locator("img")).to_have_attribute("alt", "Orysa")
        expect(viewer.locator("img")).to_have_js_property("clientWidth", 390)
        page.keyboard.press("Escape")
        expect(viewer).to_have_count(0)
        expect(photo).to_be_focused()
        assert abs(page.evaluate("scrollY") - before) < 2
        photo.press("Enter")
        viewer.locator("button").click()
        expect(viewer).to_have_count(0)
        for motion in ("reduce", "no-preference"):
            page.emulate_media(reduced_motion=motion)
            photo.press("Space")
            expect(viewer).to_be_visible()
            touch = page.context.new_cdp_session(page)
            for distance in (45, 160):
                for kind, offset in (("touchStart", 0), ("touchMove", distance), ("touchEnd", None)):
                    points = [] if offset is None else [{"x":195,"y":420+offset}]
                    touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
                if distance == 45:
                    expect(viewer).to_be_visible()
            expect(viewer).to_have_count(0)
            touch.detach()
            assert abs(page.evaluate("scrollY") - before) < 2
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

"""Private photo navigation with two accounts and a real Chromium touchscreen."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def exercise(port):
    base = f"http://127.0.0.1:{port}"
    receiver, sender = (register(port, name) for name in ("photo_me", "photo_friend"))
    path = "/messages/photo_me"

    def send(name):
        code, _, body = sender.post_multipart(path + "/attach", file_field="file", filename=name,
                                               file_bytes=(ROOT / "static" / name).read_bytes(),
                                               file_type="image/webp")
        assert code == 201, body
        return json.loads(body)["id"]

    first = send("chat-world.webp")
    for i in range(18):
        assert sender.post_json(path, {"body": str(i)})[0] == 201
    second = send("miso-aurora.webp")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(is_mobile=True, has_touch=True, viewport={"width": 390, "height": 780},
                                locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in receiver.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/messages/photo_friend")
        a = page.locator(f"#msg-{first} .chat-photo")
        b = page.locator(f"#msg-{second} .chat-photo")
        viewer = page.locator(".chat-photo-viewer")
        counter = viewer.locator(".viewer-counter")
        zoom = viewer.locator(".photo-zoom")
        photo = viewer.locator("img")

        # A double tap in the conversation is a reaction, not a zoom.
        b.tap()
        b.tap()
        expect(page.locator(f"#msg-{second} .reaction-chip")).to_be_visible()
        expect(viewer).to_have_count(0)
        b.tap()
        expect(counter).to_have_text("2 / 2")
        expect(zoom).to_be_enabled()
        expect(photo).to_have_attribute("alt", "miso-aurora.webp")
        expect(viewer.locator(".photo-from strong")).to_have_text("photo_friend")
        stage = viewer.locator(".photo-stage")
        stage.tap()
        stage.tap()
        expect(zoom).to_have_text("250%")

        session = page.context.new_cdp_session(page)

        def touch(kind, *xs):
            session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [
                {"id": i + 1, "x": x, "y": 380} for i, x in enumerate(xs)]})

        def swipe():
            touch("touchStart", 270)
            touch("touchMove", 200)
            touch("touchMove", 115)
            touch("touchEnd")

        swipe()
        expect(counter).to_have_text("2 / 2")
        assert photo.bounding_box()["x"] < -300
        zoom.tap()
        expect(zoom).to_have_text("100%")
        touch("touchStart", 140, 250)
        touch("touchMove", 100, 290)
        touch("touchMove", 85, 305)
        touch("touchEnd")
        expect(zoom).to_have_text("200%")
        page.keyboard.press("0")
        swipe()
        expect(counter).to_have_text("1 / 2")
        expect(photo).to_have_attribute("alt", "chat-world.webp")
        expect(zoom).to_be_enabled()
        page.keyboard.press("+")
        expect(zoom).to_have_text("150%")
        page.set_viewport_size({"width": 640, "height": 320})
        expect(zoom).to_have_text("100%")
        page.set_viewport_size({"width": 320, "height": 640})
        expect(viewer.locator(".viewer-next")).to_be_in_viewport(ratio=1)
        expect(viewer.locator(".viewer-prev")).to_be_in_viewport(ratio=1)
        viewer.locator(".photo-jump").tap()
        expect(viewer).to_have_count(0)
        expect(a).to_be_focused()
        expect(a).to_be_in_viewport()

        a.press("Enter")
        expect(counter).to_have_text("1 / 2")
        page.keyboard.press("ArrowRight")
        expect(photo).to_have_attribute("alt", "miso-aurora.webp")
        page.keyboard.press("Escape")
        expect(viewer).to_have_count(0)
        expect(a).to_be_focused()
        a.press("Enter")
        expect(viewer).to_be_visible()
        assert sender.post_json(path + f"/{first}/delete", {})[0] == 200
        expect(viewer).to_have_count(0)
        b.press("Enter")
        expect(counter).to_have_text("1 / 1")
        expect(viewer.locator(".viewer-next")).to_be_hidden()
        assert sender.post_json("/users/photo_me/block", {})[0] == 200
        expect(viewer).to_have_count(0, timeout=12000)
        expect(b).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            exercise(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

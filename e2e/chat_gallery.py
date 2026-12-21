"""Preview and hide personal attachments, restore visibility and return to a message."""
import io
import json
import sqlite3
from pathlib import Path
from shutil import which
import tempfile
import threading
import wave

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def run(port, database):
    base = f"http://127.0.0.1:{port}"
    me, friend = (register(port, name) for name in ("gallery_me", "gallery_friend"))
    thread = "/messages/gallery_friend"
    destination = "/messages/gallery_me"
    for client, name in [(me, "gallery_friend"), (friend, "gallery_me")]:
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200

    def attach(name, mime, data):
        status, _, body = friend.post_multipart(
            destination + "/attach", file_field="file", filename=name, file_type=mime, file_bytes=data)
        assert status == 201, body
        return json.loads(body)["id"]

    photo = (ROOT / "static/miso-aurora.webp").read_bytes()
    photos = [attach(f"{i}.webp", "image/webp", photo) for i in range(26)]
    file_id = attach("plan.txt", "text/plain", b"Draft")
    raw = io.BytesIO()
    with wave.open(raw, "wb") as sound:
        sound.setparams((1, 2, 8000, 0, "NONE", ""))
        sound.writeframes(bytes(8000 * 2 * 2))
    assert friend.post_multipart(destination + "/voice", fields={"seconds": "2"}, file_field="voice",
                                 filename="note.wav", file_type="audio/wav", file_bytes=raw.getvalue())[0] == 201
    for i in range(105):
        assert friend.post_json(destination, {"body": str(i)})[0] == 201

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 320, "height": 650}, locale="uk-UA",
                                is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in me.cookies.items()])
        page.set_default_timeout(10000)
        errors, loads = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: loads.append(req.url))
        page.goto(base + thread)
        gallery = page.locator("dialog.chat-gallery")
        panel = gallery.locator(".gallery-panel")
        rows = gallery.locator(".gallery-item")
        page.locator("#reply-box").fill("Ще пишу")
        page.locator(".chat-more").tap()
        assert not any(thread + "/media?" in url for url in loads)
        page.locator(".gallery-open").tap()
        expect(rows).to_have_count(24)
        assert panel.evaluate("p => p.scrollWidth <= p.clientWidth")
        viewer = page.locator("dialog.chat-photo-viewer")
        confirm = page.locator("dialog.gallery-confirm")
        counter = viewer.locator(".viewer-counter")
        rows.first.tap()
        expect(counter).to_have_text("1 / 24")
        viewer.locator(".gallery-visibility").tap()
        confirm.locator(".gallery-cancel").tap()
        expect(rows).to_have_count(24)
        # Swipe from the first photo, then hide the new selection.
        touch = page.context.new_cdp_session(page)
        for event, x in (("touchStart", 260), ("touchMove", 190), ("touchMove", 95), ("touchEnd", 0)):
            touch.send("Input.dispatchTouchEvent", {"type": event, "touchPoints":
                       [{"id": 1, "x": x, "y": 330}] if x else []})
        expect(counter).to_have_text("2 / 24")
        viewer.locator(".gallery-visibility").tap()
        confirm.locator(".gallery-accept").tap()
        expect(viewer).to_have_count(0)
        expect(rows).to_have_count(23)
        gallery.locator('[data-kind="hidden"]').tap()
        expect(rows).to_have_count(1)
        expect(rows.first).to_have_attribute("data-id", str(photos[-2]))
        gallery.locator(".gallery-visibility").tap()
        confirm.locator(".gallery-accept").tap()
        expect(rows).to_have_count(0)
        gallery.locator('[data-kind="voice"]').tap()
        expect(rows).to_have_count(1)
        expect(rows.first).to_contain_text("0:02")
        gallery.locator('[data-kind="files"]').tap()
        expect(rows.first).to_contain_text("plan.txt")
        gallery.locator(".gallery-visibility").tap()
        confirm.locator(".gallery-accept").tap()
        expect(rows).to_have_count(0)
        gallery.locator('[data-kind="hidden"]').tap()
        expect(rows.first).to_contain_text("plan.txt")
        expect(rows.first).to_have_attribute("href", f"{thread}?around={file_id}#msg-{file_id}")
        gallery.locator(".gallery-visibility").tap()
        confirm.locator(".gallery-accept").tap()
        expect(rows).to_have_count(0)
        gallery.locator('[data-kind="video"]').tap()
        expect(gallery.locator(".gallery-status")).to_contain_text("відеоповідомлення")
        assert not any("/voice/" in url or url.endswith(f"/attach/{file_id}") for url in loads)
        gallery.locator('[data-kind="photos"]').tap()
        gallery.locator(".gallery-more").tap()
        expect(rows).to_have_count(26)
        rows.last.scroll_into_view_if_needed()
        scroll = panel.evaluate("p => p.scrollTop")
        assert scroll > 0
        status, _, sent = friend.post_json(destination, {"body": "Нове під час перегляду"})
        assert status == 201
        incoming = json.loads(sent)["id"]

        def is_read():
            with sqlite3.connect(database) as db:
                return db.execute("SELECT read_at FROM messages WHERE id=?", (incoming,)).fetchone()[0] is not None

        page.evaluate("dispatchEvent(new Event('orysa:message'))")
        page.wait_for_timeout(200)
        assert not is_read()
        rows.last.tap()
        expect(counter).to_have_text("26 / 26")
        viewer.locator(".photo-jump").tap()
        page.wait_for_url(f"{base}{thread}?around={photos[0]}#msg-{photos[0]}")
        expect(page.locator(f"#msg-{photos[0]} .chat-photo")).to_be_visible()
        expect(page.locator(".history-focus")).to_be_in_viewport()
        expect(page.locator(".history-back")).to_contain_text("До медіа")
        assert not is_read()
        page.locator(".history-back").tap()
        expect(rows).to_have_count(26)
        expect(rows.last).to_be_in_viewport()
        assert abs(panel.evaluate("p => p.scrollTop") - scroll) < 3
        assert not is_read()
        page.keyboard.press("Escape")
        expect(gallery).to_be_hidden()
        expect(page.locator("#reply-box")).to_have_value("Ще пишу")
        for _ in range(60):
            if is_read():
                break
            page.wait_for_timeout(100)
        assert is_read()
        expect(page.locator(f"#msg-{incoming}")).to_have_count(1)

        page.locator(".chat-more").tap()
        page.locator(".gallery-open").tap()
        expect(rows).to_have_count(24)
        rows.first.tap()
        expect(viewer).to_be_visible()
        assert friend.post_json(f"{destination}/{photos[-1]}/delete", {})[0] == 200
        expect(viewer).to_have_count(0, timeout=12000)
        expect(rows).to_have_count(23, timeout=12000)
        assert friend.post_json("/users/gallery_me/block", {})[0] == 200
        expect(gallery).to_be_hidden(timeout=12000)
        expect(rows).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port, str(Path(tmp) / "chat.db"))
        finally:
            server.shutdown()
            server.server_close()

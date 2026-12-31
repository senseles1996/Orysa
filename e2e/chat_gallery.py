"""Preview and hide personal attachments, restore visibility and return to a message."""
import io
import json
import sqlite3
import subprocess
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


def test_video_gallery(port):
    """Send a real MP4 to a disposable account and browse its authenticated range URL."""
    base = f"http://127.0.0.1:{port}"
    owner, peer = (register(port, name) for name in ("reel_owner", "reel_peer"))
    thread = "/messages/reel_peer"
    destination = "/messages/reel_owner"
    clip = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-loop", "1", "-framerate", "12",
        "-i", str(ROOT / "static/miso-aurora.webp"), "-f", "lavfi", "-i", "sine=frequency=260",
        "-vf", "scale=320:320:force_original_aspect_ratio=increase,crop=320:320,format=yuv420p",
        "-c:v", "libx264", "-threads", "2", "-c:a", "aac", "-t", "8",
        "-movflags", "frag_keyframe+empty_moov", "-f", "mp4", "pipe:1"])
    ids = []
    for _ in range(2):
        status, _, body = peer.post_multipart(destination + "/attach", fields={"circle":"1"},
            file_field="file", filename="circle.mp4", file_type="video/mp4", file_bytes=clip)
        assert status == 201, body
        ids.append(json.loads(body)["id"])
    with sync_playwright() as pw:
        # Use the same H.264/AAC-capable browser as the delivery check.
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 320, "height": 650}, locale="uk-UA", is_mobile=True,
                                has_touch=True, reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        def overlapping_page(route):
            result = route.fetch()
            payload = result.json()
            if payload["items"]:
                payload["items"].append(payload["items"][0])
            route.fulfill(response=result, json=payload)

        page.route("**/messages/*/media?kind=video*", overlapping_page)
        page.goto(base + thread)
        page.locator("#reply-box").fill("Чернетка")
        page.locator(".chat-more").tap()
        page.locator(".gallery-open").tap()
        page.locator("#gallery-video").tap()
        rows = page.locator(".gallery-item.is-circle")
        expect(rows).to_have_count(2)
        expect(rows.first).to_contain_text("0:08")
        assert rows.evaluate_all("""items => {
          const [first,second] = items.map(el => el.getBoundingClientRect());
          return first.width >= 90 && first.right <= second.left &&
            Math.abs(first.top - second.top) < 2 && Math.abs(first.height-first.width) < 2;
        }""")
        rows.first.tap()
        viewer = page.locator("dialog.gallery-circle")
        video = viewer.locator("video")
        seek = viewer.locator("input")
        expect(seek).to_be_enabled()
        expect(viewer.locator(".circle-disc")).to_have_class("circle-disc playing")
        assert video.evaluate("v => !v.paused && v.videoWidth > 0")
        viewer.locator(".circle-play").tap()
        assert video.evaluate("v => v.paused")
        seek.fill("500")
        assert video.evaluate("v=>Math.abs(v.currentTime - v.duration/2)<.25")
        viewer.locator(".circle-sound").tap()
        assert video.evaluate("v => v.muted")
        for width, height in ((320, 650), (390, 844), (568, 320)):
            page.set_viewport_size({"width": width, "height": height})
            expect(viewer.locator(".circle-jump")).to_be_in_viewport(ratio=1)
            assert viewer.evaluate("d=>d.scrollWidth<=d.clientWidth && d.scrollHeight<=d.clientHeight+1")
        page.set_viewport_size({"width": 390, "height": 844})
        viewer.locator(".circle-next").tap()
        expect(video).to_have_attribute("src", f"/attach/{ids[0]}")
        expect(viewer.locator(".circle-next")).to_be_disabled()
        viewer.locator(".gallery-visibility").tap()
        assert video.evaluate("v => v.paused")
        page.locator(".gallery-accept").tap()
        expect(viewer).to_have_count(0)
        expect(rows).to_have_count(1)
        page.locator("#gallery-hidden").tap()
        expect(rows.first).to_have_attribute("data-id", str(ids[0]))
        expect(rows.locator("video")).to_have_count(0)
        rows.first.tap()
        expect(seek).to_be_enabled()
        viewer.locator(".gallery-visibility").tap()
        page.locator(".gallery-accept").tap()
        expect(rows).to_have_count(0)
        page.locator("#gallery-video").tap()
        expect(rows).to_have_count(2)
        rows.last.tap()
        viewer.locator(".circle-jump").tap()
        page.wait_for_url(f"{base}{thread}?around={ids[0]}#msg-{ids[0]}")
        expect(page.locator(".history-focus")).to_be_in_viewport()
        page.locator(".history-back").tap()
        expect(rows).to_have_count(2)
        rows.first.tap()
        expect(seek).to_be_enabled()
        assert peer.post_json(f"{destination}/{ids[-1]}/delete", {})[0] == 200
        expect(viewer).to_have_count(0, timeout=12000)
        expect(rows).to_have_count(1)
        page.locator(".gallery-close").tap()
        expect(page.locator("#reply-box")).to_have_value("Чернетка")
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
            test_video_gallery(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

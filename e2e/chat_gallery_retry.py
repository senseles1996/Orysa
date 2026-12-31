"""Retry a failed return to an older attachment without losing its gallery position."""
import base64
import json
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app

# Small local test image: no remote file or copyrighted media is fetched.
PHOTO = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII="
)


def check(port):
    base = f"http://127.0.0.1:{port}"
    reader = register(port, "retry_reader")
    sender = register(port, "retry_sender")
    thread = "/messages/retry_sender"
    destination = "/messages/retry_reader"
    ids = []
    for n in range(26):
        status, _, result = sender.post_multipart(
            destination + "/attach", file_field="file", filename=f"sample-{n}.png",
            file_type="image/png", file_bytes=PHOTO)
        assert status == 201, result
        ids.append(json.loads(result)["id"])

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 320, "height": 640}, locale="uk-UA",
                                is_mobile=True, has_touch=True, reduced_motion="reduce",
                                service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in reader.cookies.items()])
        page.set_default_timeout(9000)
        errors, writes = [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
        page.goto(base + thread)
        page.locator("#reply-box").fill("Я ще пишу")
        page.locator(".chat-more").tap()
        page.locator(".gallery-open").tap()

        gallery = page.locator("dialog.chat-gallery")
        panel = gallery.locator(".gallery-panel")
        rows = gallery.locator(".gallery-item")
        more = gallery.locator(".gallery-more")
        status = gallery.locator(".gallery-status")
        selected = gallery.locator(f'.gallery-item[data-id="{ids[0]}"]')
        viewer = page.locator("dialog.chat-photo-viewer")
        expect(rows).to_have_count(24)
        more.tap()
        expect(rows).to_have_count(26)
        rows.last.scroll_into_view_if_needed()
        scroll = panel.evaluate("el => el.scrollTop")
        assert scroll > 0
        rows.last.tap()
        expect(viewer.locator(".viewer-counter")).to_have_text("26 / 26")
        viewer.locator(".photo-jump").tap()
        page.wait_for_url(f"{base}{thread}?around={ids[0]}#msg-{ids[0]}")

        # Fail the first restoration request and the next page once each.
        # Retry must resume the same restoration, rather than become an ordinary
        # first-page load with a hidden original attachment.
        blocked = {"first", "next"}
        attempts = []

        def transient(route):
            params = parse_qs(urlsplit(route.request.url).query)
            key = "next" if "before" in params else "first"
            attempts.append(key)
            if key in blocked:
                blocked.remove(key)
                route.fulfill(status=503, body="temporary failure")
            else:
                route.continue_()

        # One unrelated image in the conversation may still be loading.
        # The gallery must be usable before the document's load event.
        slow = []
        page.route("**/static/slow-gallery-test.png", lambda route: slow.append(route))
        page.add_init_script("""if (location.search.includes('gallery=1')) {
            document.addEventListener("DOMContentLoaded", () => {
                const img = new Image();
                img.hidden = true;
                img.src = '/static/slow-gallery-test.png';
                document.body.append(img);
            });
        }""")
        page.route("**/messages/retry_sender/media?kind=photos*", transient)
        page.locator(".history-back").tap()
        expect(status).to_contain_text("Не вдалося")
        assert slow and page.evaluate("document.readyState") != "complete"
        slow.pop().fulfill(content_type="image/png", body=PHOTO)
        page.unroute("**/static/slow-gallery-test.png")
        expect(rows).to_have_count(0)
        expect(more).to_have_text("Повторити")
        more.tap()
        expect(rows).to_have_count(24)
        expect(status).to_contain_text("Не вдалося")
        expect(more).to_have_text("Повторити")
        more.tap()
        expect(rows).to_have_count(26)
        expect(selected).to_be_in_viewport()
        expect(selected).to_be_focused()
        assert abs(panel.evaluate("el => el.scrollTop") - scroll) < 3
        assert attempts == ["first", "first", "next", "next"], attempts

        # A deliberately selected different tab supersedes a pending return.
        selected.tap()
        viewer.locator(".photo-jump").tap()
        page.wait_for_url(f"{base}{thread}?around={ids[0]}#msg-{ids[0]}")
        blocked.add("first")
        page.locator(".history-back").tap()
        expect(status).to_contain_text("Не вдалося")
        gallery.locator("#gallery-files").tap()
        expect(status).to_contain_text("файли")
        gallery.locator("#gallery-photos").tap()
        expect(rows).to_have_count(24)
        expect(more).to_have_text("Показати ще")
        expect(more).to_be_enabled()
        expect(selected).to_have_count(0)
        page.keyboard.press("Escape")
        expect(gallery).to_be_hidden()
        expect(page.locator("#reply-box")).to_have_value("Я ще пишу")
        # Filling the draft may send typing status, but never mutate the
        # gallery or submit the draft.
        assert not errors and all(urlsplit(url).path == thread + "/typing" for url in writes), (errors, writes)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"),
                                        str(Path(tmp) / "media"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            print("Gallery retry restores attachment, page count, scroll, focus and draft")
        finally:
            server.shutdown()
            server.server_close()

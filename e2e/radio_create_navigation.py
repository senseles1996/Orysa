"""A create shortcut must not interrupt an already playing private radio."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from radio_navigation import observe, uninterrupted
from radio_stations import STATIONS


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "create_listener")
    register(port, "create_friend")
    assert owner.post_json("/users/create_friend/follow")[0] == 200
    mp3 = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=frequency=330:duration=30", "-f", "mp3", "pipe:1"])
    sources = {data["stream"]: key for key, data in STATIONS.items()}
    streams, errors, writes = [], [], []
    with sync_playwright() as pw, patch("radio_directory.directory"), \
            patch("radio_directory.now_playing", return_value={"title": "Local fixture"}):
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, locale="uk-UA", reduced_motion="reduce",
                                service_workers="block")
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: writes.append(req.url) if req.method == "POST" and
                req.url in [base + "/posts", base + "/stories", base + "/live/start"] else None)

        def intercept(route):
            req = route.request
            if req.url.startswith(base + "/"):
                return route.continue_()
            if req.url in sources:
                assert "referer" not in req.headers and "cookie" not in req.headers
                streams.append(sources[req.url])
                return route.fulfill(content_type="audio/mpeg", body=mp3)
            return route.abort()

        page.context.route("**/*", intercept)
        page.goto(base + "/messages/create_friend")
        page.locator(".chat-more").tap()
        page.locator(".radio-shortcut").tap()
        page.locator(".radio-toggle").tap()
        page.locator(".radio-titlebar button").last.tap()
        observe(page)
        assert len(streams) == 1, streams
        expected = streams[:]
        page.locator(".chat-back").tap()
        expect(page.locator(".chat-inbox")).to_be_visible()
        page.locator('.bottom-nav a[href="/search"]').tap()
        page.wait_for_url(base + "/search")
        expect(page.locator(".fluid-plus")).to_be_visible()
        uninterrupted(page, streams, expected)
        page.locator(".fluid-plus").tap()
        page.locator('#fluid-create [data-create="post"]').tap()
        expect(page.locator(".feed-actions details.composer[open]")).to_be_visible()
        page.wait_for_url(base + "/")
        expect(page.locator(".feed-actions textarea[name=body]")).to_be_focused()
        uninterrupted(page, streams, expected)
        page.go_back()
        page.wait_for_url(base + "/search")
        expect(page.locator('.bottom-nav a[href="/search"][aria-current]')).to_be_visible()
        uninterrupted(page, streams, expected)
        assert not writes and not errors, (writes, errors)
        browser.close()
    print("Create post transition keeps original decoder and Back history", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "radio.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""Co-watch a synthetic video on two phones. No upstream requests."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    alice, bob = [register(port, name) for name in ("watch_alice", "watch_bob")]
    for user, peer in ((alice, "watch_bob"), (bob, "watch_alice")):
        assert user.post_json(f"/users/{peer}/follow", {})[0] == 200
    source = "https://media.example.com/demo.webm?quality=720"
    unavailable = "https://media.example.com/gone.mp4"
    video = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                     "color=c=blue:s=160x90:r=10:d=15", "-c:v", "libvpx",
                                     "-an", "-f", "webm", "pipe:1"])
    errors, requests = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])

        def phone(user, peer, width):
            page = browser.new_page(viewport={"width": width, "height": 690}, is_mobile=True, has_touch=True,
                                    locale="uk-UA", reduced_motion="reduce", service_workers="block")
            page.set_default_timeout(10000)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])

            def intercept(route):
                req = route.request
                if req.url.startswith(base + "/"):
                    return route.continue_()
                if req.url not in (source, unavailable) or req.resource_type != "media":
                    errors.append(req.url)
                    return route.abort()
                requests.append((user, req.url))
                assert req.frame.url == base + "/watch/direct-player"
                assert "referer" not in req.headers and "cookie" not in req.headers
                if req.url == unavailable:
                    return route.fulfill(status=404)
                return route.fulfill(content_type="video/webm", body=video)

            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.route("**/*", intercept)
            page.goto(base + "/messages/" + peer)
            return page

        a = phone(alice, "watch_bob", 320)
        a.evaluate('document.addEventListener("orysa:resolve", () => window.resolved = true)')
        a.locator(".chat-more").tap()
        a.locator(".together-open:visible").tap()
        hub = a.locator("dialog.together-hub")
        assert hub.evaluate("n => n.scrollWidth <= n.clientWidth + 1")
        hub.locator('[data-activity="resolve"]').tap()
        expect(hub).not_to_be_visible()
        assert a.evaluate("window.resolved")
        expect(a.locator("dialog.resolve-sheet")).to_be_visible()
        a.reload()
        a.locator(".chat-more").tap()
        a.locator(".together-open:visible").tap()
        hub.locator('[data-activity="link"]').tap()
        url = hub.locator(".together-url")
        for invalid in ("https://127.0.0.1/film.mp4", source + "&signature=1", "https://nas.local/film.mov"):
            url.fill(invalid)
            hub.locator(".pair-preview").tap()
            expect(hub.locator(".pair-warning")).to_be_visible()
            expect(hub.locator("iframe")).to_have_count(0)
        assert not requests
        social = "https://www.instagram.com/reel/AbC123/?igsh=share"
        url.fill("Дивись " + social + " 👀")
        expect(hub.locator(".pair-preview")).to_be_hidden()
        expect(hub.locator("a.pair-external")).to_have_attribute("href", social)
        expect(hub.locator("iframe")).to_have_count(0)
        assert not requests
        url.fill(unavailable)
        hub.locator(".pair-preview").tap()
        expect(hub.locator("a.pair-external")).to_have_attribute("href", unavailable)
        expect(hub.locator(".pair-preview")).to_be_visible()
        url.fill("Дивись " + source + " 👀")
        expect(hub.locator("a.pair-external")).to_have_count(0)
        hub.locator(".pair-preview").tap()
        expect(hub.frame_locator(".together-direct").locator("video")).to_have_attribute("src", source)
        expect(hub.frame_locator(".together-direct").locator("video")).to_have_attribute(
            "aria-label", hub.locator(".together-direct").get_attribute("title"))
        assert hub.evaluate("n => n.scrollWidth <= n.clientWidth + 1")
        hub.locator(".together-invite").tap()
        expect(hub).not_to_be_visible()
        expect(a.locator(".pair-mount .together-direct")).to_be_visible()
        b = phone(bob, "watch_alice", 390)
        b.locator(".together-join").tap()
        expect(b.locator(".pair-source")).to_contain_text("media.example.com")
        expect(b.locator(".together-direct")).to_have_count(0)
        assert not any(user is bob for user, _ in requests)
        b.locator(".together-hub .pair-primary").tap()
        for page in (a, b):
            expect(page.locator(".pair-mount .together-direct")).to_be_visible()
            expect(page.frame_locator(".together-direct").locator("video")).to_have_attribute("src", source)
        a.locator(".together-play").tap()
        for page in (a, b):
            page.wait_for_function("""() => {
              const v=document.querySelector('.together-direct')?.contentDocument?.querySelector('video');
              return v && !v.paused && v.currentTime > .1;
            }""")
        b.locator(".together-play").tap()
        for page in (a, b):
            page.wait_for_function("""() => document.querySelector('.together-direct')
              ?.contentDocument?.querySelector('video')?.paused""")
        assert any(user is bob for user, _ in requests)
        b.reload()
        expect(b.locator(".together-join")).to_be_visible()
        expect(b.locator(".together-direct")).to_have_count(0)
        assert not errors, errors
        browser.close()
        print("Direct video preview, fallback, consent, synchronized playback and dispute tile passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "app.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

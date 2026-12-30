"""Check opt-in listening and the live chat header on two phones with a local MP3."""
from pathlib import Path
import re
from shutil import which
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from radio import STREAM


def submit(page, button, action):
    def matches(response):
        request = response.request
        return (request.method == "POST" and response.url.endswith("/together")
                and request.post_data_json["action"] == action)

    with page.expect_response(matches) as event:
        page.locator(button + ":visible").tap()
    result = event.value
    assert result.ok, (action, result.status, result.text())
    return result.json()["together"]


def playing(page):
    expect(page.locator(".radio-audio")).to_have_count(1)
    page.wait_for_function("""() => {
        const audio = document.querySelector(".radio-audio");
        return audio && !audio.paused && !audio.muted && audio.currentTime > 0.1;
    }""")


def run(port):
    base = f"http://127.0.0.1:{port}"
    host, guest = [register(port, name) for name in ("live_host", "live_guest")]
    for user, other in ((host, "live_guest"), (guest, "live_host")):
        assert user.post_json("/users/" + other + "/follow")[0] == 200
    mp3 = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=frequency=220:duration=90", "-f", "mp3", "pipe:1"])
    errors, actions = [], []
    together = "Разом"
    draft = "Музика на вечір"
    with sync_playwright() as pw, patch("radio_directory.now_playing", return_value={"title": "Night walk"}), \
            patch("radio_directory.directory") as directory:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def chat(user, other, width):
            streams = []
            page = browser.new_page(viewport={"width": width, "height": 660}, has_touch=True,
                                    is_mobile=True, locale="uk-UA", reduced_motion="reduce", service_workers="block")
            page.set_default_timeout(12000)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            page.on("pageerror", lambda error: errors.append(str(error)))

            def intercept(route):
                request = route.request
                if request.url.startswith(base + "/"):
                    if request.method == "POST" and request.url.endswith("/together"):
                        actions.append(request.post_data_json["action"])
                    return route.continue_()
                if request.url != STREAM:
                    errors.append("Unexpected external request")
                    return route.abort()
                streams.append(request.headers)
                return route.fulfill(content_type="audio/mpeg", body=mp3)

            page.context.route("**/*", intercept)
            page.goto(base + "/messages/" + other)
            return page, streams

        a, host_streams = chat(host, "live_guest", 320)
        b, guest_streams = chat(guest, "live_host", 390)
        a.locator("#reply-box").fill(draft)
        a.locator(".chat-more").tap()
        a.locator(".radio-shortcut").tap()
        a.locator(".radio-toggle").tap()
        playing(a)
        expect(b.locator(".together-bar")).to_be_hidden()
        assert host_streams and not guest_streams and not actions
        original = a.locator(".radio-audio").element_handle()
        initial_count = len(host_streams)
        room = submit(a, ".radio-sheet .radio-invite", "invite")
        assert room["kind"] == "radio" and room["station"] == "midnight"
        for page in (a, b):
            bar = page.locator(".conversation-head .together-bar")
            expect(bar).to_be_in_viewport(timeout=12000)
            assert page.locator(".conversation-head").evaluate("""h => {
                const more = h.querySelector(".chat-more").getBoundingClientRect();
                const photo = h.querySelector(".chat-portrait").getBoundingClientRect();
                return more.top < photo.bottom && more.bottom > photo.top;
            }""")
            expect(bar.locator(".pair-info strong")).to_have_text("Midnight Radio")
            expect(page.locator("#reply-box")).to_be_in_viewport()
            assert bar.evaluate("""el => el.scrollWidth <= el.clientWidth + 1 &&
                el.getBoundingClientRect().bottom < innerHeight / 2 &&
                document.documentElement.scrollWidth <= innerWidth""")
        a_status = a.locator(".together-bar .pair-info small:first-of-type")
        b_status = b.locator(".together-bar .pair-info small:first-of-type")
        expect(b_status).to_contain_text(re.compile("слухає", re.I), timeout=12000)
        expect(b.locator(".radio-audio")).to_have_count(0)
        expect(b.locator(".pair-live-song")).to_be_hidden()
        assert original.evaluate("el => el.isConnected && !el.paused") and len(host_streams) == initial_count
        assert not guest_streams
        assert submit(b, ".together-join", "join")["joined"]
        for page, status in ((a, a_status), (b, b_status)):
            playing(page)
            expect(status).to_contain_text(together, timeout=12000)
            expect(page.locator(".pair-live-song")).to_have_text("Night walk")
            expect(page.locator(".radio-mini")).to_be_hidden()
        print("Private listening, invitation, one-tap join and live listener status verified", flush=True)

        a.locator(".chat-more").tap()
        expect(a.locator(".pair-actions .pair-watch")).to_be_hidden()
        a.locator(".chat-tools .together-open").tap()
        expect(a.locator(".pair-current")).to_contain_text("Midnight Radio")
        expect(a.locator('[data-activity="youtube"]')).to_be_hidden()
        expect(a.locator('[data-activity="radio"]')).to_be_hidden()
        a.keyboard.press("Escape")
        expect(a.locator("#reply-box")).to_have_value(draft)
        # Live streams are independent. A local pause must leave the other decoder running.
        b.locator(".together-play").tap()
        expect(b.locator(".radio-audio")).to_have_count(0)
        expect(a_status).not_to_contain_text(together, timeout=12000)
        playing(a)
        b.locator(".together-play").tap()
        playing(b)
        expect(a_status).to_contain_text(together, timeout=12000)
        b.evaluate('document.dispatchEvent(new Event("orysa:ring"))')
        expect(b.locator(".radio-audio")).to_have_count(0)
        expect(a_status).not_to_contain_text(together, timeout=12000)
        playing(a)
        b.locator(".together-play:visible, .together-join:visible").tap()
        playing(b)
        expect(a_status).to_contain_text(together, timeout=12000)
        before = len(guest_streams)
        b.reload()
        expect(b.locator(".together-join")).to_be_visible()
        expect(b.locator(".radio-audio")).to_have_count(0)
        assert len(guest_streams) == before
        b.locator(".together-join").tap()
        playing(b)
        expect(b_status).to_contain_text(together, timeout=12000)
        a.locator(".together-end").tap()
        assert submit(a, ".together-confirm", "end") is None
        for page in (a, b):
            expect(page.locator(".together-bar")).to_be_hidden(timeout=12000)
            expect(page.locator(".radio-audio")).to_have_count(0)
        # Reverse roles through the music menu without opening a private stream first.
        b.locator(".chat-more").tap()
        b.locator(".together-open:visible").tap()
        b.locator('[data-activity="radio"]').tap()
        room2 = submit(b, ".radio-sheet .radio-invite", "invite")
        assert room2["station"] == "midnight" and room2["session"] != room["session"]
        playing(b)
        expect(a_status).to_contain_text(re.compile("слухає", re.I), timeout=12000)
        expect(a.locator(".radio-audio")).to_have_count(0)
        a.locator(".together-join").tap()
        playing(a)
        expect(b_status).to_contain_text(together, timeout=12000)
        b.locator(".together-end").tap()
        assert submit(b, ".together-confirm", "end") is None
        expect(a.locator(".radio-audio")).to_have_count(0, timeout=12000)
        expect(a.locator("#reply-box")).to_have_value(draft)
        assert not {"seek", "play", "pause"}.intersection(actions), actions
        assert all("referer" not in headers and "cookie" not in headers for headers in host_streams + guest_streams)
        directory.assert_not_called()
        assert not errors, errors
        browser.close()
        print("Local pause, call interruption, reload consent and shared stop verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

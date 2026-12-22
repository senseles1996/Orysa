"""Tune reviewed stations privately and in a chat, with every MP3 served locally."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from live_radio import playing, submit
from radio_stations import STATIONS


def swipe(page, touch=False):
    """Use real mouse and touch input on the background of the station card."""
    rect = page.locator(".radio-feature").bounding_box()
    x = round(rect["x"] + rect["width"] * .7)
    y = round(rect["y"] + 12)
    if touch:
        session = page.context.new_cdp_session(page)
        for step in range(6):
            session.send("Input.dispatchTouchEvent", {
                "type": "touchStart" if not step else "touchMove",
                "touchPoints": [{"x": x - step * 20, "y": y}],
            })
        session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        session.detach()
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x - 100, y, steps=5)
        page.mouse.up()


def tuned(page, station):
    expect(page.locator(".radio-audio")).to_have_attribute("src", STATIONS[station]["stream"], timeout=12000)
    playing(page)
    if page.evaluate("'mediaSession' in navigator && 'MediaMetadata' in window"):
        page.wait_for_function("""([title, station]) => {
            const meta = navigator.mediaSession.metadata;
            return meta?.title === title && meta.artist === station &&
                meta.artwork[0]?.src.startsWith('data:image/png');
        }""", arg=["On air " + station, STATIONS[station]["name"]])


def run(port):
    base = f"http://127.0.0.1:{port}"
    host, guest = [register(port, name) for name in ("tune_host", "tune_guest")]
    for user, other in ((host, "tune_guest"), (guest, "tune_host")):
        assert user.post_json("/users/" + other + "/follow")[0] == 200
    sound = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                     "sine=frequency=330:duration=90", "-f", "mp3", "pipe:1"])
    sources = {info["stream"]: code for code, info in STATIONS.items()}
    stations = list(STATIONS)
    first, second, third, fourth, fifth = (stations[i % len(stations)] for i in range(5))
    errors = []
    with sync_playwright() as pw, patch("radio_directory.directory") as directory, \
            patch("radio_directory.now_playing", side_effect=lambda code: {"title": "On air " + code}) as now:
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
                req = route.request
                if req.url.startswith(base + "/"):
                    return route.continue_()
                if req.url not in sources or "referer" in req.headers or "cookie" in req.headers:
                    errors.append("Unexpected external request or identifying headers")
                    return route.abort()
                streams.append(sources[req.url])
                return route.fulfill(content_type="audio/mpeg", body=sound)

            page.context.route("**/*", intercept)
            page.goto(base + "/messages/" + other)
            return page, streams

        a, sent = chat(host, "tune_guest", 320)
        b, received = chat(guest, "tune_host", 390)
        a.locator(".chat-more").tap()
        a.locator(".radio-shortcut").tap()
        sheet = a.locator(".radio-sheet")
        source = sheet.locator(".radio-source")
        mini = a.locator(".radio-mini")
        color = "el => getComputedStyle(el).getPropertyValue('--radio-color').trim()"
        expect(source).to_have_text(STATIONS[first]["name"])
        for station in stations[1:] + [first]:
            sheet.locator(".radio-next").press("ArrowRight")
            expect(source).to_have_text(STATIONS[station]["name"])
            expect(source).to_have_attribute("href", STATIONS[station]["site"])
            assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        for touch in (True, False):
            swipe(a, touch)
            expect(source).to_have_text(STATIONS[second]["name"])
            # Chromium can suppress a synthetic touch tap while the swipe is settling.
            sheet.locator(".radio-prev").click()
            expect(source).to_have_text(STATIONS[first]["name"])
        sheet.locator(".radio-next").click()
        expect(source).to_have_text(STATIONS[second]["name"])
        expect(a.locator(".radio-audio")).to_have_count(0)
        assert not sent and not received and not now.called
        sheet.locator(".radio-toggle").click()
        expect(a.locator(".radio-sheet")).to_be_hidden()
        tuned(a, second)
        # The swipe fixture can suppress a synthetic tap. Click the actual launcher
        # after the mini player has settled and check that the catalog reopened.
        a.locator(".radio-mini .radio-launch").click()
        expect(sheet).to_be_visible()
        expect(source).to_be_in_viewport()
        expect(sheet.locator(".radio-track")).to_have_text("On air " + second)
        feature = sheet.locator(".radio-feature")
        meter = feature.locator(".radio-bars i").first
        expect(meter).to_have_css("animation-name", "none")
        a.emulate_media(reduced_motion="no-preference")
        expect(meter).to_have_css("animation-name", "radio-meter")
        # Focus and scroll-into-view must never pan the card into its oversized waves.
        assert feature.evaluate("""el => {
            el.scrollLeft = el.scrollTop = 150;
            return !el.scrollLeft && !el.scrollTop;
        }""")
        expect(source).to_be_in_viewport()
        initial = mini.evaluate(color)
        sheet.locator(".radio-next").tap()
        tuned(a, third)
        expect(sheet.locator(".radio-track")).to_have_text("On air " + third)
        current = mini.evaluate(color)
        assert initial and current and initial != current
        assert sent == [second, third] and not received
        a.emulate_media(reduced_motion="reduce")
        print("Silent mouse/touch previews, selected stream and color changes verified", flush=True)

        room = submit(a, ".radio-sheet .radio-invite", "invite")
        assert room["station"] == third
        expect(b.locator(".together-join")).to_be_visible(timeout=12000)
        expect(b.locator(".radio-audio")).to_have_count(0)
        assert not received
        assert submit(b, ".together-join", "join")["station"] == third
        tuned(b, third)
        for page in (a, b):
            bar = page.locator(".together-bar")
            expect(bar.locator(".pair-info")).to_contain_text("Разом", timeout=12000)
            expect(bar.locator(".pair-next-station")).to_be_in_viewport()
            expect(page.locator("#reply-box")).to_be_in_viewport()
            assert bar.evaluate("el => el.scrollWidth <= el.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth")
        assert submit(a, ".pair-next-station", "tune")["station"] == fourth
        for page in (a, b):
            tuned(page, fourth)
            expect(page.locator(".pair-info strong")).to_have_text(STATIONS[fourth]["name"])
            expect(page.locator(".pair-live-song")).to_have_text("On air " + fourth)
            expect(page.locator(".pair-info")).to_contain_text("Разом", timeout=12000)
        b.locator(".together-play").tap()
        expect(b.locator(".radio-audio")).to_have_count(0)
        assert submit(a, ".pair-next-station", "tune")["station"] == fifth
        tuned(a, fifth)
        expect(b.locator(".pair-info strong")).to_have_text(STATIONS[fifth]["name"], timeout=12000)
        expect(b.locator(".radio-audio")).to_have_count(0)
        assert sent == [second, third, fourth, fifth] and received == [third, fourth]
        b.locator(".together-play").tap()
        tuned(b, fifth)
        assert received == [third, fourth, fifth]
        # No network response can arrive during this synchronous gesture.
        # The initiating phone should start loading immediately, then keep
        # the last choice if several more taps arrive before the response.
        first_change = b.locator(".pair-next-station").evaluate("""button => {
            button.click();
            const initial = document.querySelector(".radio-audio").src;
            for (let i=0; i<3; i++) button.click();
            return initial;
        }""")
        assert first_change == STATIONS[stations[5]]["stream"]
        for page in (a,b):
            tuned(page, stations[8])
            expect(page.locator(".pair-info")).to_contain_text("Разом", timeout=12000)
        a.locator(".pair-info").tap()
        a.locator(".pair-station-list summary").tap()
        assert submit(a, f'.pair-pick-station[data-station="{fifth}"]', "tune")["station"] == fifth
        for page in (a,b):
            tuned(page, fifth)
        print("Local stream starts before acknowledgement, burst tuning and direct chat selection verified")
        b.evaluate('document.dispatchEvent(new Event("orysa:ring"))')
        expect(b.locator(".radio-audio")).to_have_count(0)
        assert b.evaluate("!navigator.mediaSession?.metadata")
        tuned(a, fifth)
        a.locator(".together-end").tap()
        assert submit(a, ".together-confirm", "end") is None
        for page in (a, b):
            expect(page.locator(".together-bar")).to_be_hidden(timeout=12000)
            expect(page.locator(".radio-audio")).to_have_count(0)
        a.locator(".chat-more").tap()
        a.locator(".radio-shortcut").tap()
        unavailable = sheet.locator(".radio-feature").get_attribute("data-station")
        following = stations[(stations.index(unavailable) + 1) % len(stations)]
        a.route(STATIONS[unavailable]["stream"], lambda route: route.fulfill(status=503), times=1)
        sheet.locator(".radio-toggle").tap()
        expect(a.locator(".radio-sheet")).to_be_hidden()
        expect(mini).to_have_attribute("data-state", "error")
        a.locator(".radio-mini .radio-launch").click()
        expect(sheet).to_be_visible()
        swipe(a, touch=True)
        tuned(a, following)
        print("Swipe to skip an unavailable station verified")
        directory.assert_not_called()
        assert not errors, errors
        browser.close()
        print("Invite, shared tuning, independent pause and resume on the current station verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

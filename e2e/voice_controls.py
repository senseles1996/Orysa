"""Mobile voice controls on two private messages in a disposable chat."""
import io
import json
from pathlib import Path
from shutil import which
import tempfile
import threading
import wave

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    a, b = register(port, "voice_one"), register(port, "voice_two")
    base = f"http://127.0.0.1:{port}"
    path = "/messages/voice_two"
    raw = io.BytesIO()
    with wave.open(raw, "wb") as sound:
        sound.setparams((1, 2, 8000, 0, "NONE", ""))
        sound.writeframes(bytes(8000 * 2 * 12))

    def send(sender):
        status, _, body = sender.post_multipart(
            (path if sender is a else "/messages/voice_one") + "/voice",
            fields={"seconds": "12"}, file_field="voice", filename="short.wav",
            file_type="audio/wav", file_bytes=raw.getvalue())
        assert status == 201, body
        return json.loads(body)["id"]

    def heard(media, point):
        # Wait on media events without requiring inline script evaluation.
        assert media.evaluate("""(audio, point) => new Promise(resolve => {
          const onTime = () => {
            if (audio.paused || audio.currentTime <= point) return;
            audio.removeEventListener("timeupdate", onTime);
            clearTimeout(limit);
            resolve(true);
          };
          const limit = setTimeout(() => resolve(false), 4000);
          audio.addEventListener("timeupdate", onTime);
          onTime();
        })""", point)

    first, second = send(a), send(b)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        p = browser.new_page(viewport={"width": 320, "height": 650}, has_touch=True, is_mobile=True,
                             service_workers="block", locale="uk-UA", reduced_motion="reduce")
        p.set_default_timeout(8000)
        errors, loads = [], []
        p.on("pageerror", lambda error: errors.append(str(error)))
        p.on("request", lambda r: loads.append(r.url) if r.url.startswith(base + "/voice/") else None)

        def login(client):
            p.context.clear_cookies()
            p.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            p.goto(base + (path if client is a else "/messages/voice_one"))

        login(a)
        play, speed = p.locator(".note-play"), p.locator(".voice-speed")
        seek = p.locator(".note-track input")
        expect(play).to_have_count(2)
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        speed.first.tap()
        expect(speed).to_have_text(["1.25×", "1.25×"])
        # Set a point before Play without transferring any private bytes.
        seek.first.press("Home")
        seek.first.press("PageUp")
        assert seek.first.evaluate("el => el.valueAsNumber > 0")
        rect = seek.first.bounding_box()
        p.touchscreen.tap(rect["x"] + rect["width"] * .5, rect["y"] + 15)
        assert 430 < seek.first.evaluate("el => el.valueAsNumber") < 570
        assert not loads
        play.first.tap()
        heard(p.locator(".note-media").first, 5)
        play.last.tap()
        heard(p.locator(".note-media").last, 0)
        assert p.locator(".note-media").first.evaluate("audio => audio.paused")
        play.last.tap()
        assert any(s.endswith("/voice/" + str(first)) for s in loads)
        p.goto(base + "/messages")
        loads.clear()
        p.goto(base + path)
        expect(play).to_have_count(2)
        assert seek.first.evaluate("el => el.valueAsNumber") >= 430
        expect(speed).to_have_text(["1.25×", "1.25×"])
        assert not loads
        play.first.tap()
        heard(p.locator(".note-media").first, 5)
        play.first.tap()
        # Another user sharing the tab starts clean on the same two messages.
        login(b)
        expect(speed).to_have_text(["1×", "1×"])
        expect(seek.first).to_have_value("0")
        login(a)
        assert seek.first.evaluate("el => el.valueAsNumber") >= 430
        send(b)
        expect(speed).to_have_text(["1.25×"] * 3, timeout=12000)
        play.first.tap()
        heard(p.locator(".note-media").first, 5)
        media = p.locator(".note-media").first.element_handle()
        media.evaluate("audio => audio.currentTime = audio.duration - .04")
        expect(seek.first).to_have_value("0")
        assert media.evaluate("audio => audio.ended")
        p.reload()
        expect(seek.first).to_have_value("0")
        assert all(s.endswith(("/voice/" + str(first), "/voice/" + str(second))) for s in loads)
        # Removing a playing note must stop playback, even though the
        # previous audio element may still be held by the browser.
        play.first.tap()
        heard(p.locator(".note-media").first, .6)
        original = p.locator(".note-media").first.element_handle()
        play.first.tap()
        play.first.tap()
        assert a.post_json(f"{path}/{first}/delete")[0] == 200
        expect(play).to_have_count(2, timeout=12000)
        assert original.evaluate("audio => audio.paused")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "voice.db"), str(Path(tmp) / "media"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

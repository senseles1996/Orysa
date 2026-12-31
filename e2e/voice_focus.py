"""Measured waveforms and opt-in pause compression in a real mobile audio element."""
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
    me, peer = register(port, "listener_one"), register(port, "speaker_two")
    base = f"http://127.0.0.1:{port}"
    raw = io.BytesIO()
    with wave.open(raw, "wb") as sound:
        sound.setparams((1, 2, 8000, 0, "NONE", ""))
        sound.writeframes(bytes(8000 * 2 * 12))

    def send(envelope):
        status, _, body = peer.post_multipart(
            "/messages/listener_one/voice", fields={"seconds": "12", "voice_wave": envelope},
            file_field="voice", filename="sample.wav", file_type="audio/wav", file_bytes=raw.getvalue())
        assert status == 201, body
        return "#msg-" + str(json.loads(body)["id"])

    # Neither legacy metadata nor a purely silent note nor leading silence qualifies.
    send("bad")
    send("0" * 48)
    send("0" * 32 + "b" * 16)
    first = send("a" * 8 + "0" * 28 + "e" * 12)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        p = browser.new_page(viewport={"width": 320, "height": 700}, is_mobile=True, has_touch=True,
                             locale="en-US", service_workers="block", reduced_motion="reduce")
        p.set_default_timeout(20000)
        p.context.add_cookies([dict(name=k, value=v, url=base) for k, v in me.cookies.items()])
        errors, loads = [], []
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.on("request", lambda req: loads.append(req.url) if req.url.startswith(base + "/voice/") else None)
        p.goto(base + "/messages/speaker_two", wait_until="domcontentloaded", timeout=60000)
        expect(p.locator(".note-focus")).to_have_count(1)
        expect(p.locator(".note-track svg")).to_have_count(3)
        initial = p.locator(first)
        other = p.locator(send("f" * 15 + "0" * 18 + "3" * 15))
        expect(other.locator(".note-focus")).to_have_attribute("aria-pressed", "false", timeout=18000)
        path = ".note-track path:first-child"
        assert initial.locator(path).get_attribute("d") != other.locator(path).get_attribute("d")
        focus = initial.locator(".note-focus")
        focus.tap()
        expect(focus).to_have_attribute("aria-pressed", "true")
        initial.locator(".note-media").evaluate("el => el.dispatchEvent(new CustomEvent('voicecue',{detail:3}))")
        expect(initial.locator(".note-reply")).to_be_visible()
        for width in (320, 390, 393, 430):
            p.set_viewport_size({"width": width, "height": 700})
            assert initial.evaluate("""row => {
              const box = s => row.querySelector(s).getBoundingClientRect();
              const a = box('.note-reply'), b = box('.note-focus'), c = box('.bubble-time');
              return a.right <= b.left && b.right <= c.left && b.height >= 44 &&
                document.documentElement.scrollWidth <= innerWidth;
            }"""), width
        assert not loads
        play, audio = initial.locator(".note-play"), initial.locator(".note-media")
        play.tap()
        expect(audio).to_have_js_property("playbackRate", 2.5)
        expect(initial.locator(".voice-speed")).to_have_text("1×")
        play.tap()
        expect(audio).to_have_js_property("playbackRate", 1)
        initial.locator(".voice-speed").tap()
        expect(audio).to_have_js_property("defaultPlaybackRate", 1.25)
        play.tap()
        expect(audio).to_have_js_property("playbackRate", 2.5)
        expect(initial.locator(".voice-speed")).to_have_text("1.25×")
        # Let the real media clock cross the end of the quiet region.
        expect(audio).to_have_js_property("playbackRate", 1.25, timeout=6500)
        assert audio.evaluate("a => a.currentTime >= 8.6")
        audio.evaluate("a => a.currentTime = 4")
        expect(audio).to_have_js_property("playbackRate", 2.5)
        focus.tap()
        expect(audio).to_have_js_property("playbackRate", 1.25)
        expect(other.locator(".note-focus")).to_have_attribute("aria-pressed", "false")
        p.locator(".conversation").evaluate("el => el.dispatchEvent(new Event('chatdenied'))")
        expect(focus).to_be_disabled()
        expect(audio).to_have_js_property("paused", True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "voice.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

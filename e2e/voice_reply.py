"""Timestamp replies across two independent mobile browsers in a temporary chat."""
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
    a, b = register(port, "olena_trip"), register(port, "taras_trip")
    base = f"http://127.0.0.1:{port}"
    to_a, to_b = "/messages/olena_trip", "/messages/taras_trip"
    raw = io.BytesIO()
    with wave.open(raw, "wb") as sound:
        sound.setparams((1, 2, 8000, 0, "NONE", ""))
        sound.writeframes(bytes(8000 * 2 * 12))
    def upload(**fields):
        status, _, body = b.post_multipart(
            to_a + "/voice", fields={"seconds": "12", **fields}, file_field="voice",
            filename="short.wav", file_type="audio/wav", file_bytes=raw.getvalue())
        assert status == 201, body
        return json.loads(body)["id"]

    def message(text, target=None):
        data = {"body": text}
        if target:
            data["reply_to"] = str(target)
        status, _, body = b.post_json(to_a, data)
        assert status == 201, body
        return json.loads(body)["id"]

    note = upload(voice_wave="e" * 20 + "0" * 8 + "a" * 20)
    ordinary = message("[0:06] Текст без відповіді")
    message("[0:06] Відповідь на текст", ordinary)
    message("[0:34] За межами запису", note)
    music = which("ffmpeg") and which("ffprobe")
    if music:
        message("[0:06] Відповідь на музику", upload(music_title="Тиша"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        loads, errors = [], []

        def login(client, path):
            page = browser.new_page(viewport={"width": 320, "height": 650}, is_mobile=True,
                                    has_touch=True, service_workers="block", locale="uk-UA",
                                    reduced_motion="reduce")
            page.set_default_timeout(15000)
            page.set_default_navigation_timeout(60000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: loads.append(req.url) if req.url.startswith(base + "/voice/") else None)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.goto(base + path, wait_until="domcontentloaded")
            expect(page.locator(".note-play")).to_have_count(1)
            expect(page.locator(".voice-cue")).to_have_count(0)
            return page

        sender = login(a, to_b)
        receiver = login(b, to_a)
        field = sender.locator("#reply-box")
        action = sender.locator(".note-reply")
        target = sender.locator(".message-form [name=reply_to]")
        cancel = sender.locator(".chat-reply button")
        draft = "Домовились, зустрінемось біля вокзалу!"
        field.fill(draft)
        expect(action).to_be_hidden()

        def seek(position):
            sender.locator(".note-track input").evaluate("""(slider, position) => {
              slider.value = position;
              for (const type of ['input','change']) slider.dispatchEvent(new Event(type, {bubbles:true}));
            }""", position)

        seek(250)
        expect(action).to_be_visible()
        for width in (320, 390, 430):
            sender.set_viewport_size({"width": width, "height": 720})
            assert action.evaluate("""button => {
              const r = button.getBoundingClientRect();
              const others = button.closest('.bubble').querySelectorAll('.note-play,.voice-speed,.note-track,.note-focus,.bubble-time');
              return r.width >= 44 && r.height >= 44 && document.documentElement.scrollWidth <= innerWidth &&
                [...others].every(other => {
                  const b = other.getBoundingClientRect();
                  return r.right <= b.left || b.right <= r.left || r.top >= b.bottom || b.top >= r.bottom;
                });
            }"""), width
        action.tap()
        expect(target).to_have_value(str(note))
        expect(field).to_have_value("[0:03] " + draft)
        seek(500)
        action.tap()
        expect(field).to_have_value("[0:06] " + draft)
        sender.reload()
        expect(field).to_have_value("[0:06] " + draft)
        cancel.tap()
        expect(field).to_have_value(draft)
        expect(target).to_have_value("")
        field.fill("a" * field.evaluate("el => el.maxLength"))
        action.tap()
        expect(target).to_have_value("")
        assert field.evaluate("el => el.value.length === el.maxLength")
        field.fill(draft)
        action.tap()
        expect(field).to_have_value("[0:06] " + draft)
        expect(receiver.locator(".bubble-row")).to_have_count(6 if music else 4)
        sender.locator(".message-form button[type=submit]").tap()
        expect(field).to_have_value("")
        expect(sender.locator(".voice-cue")).to_have_count(1)
        cue = receiver.locator(".voice-cue")
        expect(cue).to_have_text("[0:06]", timeout=15000)
        expect(receiver.locator(".note-track input")).to_have_value("0")
        cue.tap()
        expect(receiver.locator(".note-track input")).to_have_value("500")
        expect(receiver.locator(".note-play")).to_be_focused()
        assert receiver.locator(".note-media").evaluate("audio => audio.paused")
        assert not loads, loads
        receiver.locator(".quote-return").tap()
        expect(cue.locator("xpath=ancestor::*[contains(@class,'bubble-row')]")).to_be_focused()
        receiver.reload()
        expect(cue).to_have_text("[0:06]")
        cue.tap()
        receiver.locator(".note-play").tap()
        assert receiver.locator(".note-media").evaluate("""audio => new Promise(resolve => {
          const timeout = setTimeout(() => resolve(false), 5000);
          function playing() {
            if (audio.paused || audio.currentTime <= 6) return;
            clearTimeout(timeout);
            audio.removeEventListener("timeupdate", playing);
            resolve(true);
          }
          audio.addEventListener("timeupdate", playing);
          playing();
        })""")
        receiver.locator(".note-play").tap()
        assert loads and all(url.endswith("/voice/" + str(note)) for url in loads), loads
        receiver.locator(".conversation").evaluate("box => box.dispatchEvent(new Event('chatdenied'))")
        expect(cue).to_have_count(0)
        expect(receiver.locator(".note-reply")).to_be_hidden()
        field.fill(draft)
        action.tap()
        assert b.post_json(f"{to_a}/{note}/delete")[0] == 200
        expect(sender.locator(".note-play")).to_have_count(0, timeout=15000)
        expect(sender.locator(".voice-cue")).to_have_count(0)
        expect(field).to_have_value(draft)
        expect(target).to_have_value("")
        # An imported note without a declared length stays plain until
        # the recipient explicitly loads the file and learns its duration.
        imported = upload(seconds="0")
        message("[0:03] Стара розмова", imported)
        sender.reload(wait_until="domcontentloaded")
        expect(sender.locator(".note-track input")).to_be_disabled()
        expect(sender.locator(".voice-cue")).to_have_count(0)
        sender.locator(".note-play").tap()
        expect(sender.locator(".voice-cue")).to_have_text("[0:03]")
        sender.locator(".voice-cue").tap()
        expect(sender.locator(".note-track input")).to_have_value("250")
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

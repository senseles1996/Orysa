"""A synthetic mic exercises the real analyser, MediaRecorder and chat upload."""
from pathlib import Path
import re
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "mic_sender"), register(port, "mic_receiver")
    for who, partner in [(a, "mic_receiver"), (b, "mic_sender")]:
        who.post_json(f"/users/{partner}/follow", {})
    b.post_json("/messages/mic_sender", {"body": "Привіт"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", has_touch=True, is_mobile=True,
                                viewport={"width": 320, "height": 640}, service_workers="block",
                                reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
        page.goto(base + "/messages/mic_receiver")
        page.evaluate("""() => {
          const Native = window.AudioContext, send = window.fetch;
          window.mics = []; window.analyses = []; window.sent = [];
          window.AudioContext = class extends Native {
            constructor(...args) {
              if (window.noAnalysis) throw new Error("Web Audio unavailable");
              super(...args);
              analyses.push(this);
            }
          };
          navigator.mediaDevices.getUserMedia = async () => {
            const mic = new Native(), out = mic.createMediaStreamDestination();
            const tone = mic.createOscillator(), gain = mic.createGain();
            tone.connect(gain).connect(out);
            if (window.quiet) gain.gain.value = 0;
            else {
              gain.gain.value = .4;
              gain.gain.setValueAtTime(0, mic.currentTime + .7);
              gain.gain.setValueAtTime(.025, mic.currentTime + 1.5);
            }
            tone.start();
            mics.push({mic, stream:out.stream});
            return out.stream;
          };
          window.fetch = function(url, options) {
            const body = options?.body;
            if (body?.has?.("voice")) {
              sent.push(body.get("voice_wave"));
              window.lastClip = body.get("voice");
            }
            return send.call(this, url, options);
          };
        }""")
        mic = page.locator(".message-form .chat-audio")
        record = page.locator("#voice-record")
        meter = page.locator(".voice-mic-meter")
        submit = page.locator(".voice-form [type=submit]")

        def released():
            expect(meter).to_have_count(0)
            page.wait_for_function("""() => analyses.every(c => c.state === "closed") &&
              mics.every(m => m.stream.getTracks().every(t => t.readyState === "ended"))""")
            page.evaluate("Promise.all(mics.map(m => m.mic.close().catch(() => {})))")

        def send(action):
            with page.expect_response(lambda r: r.url.endswith("/voice") and r.request.method == "POST") as resp:
                action()
            assert resp.value.status == 201, resp.value.text()
            expect(page.locator("dialog[open]")).to_have_count(0)
            released()
            return page.evaluate("sent.at(-1)")

        # Hold and release runs the synchronous recordready path.
        touch = page.context.new_cdp_session(page)
        def begin_hold():
            rect = mic.bounding_box()
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{
                "x": rect["x"] + rect["width"] / 2, "y": rect["y"] + rect["height"] / 2}]})
            expect(meter).to_be_visible()

        begin_hold()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.wait_for_timeout(2200)
        wave = send(lambda: touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}))
        assert wave and re.fullmatch("[0-9a-f]{48}", wave), wave
        assert re.search("[c-f].*00.*[4-9]", wave), wave

        # Cancel a new take, then pick the same bytes as an ordinary audio file.
        mic.tap()
        record.tap()
        expect(meter).to_be_visible()
        page.locator(".voice-discard").tap()
        released()
        page.locator(".voice-form input[type=file]").evaluate("""input => {
          const dt = new DataTransfer();
          dt.items.add(new File([lastClip], lastClip.name, {type:lastClip.type}));
          input.files = dt.files;
          input.dispatchEvent(new Event("change"));
        }""")
        assert send(submit.tap) is None

        # A suspended analyser during silence must encode an unknown interval
        # with nonzero bins, even when both surrounding sections are quiet.
        page.evaluate("window.quiet = true")
        mic.tap()
        record.tap()
        expect(meter).to_be_visible()
        page.evaluate("""async () => {
          const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
          const ctx = analyses.at(-1);
          await wait(1500);
          await ctx.suspend();
          await wait(500);
          await ctx.resume();
          await wait(1500);
        }""")
        record.tap()
        expect(page.locator(".voice-form audio")).to_be_visible()
        quiet = send(submit.tap)
        assert quiet and re.search("0[01]*111[01]*0", quiet), quiet

        # A failed analyser is optional. The recorder and preview still work.
        page.evaluate("window.noAnalysis = true")
        mic.tap()
        record.tap()
        expect(record).to_have_attribute("data-recording", "")
        expect(meter).to_have_count(0)
        page.wait_for_timeout(900)
        record.tap()
        expect(page.locator(".voice-form audio")).to_be_visible()
        assert send(submit.tap) is None
        assert page.evaluate("[mics.length, sent.length]") == [4, 4]

        # Revocation during a hold must cancel the mic before pointer release.
        page.evaluate("window.noAnalysis = false")
        begin_hold()
        page.wait_for_timeout(650)
        page.locator(".conversation").evaluate("box => box.dispatchEvent(new Event('chatdenied'))")
        expect(mic).to_be_disabled()
        expect(page.locator("dialog[open], dialog[data-holding]")).to_have_count(0)
        released()
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        assert page.evaluate("sent.length") == 4
        touch.detach()

        # Simulate a permission prompt that resolves after the poll denies access.
        page.reload()
        page.evaluate("""() => {
          navigator.mediaDevices.getUserMedia = () => new Promise(resolve => {
            const mic = new AudioContext(), stream = mic.createMediaStreamDestination().stream;
            window.grant = () => resolve(stream);
            window.pendingMic = {mic, stream};
          });
        }""")
        mic.tap()
        record.tap()
        page.wait_for_function("() => !!window.grant")
        page.locator(".conversation").evaluate("""box => {
          box.dispatchEvent(new Event("chatdenied"));
          grant();
        }""")
        page.wait_for_function("() => pendingMic.stream.getAudioTracks()[0].readyState === 'ended'")
        page.evaluate("pendingMic.mic.close()")
        expect(mic).to_be_disabled()
        expect(page.locator("dialog[open], .voice-mic-meter")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "mic.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

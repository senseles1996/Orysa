"""Real camera capture with synthetic devices, private playback and safe retry."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "daria_test")
    peer = register(port, "maks_demo")
    for client, user in [(owner, "maks_demo"), (peer, "daria_test")]:
        client.post_json(f"/users/{user}/follow", {})
    peer.post_json("/messages/daria_test", {"body":"Привіт! Як минув день?"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--disable-webgl", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        errors, uploads = [], []
        def chat(user, partner, width):
            page = browser.new_page(locale="uk-UA", viewport={"width":width,"height":844 if width>320 else 568},
                                    has_touch=True, is_mobile=True, service_workers="block")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("request", lambda r: errors.append("Unexpected post reaction") if "/posts/" in r.url and r.url.endswith("/reactions") else None)
            page.on("request", lambda r: uploads.append(r.url) if r.method=="POST" and r.url.endswith("/attach") else None)
            page.set_default_timeout(7500)
            page.goto(base+"/messages/"+partner)
            return page
        a, b = chat(owner,"maks_demo",390), chat(peer,"daria_test",320)
        a.evaluate("""() => {
            window.captures = [];
            const devices = navigator.mediaDevices, get = devices.getUserMedia.bind(devices);
            devices.getUserMedia = async opts => {
                const stream = await get(opts);
                captures.push(stream);
                return stream;
            };
        }""")
        def released():
            a.wait_for_function("() => captures.length && captures.every(s => s.getTracks().every(t => t.readyState === 'ended'))")
        draft = a.locator("#reply-box")
        sheet = a.locator(".note-studio")
        primary = sheet.locator(".note-primary")
        def studio():
            a.locator(".attach-plus").tap()
            a.locator(".note-open").tap()
            expect(primary).to_have_text("Записати")
        # Closing before permission resolves must still release both late tracks.
        a.evaluate("""() => {
            const devices = navigator.mediaDevices, get = devices.getUserMedia;
            devices.getUserMedia = async opts => {
                devices.getUserMedia = get;
                const stream = await get(opts);
                await new Promise(resolve => window.grant = resolve);
                return stream;
            };
        }""")
        a.locator("#circle-record").tap()
        a.wait_for_function("() => !!window.grant")
        sheet.locator(".note-close").tap()
        a.evaluate("grant()")
        released()
        draft.fill("Моя чернетка")
        studio()
        a.locator(".note-flip").tap()
        expect(primary).to_have_text("Записати")
        primary.tap()
        expect(a.locator(".note-cancel")).to_be_visible()
        a.locator(".note-cancel").tap()
        released()
        studio()
        primary.tap()
        a.wait_for_timeout(1250)
        primary.tap()
        sheet.locator(".note-redo").tap()
        expect(sheet).to_have_attribute("data-phase", "confirm")
        primary.tap()
        expect(primary).to_have_text("Записати")
        primary.tap()
        a.wait_for_timeout(1400)
        primary.tap()
        expect(sheet.locator(".note-playback")).to_be_visible()
        released()
        sheet.locator(".note-playback").tap()
        a.wait_for_function("() => document.querySelector('.note-lens video').currentTime > 0")
        assert not uploads
        original = sheet.locator("video").get_attribute("src")
        a.context.set_offline(True)
        expect(primary).to_be_disabled()
        expect(sheet.locator("small")).to_contain_text("Без мережі")
        a.context.set_offline(False)
        expect(primary).to_be_enabled()
        expect(sheet.locator("small")).not_to_contain_text("Без мережі")
        expect(sheet.locator("video")).to_have_attribute("src",original)
        assert not uploads
        a.evaluate("""() => {
          const send = window.fetch;
          let lost = false;
          window.fetch = async (path,opts) => {
            // Also lose the receipt lookup so the user can choose manual retry.
            // circle_delivery.py separately verifies automatic reconciliation.
            if (String(path).endsWith('/receipt') && lost) throw new TypeError('lookup offline');
            const response = await send(path,opts);
            if (String(path).endsWith('/attach') && !lost && response.status === 201) {
              lost = true;
              throw new TypeError('lost ack');
            }
            return response;
          };
        }""")
        primary.tap()
        expect(sheet.locator("small")).to_contain_text("не підтверджено", timeout=15000)
        primary.tap()
        expect(sheet).to_be_hidden(timeout=15000)
        expect(draft).to_have_value("Моя чернетка")
        assert len(uploads) == 2
        for page in (a,b):
            expect(page.locator(".note-disc")).to_have_count(1, timeout=12000)
            expect(page.locator(".note-disc .note-playback")).to_be_in_viewport(ratio=.95)
            disc = page.locator(".note-disc").bounding_box()
            assert abs(disc["width"] - disc["height"]) < 2 and disc["width"] >= 160, disc
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        b.locator(".note-disc .note-playback").tap()
        b.wait_for_function("() => document.querySelector('.chat-circle-video').currentTime > 0")
        b.locator(".note-disc .note-playback").tap()
        rate = b.locator(".note-rate")
        seek = b.locator(".note-controls input")
        clip = b.locator(".chat-circle-video")
        expect(clip).to_have_js_property("paused",True)
        for speed in [1.25,1.5,2,1]:
            rate.tap()
            expect(clip).to_have_js_property("playbackRate",speed)
        seek.tap()
        assert clip.evaluate("v => .4 < v.currentTime/v.duration && v.currentTime/v.duration < .6")
        expect(clip).to_have_js_property("paused",True)
        b.reload()
        expect(b.locator(".note-disc")).to_have_count(1)
        expect(b.locator(".note-disc .note-playback")).to_be_visible()
        # Double tapping twice keeps a heart. A single tap opens the picker.
        message = a.locator(".bubble > p").first
        for _ in range(2):
            with a.expect_response(lambda r: r.url.endswith("/react") and r.request.method=="POST"):
                message.tap()
                message.tap()
            expect(a.locator(".reaction-chip")).to_have_text("❤️ 1")
            expect(a.locator(".reaction-chip")).to_have_attribute("aria-pressed","true")
        expect(b.locator(".reaction-chip")).to_have_attribute("aria-pressed","false",timeout=10000)
        message.tap()
        expect(a.locator(".dm-reactions button").first).to_have_attribute("aria-pressed","true")
        a.locator(".dm-reactions button").nth(1).tap()
        expect(a.locator(".reaction-chip")).to_have_text("🔥 1")
        expect(b.locator(".reaction-chip")).to_have_text("🔥 1",timeout=10000)
        b.locator(".reaction-chip").tap()
        expect(a.locator(".reaction-chip")).to_have_text("🔥 2",timeout=10000)
        a.locator(".reaction-chip").tap()
        expect(a.locator(".reaction-chip")).to_have_attribute("aria-pressed","false")
        expect(a.locator(".reaction-chip")).to_have_text("🔥 1")
        expect(draft).to_have_value("Моя чернетка")
        b.reload()
        expect(b.locator(".reaction-chip")).to_have_attribute("aria-pressed","true")
        b.locator(".reaction-chip").tap()
        expect(b.locator(".reaction-chip")).to_have_count(0)
        b.locator(".bubble:has(.note-disc) summary").tap()
        expect(b.locator('.dm-sheet [data-command=edit]')).to_have_count(0)
        b.locator(".dm-reactions button").nth(2).tap()
        expect(a.locator(".bubble:has(.note-disc) .reaction-chip")).to_have_text("😂 1",timeout=10000)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"notes.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

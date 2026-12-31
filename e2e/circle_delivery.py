"""Record via Chromium's synthetic camera and microphone; deliver to a second local user."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def played(video):
    # A completed play() call alone cannot prove that a decoded frame was displayed.
    assert video.evaluate("""v => new Promise(resolve => {
        function done(value) {
            clearTimeout(timeout);
            v.removeEventListener('timeupdate', check);
            resolve(value);
        }
        function check() {
            if (!v.paused && v.readyState >= 2 && v.videoWidth && v.currentTime > .08) done(true);
        }
        const timeout = setTimeout(() => done(false), 8000);
        v.addEventListener('timeupdate', check);
        check();
    })"""), video.evaluate("v=>v.error?.message || 'Video did not play'")


def run(port):
    base = f"http://127.0.0.1:{port}"
    path = base + "/messages/circle_reader"
    author, recipient = [register(port, user) for user in ("circle_writer", "circle_reader")]
    errors, uploads = [], []
    with sync_playwright() as pw:
        # Some Linux Chromium builds lack decoders for the server's H.264/AAC MP4.
        browser = pw.chromium.launch(
            executable_path=which("google-chrome") or which("chromium"),
            args=["--disable-webgl", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

        def client(owner, peer, width):
            page = browser.new_page(viewport={"width": width, "height": 700}, has_touch=True, is_mobile=True,
                                    locale="uk-UA", service_workers="block", reduced_motion="reduce")
            page.set_default_timeout(15000)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(base + "/messages/" + peer)
            return page

        sender = client(author, "circle_reader", 390)
        reader = client(recipient, "circle_writer", 320)
        assert reader.evaluate("""() => !!document.createElement('video').canPlayType(
            'video/mp4; codecs="avc1.42E01E, mp4a.40.2"')"""), "Video delivery tests require H.264/AAC playback"
        sender.on("request", lambda r: uploads.append(r.url) if r.url == path + "/attach" else None)
        sheet = sender.locator("dialog.note-studio")
        lens = sheet.locator("video.circle-preview-video")
        primary = sheet.locator(".note-primary")
        pause = sheet.locator(".note-pause")
        trigger = sender.locator("#circle-record")

        def phase(name):
            expect(sheet).to_have_attribute("data-phase", name, timeout=10000)
            assert sheet.evaluate("el=>el.scrollWidth<=el.clientWidth+1")

        def record():
            phase("ready")
            assert lens.evaluate("""v => {
                window.capture = v.srcObject.getTracks();
                return ['video','audio'].every(kind => capture.some(t => t.kind===kind && t.readyState==='live'));
            }""")
            primary.tap()
            phase("recording")

        def stopped():
            # Dialog close is queued; track.stop() need not emit an ended event.
            assert sender.evaluate("""async () => {
                for(let i=0; i<80; i++) {
                    if (capture.every(t=>t.readyState==='ended')) return true;
                    await new Promise(done=>setTimeout(done,25));
                }
                return false;
            }""")

        # Cancel a recording, then retake a different recording. Both stay local.
        trigger.tap()
        phase("ready")
        sheet.locator(".note-mic").tap()
        assert lens.evaluate("v=>!v.srcObject.getAudioTracks()[0].enabled")
        record()
        sheet.locator(".note-cancel").tap()
        expect(sheet).to_be_hidden()
        stopped()
        trigger.tap()
        record()
        assert lens.evaluate("v=>v.srcObject.getAudioTracks()[0].enabled")
        sender.wait_for_timeout(1400)
        primary.tap()
        phase("preview")
        stopped()
        retake = sheet.locator(".note-redo")
        first_take = lens.get_attribute("src")
        retake.tap()
        phase("confirm")
        retake.tap()
        phase("preview")
        assert first_take.startswith("blob:") and lens.get_attribute("src") == first_take
        retake.tap()
        phase("confirm")
        primary.tap()
        record()
        sender.wait_for_timeout(950)
        pause.tap()
        phase("paused")
        stamp = sheet.locator("time").first.inner_text()
        sender.wait_for_timeout(1100)
        expect(sheet.locator("time").first).to_have_text(stamp)
        pause.tap()
        phase("recording")
        sender.wait_for_timeout(1700)
        primary.tap()
        phase("preview")
        stopped()
        sheet.locator(".note-playback").tap()
        played(lens)
        sheet.locator(".note-playback").tap()
        scrub = sheet.locator(".note-scrub input")
        scrub.press("Home")
        scrub.press("PageUp")
        assert scrub.evaluate("el=>el.valueAsNumber>0")
        assert not uploads

        # Deliver to the real server and suppress only the upload acknowledgement.
        # The receipt must reconcile this exact clip without sending it twice.
        def lose_response(route):
            result = route.fetch(timeout=45000)
            assert result.status == 201, result.text()[:200]
            route.abort("failed")

        sender.route(path + "/attach", lose_response, times=1)
        with sender.expect_response(path + "/receipt", timeout=55000) as response:
            primary.tap()
        receipt = response.value.json()
        assert response.value.request.post_data_json["kind"] == "circle"
        assert receipt["state"] == "sent", receipt
        expect(sheet).to_be_hidden()
        expect(sender.locator("video.chat-circle-video")).to_have_count(1, timeout=12000)
        disc = reader.locator(".note-disc")
        expect(disc).to_have_count(1, timeout=12000)
        video = disc.locator("video.chat-circle-video")
        expect(video).to_have_attribute("src", f"/attach/{receipt['id']}")
        expect(video).to_have_js_property("paused", True)
        play = disc.locator(".note-playback")
        rate = disc.locator(".note-rate")
        # The incoming bubble can still be animating when the video arrives.
        # Check the rendered compact width on both sides of playback, allowing
        # a single CSS pixel for fractional viewport units and device scaling.
        def expect_compact():
            reader.wait_for_function("""() => {
                const disc = document.querySelector('.note-disc:not(.note-active)');
                return !!disc && Math.abs(disc.getBoundingClientRect().width -
                    Math.min(innerWidth * .43, 174)) < 1;
            }""", timeout=5000)
            assert disc.bounding_box()["width"] < reader.viewport_size["width"] / 2

        expect_compact()
        expect(rate).to_be_hidden()
        play.tap()
        played(video)
        expect(rate).to_be_visible()
        assert disc.bounding_box()["width"] > .8 * reader.viewport_size["width"]
        assert video.evaluate("v=>v.videoWidth===v.videoHeight && v.duration>1")
        play.tap()
        expect(video).to_have_js_property("paused", True)
        expect(rate).to_be_hidden()
        expect_compact()
        # Reopen the player. Long press pauses without collapsing it, so the
        # controls remain available when the actions dialog is dismissed.
        play.tap()
        played(video)
        play.scroll_into_view_if_needed()
        rect = play.bounding_box()
        touch = reader.context.new_cdp_session(reader)
        touch.send("Input.dispatchTouchEvent", {"type":"touchStart", "touchPoints":[
            {"x":rect["x"]+rect["width"]/2, "y":rect["y"]+rect["height"]/2}]})
        menu = reader.locator("dialog.circle-actions[open]")
        try:
            expect(menu).to_be_visible(timeout=3000)
        finally:
            touch.send("Input.dispatchTouchEvent", {"type":"touchEnd", "touchPoints":[]})
            touch.detach()
        head = reader.locator(".conversation-head")
        expect(head).to_have_css("filter", "blur(6px)")
        assert video.evaluate("""v => {
            for (let el=v; el; el=el.parentElement)
                if (getComputedStyle(el).filter.includes('blur(')) return false;
            return true;
        }""")
        reader.keyboard.press("Escape")
        expect(menu).to_be_hidden()
        expect(head).to_have_css("filter", "none")
        expect(video).to_have_js_property("paused", True)
        rate.tap()
        assert video.evaluate("v=>v.playbackRate===1.25")
        before = video.evaluate("v=>v.muted")
        disc.locator(".note-sound").tap()
        assert video.evaluate("v=>v.muted") != before
        slider = disc.locator('.note-controls input[type="range"]')
        slider.press("Home")
        slider.press("PageUp")
        assert slider.evaluate("el=>el.valueAsNumber>0")
        assert reader.evaluate("document.documentElement.scrollWidth<=innerWidth")
        video.evaluate("v => {v.currentTime = v.duration - .35; v.dataset.starts='0'; v.onplay=()=>v.dataset.starts=String(+v.dataset.starts+1)}")
        play.tap()
        expect(video).to_have_js_property("ended", True)
        expect(video).to_have_js_property("paused", True)
        expect(video).to_have_js_property("loop", False)
        expect(video).to_have_attribute("data-starts", "1")
        expect(rate).to_be_hidden()
        expect_compact()
        expect(disc.locator(".note-playback")).to_have_count(1)
        reader.reload()
        expect(reader.locator("video.chat-circle-video")).to_have_count(1)

        # The server can be unreachable as the system backgrounds a hidden
        # chat. Its recorder must close immediately, even before the retry.
        sender.goto(base + "/messages")
        row = sender.locator('a.dialog[href="/messages/circle_reader"]')
        row.locator("+ .inbox-star + .inbox-more").tap()
        sender.locator('.inbox-choice[data-action="hide"]').tap()
        expect(row).to_have_count(0)
        sender.locator(".inbox-folder").tap()
        sender.locator("#hidden-password").fill("temporary123")
        sender.locator("#hidden-open").tap()
        row.tap()
        trigger.tap()
        record()
        pause.tap()
        phase("paused")
        sender.route("**/messages/lock/close", lambda route: route.abort(), times=1)
        sender.evaluate("""() => {
            Object.defineProperty(document,"hidden",{value:true,configurable:true});
            document.dispatchEvent(new Event("visibilitychange"));
            delete document.hidden;
        }""")
        expect(sender.locator(".gate-retry")).to_be_visible()
        expect(sheet).to_have_js_property("open", False)
        stopped()
        assert lens.evaluate("v=>!v.srcObject && !v.getAttribute('src')")
        sender.locator(".gate-retry").tap()
        expect(sender.locator("#hidden-gate")).to_be_visible()
        assert uploads == [path + "/attach"], uploads
        assert not errors, errors
        browser.close()
        print("Video notes: pause, retake, receipt reconciliation and recipient playback verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "notes.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""Run after scripts/decode_assets.py. Uses Chromium's synthetic devices only."""
import json
import os
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_call(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "call_demo", "display_name": "Марта Коваль",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    owner.post_json("/groups", {"name": "Студія образів", "slug": "looks"})
    status, _, body = owner.post_json("/groups/looks/channels", {"name": "Подіум", "kind": "chat"})
    assert status == 201, body
    url = f"http://127.0.0.1:{port}"
    path = url + "/groups/looks/channels/" + str(json.loads(body)["id"]) + "/call"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("""window.streams = [];
          const media = navigator.mediaDevices;
          if (media) {
            const get = media.getUserMedia.bind(media);
            media.getUserMedia = async opts => {
              const s = await get(opts);
              streams.push(s);
              return s;
            };
          }""")
        page.goto(path)
        assert page.evaluate("streams.length") == 0
        expect(page.locator("#group-call-leave")).to_be_hidden()
        # Resolve the permission prompt only after cancelling. No server
        # membership or second permission request may result.
        attempts = []
        page.on("request", lambda req: attempts.append(req.url)
                if req.url.endswith(("/join", "/call/start", "/leave")) else None)
        page.evaluate("""() => {
          const devices = navigator.mediaDevices;
          window.realMedia = devices.getUserMedia;
          window.prompts = 0;
          devices.getUserMedia = opts => new Promise((resolve, reject) => {
            prompts++;
            window.grant = async () => resolve(await realMedia(opts));
            window.refuse = () => reject(new DOMException("constraints", "OverconstrainedError"));
          });
        }""")
        page.set_viewport_size({"width": 320, "height": 568})
        cancel = page.locator("#group-call-cancel")
        video = page.locator('[data-group-call-mode="video"]')
        for action in ("refuse", "grant"):
            video.click()
            expect(cancel).to_be_focused()
            expect(cancel).to_be_in_viewport()
            cancel.press("Enter")
            expect(video).to_be_focused()
            page.evaluate("() => window." + action + "()")
        assert page.evaluate("prompts === 2 && streams.length === 1 && streams[0].getTracks().every(t => t.readyState === 'ended')")
        assert not attempts
        # A prompt granted after a network handoff must not join the room.
        video.click()
        page.wait_for_function("prompts === 3")
        page.context.set_offline(True)
        expect(cancel).to_be_hidden()
        expect(page.locator(".group-call-offline")).to_be_visible()
        for choice in page.locator("[data-group-call-mode]").all():
            expect(choice).to_be_disabled()
            choice.dispatch_event("click")
        page.context.set_offline(False)
        expect(video).to_be_enabled()
        expect(page.locator(".group-call-offline")).to_be_hidden()
        page.evaluate("grant()")
        page.wait_for_function("""streams.length === 2 &&
            streams[1].getTracks().every(t => t.readyState === 'ended')""")
        assert page.evaluate("prompts === 3") and not attempts
        page.evaluate("() => { navigator.mediaDevices.getUserMedia = realMedia; streams.length = 0; }")
        # Device access succeeded but room admission has not. A late reply
        # after cancellation or network loss must never connect the old stream.
        page.evaluate("""() => {
          const real = window.fetch;
          window.heldJoins = [];
          window.fetch = (url, opts) => {
            if (!String(url).endsWith('/call/start')) return real(url, opts);
            return new Promise(resolve => heldJoins.push({
              signal:opts.signal, finish:() => resolve(Response.json({room:{id:99}}))
            }));
          };
          window.restoreJoin = () => { window.fetch = real; };
        }""")
        for index, action in enumerate(("cancel", "offline", "timeout")):
            video.click()
            page.wait_for_function("n => heldJoins.length === n", arg=index + 1)
            expect(cancel).to_be_visible()
            if action == "cancel":
                cancel.click()
            elif action == "offline":
                page.context.set_offline(True)
            expect(cancel).to_be_hidden(timeout=12500)
            assert page.evaluate("""i => heldJoins[i].signal.aborted &&
                streams[i].getTracks().every(t => t.readyState === 'ended')""", index)
            page.context.set_offline(False)
            expect(video).to_be_enabled()
            page.evaluate("i => heldJoins[i].finish()", index)
            expect(page.locator("#group-call-status")).to_contain_text("Пристрої вимкнено")
            expect(page.locator("#group-call-leave")).to_be_hidden()
        assert not attempts
        page.evaluate("() => { restoreJoin(); streams.length = 0; }")
        page.locator('[data-group-call-mode="avatar"]').click()
        expect(cancel).to_be_hidden()
        canvas = page.locator(".group-call-avatar canvas.poster-ready")
        canvas.wait_for(timeout=90000)
        assert page.evaluate("streams[0].getVideoTracks().length") == 0
        camera = page.locator("#group-call-camera")
        expect(camera).to_be_hidden()
        expect(page.locator("#group-call-status")).to_contain_text("mesh")
        expect(page.locator('[data-group-call-mode="audio"]')).to_be_hidden()
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        mute = page.locator("#group-call-mute")
        mute.click()
        expect(page.locator("#group-call-mute")).to_contain_text("Увімкнути")
        assert page.evaluate("!streams[0].getAudioTracks()[0].enabled")
        expect(mute).to_be_enabled()
        # The server unmutes, then connectivity drops before the reply reaches
        # the page. A delayed success must not enable the microphone.
        page.evaluate("""() => {
          const real = window.fetch;
          window.fetch = async (url, opts) => {
            const response = await real(url, opts);
            if (!String(url).endsWith('/mute')) return response;
            window.fetch = real;
            const data = await response.json();
            return new Promise(resolve => {
              window.releaseMute = () => resolve(Response.json(data));
              document.body.dataset.muteHeld = "true";
            });
          };
        }""")
        mute.click()
        expect(page.locator("body")).to_have_attribute("data-mute-held", "true")
        page.context.set_offline(True)
        expect(mute).to_be_enabled()
        page.context.set_offline(False)
        assert page.evaluate("navigator.onLine")
        page.evaluate("window.releaseMute()")
        expect(mute).to_contain_text("Увімкнути")
        assert page.evaluate("!streams[0].getAudioTracks()[0].enabled")
        # Hold the follow-up roster after a fresh tap. Muting must work now.
        page.evaluate("""() => {
          const real = window.fetch;
          window.fetch = (url, opts) => {
            if (/^[/]group-calls[/][0-9]+$/.test(url) && streams[0].getAudioTracks()[0].enabled) {
              window.fetch = real;
              return new Promise(resolve => {
                window.releaseRoster = () => resolve(real(url, opts));
                document.body.dataset.rosterHeld = "true";
              });
            }
            return real(url, opts);
          };
        }""")
        mute.click()
        expect(page.locator("body")).to_have_attribute("data-roster-held", "true")
        expect(mute).to_be_enabled()
        mute.click()
        assert page.evaluate("!streams[0].getAudioTracks()[0].enabled")
        page.evaluate("releaseRoster()")
        page.route("**/group-calls/*/leave", lambda r: r.fulfill(status=503, json={}), times=1)
        page.locator("#group-call-leave").click()
        retry = page.locator("#group-call-retry-leave")
        expect(retry).to_be_enabled()
        expect(page.locator("#group-call-status")).to_contain_text("не підтвердив")
        assert page.evaluate("streams[0].getTracks().every(t => t.readyState === 'ended')")
        with page.expect_response(lambda r: r.url.endswith("/leave") and r.ok):
            retry.click()
        expect(page.locator("#group-call-status")).to_contain_text("Ви вийшли")
        expect(retry).to_be_hidden()
        expect(page.locator(".group-call-tile")).to_have_count(0)
        assert page.evaluate("streams[0].getTracks().every(t => t.readyState === 'ended')")
        # Returning as the last participant must resolve a fresh room.
        audio = page.locator('[data-group-call-mode="audio"]')
        with page.expect_request(lambda r: r.url.endswith("/call/start")):
            audio.click()
        end = page.locator("#group-call-end")
        sheet = page.locator(".group-end-sheet")
        requests = []
        page.on("request", lambda req: requests.append(req.url) if req.url.endswith("/end") else None)
        end.click()
        expect(sheet.locator(".btn-secondary")).to_be_focused()
        sheet.evaluate("el => Promise.all(el.getAnimations().map(a => a.finished))")
        bounds = sheet.bounding_box()
        assert abs(bounds["y"] + bounds["height"] - page.viewport_size["height"]) < 1
        page.keyboard.press("Escape")
        expect(sheet).to_be_hidden()
        expect(end).to_be_focused()
        end.click()
        sheet.locator(".btn-secondary").click()
        assert not requests
        assert page.evaluate("streams[1].getAudioTracks()[0].readyState === 'live'")
        # A network handoff can stall the host's end request indefinitely.
        # Keep personal leave available and require a new confirmation.
        page.evaluate("""() => {
          const send = window.fetch;
          window.endAttempts = 0;
          window.fetch = (url, options) => {
            if (!String(url).endsWith('/end')) return send(url, options);
            window.endAttempts++;
            window.endSignal = options.signal;
            return new Promise((_, reject) => options.signal?.addEventListener(
              'abort', () => reject(options.signal.reason), {once:true}));
          };
          window.restoreFetch = () => { window.fetch = send; };
        }""")
        end.click()
        sheet.locator(".btn-danger").click()
        expect(end).to_be_disabled()
        expect(page.locator("#group-call-leave")).to_be_enabled()
        expect(end).to_be_enabled(timeout=10500)
        expect(page.locator("#group-call-status")).to_contain_text("не підтверджено")
        page.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        assert page.evaluate("endAttempts === 1 && endSignal.aborted")
        assert page.evaluate("streams[1].getAudioTracks()[0].readyState === 'live'")
        page.evaluate("restoreFetch()")
        page.route("**/group-calls/*/end", lambda route: route.abort(), times=1)
        end.click()
        with page.expect_event("requestfailed", predicate=lambda r: r.url.endswith("/end")):
            sheet.locator(".btn-danger").click()
        expect(end).to_be_enabled()
        assert len(requests) == 1
        assert page.evaluate("streams[1].getAudioTracks()[0].readyState === 'live'")
        requests.clear()
        end.click()
        sheet.locator(".btn-danger").click()
        expect(page.locator("#group-call-status")).to_contain_text("завершено для всіх")
        assert len(requests) == 1
        assert page.evaluate("streams[1].getTracks().every(t => t.readyState === 'ended')")
        with page.expect_request(lambda r: r.url.endswith("/call/start")):
            audio.click()
        expect(end).to_be_visible()
        expect(page.locator(".group-call-tile video")).to_be_hidden()
        with page.expect_response(lambda r: r.url.endswith("/leave")):
            page.locator("#group-call-leave").click()
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(path)
        page.locator('[data-group-call-mode="video"]').click()
        preview = page.locator("video.self-preview")
        expect(preview).to_be_visible(timeout=15000)

        def expect_frames():
            assert preview.evaluate("""v => new Promise(resolve => {
              const timer = setTimeout(() => resolve(false), 4000);
              v.requestVideoFrameCallback(() => {
                clearTimeout(timer);
                resolve(!v.paused && v.videoWidth > 0 && v.muted &&
                  v.srcObject.getTracks().length === 1 &&
                  v.srcObject.getTracks()[0] === streams[0].getVideoTracks()[0]);
              });
            })""")

        expect_frames()
        wake = "document.dispatchEvent(new Event('visibilitychange'))"
        unmute = "streams[0].getVideoTracks()[0].dispatchEvent(new Event('unmute'))"
        for event in (wake, unmute):
            preview.evaluate("v => v.pause()")
            page.evaluate(event)
            assert preview.evaluate("v => !v.paused")
            expect_frames()
        expect(camera).to_be_visible()
        camera.click()
        expect(preview).to_be_hidden()
        assert page.evaluate("!streams[0].getVideoTracks()[0].enabled && streams[0].getAudioTracks()[0].enabled")
        mute = page.locator("#group-call-mute")
        blocked = []
        page.route("**/group-calls/*/mute", lambda route: blocked.append(route))
        with page.expect_request(lambda r: r.url.endswith("/mute")):
            mute.click()
        assert page.evaluate("!streams[0].getAudioTracks()[0].enabled")
        expect(mute).to_be_disabled()
        expect(page.locator(".group-call-meta .muted").first).to_contain_text("Відео на паузі")
        blocked.pop().abort()
        expect(mute).to_be_enabled()
        page.evaluate(wake)
        page.evaluate(unmute)
        assert preview.evaluate("v => v.hidden && !v.srcObject")
        # A stale unmuted poll must not reopen either local device.
        with page.expect_response(lambda r: r.request.method == "GET" and
                                  r.url.split("/")[-1].isdigit() and "/group-calls/" in r.url):
            pass
        assert page.evaluate("streams[0].getTracks().every(t=>!t.enabled)")
        expect(preview).to_be_hidden()
        page.unroute("**/group-calls/*/mute")
        mute.click()
        expect(mute).to_contain_text("Вимкнути")
        assert page.evaluate("streams[0].getAudioTracks()[0].enabled")
        camera.click()
        expect(preview).to_be_visible()
        assert page.evaluate("streams.length === 1 && streams[0].getVideoTracks()[0].enabled")
        expect_frames()
        page.evaluate("""() => {
          const track = streams[0].getVideoTracks()[0];
          track.stop();
          track.dispatchEvent(new Event('ended'));
        }""")
        page.evaluate(wake)
        expect(preview).to_be_hidden()
        expect(camera).to_contain_text("Підключити камеру")
        assert page.evaluate("streams.length === 1")
        camera.click()
        expect(preview).to_be_visible()
        expect_frames()
        assert page.evaluate("""streams.length === 2 && !streams[1].getAudioTracks().length &&
          streams[1].getVideoTracks()[0] === streams[0].getVideoTracks()[0]""")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 720})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("window.dispatchEvent(new Event('pagehide'))")
        assert page.evaluate("streams[0].getTracks().every(t => t.readyState === 'ended')")
        expect(page.locator(".group-call-tile")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_call(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

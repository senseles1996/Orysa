"""Two isolated Chromium sessions. Exercise a dropped offer and a network with no ICE routes."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    host = register(port, "live_studio")
    guest = register(port, "live_guest")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        errors = []

        def enter(client):
            page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                                    reduced_motion="reduce", service_workers="block")
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in client.cookies.items()])
            # Simulate an empty ICE candidate list without touching real networks.
            page.add_init_script(r"""
              window.mediaRequests = 0;
              window.allPeers = [];
              const media = navigator.mediaDevices;
              const get = media.getUserMedia.bind(media);
              media.getUserMedia = opts => {
                if (window.denyCamera) return Promise.reject(new DOMException("Denied", "NotAllowedError"));
                mediaRequests++;
                return get(opts);
              };
              window.RTCPeerConnection = class extends RTCPeerConnection {
                constructor() {
                  super({iceServers:[]});
                  allPeers.push(this);
                }
                get localDescription() {
                  const desc = super.localDescription;
                  if (!desc) return null;
                  return {type:desc.type, sdp:desc.sdp.replace(/^a=candidate:.*\r?\n/gm, '')};
                }
              };
            """)
            if client is host:
                writes = []
                page.on("request", lambda r: writes.append(r.url) if r.method == "POST" and
                        r.url.endswith("/live/start") else None)
                page.goto(base + "/search")
                page.locator(".fluid-plus").click()
                page.locator('#fluid-create [data-create="live"]').click()
                sheet = page.locator("dialog.live-setup")
                expect(sheet).to_be_visible()
                launch = page.locator(".live-open")
                expect(launch).to_have_attribute("aria-expanded", "true")
                page.keyboard.press("Escape")
                expect(launch).to_be_focused()
                launch.press("Enter")
                sheet.locator("input[name=title]").fill("Live")
                submit = sheet.locator("button[type=submit]")
                page.evaluate("""() => {
                  Object.defineProperty(visualViewport, 'height', {value:380, configurable:true});
                  visualViewport.dispatchEvent(new Event('resize'));
                }""")
                expect(sheet).to_have_css("bottom", "188px")
                box = sheet.bounding_box()
                assert box["y"] + box["height"] <= 381, box
                expect(submit).to_be_in_viewport(ratio=1)
                assert not writes and page.evaluate("mediaRequests === 0")
                submit.click()
                page.wait_for_url(base + "/live/live_studio")
                assert len(writes) == 1
            else:
                page.goto(base + "/live/live_studio")
            expect(page.locator(".live-camera")).to_be_visible()
            assert page.evaluate("mediaRequests === 0")
            return page

        def start(page):
            page.locator(".live-camera").click()
            page.locator("dialog[open] .btn-primary").click()

        a, b = enter(host), enter(guest)
        a.evaluate("window.denyCamera = true")
        start(a)
        expect(a.locator(".broadcast-status")).to_contain_text("Дозвольте доступ до камери")
        expect(a.locator(".live-camera")).to_have_attribute("aria-pressed", "false")
        expect(a.locator(".live-camera")).to_be_enabled()
        a.evaluate("window.denyCamera = false")
        start(a)
        expect(a.locator(".live-video")).to_be_visible(timeout=15000)
        offers = []

        def interrupt(route):
            if route.request.method == "POST":
                offers.append(route.request.post_data_json["payload"]["id"])
                if len(offers) == 1:
                    return route.fulfill(status=201, json={"ok":True, "id":1})
            route.continue_()

        b.route(base + "/live/signal", interrupt)
        start(b)
        waiting = b.locator(".live-waiting")
        expect(waiting).to_contain_text("Підключаємо")
        expect(b.locator(".live-room .avatar-3d")).to_be_hidden()
        expect(b.locator(".live-camera")).to_be_in_viewport()
        assert b.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(waiting).to_contain_text("Відновлюємо", timeout=14000)
        expect(b.locator(".broadcast-status")).to_contain_text("іншу мережу", timeout=15000)
        assert len(offers) == len(set(offers)) == 2
        assert b.evaluate("allPeers.every(pc => pc.signalingState === 'closed')")
        expect(waiting).to_be_hidden()
        expect(b.locator(".live-room .avatar-3d")).to_be_visible()
        # Cancel a new attempt before its automatic retry can fire.
        b.unroute(base + "/live/signal")
        b.route(base + "/live/signal", lambda r: r.fulfill(json={"ok":True, "signals":[]}))
        with b.expect_response(lambda r: r.url.endswith("/live/signal") and r.request.method == "POST"):
            start(b)
        b.locator(".live-camera").click()
        expect(waiting).to_be_hidden()
        expect(b.locator(".live-room .avatar-3d")).to_be_visible()
        b.wait_for_timeout(7500)
        assert b.evaluate("mediaRequests === 0 && allPeers.length === 3 && allPeers.every(pc => pc.signalingState === 'closed')")
        assert a.evaluate("mediaRequests === 1")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "live.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

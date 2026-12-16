"""Direct call lifecycle in a disposable app with simulated signalling and devices."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def check(port):
    a, b = register(port, "caller_demo"), register(port, "friend_demo")
    for client, name in [(a, "friend_demo"), (b, "caller_demo")]:
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200
    base = f"http://127.0.0.1:{port}"
    path = base + "/calls/friend_demo"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.route(base + "/calls", lambda route: route.fulfill(json={"id": 12}))
        page.route(base + "/calls/12**", lambda route: route.fulfill(json={"status": "ringing", "signals": []}))
        page.add_init_script("""
          Object.defineProperty(navigator, 'connection', {value:{saveData:true}});
          window.streams = [];
          const devices = navigator.mediaDevices;
          const get = devices.getUserMedia.bind(devices);
          devices.getUserMedia = async opts => {
            const s = await get(opts);
            streams.push(s);
            return s;
          };
        """)
        page.goto(path)
        video = page.locator('[data-call-mode="video"]')
        hangup = page.locator("#call-hangup")
        local = page.locator("#call-local")
        expect(local).to_be_hidden()
        expect(page.locator("#call-remote")).to_be_hidden()
        assert page.evaluate("streams.length === 0")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for width in (320, 390, 768):
            page.set_viewport_size({"width":width, "height":568})
            for button in page.locator("[data-call-mode]").all():
                expect(button).to_be_in_viewport(ratio=.99)
                assert button.evaluate("""b => {
                  const r = b.getBoundingClientRect();
                  const nav = document.querySelector('.bottom-nav').getBoundingClientRect();
                  return (r.bottom <= nav.top || r.top >= nav.bottom) &&
                         r.left >= 0 && r.right <= innerWidth;
                }""")
        page.set_viewport_size({"width":320, "height":568})
        video.click()
        expect(local).to_be_visible()
        expect(hangup).to_be_in_viewport()
        expect(video).to_be_hidden()
        page.evaluate("window.dispatchEvent(new Event('pagehide'))")
        assert page.evaluate("streams[0].getTracks().every(t => t.readyState === 'ended')")
        assert local.evaluate("el => !el.srcObject")
        expect(video).to_be_enabled()
        page.goto(path + "?incoming=12&mode=video")
        expect(video).to_be_hidden()
        page.evaluate("""() => {
          const d = navigator.mediaDevices;
          window.asks = 0;
          d.getUserMedia = () => new Promise((resolve, reject) => {
            window.asks++;
            window.fail = () => reject(new DOMException('constraints', 'OverconstrainedError'));
          });
        }""")
        page.get_by_role("button", name="Прийняти").click()
        expect(hangup).to_be_focused()
        with page.expect_request("**/calls/12/end"):
            hangup.click()
        page.evaluate("window.fail()")
        assert page.evaluate("asks === 1")
        expect(hangup).to_be_hidden()
        expect(video).to_be_visible()
        page.goto(path)
        page.evaluate("() => { window.RTCPeerConnection = class { constructor() { throw Error('offline'); } }; }")
        with page.expect_request("**/calls/12/end"):
            page.locator('[data-call-mode="avatar"]').click()
        expect(hangup).to_be_hidden()
        assert page.evaluate("streams[0].getVideoTracks().length === 0 && streams[0].getAudioTracks()[0].readyState === 'ended'")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

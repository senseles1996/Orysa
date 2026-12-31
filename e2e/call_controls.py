"""Exercise direct-call controls on localhost with two accounts and dummy media."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from call_flow_local import CAPTURE, register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "vera_call"), register(port, "oleg_call")
    for client, name in ((a, "oleg_call"), (b, "vera_call")):
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl", "--allow-loopback-in-peer-connection",
                  "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream=device-count=4"])
        errors = []

        def phone(client):
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                    has_touch=True, is_mobile=True, service_workers="block", reduced_motion="reduce")
            page.add_init_script(CAPTURE)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            return page

        caller, peer = phone(a), phone(b)
        for mode in ("audio", "video"):
            caller.goto(base + "/calls/oleg_call?mode=" + mode)
            speaker = caller.locator("#call-speaker")
            speaker.wait_for()
            invitation = json.loads(b.request("GET", "/calls/incoming")[2])["incoming"][0]
            peer.goto(base + f"/calls/vera_call?incoming={invitation['id']}&mode={mode}")
            expect(peer.locator("#call-speaker")).to_be_hidden()
            peer.locator('[data-answer="accept"]').tap()
            assert caller.evaluate("""async () => {
                for (let i = 0; i < 160; i++) {
                  if (document.getElementById('call-remote').srcObject?.getAudioTracks().length) return true;
                  await new Promise(done => setTimeout(done, 100));
                }
                return false;
            }""")
            # Real signaling and media tracks, simulated transport state on loopback-only hosts.
            caller.evaluate("""() => {
              const pc = peers[0];
              if (pc.connectionState !== 'connected') {
                Object.defineProperty(pc, 'connectionState', {value:'connected', configurable:true});
                pc.dispatchEvent(new Event('connectionstatechange'));
              }
            }""")
            for width, height in [(320, 568), (844, 390), (390, 844)]:
                caller.set_viewport_size({"width": width, "height": height})
                caller.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done())))")
                assert caller.evaluate("""mode => {
                  const box = selector => document.querySelector(selector).getBoundingClientRect();
                  if (mode === "audio") {
                    const face = box('.call-portrait'), name = box('.call-name'), status = box('#call-status');
                    if (name.top < face.bottom || name.top-face.bottom > 64 ||
                        status.top < name.bottom || status.top-name.bottom > 16) return false;
                  }
                  let right = 0;
                  for (const id of ['#call-audio','#call-speaker','#call-hangup']) {
                    const target = box(id), icon = getComputedStyle(document.querySelector(id+' svg'));
                    if (target.left < right || target.width < 44 || target.bottom > innerHeight ||
                        Math.abs(target.top - box('#call-audio').top) > 1 ||
                        icon.width !== icon.height || parseFloat(icon.width) < 44 ||
                        icon.borderRadius !== '50%') return false;
                    right = target.right;
                  }
                  return document.documentElement.scrollWidth <= innerWidth;
                }""", mode), (mode, width)
            mic = caller.locator("#call-audio")
            speaker.tap()
            expect(speaker).to_have_attribute("aria-pressed", "false")
            assert caller.evaluate("document.getElementById('call-remote').muted && tx('audio').enabled")
            mic.tap()
            speaker.tap()
            assert caller.evaluate("!document.getElementById('call-remote').muted && !tx('audio').enabled")
            mic.tap()
            assert caller.evaluate("tx('audio').enabled")
            caller.locator("#call-hangup").tap()
            expect(speaker).to_be_hidden()
            expect(peer.locator("#call-hangup")).to_be_hidden(timeout=14000)
            assert caller.evaluate("captures.every(track => track.readyState === 'ended')")
        assert not errors, errors
        browser.close()
        print("Direct audio/video layout, incoming sound, mic and hangup passed on three sizes")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "calls.db"), str(Path(tmp) / "uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

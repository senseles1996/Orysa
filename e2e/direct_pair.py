"""Local WebRTC signalling and hangup. Set ORYSA_REQUIRE_RTP=1 to require audio packets."""
from pathlib import Path
from shutil import which
import os
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    alice, bob = register(port, "alice_test"), register(port, "bob_test")
    for user, name in [(alice, "bob_test"), (bob, "alice_test")]:
        assert user.post_json(f"/users/{name}/follow", {})[0] == 200

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required"])
        errors = []

        def session(user):
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                    service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in user.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.add_init_script("""
              Object.defineProperty(navigator, "connection", {value:{saveData:true}});
              const Peer = window.RTCPeerConnection;
              window.RTCPeerConnection = class extends Peer {
                constructor() {
                  // Host candidates only. No external STUN/TURN connections.
                  super({iceServers: []});
                  window.peerUnderTest = this;
                }
              };
              const devices = navigator.mediaDevices;
              const get = devices.getUserMedia.bind(devices);
              devices.getUserMedia = async opts => window.localMedia = await get(opts);
            """)
            return page

        caller, receiver = session(alice), session(bob)
        caller.goto(base + "/calls/bob_test")
        caller.locator('[data-call-mode="avatar"]').click()
        expect(caller.locator("#call-status")).to_contain_text("Дзвонимо")
        receiver.goto(base + "/messages")
        receiver.locator(".incoming-call a").click(timeout=12000)
        receiver.get_by_role("button", name="Прийняти").click()
        expect(receiver.locator(".incoming-call")).to_have_count(0)
        for page in (caller, receiver):
            # The remote track can exist before ICE succeeds. Never claim
            # connectivity based on the track event alone.
            for _ in range(100):
                if page.evaluate("window.peerUnderTest?.remoteDescription != null"):
                    break
                page.wait_for_timeout(150)
            assert page.evaluate("peerUnderTest.remoteDescription !== null")
            assert page.evaluate("localMedia.getVideoTracks().length === 0")
            assert page.evaluate("""() => peerUnderTest.connectionState === 'connected' ||
                !document.querySelector('#call-status').textContent.includes("На зв'язку")""")
            # Managed Chromium may disable direct UDP. Require packet delivery
            # explicitly on a media-capable runner, without changing policy.
            if os.getenv("ORYSA_REQUIRE_RTP") != "1":
                continue
            expect(page.locator("#call-status")).to_contain_text("На зв'язку", timeout=20000)
            assert page.evaluate("""async () => {
              for (let i = 0; i < 50; i++) {
                const stats = await peerUnderTest.getStats();
                for (const s of stats.values()) {
                  if (s.type === 'inbound-rtp' && s.kind === 'audio' && s.bytesReceived > 0) return true;
                }
                await new Promise(done => setTimeout(done, 100));
              }
              return false;
            }"""), "No inbound audio"
        with receiver.expect_response(lambda r: r.url.endswith("/end") and r.ok):
            receiver.locator("#call-hangup").click()
        for page in (receiver, caller):
            expect(page.locator("#call-hangup")).to_be_hidden(timeout=6000)
            assert page.evaluate("localMedia.getTracks().every(t => t.readyState === 'ended')")
            assert page.evaluate("peerUnderTest.connectionState === 'closed'")
        # The other participant can also hang up before permission is granted.
        caller.evaluate("""() => {
          const devices = navigator.mediaDevices;
          const get = devices.getUserMedia;
          devices.getUserMedia = opts => new Promise(resolve => {
            window.grantLater = async () => resolve(await get(opts));
          });
        }""")
        with caller.expect_response(lambda r: r.url == base + "/calls" and r.ok):
            caller.locator('[data-call-mode="audio"]').click()
        receiver.goto(base + "/messages")
        receiver.locator(".incoming-call a").click(timeout=12000)
        with receiver.expect_response(lambda r: r.url.endswith("/decline") and r.ok):
            receiver.get_by_role("button", name="Відхилити").click()
        expect(caller.locator("#call-status")).to_contain_text("відхилив", timeout=6000)
        caller.evaluate("window.grantLater()")
        assert caller.evaluate("localMedia.getTracks().every(t => t.readyState === 'ended')")
        expect(caller.locator("#call-hangup")).to_be_hidden()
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

"""Exercise in-call chat, updates to the media controls and delivery retry.

Run with python e2e/call_flow_local.py. Uses temporary accounts, a local server
and direct host candidates only. No external ICE servers or physical devices.
Use --simulate-transport only for a browser with no host ICE candidates.
This exercises signaling and the UI but does not verify actual RTP.
"""
import argparse
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import parse_qs

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


# Keep Chromium's real peer, track, negotiation and statistics behavior.
# Isolate ICE in the test tabs, retaining a reference for teardown assertions.
CAPTURE = """
window.peers = [];
window.captures = [];
window.RTCPeerConnection = class extends RTCPeerConnection {
  constructor(config) {
    super({...config, iceServers: []});
    peers.push(this);
  }
};
const devices = navigator.mediaDevices;
const request = devices.getUserMedia.bind(devices);
devices.getUserMedia = async (...args) => {
  const stream = await request(...args);
  captures.push(...stream.getTracks());
  return stream;
};
window.tx = kind => peers[0].getSenders().find(s => s.track?.kind === kind).track;
"""


def connect_ui_only(page):
    # Wait for the real negotiated offer and answer. Simulate only connection
    # state events in an isolated tab. No packets or media stats are invented.
    assert page.evaluate("""async () => {
        for (let i=0; i<120; i++) {
            const pc=peers[0];
            if (pc?.signalingState === 'stable' && pc.localDescription && pc.remoteDescription &&
                pc.getReceivers().some(r => r.track.kind === 'video')) {
                window.reportState = value => {
                    Object.defineProperty(pc, 'connectionState', {value, configurable:true});
                    pc.dispatchEvent(new Event('connectionstatechange'));
                };
                reportState('connected');
                return true;
            }
            await new Promise(resolve => setTimeout(resolve, 100));
        }
        return false;
    }"""), "Expected a completed WebRTC negotiation"


def check_media(page):
    expect(page.locator(".call-elapsed")).to_be_visible(timeout=16000)
    assert page.evaluate("""async () => {
      const start = performance.now();
      while (performance.now() - start < 10000) {
        const pc = peers[0];
        if (pc?.connectionState !== 'connected') return false;
        const stats = [...(await pc.getStats()).values()];
        const received = kind => stats.find(x => x.type === "inbound-rtp" && x.kind === kind);
        const audio = received('audio');
        const remote = document.querySelector('#call-remote');
        if (audio?.packetsReceived > 5 && audio.bytesReceived > 0 && audio.totalAudioEnergy > 0 &&
               remote.srcObject?.getAudioTracks().length === 1 && !remote.paused &&
               received('video')?.framesDecoded > 0 && remote.videoWidth > 0) return true;
        await new Promise(resolve => setTimeout(resolve, 150));
      }
      return false;
    }"""), "No decoded media or no incoming audio energy"
    assert page.evaluate("peers.length === 1 && peers[0].getConfiguration().iceServers.length === 0")


def wake(page):
    if page.locator(".call-card.controls-idle").count():
        page.touchscreen.tap(50, 180)


def toggle(page, kind, paused, mini=False):
    if not mini:
        wake(page)
    compact = {"audio": ".mini-mic", "video": ".mini-video"}
    selector = compact[kind] if mini else "#call-" + kind
    page.locator(selector).tap()
    expected = "paused" if paused else "on"
    expect(page.locator("#call-" + kind)).to_have_attribute("data-state", expected)
    expect(page.locator(".call-card")).to_have_attribute(f"data-{kind}-state", expected)
    if mini:
        expect(page.locator(selector)).to_have_attribute("data-state", expected)
        label = page.locator("#call-" + kind).get_attribute("aria-label")
        expect(page.locator(selector)).to_have_attribute("aria-label", label)
    assert page.evaluate("kind => tx(kind).enabled", kind) == (not paused)
    if kind == "video":
        assert page.evaluate("!!document.querySelector('#call-local').srcObject") == (not paused)


def check_stopped(page):
    expect(page.locator("#call-hangup")).to_be_hidden(timeout=10000)
    expect(page.locator(".call-thread")).to_be_hidden()
    expect(page.locator(".call-elapsed")).to_be_hidden()
    assert page.evaluate("""peers.every(pc => pc.signalingState === 'closed') &&
        captures.every(track => track.readyState === 'ended') &&
        [...document.querySelectorAll('.call-card video')].every(el => !el.srcObject)""")


def run(port, simulate):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "call_anna"), register(port, "call_taras")
    for client, peer in [(a, "call_taras"), (b, "call_anna")]:
        assert client.post_json(f"/users/{peer}/follow", {})[0] == 200
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl", "--allow-loopback-in-peer-connection",
                  "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream=device-count=2"])

        def participant(client, peer, width):
            page = browser.new_page(viewport={"width": width, "height": 780}, locale="uk-UA",
                                    has_touch=True, is_mobile=True, service_workers="block")
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                       else route.abort())
            page.add_init_script(CAPTURE)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(12000)
            page.goto(base + "/messages/" + peer)
            return page

        caller = participant(a, "call_taras", 390)
        callee = participant(b, "call_anna", 320)
        caller.locator(".chat-video").tap()
        callee.locator(".incoming-call a").tap()
        expect(callee.locator('[data-answer="accept"]')).to_be_enabled()
        assert callee.evaluate("captures.length === 0 && peers.length === 0")
        callee.locator('[data-answer="accept"]').tap()
        for page in (caller, callee):
            if simulate:
                connect_ui_only(page)
            else:
                check_media(page)
            expect(page.locator(".call-card")).to_have_attribute("data-connection", "connected")
        print("SDP exchanged. " + ("Transport simulated, no RTP test." if simulate else
                                 "Two-way audio energy and decoded video verified."), flush=True)
        if simulate:
            caller.evaluate("reportState('disconnected')")
            expect(caller.locator(".call-card")).to_have_attribute("data-connection", "reconnecting")
            caller.evaluate("reportState('connected')")
            expect(caller.locator(".call-card")).to_have_attribute("data-connection", "connected")
        toggle(caller, "audio", True)
        # Device replacement must retain mute and update the preview.
        caller.evaluate("""() => {
            const mic = tx('audio');
            mic.stop();
            mic.dispatchEvent(new Event('ended'));
        }""")
        mic = caller.locator("#call-audio")
        expect(mic).to_have_attribute("data-state", "lost")
        mic.tap()
        expect(mic).to_have_attribute("data-state", "paused")
        assert caller.evaluate("tx('audio').readyState === 'live' && !tx('audio').enabled")
        caller.evaluate("""() => {
            window.beforeFlip = tx("video");
            window.cameraId = beforeFlip.getSettings().deviceId;
        }""")
        wake(caller)
        flip = caller.locator("#call-flip")
        flip.tap()
        expect(caller.locator(".call-notice")).to_have_text("Камеру перемкнено")
        assert caller.evaluate("""beforeFlip.readyState === "ended" && !tx("audio").enabled &&
            cameraId && tx("video").getSettings().deviceId !== cameraId &&
            document.querySelector("#call-local").srcObject.getVideoTracks()[0] === tx("video")""")
        toggle(caller, "video", True)
        expect(flip).to_be_disabled()
        for page in (caller, callee):
            wake(page)
            page.locator(".call-chat-open").tap()
            expect(page.locator(".call-thread")).to_be_visible()
            assert page.locator(".call-strip button").evaluate_all("""buttons => buttons.every(button => {
                const rect = button.getBoundingClientRect();
                return rect.width > 0 && rect.left >= 0 && rect.right <= innerWidth;
            })"""), "Chat controls must fit on screen"
        toggle(caller, "video", False, mini=True)
        toggle(caller, "audio", False, mini=True)
        toggle(callee, "audio", True, mini=True)
        toggle(callee, "video", True, mini=True)
        # The original request reaches the server, but its response is lost.
        # One explicit retry must use the same message id and deliver once.
        attempts = []

        def lose_response(route):
            if route.request.method != "POST":
                route.continue_()
                return
            attempts.append(parse_qs(route.request.post_data)["client_message_id"][0])
            response = route.fetch()
            assert response.ok
            if len(attempts) == 1:
                route.abort()
            else:
                assert response.json()["replayed"]
                route.fulfill(response=response)

        caller.route(base + "/messages/call_taras", lose_response)
        body = "Чуєш мене?"
        field = caller.locator(".call-write input")
        send = caller.locator(".call-write button")
        field.fill(body)
        send.tap()
        expect(caller.locator(".call-thread [role=status]")).to_contain_text("не підтверджено")
        expect(field).to_have_value(body)
        send.tap()
        expect(field).to_have_value("")
        assert len(attempts) == 2 and attempts[0] == attempts[1]
        expect(callee.locator(".call-lines p")).to_have_text([body], timeout=9000)
        expect(caller.locator(".call-lines p.own")).to_have_text([body], timeout=9000)
        callee.locator(".call-strip button").first.tap()
        expect(callee.locator(".call-thread")).to_be_hidden()
        toggle(callee, "video", False)
        toggle(callee, "audio", False)
        wake(callee)
        callee.locator(".call-chat-open").tap()
        if not simulate:
            for page in (caller, callee):
                check_media(page)
        callee.locator(".mini-end").tap()
        for page in (caller, callee):
            check_stopped(page)
        callee.locator(".call-return-chat").tap()
        expect(callee.locator(".bubble-row .bubble > p")).to_have_text([body])
        print("Call controls, in-call chat, delivery retry and teardown verified.", flush=True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate-transport", action="store_true",
                        help="Use simulated connection states after real SDP negotiation, skip RTP checks.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "call.db"), str(Path(tmp) / "uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port, args.simulate_transport)
        finally:
            server.shutdown()
            server.server_close()

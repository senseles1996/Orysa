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
// Chromium's second fake camera is a depth sensor. It can draw a
// monochrome preview but is unsuitable for a normal WebRTC video sender.
// Expose the two native I420 webcams, preserving their real device IDs.
const enumerate = devices.enumerateDevices.bind(devices);
devices.enumerateDevices = async () => {
  let index = 0;
  return (await enumerate()).filter(d => d.kind !== 'videoinput' || [0, 3].includes(index++));
};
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
    # state events in an isolated tab. No RTP assertions in this mode.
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


def check_media(page, role, phase):
    # Each check starts a new interval, including after replacing the track.
    # Only numeric counters and state names may leave this test page.
    result = page.evaluate("""async () => {
      const deadline = performance.now() + 24000;
      let first, state = {};
      do {
        const pc = peers[0];
        if (pc) {
          const stats = [...(await pc.getStats()).values()];
          const received = kind => stats.find(x => x.type === 'inbound-rtp' && x.kind === kind);
          const a = received('audio'), v = received('video');
          const sent = stats.find(x => x.type === 'outbound-rtp' && x.kind === 'video');
          const remote = document.querySelector('#call-remote');
          const count = type => stats.filter(x => x.type === type).length;
          const now = {packets:a?.packetsReceived || 0, bytes:a?.bytesReceived || 0,
                       energy:a?.totalAudioEnergy || 0, frames:v?.framesDecoded || 0,
                       videoBytes:v?.bytesReceived || 0, encoded:sent?.framesEncoded || 0};
          if (!first || pc.connectionState !== 'connected') first = now;
          const fresh = Object.fromEntries(Object.keys(now).map(k => [k, now[k] - first[k]]));
          const playing = remote?.srcObject?.getAudioTracks().length === 1 &&
              remote.srcObject.getVideoTracks().length === 1 &&
              !remote.paused && !remote.muted && remote.videoWidth > 0;
          state = {connection:pc.connectionState, signaling:pc.signalingState,
                   gathering:pc.iceGatheringState, ice:pc.iceConnectionState,
                   localCandidates:count('local-candidate'), remoteCandidates:count('remote-candidate'),
                   playing, fresh, dropped:v?.framesDropped, limitation:sent?.qualityLimitationReason};
          if (pc.connectionState === 'closed') break;
          if (playing && fresh.packets > 5 && fresh.bytes > 0 && fresh.energy > 0 &&
              fresh.frames >= 3 && fresh.videoBytes > 0 && fresh.encoded >= 3 &&
              pc.connectionState === 'connected' &&
              peers.length === 1 && pc.getConfiguration().iceServers.length === 0) {
            return {...state, ok:true};
          }
        }
        await new Promise(resolve => setTimeout(resolve, 200));
      } while (performance.now() < deadline);
      return state;
    }""")
    assert result.get("ok"), f"Missing fresh media for {role} {phase}: {result}"
    expect(page.locator(".call-elapsed")).to_be_visible()
    print(f"WebRTC {role} {phase} media delta {result['fresh']}", flush=True)


def check_switched_preview(page):
    frames = page.evaluate("""async () => {
        const preview = document.querySelector('#call-local');
        let count = 0;
        const frame = () => {
            if (++count < 4) preview.requestVideoFrameCallback(frame);
        };
        preview.requestVideoFrameCallback(frame);
        for (let i = 0; i < 80 && count < 4; i++)
            await new Promise(resolve => setTimeout(resolve, 100));
        return count;
    }""")
    assert frames == 4, f"Replacement camera preview stalled after {frames} frames"


def wake(page):
    # Restart the fullscreen inactivity timer even if it is about to expire.
    page.touchscreen.tap(50, 180)
    expect(page.locator(".call-card.controls-idle")).to_have_count(0)


def check_camera_interruptions(page):
    flip = page.locator("#call-flip")
    wake(page)
    # A busy second camera must leave the active hardware and mute state alone.
    page.evaluate("""() => {
        const devices = navigator.mediaDevices;
        const capture = devices.getUserMedia;
        devices.getUserMedia = async () => {
            devices.getUserMedia = capture;
            throw new DOMException("Camera in use", "NotReadableError");
        };
    }""")
    flip.tap()
    expect(page.locator(".call-notice")).to_have_text("Не вдалося перемкнути камеру")
    expect(flip).to_be_enabled()
    assert page.evaluate("""beforeFlip === tx('video') && beforeFlip.readyState === 'live' &&
        beforeFlip.enabled && !tx('audio').enabled""")

    # Deliver the second camera after Pause and wait for it to be released.
    page.evaluate("""() => {
        const devices = navigator.mediaDevices;
        const capture = devices.getUserMedia;
        window.cameraReady = new Promise(ready => {
            devices.getUserMedia = async opts => {
                devices.getUserMedia = capture;
                const stream = await capture(opts);
                window.delayedTrack = stream.getVideoTracks()[0];
                await new Promise(resolve => { window.releaseCamera = resolve; ready(true); });
                return stream;
            };
        });
    }""")
    wake(page)
    flip.tap()
    expect(flip).to_be_disabled()
    assert page.evaluate("Promise.race([cameraReady, new Promise(r => setTimeout(r, 6000, false))])")
    toggle(page, "video", True)
    page.evaluate("releaseCamera()")
    expect(flip).not_to_have_attribute("aria-busy", "true")
    assert page.evaluate("""delayedTrack.readyState === "ended" && !tx("audio").enabled &&
        tx("video") === beforeFlip && !beforeFlip.enabled""")
    toggle(page, "video", False)


def check_stalled_camera(page):
    # Freeze only the sender-side counter for this one switch. The peer's
    # genuine getStats() and the subsequent two-way media checks stay intact.
    page.evaluate("""() => {
        const sender = peers[0].getSenders().find(s => s.track === beforeFlip);
        window.stall = {sender, polls:0};
        sender.getStats = async () => {
            stall.track = sender.track;
            stall.polls++;
            return new Map([['video', {kind:'video', type:'outbound-rtp', framesEncoded:42}]]);
        };
    }""")
    try:
        wake(page)
        flip = page.locator("#call-flip")
        flip.tap()
        expect(page.locator(".call-notice")).to_contain_text("Повернули попередню камеру", timeout=9000)
        expect(flip).to_be_enabled()
        assert page.evaluate("""stall.polls > 1 && stall.track !== beforeFlip &&
            stall.track.readyState === 'ended' && tx('video') === beforeFlip &&
            beforeFlip.readyState === 'live' && beforeFlip.enabled && !tx('audio').enabled &&
            document.querySelector('#call-local').srcObject.getVideoTracks()[0] === beforeFlip""")
        check_switched_preview(page)
        print("Frozen encoder restored the prior camera and retained mute.", flush=True)
    finally:
        page.evaluate("delete stall.sender.getStats")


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
                  "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream=device-count=4"])

        def participant(client, peer, width):
            page = browser.new_page(viewport={"width": width, "height": 780}, locale="uk-UA",
                                    has_touch=True, is_mobile=True, service_workers="block")
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                       else route.abort())
            page.add_init_script(CAPTURE)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(16000)
            page.goto(base + "/messages/" + peer)
            return page

        caller = participant(a, "call_taras", 390)
        callee = participant(b, "call_anna", 320)
        caller.locator(".chat-video").tap()
        callee.locator(".incoming-call a").tap()
        expect(callee.locator('[data-answer="accept"]')).to_be_enabled()
        assert callee.evaluate("captures.length === 0 && peers.length === 0")
        callee.locator('[data-answer="accept"]').tap()
        participants = [(caller, "caller"), (callee, "callee")]
        for page, role in participants:
            if simulate:
                connect_ui_only(page)
            else:
                check_media(page, role, "on answer")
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
        wake(caller)
        mic.tap()
        expect(mic).to_have_attribute("data-state", "paused")
        assert caller.evaluate("tx('audio').readyState === 'live' && !tx('audio').enabled")
        caller.evaluate("""() => {
            window.beforeFlip = tx("video");
            window.cameraId = beforeFlip.getSettings().deviceId;
        }""")
        check_camera_interruptions(caller)
        check_stalled_camera(caller)
        if simulate:
            # This test tab has no transport and cannot encode outgoing video.
            # Exercise the no-stats fallback only in that explicitly selected mode.
            caller.evaluate("stall.sender.getStats = undefined")
        wake(caller)
        flip = caller.locator("#call-flip")
        flip.tap()
        expect(caller.locator(".call-notice")).to_have_text("Камеру перемкнено")
        assert caller.evaluate("""beforeFlip.readyState === "ended" && !tx("audio").enabled &&
            cameraId && tx("video").getSettings().deviceId !== cameraId &&
            document.querySelector("#call-local").srcObject.getVideoTracks()[0] === tx("video")""")
        check_switched_preview(caller)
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
        for page, role in participants:
            page.locator(".call-strip button").first.tap()
            expect(page.locator(".call-thread")).to_be_hidden()
            expect(page.locator("#call-remote")).to_be_visible()
        toggle(callee, "video", False)
        toggle(callee, "audio", False)
        if not simulate:
            for page, role in participants:
                check_media(page, role, "after camera switch and resume")
        wake(callee)
        callee.locator(".call-chat-open").tap()
        expect(callee.locator(".call-thread")).to_be_visible()
        callee.locator(".mini-end").tap()
        for page in (caller, callee):
            check_stopped(page)
        callee.locator(".call-return-chat").tap()
        expect(callee.locator(".bubble-row .bubble > p")).to_have_text([body])
        print("Call controls, in-call chat, delivery retry and teardown verified.", flush=True)
        assert not errors, errors
        browser.close()


def verify_call(*, simulate=False):
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "call.db"), str(Path(tmp) / "uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port, simulate)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate-transport", action="store_true",
                        help="Use simulated connection states after real SDP negotiation, skip RTP checks.")
    verify_call(simulate=parser.parse_args().simulate_transport)

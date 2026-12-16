"""Two local Chromium participants with synthetic devices and local ICE only.

Set ORYSA_TEST_MEDIA_FLOW=1 to additionally require remote playback on
machines that allow direct WebRTC traffic between local browsers.
"""
from pathlib import Path
from shutil import which
import tempfile
import threading
import json
import os
import time
import sys

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_recovery(port, expect_turn=False):
    url = f"http://127.0.0.1:{port}"
    owner, guest = Client(port), Client(port)
    for client, name in [(owner, "owner"), (guest, "guest")]:
        assert client.request("POST", "/register", data={
            "username": "demo_" + name, "display_name": name,
            "password":"temporary123", "date_of_birth":"1990-01-01",
            "rules_accepted":"1"})[0] == 303
    owner.post_json("/groups", {"name":"Студія", "slug":"studio"})
    guest.post_json("/groups/studio/join", {})
    status, _, body = owner.post_json("/groups/studio/channels", {"name":"Ефір", "kind":"chat"})
    assert status == 201
    path = url + "/groups/studio/channels/" + str(json.loads(body)["id"]) + "/call"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        errors = []

        def join(client):
            p = browser.new_page(locale="uk-UA", viewport={"width":390, "height":844},
                                 service_workers="block")
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.context.add_cookies([{"name":k, "value":v, "url":url} for k,v in client.cookies.items()])
            p.add_init_script("""
              window.pcs = [];
              window.RTCPeerConnection = class extends RTCPeerConnection {
                constructor(config) { super({iceServers:[]}); window.suppliedIce = config.iceServers; pcs.push(this); }
              };
              window.requests = [];
              const devices = navigator.mediaDevices;
              const get = devices.getUserMedia.bind(devices);
              devices.getUserMedia = async opts => {
                requests.push(opts);
                if (window.deny) throw new DOMException("No", "NotAllowedError");
                if (window.delay) await new Promise(resolve => window.grant = resolve);
                const s = await get(opts);
                window.latest = s;
                return s;
              };
              window.sender = kind => pcs[0].getSenders().find(s => s.track.kind === kind);
              window.disconnect = kind => {
                const t = sender(kind).track;
                t.stop();
                t.dispatchEvent(new Event("ended"));
              };
            """)
            p.goto(path)
            p.locator('[data-group-call-mode="video"]').click()
            expect(p.locator("video.self-preview")).to_be_visible(timeout=15000)
            return p

        def wait_until(p, expression, arg=None):
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if p.evaluate(expression, arg):
                    return
                p.wait_for_timeout(200)
            raise AssertionError((expression, errors, p.evaluate("pcs.map(pc => [pc.connectionState, pc.signalingState])")))

        page = join(owner)
        other = join(guest)
        for participant in (page, other):
            wait_until(participant, "!!pcs[0]?.currentRemoteDescription && !!pcs[0]?.currentLocalDescription")
            assert participant.evaluate("suppliedIce.length") == (2 if expect_turn else 1)
            if expect_turn:
                assert participant.evaluate("""suppliedIce[1].urls[0] === 'turn:relay.invalid:3478' &&
                    !!suppliedIce[1].credential && !!suppliedIce[1].username""")
        playback = os.environ.get("ORYSA_TEST_MEDIA_FLOW") == "1"
        if playback:
            wait_until(page, "pcs[0]?.connectionState === 'connected'")
        remote = other.locator("video:not(.self-preview)")
        expect(remote).to_be_visible(timeout=12000)
        microphone = page.locator("#group-call-mute")
        camera = page.locator("#group-call-camera")
        microphone.click()
        expect(microphone).to_be_enabled()
        page.evaluate("disconnect('audio')")
        expect(microphone).to_have_text("Підключити мікрофон")
        assert page.evaluate("requests.length === 1")
        microphone.click()
        expect(microphone).to_have_text("Увімкнути мікрофон")
        assert page.evaluate("!requests[1].video && !sender('audio').track.enabled && sender('audio').track.readyState === 'live'")
        page.evaluate("disconnect('video'); window.deny = true")
        expect(camera).to_have_text("Підключити камеру")
        expect(page.locator("video.self-preview")).to_be_hidden()
        camera.click()
        expect(camera).to_be_enabled()
        expect(camera).to_have_text("Підключити камеру")
        # Failed sender negotiation must close the replacement track.
        page.evaluate("""() => { window.deny = false;
            sender('video').replaceTrack = () => Promise.reject(new Error('test')); }""")
        camera.click()
        expect(camera).to_have_text("Підключити камеру")
        assert page.evaluate("latest.getVideoTracks()[0].readyState === 'ended'")
        page.evaluate("delete sender('video').replaceTrack")
        camera.click()
        expect(page.locator("video.self-preview")).to_be_visible()
        assert page.evaluate("!requests[4].audio && sender('video').track === latest.getVideoTracks()[0] && !sender('audio').track.enabled")
        if playback:
            frames = remote.evaluate("v => v.getVideoPlaybackQuality().totalVideoFrames")
            wait_until(other, """n => document.querySelector('video:not(.self-preview)')
                .getVideoPlaybackQuality().totalVideoFrames > n + 5""", arg=frames)
        camera.click()
        page.evaluate("disconnect('video')")
        camera.click()
        expect(camera).to_have_text("Відновити відео")
        assert page.evaluate("!sender('video').track.enabled")
        page.evaluate("disconnect('video'); window.delay = true")
        camera.click()
        expect(camera).to_be_disabled()
        page.locator("#group-call-leave").click()
        page.evaluate("window.latest = null; grant()")
        wait_until(page, "latest?.getTracks().every(t => t.readyState === 'ended')")
        expect(page.locator("#group-call-leave")).to_be_hidden()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_recovery(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

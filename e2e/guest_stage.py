"""Invited guest and host with duplex audio and video in separate browser contexts with synthetic media."""
import argparse
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from relay_peer import install_peer


def check(port, negotiation_only):
    url = f"http://127.0.0.1:{port}"
    host = register(port, "video_host")
    viewer = register(port, "video_fan")
    assert host.post_json("/live/start", {"title": "Video"})[0] == 201
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        def enter(user):
            page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":640},
                                    service_workers="block")
            install_peer(page, False)
            page.context.add_cookies([{"name": k, "value": v, "url":url} for k,v in user.cookies.items()])
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.add_init_script("""Object.defineProperty(navigator,'connection',{value:{saveData:true}});
              window.tracks = [];
              const media = navigator.mediaDevices, get = media.getUserMedia.bind(media);
              media.getUserMedia = async opts => {
                const stream = await get(opts);
                tracks.push(...stream.getTracks());
                return stream;
              };""")
            page.goto(url+"/live/video_host")
            expect(page.locator(".live-camera")).to_be_visible()
            assert page.evaluate("tracks.length === 0 && document.documentElement.scrollWidth <= innerWidth")
            return page

        def start(page):
            page.locator(".live-camera").click()
            page.locator("dialog[open] .btn-primary").click()

        def frames(page):
            video = page.locator(".live-video")
            expect(video).to_be_visible(timeout=18000)
            expect(page.locator(".live-room .avatar-3d")).to_be_hidden()
            assert video.evaluate("""v => new Promise(resolve => {
              setTimeout(() => resolve(false), 4000);
              v.requestVideoFrameCallback(() => resolve(!v.paused && v.videoWidth > 0));
            })""")

        a = enter(host)
        b = enter(viewer)
        c = enter(register(port,"video_spectator"))
        for page in (a, b, c):
            page.set_default_timeout(11000)
            expect(page.locator(".guest-open")).to_be_visible()
        # The host and guest use the existing one-way live stream to talk back.
        start(a)
        frames(a)
        a.locator(".live-sound").click()
        expect(a.locator(".live-sound")).to_have_attribute("aria-pressed", "true")
        if not negotiation_only:
            start(b)
            frames(b)
            b.locator(".live-sound").click()
            expect(b.locator(".live-sound")).to_have_attribute("aria-pressed", "true", timeout=12000)
        b.locator(".guest-open").click()
        b.locator(".guest-request").click()
        a.locator(".guest-open").click()
        a.locator(".guest-invite").click()
        expect(b.locator(".guest-video")).to_be_visible()
        assert b.evaluate("tracks.length === 0")
        b.locator(".guest-video").click()
        expect(b.locator(".guest-tile")).to_be_visible()
        assert b.evaluate("tracks.length === 2 && document.querySelector('.guest-screen').muted")
        c.locator(".guest-open").click()
        for page in (a, c):
            page.locator(".guest-watch").click()
            page.wait_for_function("""() => {
              const stream = document.querySelector('.guest-screen').srcObject;
              return stream?.getVideoTracks().length === 1 && stream.getAudioTracks().length === 1 &&
                allPeers.some(p => p.localDescription && p.remoteDescription && p.signalingState === "stable");
            }""", timeout=13000)
            if not negotiation_only:
                page.wait_for_function("()=>document.querySelector('.guest-screen').videoWidth>0", timeout=16000)
                if page.locator(".guest-screen").evaluate("v=>v.muted || v.paused"):
                    page.locator(".guest-sound").click()
                page.wait_for_function("""() => {
                  const video = document.querySelector('.guest-screen');
                  return !video.muted && !video.paused;
                }""", timeout=5000)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert c.evaluate("tracks.length === 0")
        if not negotiation_only:
            for page in (a, b, c):
                page.wait_for_function("""async () => {
                  const reports = await Promise.all(allPeers.map(p => p.getStats()));
                  return reports.some(r => [...r.values()].some(s => s.type === 'inbound-rtp'
                    && s.kind === 'audio' && s.bytesReceived > 0 && s.totalAudioEnergy > 0));
                }""", timeout=12000)
        b.locator(".guest-sound").click()
        assert b.evaluate("!tracks.find(t => t.kind === 'audio').enabled")
        c.locator(".guest-stop").click()
        expect(c.locator(".guest-tile")).to_be_hidden()
        a.locator(".guest-open").click()
        a.locator(".guest-remove").click()
        expect(b.locator(".guest-tile")).to_be_hidden(timeout=8000)
        assert b.evaluate("tracks.every(t => t.readyState === 'ended')")
        assert a.evaluate("tracks.some(t => t.readyState === 'live')")
        # A second invitation allows a fresh audio-only consent, never a cached video grant.
        a.locator(".guest-sheet .broadcast-icon").click()
        b.locator(".guest-open").click()
        b.locator(".guest-request").click()
        a.locator(".guest-open").click()
        a.locator(".guest-invite").click()
        b.locator(".guest-audio").click()
        expect(b.locator(".guest-tile")).to_be_visible()
        expect(b.locator(".guest-screen")).to_be_hidden()
        assert b.evaluate("tracks.length === 3 && tracks[2].kind === 'audio'")
        # An externally ended device track must never be published further.
        b.evaluate("tracks[2].stop()")
        expect(b.locator(".guest-tile")).to_be_hidden(timeout=7000)
        expect(a.locator(".guest-remove")).to_be_hidden(timeout=7000)
        assert not errors, errors
        browser.close()


def run(negotiation_only=False):
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, negotiation_only)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--negotiation-only", action="store_true", help="For loopback-only sandboxes without ICE candidates. Exchange real SDP but skip RTP checks.")
    args = parser.parse_args()
    run(args.negotiation_only)

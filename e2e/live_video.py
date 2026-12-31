"""One-way live video in separate browser contexts with synthetic media."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from relay_peer import install_peer


def check(port):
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
            page.on("crash", lambda _: errors.append("live room crashed"))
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
            try:
                expect(video).to_be_visible(timeout=18000)
            except AssertionError as error:
                # Preserve the failure and distinguish a missing route from
                # decoder/autoplay issues without printing SDP or addresses.
                state = page.evaluate("""() => allPeers.map(pc => ({
                    connection:pc.connectionState, gathering:pc.iceGatheringState,
                    candidates:[pc.localDescription,pc.remoteDescription].map(
                        desc => desc ? (desc.sdp.match(/^a=candidate:/gm) || []).length : null)
                }))""")
                raise AssertionError(f"Live frames missing. Peer states {state}, errors {errors}") from error
            expect(page.locator(".live-room .avatar-3d")).to_be_hidden()
            assert video.evaluate("""v => new Promise(resolve => {
              setTimeout(() => resolve(false), 4000);
              v.requestVideoFrameCallback(() => resolve(!v.paused && v.videoWidth > 0));
            })""")

        a = enter(host)
        assert host.post_json("/settings/privacy", {"is_private":"1"})[0] == 200
        start(a)
        expect(a.locator(".broadcast-status")).to_contain_text("публічного")
        assert a.evaluate("tracks.length === 0")
        assert host.post_json("/settings/privacy", {"is_private":"0"})[0] == 200
        b = enter(viewer)
        start(a)
        frames(a)
        assert a.evaluate("tracks.length === 1 && tracks[0].kind === 'video'")
        a.locator(".live-options summary").click()
        a.get_by_text("Дзеркало", exact=True).click()
        a.locator(".lens-tools select").select_option(label="Бузок")
        a.get_by_label("Масштаб").press("End")
        a.get_by_label("Яскравість").press("End")
        a.get_by_label("Повернути на 90°").click()
        a.locator(".live-options summary").click()
        start(b)
        frames(b)
        expect(b.locator(".live-waiting")).to_be_hidden()
        assert b.locator(".live-video").evaluate("v => v.videoWidth < v.videoHeight")
        assert b.locator(".live-video").evaluate("""v => {
          const ctx = document.createElement('canvas').getContext('2d');
          ctx.drawImage(v,0,0,1,1);
          return Math.min(...ctx.getImageData(0,0,1,1).data) >= 110;
        }""")
        expect(b.locator(".live-options")).to_be_hidden()
        a.locator(".live-sound").click()
        expect(a.locator(".live-sound")).to_have_attribute("aria-pressed", "true")
        b.locator(".live-sound").click()
        expect(b.locator(".live-sound")).to_have_attribute("aria-pressed", "true", timeout=12000)
        assert b.evaluate("""async () => {
          for (let i=0; i<60; i++) {
            const stats = await peerUnderTest.getStats();
            if ([...stats.values()].some(s => s.type === 'inbound-rtp' &&
                s.kind === 'audio' && s.bytesReceived > 0 && s.totalAudioEnergy > 0)) return true;
            await new Promise(resolve => setTimeout(resolve, 150));
          }
          return false;
        }""")
        a.locator(".live-sound").click()
        assert a.evaluate("tracks.find(t=>t.kind==='audio').readyState==='ended'")
        frames(b)
        assert b.evaluate("tracks.length === 0")
        a.locator(".live-camera").click()
        assert a.evaluate("tracks.every(t => t.readyState === 'ended')")
        expect(a.locator(".live-video")).to_be_hidden()
        expect(b.locator(".live-video")).to_be_hidden(timeout=20000)
        for page in (a, b):
            # A muted track hides video before the recovery window expires.
            expect(page.locator(".live-room .avatar-3d")).to_be_visible(timeout=26000)
            expect(page.locator(".live-waiting")).to_be_hidden()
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

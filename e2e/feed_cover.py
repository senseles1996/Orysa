"""A Studio cover must not move the real player or fetch video on Save-Data."""
import json
from pathlib import Path
import re
from shutil import which
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(tmp, port):
    url = f"http://127.0.0.1:{port}"
    clip = tmp / "two-colours.mp4"
    # Red for 0–2s (playback starts at 0.5s), blue for 2–4s (cover at 3s).
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "color=red:s=320x180:d=2[r];color=blue:s=320x180:d=2[b];"
                    "[r][b]concat=n=2:v=1:a=0", "-c:v", "libx264", "-threads", "1",
                    str(clip)], check=True)
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "cover_demo", "display_name": "Автор", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    status, _, raw = user.post_multipart("/posts", fields={"body": "Колір"},
                                         file_field="image", filename=clip.name,
                                         file_bytes=clip.read_bytes(), file_type="video/mp4")
    assert status == 201
    post = json.loads(raw)
    assert user.request("POST", f"/studio/edit/{post['id']}", {
        "csrf_token": user.csrf(), "trim_start": "0.5", "trim_end": "3.5",
        "speed": "1.5", "cover_at": "3"})[0] == 303
    assert "data-cover-at" not in user.request("GET", "/watch")[2]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 700},
                                reduced_motion="reduce", service_workers="block")
        # Disable the HTTP cache so a repeated probe cannot go unnoticed.
        page.route("**/*", lambda route: route.continue_())
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        # Signed-out visitors enter through the landing page at /.
        feed = url + "/?feed=all"
        page.goto(feed)
        video = page.locator("video[data-cover-at]")
        expect(video).to_have_attribute("preload", "none")
        video.scroll_into_view_if_needed()
        expect(video).to_have_attribute("poster", re.compile("^data:image/jpeg"), timeout=10000)
        assert video.evaluate("""async v => {
            const image = new Image();
            image.src = v.poster;
            await image.decode();
            const ctx = document.createElement("canvas").getContext("2d");
            ctx.drawImage(image, 0, 0, 1, 1);
            const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
            return b > 220 && r < 30 && v.paused && v.currentTime === 0;
        }""")
        assert video.evaluate("""async v => {
            await v.play();
            v.pause();
            return v.currentTime >= 0.5 && v.currentTime < 2 && v.playbackRate === 1.5;
        }""")
        # Simulate a decoder that notifies us only after seeked. An early draw
        # would silently produce an empty (black) JPEG on some mobile browsers.
        delayed = browser.new_page(viewport={"width": 390, "height": 700},
                                   reduced_motion="reduce", service_workers="block")
        delayed.add_init_script("""
          HTMLVideoElement.prototype.requestVideoFrameCallback = function(callback) {
            this.addEventListener("seeked", () => {
              setTimeout(() => {
                window.coverFrameReady = true;
                callback(performance.now(), {mediaTime:this.currentTime});
              }, 90);
            }, {once:true});
            return 10;
          };
          const draw = CanvasRenderingContext2D.prototype.drawImage;
          CanvasRenderingContext2D.prototype.drawImage = function(source, ...args) {
            if (source instanceof HTMLVideoElement && !source.isConnected) {
              window.coverDrawnBeforeFrame = !window.coverFrameReady;
            }
            return draw.call(this, source, ...args);
          };
        """)
        delayed.goto(feed)
        target = delayed.locator("video[data-cover-at]")
        target.scroll_into_view_if_needed()
        expect(target).to_have_attribute("poster", re.compile("^data:image/jpeg"), timeout=10000)
        assert delayed.evaluate("window.coverDrawnBeforeFrame === false")
        delayed.close()
        # Exercise the no-frame-callback fallback in the dynamically loaded feed.
        page.add_init_script("HTMLVideoElement.prototype.requestVideoFrameCallback = undefined")
        # With a cover alone the native playback controls keep the chosen speed.
        assert user.request("POST", f"/studio/edit/{post['id']}", {
            "csrf_token": user.csrf(), "cover_at": "3"})[0] == 303
        for index in range(20):
            assert user.post_json("/posts", {"body": f"Допис {index}"})[0] == 201
        page.reload()
        expect(video).to_have_count(0)
        page.locator("[data-infinite-next]").scroll_into_view_if_needed()
        video.scroll_into_view_if_needed()
        expect(video).to_have_attribute("poster", re.compile("^data:image/jpeg"), timeout=10000)
        assert video.evaluate("""async v => {
            v.playbackRate = 1.25;
            await v.play();
            v.pause();
            return v.playbackRate === 1.25;
        }""")
        page.add_init_script("Object.defineProperty(navigator, 'connection', {value:{saveData:true}})")
        requests.clear()
        page.goto(feed + "&page=2")
        video.scroll_into_view_if_needed()
        expect(video).to_be_in_viewport()
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert url + post["image_url"] not in requests
        assert user.post_json("/posts", {"repost_of": post["id"]})[0] == 201
        page.goto(feed)
        repost = page.locator("article.post").first
        expect(repost.locator(".repost-embed video[data-cover-at]")).to_have_count(1)
        expect(repost.locator(".post-look")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(Path(folder), server.server_port)
        finally:
            server.shutdown()
            server.server_close()

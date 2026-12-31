"""Real home feed, one image request, and a frame-safe transition to playback."""
import json
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    client = register(port, "frame_reader")

    def upload(data, filename, mime):
        status, _, body = client.post_multipart(
            "/posts", fields={"body": "Тест медіа"}, file_field="image", filename=filename,
            file_bytes=data, file_type=mime)
        assert status == 201, body
        return json.loads(body)

    # A second of actual black frames followed by a blue sky.
    movie = subprocess.check_output([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=skyblue:s=240x160:d=5:r=15",
        "-vf", "drawbox=w=iw:h=ih:color=black:t=fill:enable='lt(t,1)'",
        "-c:v", "libvpx", "-threads", "1", "-f", "webm", "pipe:1"])
    clip = upload(movie, "demo.webm", "video/webm")
    photo = upload((Path(__file__).resolve().parents[1] / "static/icon-192.png").read_bytes(),
                   "cover.png", "image/png")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        errors = []
        for limited in (False, True):
            page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                    reduced_motion="reduce", service_workers="block",
                                    is_mobile=True, has_touch=True)
            page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in client.cookies.items()])
            page.add_init_script("""
              window.warmed = [];
              const decode = HTMLImageElement.prototype.decode;
              HTMLImageElement.prototype.decode = function() {
                if (this.matches('article.post > img.post-image')) warmed.push(this.src);
                return decode.call(this);
              };
              Object.defineProperty(navigator,'connection',{value:{effectiveType:'4g',saveData:
            """ + json.dumps(limited) + "}})")
            requests = []
            page.on("request", lambda req: requests.append(req.url))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base + "/") else r.abort())
            page.goto(base + "/?feed=all")
            image = page.locator("#post-" + str(photo["id"]) + " img.post-image")
            expect(image).to_have_attribute("fetchpriority", "high")
            expect(image).to_have_attribute("loading", "eager")
            expect(image).to_have_js_property("naturalWidth", 192)
            if not limited:
                page.wait_for_function("() => warmed.length > 0")
            assert page.evaluate("warmed.length") == (0 if limited else 1)
            assert requests.count(base + photo["image_url"]) == 1
            card = page.locator("#post-" + str(clip["id"]))
            video = card.locator("video")
            video.scroll_into_view_if_needed()
            if limited:
                assert base + clip["image_url"] not in requests
                assert video.evaluate("v=>!v.poster && v.paused")
            else:
                page.wait_for_function("()=>document.querySelector('.feed-clip video').poster.startsWith('data:image/jpeg')")
            video.evaluate("""v => v.addEventListener("playing", () => {
              const layer = v.parentElement.querySelector(".media-curtain");
              window.held = !!layer && getComputedStyle(layer).pointerEvents === "none" &&
                v.controls && !v.paused && (!v.poster || layer.querySelector('img')?.src === v.poster);
            }, {once:true})""")
            card.locator(".clip-play").tap()
            page.wait_for_function("()=>window.held !== undefined")
            assert page.evaluate("held")
            expect(card.locator(".media-curtain")).to_have_count(0, timeout=10000)
            assert video.evaluate("v => v.currentTime >= 1 && v.controls")
            page.close()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/db", tmp + "/media")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

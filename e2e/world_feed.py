"""Exercise Watch with a real vertical upload and a second account."""
import json
from pathlib import Path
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
    clip = tmp / "portrait.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=270x480:rate=10:duration=3", "-c:v", "libvpx",
                    "-threads", "1", "-movflags", "+faststart", str(clip)], check=True)
    author, viewer = Client(port), Client(port)
    for client, handle, name in ((author, "clip_author", "Софія Коваль"),
                                 (viewer, "clip_viewer", "Читач")):
        assert client.request("POST", "/register", data={
            "username": handle, "display_name": name, "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    status, _, raw = author.post_multipart("/posts", fields={"body": "Перший сніг у Карпатах"},
                                           file_field="image", filename=clip.name,
                                           file_bytes=clip.read_bytes(), file_type="video/webm")
    assert status == 201
    post_id = json.loads(raw)["id"]
    permalink = f"/posts/{post_id}/comments"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(has_touch=True, locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5500)
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in viewer.cookies.items()])
        page.add_init_script("""Object.defineProperty(navigator, "share", {
            value: async ({url}) => { window.shared = url; }
        })""")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url + "/watch?mode=latest")
        video = page.locator(".slide:not([data-studio-film]) video")
        page.wait_for_function("""() => {
            const v=document.querySelector('.slide:not([data-studio-film]) video');
            return v.paused && v.currentTime===0 && v.poster.startsWith("data:image/");
        }""", timeout=12000)
        room = page.locator(".watch-world")
        expect(room).to_have_count(0)
        expect(page.locator(".slide img.post-image, .slide-avatar")).to_have_count(0)
        expect(page.locator(".watch-live")).to_have_attribute("href", "/live")
        expect(page.locator(".watch-exit")).to_be_visible()
        expect(page.locator(".watch-identity")).to_contain_text("Софія Коваль")
        expect(page.locator(".watch-identity")).to_contain_text("@clip_author")
        expect(page.locator(".rail-btn:has([data-comment-count])")).to_have_attribute("href", permalink)
        expect(page.locator('.bottom-nav a[href="/"]')).to_have_attribute("aria-current", "location")
        # Respect reduced motion on entry. Request metadata before seeking.
        video.evaluate("v => v.preload='metadata'")
        seek = page.get_by_role("slider", name="Позиція відео")
        expect(seek).to_be_visible()
        page.evaluate("document.fonts.ready")
        for width, height in ((390, 844), (320, 640), (844, 390), (568, 320)):
            page.set_viewport_size({"width": width, "height": height})
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            assert video.evaluate("""v => v.offsetWidth === innerWidth &&
                v.offsetHeight === innerHeight && getComputedStyle(v).objectFit === 'cover'"""), width
            blocked = page.locator(".watch-play,.watch-sound,.watch-fit,.watch-seek,"
                                   ".bottom-nav a,.watch-tabs a,.rail-btn").evaluate_all("""
                links => links.filter(a => {
                    const r = a.getBoundingClientRect();
                    return !a.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
                }).map(a => a.className || a.href)
            """)
            assert not blocked, (width, blocked)
            assert page.locator("nav.bottom-nav").evaluate("""nav => {
                const dock = nav.getBoundingClientRect();
                const labels = [...nav.querySelectorAll("a > span:last-child")];
                return labels.length && labels.every(el => {
                    const r = el.getBoundingClientRect();
                    return r.height > 0 && r.bottom <= dock.bottom+1 && r.top >= dock.top-1;
                });
            }"""), ("Cropped Watch navigation", width, height)
            assert page.evaluate("""() => {
                const top = document.querySelector('.bottom-nav').getBoundingClientRect().top;
                return [...document.querySelectorAll('.watch-seek,.slide .watch-progress,.slide .watch-time')]
                    .every(el => el.getBoundingClientRect().bottom <= top);
            }"""), width
        page.set_viewport_size({"width": 390, "height": 844})
        seek.tap()
        assert video.evaluate("v => v.paused && Math.abs(v.currentTime - 1.5) < .07")
        seek.press("ArrowRight")
        assert video.evaluate("v => v.paused && Math.abs(v.currentTime - 2.5) < .07")
        seek.press("Home")
        expect(video).to_have_js_property("currentTime", 0)
        # A double tap likes the paused clip without toggling playback.
        like = page.locator(".slide-rail [data-like]")
        for _ in range(2):
            page.touchscreen.tap(180, 300)
            page.wait_for_timeout(240)
        expect(like).to_have_attribute("aria-pressed", "true")
        page.wait_for_timeout(320)
        expect(video).to_have_js_property("paused", True)
        like.click()
        expect(like).to_have_attribute("aria-pressed", "false")
        page.locator(".watch-play").click()
        expect(video).to_have_js_property("paused", False)
        page.locator(".watch-sound").click()
        expect(video).to_have_js_property("muted", False)
        page.locator(".rail-btn:has([data-comment-count])").first.click()
        expect(page.locator("dialog.fluid-thread .thread-entry")).to_be_visible()
        expect(seek).to_be_hidden()
        page.wait_for_function("() => document.querySelector('.slide video').offsetHeight < innerHeight / 2")
        page.keyboard.press("Escape")
        expect(page.locator("dialog.fluid-thread")).to_have_count(0)
        page.wait_for_function("() => document.querySelector('.slide video').offsetHeight === innerHeight")
        page.locator(".watch-fit").click()
        expect(video).to_have_js_property("controls", True)
        expect(seek).to_be_hidden()
        expect(page.locator(".bottom-nav")).to_be_hidden()
        page.wait_for_function("() => document.querySelector('.slide video').offsetHeight === innerHeight")
        page.keyboard.press("Escape")
        expect(video).to_have_js_property("controls", False)
        expect(page.locator(".bottom-nav")).to_be_visible()
        page.locator(".watch-share").click()
        assert page.evaluate("window.shared") == url + permalink
        for selector in ("[data-bookmark]", "[data-like]"):
            button = page.locator(".slide-rail " + selector)
            button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
        assert author.request("POST", f"/studio/edit/{post_id}", {
            "csrf_token": author.csrf(), "trim_start": "0.5", "trim_end": "2.5"})[0] == 303
        page.reload()
        video.evaluate("v => v.preload='metadata'")
        expect(seek).to_have_attribute("max", "2")
        seek.press("End")
        assert video.evaluate("v => v.paused && v.currentTime > 2.4 && v.currentTime < 2.5")
        seek.press("Home")
        expect(video).to_have_js_property("currentTime", 0.5)
        rect = seek.bounding_box()
        page.mouse.move(rect["x"] + 4, rect["y"] + 22)
        page.mouse.down()
        page.mouse.move(rect["x"] + rect["width"] / 2, rect["y"] + 22)
        expect(page.locator(".watch-time")).to_have_text("0:01 / 0:02")
        expect(video).to_have_js_property("currentTime", 0.5)
        page.mouse.up()
        assert video.evaluate("v => v.paused && Math.abs(v.currentTime - 1.5) < .07")
        expect(page.locator(".watch-save")).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".slide-rail [data-like-count]")).to_have_text("1")
        page.locator(".watch-byline .author-name").click()
        expect(page).to_have_url(url + "/profile/clip_author")
        assert viewer.post_json("/users/clip_author/block")[0] == 200
        page.goto(url + "/watch?mode=latest")
        expect(room).to_have_count(0)
        expect(video).to_have_count(0)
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

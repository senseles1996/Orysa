"""Exercise Watch with a real vertical upload and a second account."""
import json
import os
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


def check_recovery(browser, url, viewer):
    """Fail a real upload, retry on the same slide, and exercise a stalled load."""
    page = browser.new_page(locale="uk-UA", viewport={"width":390, "height":844},
                            has_touch=True, is_mobile=True, service_workers="block")
    page.set_default_timeout(9000)
    page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in viewer.cookies.items()])
    errors, requests, pending = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def transport(route):
        requests.append(route.request.url)
        if len(requests) == 1:
            route.abort("failed")
        elif len(requests) == 2:
            pending.append(route)
        else:
            route.continue_()

    page.route("**/media/*.webm", transport)
    page.goto(url+"/watch")
    original = page.locator(".slide video").element_handle()
    retry = page.get_by_role("button", name="Повторити")
    expect(retry).to_be_visible()
    for w,h in [(390,844),(320,568),(568,320),(844,390)]:
        page.set_viewport_size({"width":w, "height":h})
        page.wait_for_timeout(270)
        assert retry.evaluate("""b=>{
            const r=b.getBoundingClientRect();
            return r.height>=44 && b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
        }""")
        assert page.locator("nav.bottom-nav").evaluate("""nav => {
            const dock=nav.getBoundingClientRect();
            return [...nav.querySelectorAll('a > span:last-child')].every(s=>{
                const r=s.getBoundingClientRect();
                return r.bottom<=dock.bottom+1 && r.top>=dock.top-1;
            });
        }""")
        if os.environ.get("WATCH_SHOTS"):
            page.screenshot(path=str(Path(os.environ["WATCH_SHOTS"])/f"retry-{w}.png"))
    assert len(requests)==1
    page.set_viewport_size({"width":390, "height":844})
    retry.tap()
    expect(page.locator(".watch-media-error.waiting")).to_be_visible()
    expect(retry).to_be_hidden()
    assert len(requests)==2 and len(pending)==1
    expect(retry).to_be_visible(timeout=14000)
    assert len(requests)==2
    retry.tap()
    pending.pop().abort("aborted")  # Release the intercepted, superseded request.
    page.wait_for_function("() => document.querySelector('.slide video').currentTime>0")
    expect(page.locator(".watch-media-error")).to_have_count(0)
    assert len(requests)>=3 and len(set(requests))==1
    assert original.evaluate("v=>v===document.querySelector('.slide video') && v.muted && !v.paused")
    assert not errors, errors
    page.close()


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
    permalink = f"/posts/{json.loads(raw)['id']}/comments"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        check_recovery(browser, url, viewer)
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5500)
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in viewer.cookies.items()])
        page.add_init_script("""Object.defineProperty(navigator, "share", {
            value: async ({url}) => { window.shared = url; }
        })""")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url + "/watch")
        video = page.locator(".slide video")
        page.wait_for_function("""() => {
            const v=document.querySelector('.slide video');
            return v.paused && v.currentTime===0 && v.poster.startsWith("data:image/");
        }""", timeout=12000)
        room = page.locator(".watch-world")
        expect(room).to_have_attribute("href", "/profile/clip_author#world-room")
        expect(page.locator(".watch-identity")).to_contain_text("Софія Коваль")
        expect(page.locator(".watch-identity")).to_contain_text("@clip_author")
        expect(page.locator(".rail-btn:has([data-comment-count])")).to_have_attribute("href", permalink)
        expect(page.locator('.bottom-nav a[href="/"]')).to_have_attribute("aria-current", "location")
        for width, height in ((390, 844), (320, 640), (844, 390), (568, 320)):
            page.set_viewport_size({"width": width, "height": height})
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            assert video.evaluate("""v => v.offsetWidth === innerWidth &&
                v.offsetHeight === innerHeight && getComputedStyle(v).objectFit === 'cover'"""), width
            blocked = page.locator(".watch-world,.watch-play,.watch-sound,.watch-fit,"
                                   ".watch-compose,.bottom-nav a,.watch-tabs a,.rail-btn").evaluate_all("""
                links => links.filter(a => {
                    const r = a.getBoundingClientRect();
                    return !a.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
                }).map(a => a.className || a.href)
            """)
            assert not blocked, (width, blocked)
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator(".watch-play").click()
        expect(video).to_have_js_property("paused", False)
        page.locator(".watch-sound").click()
        expect(video).to_have_js_property("muted", False)
        page.locator(".watch-fit").click()
        expect(video).to_have_js_property("controls", True)
        expect(page.locator(".bottom-nav")).to_be_hidden()
        page.keyboard.press("Escape")
        expect(video).to_have_js_property("controls", False)
        page.locator(".watch-share").click()
        assert page.evaluate("window.shared") == url + permalink
        for selector in ("[data-bookmark]", "[data-like]"):
            button = page.locator(".slide-rail " + selector)
            button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
        page.reload()
        expect(page.locator(".watch-save")).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".slide-rail [data-like-count]")).to_have_text("1")
        room.click()
        expect(page).to_have_url(url + "/profile/clip_author#world-room")
        assert viewer.post_json("/users/clip_author/block")[0] == 200
        page.goto(url + "/watch")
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

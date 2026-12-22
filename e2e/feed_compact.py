"""Check compact media, reactions, comment entry and touch navigation in the home feed."""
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
    author = Client(port)
    author.cookies.update(lang="uk")
    assert author.request("POST", "/register", data={
        "username": "andrii", "display_name": "Андрій", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    assert author.post_json("/groups", {"name": "Orysa"})[0] == 201
    assert author.post_multipart("/posts", fields={"body": "Вечір", "group_slug": "orysa"},
                                 file_field="image", filename="photo.png",
                                 file_bytes=(ROOT / "static/icon-192.png").read_bytes())[0] == 201
    # VP8 is available even on Chromium builds without an H.264 decoder.
    clip = tmp / "sea.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "color=blue:s=320x180:d=1", "-c:v", "libvpx", "-threads", "1",
                    str(clip)], check=True)
    status, _, raw = author.post_multipart("/posts", fields={"body": ""}, file_field="image",
                                          filename=clip.name, file_bytes=clip.read_bytes(),
                                          file_type="video/webm")
    assert status == 201, raw
    asset = url + json.loads(raw)["image_url"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, locale="uk-UA", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in author.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        # Make preview eligibility independent of the CI host's network estimate.
        page.add_init_script("""Object.defineProperty(navigator, 'connection', {
            value:{saveData:false, effectiveType:'4g'}
        })""")
        page.goto(url)
        first, second = page.locator("article.post").first, page.locator("article.post").nth(1)
        player = first.locator("video.post-video")
        player.scroll_into_view_if_needed()
        expect(player).to_be_in_viewport()
        expect(player).to_have_attribute("poster", re.compile("^data:image/jpeg"), timeout=10000)
        assert player.evaluate("""async v => {
            const image = new Image();
            image.src = v.poster;
            await image.decode();
            const context = document.createElement('canvas').getContext('2d');
            context.drawImage(image, 0, 0, 1, 1);
            const [r, g, b] = context.getImageData(0, 0, 1, 1).data;
            return b > 200 && r < 30 && g < 30;
        }""")
        assert player.evaluate("v => v.paused && v.playsInline && !v.currentTime && v.preload === 'none'")
        expect(second.locator(".group-chip")).to_have_accessible_name("Спільнота Orysa")
        expect(second.locator(".group-chip")).to_have_attribute("href", "/groups/orysa")
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            # Measure layout, independent of the native media controls and animation.
            assert first.evaluate("""a => {
                const img = a.nextElementSibling.querySelector("img.post-image");
                const video = a.querySelector("video");
                const top = el => { let n=0; for (;el;el=el.offsetParent) n+=el.offsetTop; return n; };
                return top(img)-top(video)-video.offsetHeight <= 160 &&
                    document.documentElement.scrollWidth <= innerWidth &&
                    [...a.querySelectorAll(".post-actions > .like-btn, .post-actions > details > summary, .btn-send")]
                      .filter(el=>el.getClientRects().length)
                      .every(el=>el.offsetWidth>=44 && el.offsetHeight>=44);
            }""")
        for name in ("reaction", "share"):
            menu = first.locator(f"details.{name}-menu")
            menu.locator(":scope > summary").tap()
            panel = menu.locator(":scope > div")
            expect(panel).to_be_in_viewport(ratio=.99)
            assert panel.evaluate("p=>p.scrollWidth<=p.clientWidth+1")
            page.keyboard.press("Escape")
            expect(panel).to_be_hidden()

        # Model iOS's keyboard: the visual viewport shrinks and can also pan,
        # whereas the layout viewport still has the full dimensions.
        def keyboard(height, offset=0):
            page.evaluate("""([height,top])=>{
                Object.defineProperties(visualViewport,{
                    height:{configurable:true,value:height},offsetTop:{configurable:true,value:top}
                });
                visualViewport.dispatchEvent(new Event('resize'));
            }""", [height, offset])

        inline = first.locator(".comment-form input[name=body]")
        inline.fill("Чернетка")
        keyboard(300)
        page.wait_for_function("""()=>document.activeElement.getBoundingClientRect().bottom<=300""")
        first.locator(".post-actions a[href$='/comments']").tap()
        sheet = page.locator("dialog.fluid-thread")
        entry = sheet.locator(".thread-entry input[name=body]")
        expect(entry).to_have_value("Чернетка")
        entry.fill("Після повороту")
        page.set_viewport_size({"width": 844, "height": 390})
        keyboard(178, 26)
        page.wait_for_function("""() => ['.thread-exit','.thread-entry input[name=body]','.thread-entry .btn-send'].every(s => {
            const r=document.querySelector(s).getBoundingClientRect();
            return r.top>=26 && r.bottom<=204 && r.height>=44 && r.right<=innerWidth;
        })""")
        expect(entry).to_have_value("Після повороту")
        sheet.locator(".thread-exit").tap()
        expect(inline).to_have_value("Після повороту")
        page.set_viewport_size({"width": 390, "height": 844})
        keyboard(844)
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        session = page.context.new_cdp_session(page)

        def swipe():
            y = page.locator(".home-filters").bounding_box()["y"] + 20
            for event, x in (("touchStart", 220), ("touchMove", 145), ("touchMove", 90), ("touchEnd", 0)):
                session.send("Input.dispatchTouchEvent", {"type": event,
                             "touchPoints": [{"x": x, "y": y}] if x else []})

        swipe()
        expect(inline).to_have_value("Після повороту")
        first.locator(".comment-form .btn-send").tap()
        expect(first.locator(".comments")).to_contain_text("Після повороту")
        expect(inline).to_have_value("")
        swipe()
        expect(page).to_have_url(url + "/?feed=following")
        # Use a cold browser context. An in-flight poster request on the
        # previous feed is allowed, and a warm cache could mask a preload.
        page.close()
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, locale="uk-UA", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in author.cookies.items()])
        page.on("pageerror", lambda e: errors.append(str(e)))
        requests = []
        page.on("request", lambda request: requests.append(request.url))
        page.add_init_script("Object.defineProperty(navigator, 'connection', {value:{saveData:true}})")
        page.goto(url)
        player = page.locator("article.post").first.locator("video.post-video")
        expect(player).to_be_in_viewport()
        assert player.evaluate("v => v.preload === 'none' && v.paused && !v.poster")
        page.evaluate("()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")
        assert asset not in requests
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(tmp / "test.db"), str(tmp / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(tmp, server.server_port)
        finally:
            server.shutdown()
            server.server_close()

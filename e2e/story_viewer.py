"""Check story navigation against a temporary Orysa instance."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(tmp, port):
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "preview_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303

    viewer = Client(port)
    assert viewer.request("POST", "/register", data={
        "username": "story_guest", "display_name": "Дарина",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    assert Client(port).request("GET", "/stories/preview_demo")[0] == 403

    def add_story(caption):
        assert user.post_multipart("/stories", fields={"body": caption},
                                   file_field="image", filename="logo.png",
                                   file_bytes=(ROOT / "static/icon-192.png").read_bytes())[0] == 201

    add_story("Перша історія")
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", has_touch=True, is_mobile=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(msg.text)
                if "duplicate view-transition-name" in msg.text else None)
        page.add_init_script("""addEventListener('pagereveal', event => {
            if (!event.viewTransition) return;
            event.viewTransition.ready.then(() => window.storyTransition = 'ready',
                () => window.storyTransition = 'failed');
        })""")
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/login#story=../admin")
        expect(page.locator('.auth-card form[action="/login"]')).to_have_count(1)
        page.goto(url + "/")
        page.locator('a.story-ring[href="/login#story=preview_demo"]').tap()
        expect(page.locator(".fit-return")).to_contain_text("@preview_demo")
        page.wait_for_function("() => window.storyTransition === 'ready'", timeout=5000)
        page.fill("input[name=username]", "story_guest")
        page.fill("input[name=password]", "temporary123")
        page.locator(".auth-card button[type=submit]").click()
        page.wait_for_url(url + "/stories/preview_demo")
        expect(page.locator(".story-card")).to_have_count(1)
        expect(page.locator(".story-controls")).to_have_count(0)
        add_story("Друга історія")
        page.reload()
        status = page.locator(".story-controls [role=status]")
        expect(status).to_have_text("1 / 2")
        active = page.locator(".story-card:not([inert])")
        expect(active).to_contain_text("Перша історія")
        active.locator(".post-menu summary").click()
        expect(active.locator('form[action^="/report/story/"]')).to_be_visible()
        active.locator(".post-menu summary").click()
        touch = page.context.new_cdp_session(page)
        for motion in ("no-preference", "reduce"):
            page.emulate_media(reduced_motion=motion)
            page.evaluate("""async () => {
                await Promise.allSettled(document.getAnimations().filter(a =>
                    Number.isFinite(a.effect.getComputedTiming().endTime)).map(a => a.finished));
                document.querySelector(".story-rail").scrollIntoView({block:"center", behavior:"instant"});
            }""")
            box = active.locator("img").bounding_box()
            for i in range(9):
                kind = "touchMove" if i else "touchStart"
                point = {"x": box["x"] + box["width"] * (.9 - .1*i), "y": box["y"] + 45}
                touch.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [point]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(status).to_have_text("2 / 2")
            expect(active).to_contain_text("Друга історія")
            page.wait_for_function("() => {const r=document.querySelector('.story-rail'); return Math.abs(r.scrollLeft-r.clientWidth)<1}")
            page.locator(".story-controls button").first.tap()
            expect(status).to_have_text("1 / 2")
            page.wait_for_function("() => document.querySelector('.story-rail').scrollLeft === 0")
        touch.detach()
        page.locator(".story-rail").press("ArrowRight")
        expect(status).to_have_text("2 / 2")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            expect(active).to_contain_text("Друга історія")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('main > p > a[href="/"]').tap()
        expect(page).to_have_url(url + "/")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
        page.goto(url + "/stories/preview_demo")
        expect(active.locator('form[action$="/delete"]')).to_be_visible()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(tmp / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(tmp, server.server_port)
        finally:
            server.shutdown()
            server.server_close()

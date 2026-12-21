"""Real studio actor, isolated local profile. No photos or production writes."""
from pathlib import Path
from shutil import which
import os
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    owner = register(port, "camera_test")
    config = dict(social_app.model_studio.DEFAULT, active=1, model=14, tone=3, motion=2, angle=10)
    assert owner.post_json("/model/save", {"settings": config, "revision": 0})[0] == 200
    with sync_playwright() as pw:
        gpu = os.getenv("MODEL_GPU")
        args = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] if gpu else ["--disable-webgl"]
        browser = pw.chromium.launch(executable_path=which("chromium"), args=args)
        page = browser.new_page(locale="uk-UA", viewport={"width":390, "height":844},
                                has_touch=True, service_workers="block",
                                reduced_motion="no-preference" if gpu else "reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors, writes = [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" and
                r.url.endswith(("/avatar/save", "/model/save", "/shop/checkout", "/shop/buy")) else None)
        page.set_default_timeout(20000)
        profile = url + "/profile/camera_test"
        page.goto(profile)
        actor = page.locator("#world-room .pm-set")
        canvas = actor.locator(".pm-figure.live canvas")
        expect(canvas).to_be_visible(timeout=30000)
        canvas.evaluate("node => window.originalCanvas = node")
        slider = actor.locator(".pm-touch")
        camera = actor.locator("[data-guide=frame]")
        light = actor.locator("[data-guide=light]")
        scene = actor.locator("[data-guide=scene]")
        camera.tap()
        expect(actor).to_have_attribute("data-frame", "0")
        expect(camera).to_have_accessible_name("Камера · На весь зріст. Далі — До пояса")
        for w, h in [(320,568), (568,320), (844,390), (1280,800), (390,844)]:
            page.set_viewport_size({"width":w, "height":h})
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))")
            assert actor.locator(".pm-room-guides button").evaluate_all("""buttons => buttons.length===3 &&
              buttons.every(b => {
                const r=b.getBoundingClientRect();
                return r.width>=44 && r.height>=44 && r.left>=0 && r.right<=innerWidth &&
                  b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
              })"""), (w,h)
        camera.tap()
        light.tap()
        slider.press("ArrowRight")
        expect(slider).to_have_attribute("aria-valuenow", "20")
        expect(actor).to_have_attribute("data-light", "2")
        expect(actor).to_have_attribute("data-frame", "1")
        place = actor.locator(".pm-land:not(.pm-fading) .pm-place").get_attribute("data-scene")
        entry = page.locator(".loft-room-closet")
        dialog = page.locator("dialog.profile-wardrobe")
        for trigger in (entry, scene):
            trigger.tap()
            expect(dialog).to_have_attribute("data-room-light", "2")
            expect(dialog.locator(".wc-location").last).to_have_attribute("data-scene", place)
            assert dialog.locator(".pm-figure canvas").evaluate("node => node===window.originalCanvas")
            dialog.locator(".pm-touch").press("ArrowRight")
            dialog.locator(".wc-close").tap()
            expect(trigger).to_be_focused()
            expect(actor).to_have_attribute("data-frame", "1")
            expect(actor).to_have_attribute("data-light", "2")
            expect(slider).to_have_attribute("aria-valuenow", "20")
            assert canvas.evaluate("node => node===window.originalCanvas")
        camera.tap()
        expect(actor).to_have_attribute("data-frame", "2")
        # Closing two fittings must not put two duplicate rooms behind us.
        page.go_back()
        expect(page).to_have_url(profile)
        expect(camera).to_have_accessible_name("У кімнату")
        expect(slider).to_have_attribute("aria-valuenow", "10")
        page.go_forward()
        expect(page).to_have_url(profile + "#world-room")
        expect(entry).to_be_visible()
        page.go_forward()
        expect(dialog).to_be_visible()
        expect(dialog.locator('.wc-rack[data-mode="scene"]')).to_be_visible()
        page.keyboard.press("Escape")
        expect(scene).to_be_focused()
        expect(page).to_have_url(profile + "#world-room")
        page.keyboard.press("Escape")
        expect(page).to_have_url(profile)
        expect(actor).to_have_attribute("data-frame", "0")
        expect(actor).to_have_attribute("data-light", "1")
        expect(slider).to_have_attribute("aria-valuenow", "10")
        assert canvas.evaluate("node => node===window.originalCanvas")
        # The profile shortcut skips both panels without reopening the room.
        page.locator('.loft-actions [href="#world-room"]').tap()
        entry.tap()
        dialog.locator(".wc-dock button").tap()
        expect(page).to_have_url(profile)
        expect(dialog).not_to_be_visible()
        page.go_forward()
        expect(page).to_have_url(profile + "#world-room")
        # A direct URL composes the first frame before room state exists.
        page.goto(url + "/me?tab=world")
        page.reload()
        expect(canvas).to_be_visible(timeout=30000)
        expect(camera).to_have_text("Зріст")
        assert camera.locator("span").evaluate("e=>getComputedStyle(e).animationName==='none' && getComputedStyle(e).opacity==='1'")
        expect(actor).to_have_attribute("data-frame", "0")
        expect(entry).to_be_visible()
        page.locator("[data-loft-back]").tap()
        expect(page).to_have_url(profile)
        page.goto(url + "/me?tab=wardrobe")
        dialog.locator(".wc-close").tap()
        expect(page).to_have_url(profile)
        expect(dialog).not_to_be_visible()
        assert not writes and not errors, (writes, errors)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()

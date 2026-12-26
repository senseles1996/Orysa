"""Exercise real touch input, 3D, motion preference and server-backed styling."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "sofia_guest")
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", service_workers="block", has_touch=True,
                                is_mobile=True, viewport={"width": 390, "height": 844})
        page.set_default_timeout(10000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "/?world=sofia")
        touch = page.context.new_cdp_session(page)

        def swipe(x, y, dx):
            for event, k in (("touchStart", 0), ("touchMove", .33), ("touchMove", 1)):
                touch.send("Input.dispatchTouchEvent", {"type": event,
                           "touchPoints": [{"x": x+dx*k, "y": y}]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

        def visible(name):
            expect(page.locator(".ow-"+name)).to_be_in_viewport()

        visible("feed")
        assert not page.locator(".ow-actor canvas").count()
        page.locator('[data-do="like"]').tap()
        expect(page.locator('[data-do="like"]')).to_have_attribute("aria-pressed", "true")
        swipe(240, 300, -120)
        visible("room")
        actor = page.locator(".ow-actor")
        expect(page.locator(".ow-actor.live canvas")).to_be_visible()
        page.wait_for_timeout(760)
        swipe(200, 345, 76)
        expect(actor).not_to_have_attribute("aria-valuenow", "0")
        page.locator('.ow-walk').tap()
        expect(page.locator('.ow-stride')).to_have_count(1)
        page.locator('.ow-light').tap()
        expect(page.locator('.ow-room')).to_have_attribute("data-light", "2")
        page.locator('.ow-tag').tap()
        visible("style")
        for i in (3, 2, 1, 0):
            button = page.locator(f'[data-coat="{i}"]')
            button.tap()
            expect(button).to_have_attribute("aria-pressed", "true")
        page.locator('[data-do="save"]').tap()
        expect(page.locator('[data-do="save"]')).to_be_disabled()
        page.reload()
        expect(page.locator('[data-coat="0"]')).to_have_attribute("aria-pressed", "true")
        swipe(100, 325, 110)
        visible("room")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k,v in owner.cookies.items()])
        page.goto(base + "/?world=sofia#style")
        expect(page.locator('[data-coat="2"]')).to_have_attribute("aria-pressed", "true")
        page.locator('[data-coat="3"]').tap()
        expect(page.locator('[data-coat="3"]')).to_have_attribute("aria-pressed", "true")
        with page.expect_response("**/world/choice") as response:
            page.locator('[data-do="save"]').tap()
        assert response.value.ok
        page.evaluate("localStorage.clear()")
        page.reload()
        expect(page.locator('[data-coat="3"]')).to_have_attribute("aria-pressed", "true")
        page.set_viewport_size({"width": 1280, "height": 854})
        page.emulate_media(reduced_motion="reduce")
        for side in ("feed", "room", "style"):
            visible(side)
        expect(page.locator('#orysa-world.ow-static')).to_have_count(1)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.emulate_media(reduced_motion="no-preference")
        page.goto(base + "/search")
        expect(page.locator(".collection-actor.live canvas")).to_be_visible()
        page.locator(".collection-controls button").last.click()
        expect(page.locator(".collection-actor.live canvas")).to_be_visible()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            print("Sofia story, touch rotation, lighting, wardrobe, account storage and search passed")
        finally:
            server.shutdown()
            server.server_close()

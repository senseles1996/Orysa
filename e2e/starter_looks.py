"""Guest portrait choice on small screens and actual signup without WebGL."""
import json
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        errors = []
        for locale in ("uk-UA", "en-US", "ar"):
            page = browser.new_page(locale=locale, reduced_motion="reduce", service_workers="block")
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(url + "/?feed=all")
            for width in (320, 390, 768, 1280):
                page.emulate_media(reduced_motion="no-preference" if width == 390 else "reduce")
                page.set_viewport_size({"width":width, "height":760})
                page.evaluate("w => document.documentElement.dataset.theme = w === 320 ? 'light' : 'dark'", width)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for key in social_app.STARTER_LOOKS:
                    option = page.locator(f'.hero label:has(input[value="{key}"])')
                    option.click()
                    portrait = page.locator(".hero-poster:visible")
                    expect(portrait).to_have_count(1)
                    assert portrait.evaluate("""async img => {
                        await img.decode();
                        return img.height >= 180 && img.width >= 120 && img.naturalWidth === 432;
                    }""")
                    assert f"starter-{key}.webp" in portrait.get_attribute("src")
                    assert f"starter_look={key}" in page.locator(".bottom-nav .bn-center").get_attribute("href")
            expect(portrait).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.locator('.hero label:has(input[value="iris"])').click()
            expect(portrait).to_have_css("animation-name", "starter-arrive")
            assert portrait.evaluate("img => img.height >= 180 && img.offsetParent.matches('form.hero')")
            page.emulate_media(reduced_motion="reduce")
            page.locator('.hero label:has(input[value="onyx"])').click()
            page.set_viewport_size({"width":320, "height":720})
            page.locator(".btn-hero").click()
            page.wait_for_url(url + "/register?starter_look=onyx")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            selected = page.locator('input[name="starter_look"]:checked')
            expect(selected).to_have_value("onyx")
            if locale == "uk-UA":
                selected.press("ArrowLeft")
                expect(selected).to_have_value("coral")
                page.fill('input[name=username]', "test_look")
                page.fill('input[name=password]', "temporary123")
                page.fill('input[name=display_name]', "Тест")
                page.fill('input[name=date_of_birth]', "1990-01-01")
                page.check('input[name=rules_accepted]')
                page.locator("[data-testid=auth-submit]").click()
                page.wait_for_url(url + "/welcome")
                config = page.locator("canvas[data-avatar-hero]").get_attribute("data-avatar-3d")
                assert json.loads(config) == social_app.STARTER_LOOKS["coral"]
            page.close()
        # Use real touch input on the portrait. Swiping updates the normal
        # radio field and the separate bottom sign-up link, including in RTL.
        for locale in ("uk-UA", "ar"):
            page = browser.new_page(locale=locale, viewport={"width": 390, "height": 844},
                                    is_mobile=True, has_touch=True, reduced_motion="reduce")
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(url + "/?feed=all")
            touch = page.context.new_cdp_session(page)
            selected = page.locator('.hero input[name="starter_look"]:checked')
            expect(selected).to_have_value("iris")
            rect = page.locator(".hero-poster:visible").bounding_box()
            x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] * .35
            forward = 76 if locale == "ar" else -76

            def swipe(dx, dy=0, cancel=False):
                for kind, factor in (("touchStart", 0), ("touchMove", .5), ("touchMove", 1)):
                    touch.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [
                        {"x": x + dx * factor, "y": y + dy * factor}]})
                # Do not synthesize a fling by lifting in the same millisecond.
                page.wait_for_timeout(100)
                touch.send("Input.dispatchTouchEvent", {
                    "type": "touchCancel" if cancel else "touchEnd", "touchPoints": []})

            swipe(10)
            swipe(forward, cancel=True)
            expect(selected).to_have_value("iris")
            swipe(forward)
            expect(selected).to_have_value("ocean")
            swipe(-forward)
            expect(selected).to_have_value("iris")
            swipe(-forward)
            expect(selected).to_have_value("onyx")
            join = page.locator(".bottom-nav .bn-center")
            expect(join).to_have_js_property("href", url + "/register?starter_look=onyx")
            # Leave Chromium's touch suppression window after the last swipe.
            page.wait_for_timeout(850)
            join.tap()
            page.wait_for_url(url + "/register?starter_look=onyx")
            expect(page.locator('input[name="starter_look"]:checked')).to_have_value("onyx")
            page.close()
        page = browser.new_page(java_script_enabled=False, locale="uk-UA", reduced_motion="no-preference",
                                viewport={"width": 375, "height": 810}, is_mobile=True, has_touch=True)
        page.goto(url)
        for target in ('.hero label:has(input[value="ocean"])', '.btn-hero'):
            box = page.locator(target).bounding_box()
            page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        expect(page.locator('input[name="starter_look"]:checked')).to_have_value("ocean")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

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
            page.goto(url + "/")
            page.locator(".arrival-create").click()
            page.wait_for_url(url + "/register")
            for width in (320, 390, 768, 1280):
                page.set_viewport_size({"width":width, "height":760})
                page.evaluate("w => document.documentElement.dataset.theme = w === 320 ? 'light' : 'dark'", width)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for number, _ in social_app.STARTER_MODELS.values():
                    option = page.locator(f'.starter-looks label:has(input[value="model-{number}"])')
                    option.click()
                    expect(option.locator("input")).to_be_checked()
                    portrait = option.locator("img")
                    portrait.evaluate("img => img.decode()")
                    assert f"portrait-{number}.webp" in portrait.get_attribute("src")
            if locale == "uk-UA":
                selected = page.locator('input[name="starter_look"]:checked')
                selected.press("ArrowLeft")
                expect(selected).to_have_value("model-16")
                page.fill('input[name=username]', "test_look")
                page.fill('input[name=password]', "temporary123")
                page.fill('input[name=display_name]', "Тест")
                page.fill('input[name=date_of_birth]', "1990-01-01")
                page.check('input[name=rules_accepted]')
                page.locator("[data-testid=auth-submit]").click()
                page.wait_for_url(url + "/welcome")
                page.goto(url + "/profile/test_look")
                config = page.locator("[data-studio]").first.get_attribute("data-studio")
                assert json.loads(config)["model"] == 16
            page.close()
        # The new entry point and avatar selection also work without script.
        page = browser.new_page(java_script_enabled=False, locale="uk-UA", reduced_motion="reduce",
                                viewport={"width": 375, "height": 810}, is_mobile=True, has_touch=True)
        page.goto(url)
        page.locator(".arrival-create").tap()
        page.wait_for_url(url + "/register")
        choice = page.locator('.starter-looks label:has(input[value="model-17"])')
        choice.scroll_into_view_if_needed()
        box = choice.bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        expect(page.locator('input[name="starter_look"]:checked')).to_have_value("model-17")
        page.locator('.starter-looks label:has(input[value="model-25"])').tap()
        expect(page.locator('input[name="starter_look"]:checked')).to_have_value("model-25")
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

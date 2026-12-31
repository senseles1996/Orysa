"""Shop-to-wardrobe links and consent controls on an isolated account."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_app import Client, social_app


def check(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "studio_test", "display_name": "Софія", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        original = None
        for piece in ("hoodie", "boots", "glasses", "wardrobe_room", "shirt"):
            page.goto(url + "/avatar#piece=" + piece)
            expect(page).to_have_url(url + "/profile/studio_test#piece=" + piece)
            item = page.locator(f'.wc-rack button[data-piece="{piece}"]')
            expect(item).to_be_focused()
            expect(item).to_have_attribute("aria-pressed", "true")
            saved = page.locator("#world-room").get_attribute("data-collection")
            if original is None:
                original = saved
            assert saved == original
        # A retired scene may still appear in a bookmark. Never equip it or
        # silently show an unrelated selection as the requested item.
        page.goto(url + "/avatar#piece=aurora_room")
        expect(page.locator(".wc-message")).to_have_text("Річ недоступна")
        expect(page.locator('.wc-rack button[data-piece="aurora_room"]')).to_have_count(0)
        assert page.locator("#world-room").get_attribute("data-collection") == original
        page.keyboard.press("Escape")
        expect(page.locator(".profile-wardrobe")).to_be_hidden()
        page.goto(url + "/photo3d")
        expect(page.locator("#photo3d-file")).to_be_disabled()
        expect(page.locator("#photo3d-consent")).not_to_be_checked()
        expect(page.locator("#photo3d-own")).not_to_be_checked()
        reset = page.locator(".studio-reset-options")
        expect(reset.locator("button")).to_be_hidden()
        reset.locator("summary").click()
        expect(reset.locator("button")).to_be_visible()
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            label = page.locator("label:has(#photo3d-consent)")
            assert label.evaluate("l => getComputedStyle(l).flexDirection === 'row'")
        page.locator(".studio-return").click()
        expect(page.locator("dialog.profile-wardrobe")).to_be_visible()
        assert not writes, writes
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

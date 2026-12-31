"""Check 3D portrait framing and readable guest captions with isolated accounts."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    name = "oksana_demo_12345678"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": name, "display_name": "Оксана",
        "password": "temporary123", "date_of_birth": "1990-01-01", "rules_accepted": "1",
    })[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.goto(url + "/?feed=all")
        expect(page.locator(".starter-looks, .collection-preview")).to_have_count(0)
        expect(page.locator('.hero-people')).to_have_count(0)
        page.goto(url + '/search')
        card = page.locator('.hero-person-photo[href="/profile/oksana_demo_12345678"]')
        expect(card.locator("canvas.poster-ready")).to_be_visible(timeout=60000)
        expect(card.locator(".person-sub")).to_contain_text("@oksana_demo_12345678")
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            page.evaluate("theme => document.documentElement.dataset.theme = theme",
                          "light" if width == 320 else "dark")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator(".hero-person-photo .person-sub").evaluate_all(
                "labels => labels.every(el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight)")
        card.click()
        page.wait_for_url(url + "/profile/oksana_demo_12345678")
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

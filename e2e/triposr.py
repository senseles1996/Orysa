"""Compare the shipped TripoSR example on a small phone."""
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
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                service_workers="block", reduced_motion="reduce")
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: requests.append(req.url))
        page.goto(f"http://127.0.0.1:{port}/marketplace?cat=items")
        jacket = page.locator('.basic3d-card:has(canvas[data-item-3d*="item-jacket.glb"]) .item-expand')
        jacket.click()
        dialog = page.locator("dialog.item-viewer[open]")
        dialog.get_by_role("button", name="Зображення").click()
        expect(dialog.locator(".item-source")).to_be_visible()
        assert not any("triposr-jacket" in url for url in requests)
        sample = dialog.get_by_role("button", name="TripoSR")
        sample.click()
        view = dialog.locator('canvas[data-item-3d*="triposr"][data-item3d-ready="1"]')
        expect(view).to_be_visible(timeout=30000)
        expect(sample).to_have_attribute("aria-pressed", "true")
        expect(dialog.locator(".item-tryon")).to_be_hidden()
        guide = dialog.locator('a[href$="/tools/triposr"]')
        expect(guide).to_be_visible()
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth")
        dialog.get_by_role("button", name="Каталог").click()
        expect(view).to_be_hidden()
        expect(guide).to_have_count(0)
        expect(dialog.locator(".item-tryon")).to_be_visible()
        page.keyboard.press("Escape")
        expect(jacket).to_be_focused()
        jacket.click()
        sample.press("Enter")
        expect(view).to_be_visible()
        assert sum("triposr-jacket" in url for url in requests) == 1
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

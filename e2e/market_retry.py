"""Recover from a lost script and GLB in the same marketplace dialog."""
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
        page.route("**/avatar3d.js*", lambda route: route.abort(), times=1)
        page.route("**/item-dress.glb*", lambda route: route.abort(), times=1)
        page.goto(f"http://127.0.0.1:{port}/marketplace?cat=items")
        dress = page.locator('.basic3d-card:has(canvas[data-item-3d*="item-dress.glb"]) .item-expand')
        dress.click()
        dialog = page.locator("dialog.item-viewer[open]")
        retry = dialog.get_by_role("button", name="Повторити")
        expect(retry).to_be_in_viewport()
        expect(dialog.locator("p.muted")).to_be_hidden()
        expect(dialog.locator(".item-tryon")).to_be_in_viewport(ratio=.99)
        assert dialog.locator(".item-poster").bounding_box()["y"] + dialog.locator(".item-poster").bounding_box()["height"] <= retry.bounding_box()["y"]
        expect(dialog.locator(".item-poster")).to_be_visible()
        assert not any(".glb" in url for url in requests)
        retry.press("Enter")
        expect(retry).to_be_visible()
        assert sum("item-dress.glb" in url for url in requests) == 1
        expect(dialog.locator("button.btn-secondary")).to_be_focused()
        page.keyboard.press("Escape")
        expect(dress).to_be_focused()
        status = page.locator('.basic3d-stage > [role="status"]').first
        expect(status).to_be_visible()
        assert status.evaluate("""node => {
            const stage = node.parentElement.getBoundingClientRect();
            const badge = node.getBoundingClientRect();
            return badge.top > stage.top + stage.height / 2 && badge.bottom <= stage.bottom + 1;
        }""")
        dress.click()
        retry.click()
        expect(dialog.locator('canvas[data-item3d-ready="1"]')).to_be_visible(timeout=20000)
        expect(dialog.locator(".item-poster")).to_be_hidden()
        expect(dialog.locator("[role=status]")).to_have_count(0)
        assert sum("item-dress.glb" in url for url in requests) == 2
        assert sum("avatar3d.js" in url for url in requests) == 2
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth")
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

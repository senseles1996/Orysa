"""Check compact market categories and navigation on a temporary server."""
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
    base = f"http://127.0.0.1:{port}/marketplace?cat="
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "market_demo", "display_name": "Орися", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        for locale, theme, width in (("uk-UA", "dark", 390), ("en-US", "light", 320)):
            page = browser.new_page(locale=locale, viewport={"width": width, "height": 844},
                                    reduced_motion="reduce", service_workers="block")
            cookies = {"orysa_theme": theme}
            if locale == "uk-UA":
                cookies.update(user.cookies)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in cookies.items()])
            page.set_default_timeout(5000)
            page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "items")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            bar = page.locator(".market-tabs")
            more = bar.locator("button")
            links = bar.locator("a:visible")
            expect(links).to_have_count(3)
            expect(page.locator('.market-heading a[href="/pricing"]')).to_be_visible()
            expect(page.locator(".basic3d-grid").first).to_be_in_viewport()
            item = page.locator(".item-expand").first
            expect(item.locator("strong")).to_be_visible()
            item.press("Enter")
            expect(page.locator("dialog.item-viewer[open]")).to_be_visible()
            page.keyboard.press("Escape")
            expect(item).to_be_focused()
            more.press("Enter")
            expect(links).to_have_count(6)
            # Expanded choices must be accessible immediately, without an
            # undisclosed horizontal scroll inside the category row.
            assert bar.evaluate("""nav => [...nav.querySelectorAll('a, button')].every(el => {
              const r = el.getBoundingClientRect(), b = nav.getBoundingClientRect();
              return !r.width || (r.left >= b.left && r.right <= b.right + 1 &&
                r.top >= b.top && r.bottom <= b.bottom + 1 && r.height >= 44 && r.width >= 44);
            })""")
            page.keyboard.press("Tab")
            expect(bar.locator("#market-categories a").first).to_be_focused()
            page.keyboard.press("Escape")
            expect(more).to_be_focused()
            expect(links).to_have_count(3)
            for key in ("exclusive", "rooms", "cars", "pets", "all", "items"):
                link = bar.locator(f'a[href="/marketplace?cat={key}"]')
                if not link.is_visible():
                    more.click()
                link.click()
                page.wait_for_url(base + key)
                expect(link).to_have_attribute("aria-current", "page")
                expect(link).to_be_visible()
                expect(links).to_have_count(3)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert bar.evaluate("""nav => [...nav.querySelectorAll('a, button')].every(el => {
                  const r = el.getBoundingClientRect();
                  return !r.width || (r.left >= 0 && r.right <= innerWidth && r.height >= 44 && r.width >= 44);
                })""")
            page.set_viewport_size({"width": 320, "height": 640})
            page.evaluate("document.documentElement.style.fontSize = '20px'")
            more.click()
            expect(links).to_have_count(6)
            assert bar.evaluate("""nav => [...nav.querySelectorAll('a, button')].every(el => {
              const r = el.getBoundingClientRect(), b = nav.getBoundingClientRect();
              return !r.width || (r.left >= b.left && r.right <= b.right + 1 &&
                r.top >= b.top && r.bottom <= b.bottom + 1 && r.height >= 44 && r.width >= 44);
            })""")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            page.close()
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

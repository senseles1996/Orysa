"""Check section access, keyboard focus and layout on both color schemes."""
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    actor = register(port, "nav_test")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in actor.cookies.items()])
        for theme in ("dark", "light"):
            page.context.add_cookies([{"name": "orysa_theme", "value": theme, "url": url}])
            page.goto(url + "/")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            dlg = page.locator(".ui-dialog")
            search = dlg.locator(".ui-filter")
            for width in (320, 390, 1049, 1050, 1280):
                page.set_viewport_size({"width": width, "height": 740})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.keyboard.press("Control+k")
                expect(dlg).to_be_visible()
                expect(dlg.locator(".ui-route:visible")).to_have_count(8)
                assert dlg.evaluate("el => el.scrollWidth <= el.clientWidth")
                search.fill("xyz")
                expect(dlg.locator("[role=status]")).to_be_visible()
                search.fill("  ЗБЕРЕжені ")
                expect(dlg.locator(".ui-route:visible")).to_have_count(2)
                page.keyboard.press("ArrowDown")
                expect(dlg.locator('a[href="/saved"]')).to_be_focused()
                page.keyboard.press("Escape")
                expect(dlg).to_be_hidden()
            page.keyboard.press("Control+k")
            expect(search).to_be_focused()
            search.fill("налашт")
            search.press("Enter")
            expect(page).to_have_url(url + "/settings")
            page.keyboard.press("Control+k")
            expect(page.locator(".ui-dialog [aria-current]")).to_have_attribute("href", "/settings")
            for link in page.locator(".ui-dialog a").evaluate_all("links => links.map(a => a.href)"):
                response = page.goto(link)
                assert response.ok and page.url == link, (link, page.url, response.status)
                if "#wardrobe" in link:
                    expect(page.locator(".profile-wardrobe")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), link
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/nav.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

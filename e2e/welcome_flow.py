"""Exercise optional welcome navigation and composer entry on a temporary server."""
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
    for name in ("oksana_demo", "daria_demo"):
        user = Client(port)
        assert user.request("POST", "/register", data={
            "username":name, "display_name":"Оксана" if name.startswith("o") else "Дарина",
            "password":"temporary123", "date_of_birth":"1990-01-01", "rules_accepted":"1",
        })[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in user.cookies.items()])
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        page.goto(url + "/welcome")
        tabs = page.locator(".welcome-progress [role=tab]")
        expect(tabs).to_have_count(3)
        expect(page.locator(".welcome-step:visible")).to_have_count(1)
        page.locator('.welcome-step a[href="/avatar"]').click()
        page.wait_for_url(url + "/avatar")
        page.go_back()
        tabs.nth(0).press("End")
        expect(tabs.nth(2)).to_be_focused()
        tabs.nth(2).press("Home")
        expect(tabs.nth(0)).to_be_focused()
        page.locator('.welcome-finish button[type=button]').click()
        follow = page.locator('[data-follow=oksana_demo]')
        follow.click()
        expect(follow).to_have_attribute("data-following", "1")
        for width in (320,390,768):
            page.set_viewport_size({"width":width, "height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":390, "height":844})
        tabs.nth(1).press("ArrowRight")
        expect(tabs.nth(2)).to_have_attribute("aria-selected", "true")
        page.locator('.welcome-step a[href="/#compose"]').click()
        expect(page.locator(".composer textarea[name=body]")).to_be_focused()
        expect(page.locator(".composer textarea[name=body]")).to_be_in_viewport()
        page.go_back()
        expect(tabs.nth(2)).to_have_attribute("aria-selected", "true")
        tabs.first.click()
        assert url + "/welcome/finish" not in writes
        page.locator(".welcome-finish button[type=submit]").click()
        page.wait_for_url(url + "/")
        page.goto(url + "/welcome")
        expect(page).to_have_url(url + "/")
        assert writes.count(url + "/welcome/finish") == 1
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

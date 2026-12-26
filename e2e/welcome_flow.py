"""Exercise optional welcome navigation and composer entry on a temporary server."""
from pathlib import Path
from shutil import which
import sys
import re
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
            "starter_look":"model-17", "password":"temporary123", "date_of_birth":"1990-01-01", "rules_accepted":"1",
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
        expect(page.locator(".tour-actor img")).to_have_attribute("src", re.compile("portrait-17[.]webp"))
        expect(page.locator(".tour-actor.live canvas")).to_be_visible(timeout=20000)
        expect(page.locator(".tour-play")).to_have_attribute("aria-label", "Відтворити")
        slider = page.locator(".tour-rotate")
        slider.press("ArrowRight")
        expect(slider).to_have_attribute("aria-valuenow", "15")
        page.locator('.welcome-step a[href="/me?tab=wardrobe"]').click()
        page.wait_for_url(url + "/profile/daria_demo#wardrobe")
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
        # Open the private room from the tour, verify the same actor and
        # confirm that no other account received a portrait or draft.
        owner = Client(port)
        assert owner.request("POST", "/register", data={
            "username":"owner_demo", "display_name":"Олена", "starter_look":"model-16",
            "password":"temporary123", "date_of_birth":"1990-01-01", "rules_accepted":"1",
        })[0] == 303
        room = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                reduced_motion="reduce", service_workers="block")
        room.on("pageerror", lambda e: errors.append(str(e)))
        room.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in owner.cookies.items()])
        room.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        requests = []
        room.on("request", lambda req: requests.append(req.url))
        room.goto(url + "/welcome")
        expect(room.locator(".tour-load")).to_be_visible()
        assert not any("/runway-3d.js" in u or ".glb" in u for u in requests)
        room.locator(".tour-enter button").click()
        expect(room).to_have_url(url + "/profile/owner_demo#world-room")
        expect(room.locator(".pm-badge")).to_be_visible(timeout=10000)
        expect(room.locator(".pm-figure img")).to_have_attribute("src", re.compile("portrait-16[.]webp"))
        expect(room.locator(".pm-figure.live canvas")).to_be_visible(timeout=20000)
        expect(room.locator(".pm-credit")).to_have_count(0)
        assert '/help/3d-studio' in owner.request("GET", "/help")[2]
        article = owner.request("GET", "/help/3d-studio")[2]
        assert "Digital Reality Lab" in article and 'href="/static/scans-LICENSE.txt"' in article
        assert "HSRD-100" in owner.request("GET", "/static/scans-LICENSE.txt")[2]
        room.locator("[data-loft-back]").click()
        expect(room.locator(".pm-set")).to_be_hidden()
        expect(room.locator(".loft-choose")).to_be_visible()
        room.locator('.loft-actions a[href="#world-room"]').click()
        expect(room.locator(".pm-figure.live canvas")).to_be_visible()
        expect(room.locator(".pm-set")).to_have_count(1)
        assert owner.request("GET", "/welcome")[0] == 303
        public = user.request("GET", "/profile/owner_demo")[2]
        assert 'data-studio="' not in public and 'data-portrait=""' in public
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

"""Changing a marketplace search dismisses an obsolete edition deep-link."""
from pathlib import Path
from shutil import which
from urllib.parse import parse_qs, urlsplit
import re
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "market_navigation")
    old_title = "Moonlight sample edition"
    new_title = "Sunrise sample edition"
    for title in (old_title, new_title):
        status, _, data = owner.post_json("/marketplace/editions", {
            "field":"shoes", "value":"sneakers", "title":title,
            "edition_size":10, "price_coins":75,
        })
        assert status == 201, data
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl", "--disable-features=BackForwardCache"])
        for width, height, theme in ((320, 640, "dark"), (390, 844, "light")):
            page = browser.new_page(locale="en-US", viewport={"width":width, "height":height},
                                    has_touch=True, is_mobile=True, reduced_motion="reduce",
                                    service_workers="block")
            page.set_default_timeout(8000)
            page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
            page.context.add_cookies([{"name":k, "value":v, "url":base}
                                      for k,v in dict(owner.cookies, orysa_theme=theme).items()])
            errors, writes = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: writes.append(req.url) if req.method=="POST" else None)
            origin = base + "/search?tab=things&q=Moonlight"
            page.goto(origin)
            page.locator("main .item-card a").first.tap()
            expect(page.locator(".market-card.edition-match")).to_be_focused()
            assert urlsplit(page.url).fragment.startswith("edition=")
            old = page.locator(".market-card").filter(has_text=old_title)
            new = page.locator(".market-card").filter(has_text=new_title)
            expect(old).to_have_class(re.compile(r"\bedition-match\b"))
            search = page.locator(".shop-query")
            # Editing a browsing filter should exit the prior deep-link without
            # adding a history entry or stealing focus from the search field.
            search.fill("Sunrise")
            expect(new).to_be_visible()
            expect(old).to_be_hidden()
            expect(search).to_be_focused()
            expect(page.locator(".edition-match, .edition-next, .edition-missing")).to_have_count(0)
            assert urlsplit(page.url).fragment == ""
            assert parse_qs(urlsplit(page.url).query)["q"] == ["Sunrise"]
            page.reload()
            expect(search).to_have_value("Sunrise")
            expect(new).to_be_visible()
            expect(old).to_be_hidden()
            expect(page.locator(".edition-match, .edition-next, .edition-missing")).to_have_count(0)
            page.locator(".shop-reset").tap()
            expect(search).to_have_value("")
            expect(search).to_be_focused()
            expect(old).to_be_visible()
            expect(new).to_be_visible()
            assert urlsplit(page.url).fragment == ""
            page.go_back()
            expect(page).to_have_url(origin)
            # A direct link to a removed listing should likewise dismiss
            # its old warning once the user chooses a different filter.
            page.goto(base + "/marketplace?cat=items#edition=Removed&author=%40market_navigation")
            expect(page.locator(".edition-missing")).to_be_focused()
            search.fill("Sunrise")
            expect(search).to_be_focused()
            expect(new).to_be_visible()
            expect(page.locator(".edition-missing, .edition-match")).to_have_count(0)
            assert urlsplit(page.url).fragment == ""
            assert not errors and not writes, (errors,writes)
            page.close()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1",0,str(Path(folder)/"app.db"),
                                       str(Path(folder)/"uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            print("Marketplace filter, deep-link cleanup and Back passed")
        finally:
            server.shutdown()
            server.server_close()

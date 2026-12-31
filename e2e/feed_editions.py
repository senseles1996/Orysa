"""Test feed edition matching and rail navigation on an isolated server."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_editions(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "line_art", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    title = "Orysa & Co · Кросівки #1"
    def edition(name, price):
        status, _, body = owner.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers", "title": name,
            "edition_size": 10, "price_coins": price})
        assert status == 201, body
    edition(title, 125)
    edition(title, 75)
    edition("Вечірня колекція", 125)
    edition("Синє небо", 55)
    assert owner.post_json("/posts", {"body": "Моя колекція"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":640},
                                has_touch=True, service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in owner.cookies.items()])
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        page.goto(url + "/")
        items = page.locator(".rail-item")
        expect(items).to_have_count(4)
        chosen = items.last
        chosen.evaluate("a=>a.scrollIntoView({inline:'center', block:'center', behavior:'instant'})")
        expect(chosen).to_be_in_viewport(ratio=.95)
        chosen.tap()
        match = page.locator(".edition-match")
        expect(match).to_have_count(1)
        expect(match).to_be_focused()
        expect(match.locator("strong")).to_have_text(title)
        expect(match.locator(".market-price")).to_contain_text("125")
        original = page.url
        page.go_back()
        expect(chosen).to_be_focused()
        expect(chosen).to_be_in_viewport(ratio=.95)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(original.replace("coins=125", "coins=777"))
        expect(page.locator(".edition-missing")).to_be_visible()
        expect(match).to_have_count(0)
        edition(title,125)
        page.goto(url + "/")  # fetch the updated catalogue on a fresh navigation
        page.goto(original)
        expect(match).to_have_count(2)
        match.first.locator(".edition-next").press("Enter")
        expect(match.last).to_be_focused()
        assert not errors and not writes, (errors, writes)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_editions(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

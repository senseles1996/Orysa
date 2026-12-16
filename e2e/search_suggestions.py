"""Test direct search suggestions and back navigation on an isolated server."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_search(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "line_art", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    assert owner.post_json("/groups", {"name":"Лінія горизонту", "slug":"line-club"})[0] == 201
    owner.post_json("/posts", {"body":"#line_style"})
    owner.post_json("/settings/business", {"is_business": "1", "business_name": "Line Art",
                                            "business_category": "Взуття"})
    title = "Line Art & Co · Кросівки кольору нічного неба"
    owner.post_json("/marketplace/editions", {"field": "shoes", "value": "sneakers",
                    "title": title, "edition_size": 10, "price_coins": 50})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                                has_touch=True, service_workers="block", reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/search")
        field = page.locator("[data-search-suggest]")
        matches = page.locator(".search-matches")
        explore = page.locator(".search-explore")
        pieces = explore.locator(".search-pieces a")
        expect(pieces).to_have_count(4)
        expect(pieces.first).to_be_hidden()
        expect(explore.locator("a").first).to_have_attribute("href", "/people")
        for w, h in ((320, 568), (390, 844), (768, 960)):
            page.set_viewport_size({"width": w, "height": h})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert explore.locator(":scope > a").evaluate_all("""links=>links.every(a=>{
                const r=a.getBoundingClientRect();
                return r.height>=44 && r.width>=44 && a.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
            })""")
        for path in ("/trending", "/people", "/groups"):
            with page.expect_navigation() as response:
                explore.locator(f'a[href="{path}"]').tap()
            assert response.value.ok and page.url == url + path
            page.go_back()
        for i, key in enumerate(("hoodie", "shirt", "jeans", "sneakers")):
            if not pieces.first.is_visible():
                explore.locator("summary").tap()
            pieces.nth(i).tap()
            page.wait_for_url(url + f"/search?q={key}&tab=style&piece={key}")
            expect(page.locator('.feed-tabs [aria-current]')).to_have_text("Стиль")
            page.go_back()
        page.set_viewport_size({"width": 320, "height": 640})
        page.goto(url + "/search?q=unknown-query-654")
        retry = page.locator(".search-no-results button")
        retry.tap()
        expect(field).to_be_focused()
        assert field.evaluate("f=>f.selectionStart===0 && f.selectionEnd===f.value.length")
        page.keyboard.type("lin")
        expect(matches).to_be_visible()
        expect(explore).to_be_hidden()
        expect(retry).to_be_hidden()
        field.fill("")
        expect(explore).to_be_visible()
        expect(matches).to_be_hidden()
        page.goto(url + "/search")
        field.fill("line")
        links = matches.locator("a")
        expect(links).to_have_count(4)
        for w in (320, 390, 768):
            page.set_viewport_size({"width":w, "height":700})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert links.evaluate_all("""links=>links.every(link=>link.getBoundingClientRect().height>=44)""")
        field.press("ArrowDown")
        expect(links.first).to_be_focused()
        page.keyboard.press("ArrowDown")
        expect(links.nth(1)).to_be_focused()
        page.keyboard.press("Escape")
        expect(field).to_be_focused()
        expect(matches).to_be_hidden()
        expect(field).to_have_value("line")
        field.fill("lin")
        expect(links).to_have_count(4)
        links.first.tap()
        page.wait_for_url(url + "/profile/line_art")
        page.go_back()
        expect(field).to_have_value("lin")
        expect(links.first).to_be_focused()
        assert not page.evaluate("history.state?.searchReturn")
        links.nth(1).press("Enter")
        page.wait_for_url(url + "/groups/line-club")
        page.go_back()
        expect(links.nth(1)).to_be_focused()
        links.nth(2).tap()
        page.wait_for_url(url + "/tags/line_style")
        page.go_back()
        expect(links.nth(2)).to_be_focused()
        page.set_viewport_size({"width":320,"height":640})
        links.last.tap()
        match = page.locator(".market-card.edition-match")
        expect(match).to_be_focused()
        expect(match.locator("strong")).to_have_text(title)
        expect(match.locator("strong")).to_be_in_viewport(ratio=.99)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.go_back()
        expect(links.last).to_be_focused()
        field.fill("x")
        expect(matches).to_be_hidden()
        page.route("**/api/search/suggest?*", lambda route: route.abort())
        with page.expect_event("requestfailed", predicate=lambda r: "/api/search/suggest?" in r.url):
            field.fill("line_art")
        field.press("Enter")
        page.wait_for_url(url + "/search?q=line_art")
        expect(page.locator('main a[href="/profile/line_art"]').first).to_be_visible()
        # Both the search result and the suggestion use the same public edition.
        page.goto(url + "/search?tab=things&q=line")
        page.locator("main .item-card a").first.click()
        expect(match).to_be_focused()
        original = page.url
        writes = []
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        page.goto(original.replace("author=%40line_art", "author=%40line_artist"))
        expect(page.locator(".edition-missing")).to_be_focused()
        expect(match).to_have_count(0)
        page.locator(".edition-missing a").click()
        expect(page.locator("main .item-grid")).to_contain_text(title)
        owner.post_json("/marketplace/editions", {"field": "shoes", "value": "sneakers",
                        "title": title, "edition_size": 10, "price_coins": 75})
        page.goto(original)
        expect(match).to_have_count(2)
        match.first.locator(".edition-next").click()
        expect(match.last).to_be_focused()
        match.last.locator(".edition-next").press("Enter")
        expect(match.first).to_be_focused()
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        page.reload()
        expect(match).to_have_count(2)
        expect(match.first.locator(".market-buy button")).to_be_visible()
        page.evaluate("document.documentElement.dataset.theme='light'")
        for w in (320, 390, 768):
            page.set_viewport_size({"width":w,"height":740})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert match.first.locator("button").evaluate_all("""buttons=>buttons.every(b=>{
                const box=b.getBoundingClientRect(), card=b.closest(".edition-match").getBoundingClientRect();
                return box.left>=card.left && box.right<=card.right && box.height>=44;
            })""")
        assert not writes, writes
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_search(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

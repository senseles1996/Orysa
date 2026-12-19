"""Test bilingual clothing suggestions and style profiles on an isolated server."""
from urllib.parse import urlencode
from pathlib import Path
from shutil import which
import os
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_style(port, db_path):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "line_art", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                                has_touch=True, service_workers="block", reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/search")
        field = page.locator("[data-search-suggest]")
        matches = page.locator(".search-matches")
        field.fill("КРОС")
        choice = matches.locator(".style-suggestion")
        expect(choice).to_contain_text("Кросівки")
        choice.tap()
        expect(field).to_have_value("Кросівки")
        result = page.locator(".style-person")
        expect(result).to_contain_text("На аватарі · Кросівки")
        expect(result.locator(".garment-photo")).to_be_visible()
        for width in (320,390,768):
            page.set_viewport_size({"width":width, "height":700})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator('.feed-tabs a[href*="tab=people"]')).to_have_attribute(
            "href", url + "/search?" + urlencode({"q":"Кросівки","tab":"people"}))
        result.tap(position={"x":18,"y":22})
        page.wait_for_url(url + "/profile/line_art")
        page.go_back()
        expect(result).to_be_visible()
        page.go_back()
        expect(choice).to_be_focused()
        field.fill("Сорочка")
        field.press("Enter")
        style = page.locator('.feed-tabs a[href*="tab=style"]')
        style.click()
        expect(result).to_have_count(1)
        expect(result).to_contain_text("Сорочка")
        worn = page.locator(".style-filter button").last
        all_items = page.locator(".style-filter button").first
        expect(worn).to_have_text("На аватарі · 0")
        worn.press("Enter")
        expect(result).to_be_hidden()
        expect(page.locator(".style-filter + p")).to_contain_text("ніхто")
        all_items.click()
        expect(result).to_be_visible()
        field.fill("T-shirt")
        field.press("Enter")
        expect(result).to_have_count(1)
        expect(result).to_contain_text("Футболка")
        owner.post_json("/settings/language", {"language":"en"})
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k,v in owner.cookies.items()])
        page.goto(url + "/search")
        page.route("**/api/search/suggest?*", lambda route: route.abort())
        field.fill("джин")
        expect(choice).to_contain_text("Jeans")
        field.press("ArrowDown")
        choice.press("Enter")
        expect(field).to_have_value("Jeans")
        expect(result).to_contain_text("Wearing · Jeans")
        expect(worn).to_have_text("Wearing · 1")
        expect(style).to_have_text("Style")
        expect(page.locator(".style-results h2")).to_have_text("Looks by style")
        second = Client(port)
        assert second.request("POST", "/register", data={
            "username":"blue_art", "display_name":"Марта", "password":"temporary456",
            "date_of_birth":"1990-01-01", "rules_accepted":"1"})[0] == 303
        assert second.post_json("/avatar/save", {"avatar":{"top":"shirt"}})[0] == 200
        # Newer T-shirts used to crowd both actual shirts out of the first 20 rows.
        now = social_app.now_iso()
        db = social_app.connect(db_path)
        try:
            with db:
                for n in range(24):
                    user = db.execute(
                        "INSERT INTO users(username,display_name,password_hash,age_band,created_at) "
                        "VALUES(?, 'Test', '!', '18+', ?)", (f"tee_{n}", now))
                    db.execute("INSERT INTO inventory(user_id,field,value,acquired_at) "
                               "VALUES(?, 'top', 'tshirt', ?)", (user.lastrowid, now))
                db.execute("UPDATE users SET is_private=1 WHERE username='tee_0'")
                db.execute("INSERT INTO inventory(user_id,field,value,acquired_at) "
                           "SELECT id,'top','shirt',? FROM users WHERE username='tee_0'", (now,))
        finally:
            db.close()
        page.context.clear_cookies()
        page.set_viewport_size({"width":320,"height":640})
        page.goto(url + "/search?q=shirt&tab=style&piece=shirt")
        visible = page.locator(".style-person:visible")
        if os.getenv("STYLE_SHOTS"):
            page.screenshot(path=str(Path(os.environ["STYLE_SHOTS"]) / "style.png"))
        expect(visible).to_have_count(2)
        expect(page.locator("main h1")).to_have_text("Пошук")
        expect(page.locator(".style-results h2")).to_have_text("Образи за стилем")
        expect(page.locator(".search-form button")).to_have_text("Знайти")
        expect(style).to_have_text("Стиль")
        expect(all_items).to_have_text("У колекції · 2")
        expect(worn).to_have_text("На аватарі · 1")
        expect(result.last).to_contain_text("У колекції · Сорочка")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        worn.tap()
        expect(visible).to_have_count(1)
        expect(visible.first).to_contain_text("@blue_art")
        visible.first.tap()
        page.wait_for_url(url + "/profile/blue_art")
        page.go_back()
        expect(worn).to_have_attribute("aria-pressed","true")
        expect(visible).to_have_count(1)
        all_items.press("Enter")
        expect(visible).to_have_count(2)
        assert "wearing=" not in page.url
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_style(server.server_port, str(Path(tmp) / "test.db"))
        finally:
            server.shutdown()
            server.server_close()

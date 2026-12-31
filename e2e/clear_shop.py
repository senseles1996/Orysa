"""An isolated shop. A wardrobe shortcut or a cancelled purchase must not spend coins."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port, db):
    base = f"http://127.0.0.1:{port}"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "shop_demo", "display_name": "Орися", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in dict(user.cookies, lang="uk").items()])
        errors, purchases = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: purchases.append(r.url)
                if r.method == "POST" and r.url.endswith(("/avatar/save", "/shop/buy")) else None)
        images = []
        page.on("request", lambda r: images.append(urlsplit(r.url).path) if r.resource_type == "image" else None)
        page.set_viewport_size({"width": 320, "height": 568})
        page.goto(base + "/shop?slot=shoes&q=boot")
        boots = page.locator('[data-piece="boots"]')
        expect(boots).to_be_visible()
        for control in (page.locator(".shop-reset"), boots.locator(".shop-need"),
                        *boots.locator(".shop-outfit").all()):
            expect(control).to_be_visible()
            box = control.bounding_box()
            assert box["width"] >= 44 and box["height"] >= 44
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base + "/shop")
        hoodie = page.locator('[data-piece="hoodie"]')
        expect(hoodie.locator(".garment-photo")).to_be_in_viewport()
        # Room backgrounds start far below the clothing grid. Scrolling to one
        # room should load its preview without downloading the entire catalogue.
        sunset = page.locator('[data-piece="sunset"] .item-stage')
        expect(sunset).not_to_be_in_viewport()
        assert "/static/wardrobe-collection.webp" in images
        assert "/static/sofia-loft.webp" not in images
        with page.expect_response("**/static/sofia-loft.webp") as photo:
            sunset.scroll_into_view_if_needed()
        assert photo.value.ok
        expect(sunset.locator(".room-art")).to_have_attribute("data-scene", "sunset")
        assert "/static/riviera.webp" not in images
        # A filter can bring a distant scene into view without scrolling.
        page.evaluate("window.scrollTo({top:0, behavior:'instant'})")
        with page.expect_response("**/static/riviera.webp") as photo:
            page.locator(".shop-query").fill("riviera")
        assert photo.value.ok
        expect(page.locator('.room-art[data-scene="riviera"]')).to_be_in_viewport()
        page.locator(".shop-reset").click()
        expect(hoodie.locator(".price-tag")).to_contain_text("100")
        expect(hoodie.locator(".btn-price")).to_have_count(0)
        wallet = page.locator(".shop-wallet")
        wallet.press("Enter")
        expect(page.locator("#shop-balance .coin-history")).to_be_visible()
        wallet.press("Enter")
        expect(page.locator("#shop-balance")).to_be_hidden()
        select = page.locator(".shop-filter")
        select.select_option("shoes")
        expect(hoodie).to_be_hidden()
        expect(page.locator('[data-piece="boots"]')).to_be_visible()
        select.select_option("top")
        hoodie.locator(".shop-open").click()
        expect(page).to_have_url(base + "/profile/shop_demo#piece=hoodie")
        target = page.locator('.wc-rack button[data-piece="hoodie"]')
        expect(target).to_be_in_viewport()
        expect(target).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".wc-save")).to_be_disabled()
        expect(page.locator(".wc-shop")).to_have_attribute("href","/shop?piece=hoodie")
        # An account without a personal rig sees the same named combinations.
        # This is a layout preview, with no public avatar write or bundle charge.
        if not page.locator("#wc-tabs").is_visible():
            page.locator(".wc-inventory").click()
        page.locator('#wc-tabs [data-slot="atelier"]').click()
        rack = page.locator('.wc-rack[data-mode="atelier"] button')
        expect(rack).to_have_count(3)
        for i, (top, bottom, shoes) in enumerate((("jacket", "cargo", "boots"),
                                                 ("shirt", "trousers", "shoes"),
                                                 ("blazer", "trousers", "platform"))):
            rack.nth(i).click()
            expect(page.locator(".wc-layout [data-item]")).to_have_count(3)
            assert page.locator(".wc-layout [data-item]").evaluate_all(
                "nodes => nodes.map(n => n.dataset.item)") == [top, bottom, shoes]
            expect(page.locator(".wc-buy:visible, .wc-save:visible")).to_have_count(0)
        page.locator(".wc-shop").click()
        expect(page.locator('[data-collection="atelier"]')).to_have_attribute("aria-pressed","true")
        cards = page.locator(".item-card:visible")
        expect(cards).to_have_count(3)
        assert set(cards.evaluate_all("cards => cards.map(c => c.dataset.piece)")) == {"blazer", "trousers", "platform"}
        page.locator(".shop-query").fill("")
        expect(cards).to_have_count(8)
        page.locator('[data-collection="ss27"]').click()
        expect(page.locator('[data-piece="blazer"]')).to_be_visible()
        with social_app.connect(db) as conn:
            conn.execute("INSERT OR REPLACE INTO wallets(user_id,balance) "
                         "SELECT id, 500 FROM users WHERE username='shop_demo'")
            conn.commit()
        page.goto(base + "/shop")
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 740})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width": 320, "height": 568})
        hoodie.locator(".btn-price").click()
        dialog = page.locator("dialog.confirm-sheet")
        expect(dialog).to_contain_text("100")
        dialog.locator("button.btn-secondary").press("Enter")
        expect(dialog).to_have_count(0)
        expect(wallet).to_contain_text("500")
        status, _, data = user.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers", "title": "Пробна колекція",
            "edition_size": 10, "price_coins": 125})
        assert status == 201, data
        page.locator(".shop-market").click()
        expect(page.locator(".market-tabs")).to_be_visible()
        edition = page.locator(".market-card")
        expect(edition.locator(".market-price")).to_contain_text("125")
        expect(edition.locator(".garment-photo")).to_be_visible()
        expect(edition.locator(".market-buy button")).to_be_visible()
        compare = edition.locator(".market-compare")
        assert compare.bounding_box()["height"] >= 44
        expect(edition.locator(".market-waitlist button").first).to_be_hidden()
        edition.locator(".edition-alerts summary").press("Enter")
        expect(edition.locator(".market-waitlist button").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors and not purchases, (errors, purchases)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1", 0, db)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, db)
        finally:
            server.shutdown()
            server.server_close()

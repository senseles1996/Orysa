"""Check the campaign, shop, avatar and initial model tone on a mobile screen."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "coat_shop")
    errors, purchases = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 320, "height": 640}, has_touch=True,
                                is_mobile=True, locale="uk-UA", service_workers="block")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: purchases.append(req.url) if "/shop/buy" in req.url else None)
        page.set_default_timeout(12000)
        page.goto(base + "/?world=sofia")
        video = page.locator(".ow-filming video")
        expect(video).to_be_visible(timeout=10000)
        page.wait_for_function("""() => {
            const v = document.querySelector('.ow-filming video');
            return v && !v.paused && v.muted && v.loop && v.currentTime > .1;
        }""")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.goto(base + "/?world=sofia&coat=2#style")
        expect(page.locator(".ow-style")).to_be_in_viewport()
        page.locator(".ow-open-piece").tap()
        expect(page).to_have_url(base + "/shop?piece=sofia_lilac")
        expect(page.locator(".item-card:visible")).to_have_count(1)
        page.locator('[data-piece="sofia_lilac"] .shop-open').tap()
        expect(page).to_have_url(base + "/avatar#piece=sofia_lilac")
        item = page.locator('button[data-avatar-value="sofia_lilac"]')
        expect(item).to_be_in_viewport()
        expect(item).to_have_attribute("aria-pressed", "false")
        item.tap()
        expect(item).to_have_attribute("aria-pressed", "true")
        with page.expect_response("**/avatar/save") as saved:
            page.locator("#avatar-save").tap()
        assert saved.value.ok
        config = saved.value.json()["avatar"]
        assert config["top"] == "sofia_lilac" and config["top_color"] == "#aa93cd"
        page.goto(base + "/model")
        page.locator('[data-tab="style"]').tap()
        expect(page.locator('[data-key="tone"][data-value="3"]')).to_have_attribute("aria-pressed", "true")
        page.goto(base + "/shop?collection=sofia")
        expect(page.locator(".item-card:visible")).to_have_count(4)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator(".shop-query").fill("лаванд")
        expect(page.locator(".item-card:visible")).to_have_count(1)
        page.locator(".store-tabs .shop-market").tap()
        expect(page.locator(".shop-query")).to_have_value("лаванд")
        page.locator('.store-tabs a[href^="/shop?"]').tap()
        expect(page.locator(".shop-query")).to_have_value("лаванд")
        assert not purchases and not errors, (purchases, errors)
        browser.close()
        print("Film, shop, wardrobe, model and marketplace passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

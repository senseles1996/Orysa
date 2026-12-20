"""Feed dock returns and search category navigation on a disposable server."""
from pathlib import Path
from shutil import which
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "reading_demo")
    for i in range(5):
        assert user.post_json("/posts", {"body": f"Доповнення {i} " + "вечір " * 40})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":640}, service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        home = page.locator('.bottom-nav a[href="/"]')
        for mode in ("all", "foryou"):
            page.goto(base + "/?feed=" + mode)
            post = page.locator("main article.post").nth(2)
            page.wait_for_timeout(600)
            post.evaluate("p=>scrollBy({top:p.getBoundingClientRect().top-70,behavior:'instant'})")
            page.wait_for_timeout(650)
            ident = post.get_attribute("id")
            y = post.bounding_box()["y"]
            page.locator('.bottom-nav a[href="/search"]').click()
            page.wait_for_url(base + "/search")
            home.click()
            expect(page.locator('.home-filters [aria-current]')).to_have_attribute("href", "/?feed=" + mode)
            page.wait_for_timeout(700)
            assert abs(y) < 130
            assert abs(page.locator('#'+ident).bounding_box()['y'] - y) < 5
            home.click()
            page.wait_for_function("()=>scrollY===0")
        page.goto(base + "/search?q=reading_demo&tab=things")
        active = page.locator(".feed-tabs [aria-current]")
        expect(active).to_be_in_viewport(ratio=0.99)
        active.press("End")
        expect(page.locator(".feed-tabs a").last).to_be_focused()
        page.keyboard.press("Home")
        expect(page.locator(".feed-tabs a").first).to_be_focused()
        page.locator(".find-everywhere").click()
        result = page.locator('.people-list a[href="/profile/reading_demo"]')
        expect(result).to_be_visible()
        field = page.locator('[data-search-suggest]')
        field.fill("Інше")
        expect(result).to_be_hidden()
        page.locator(".find-undo").click()
        expect(field).to_have_value("reading_demo")
        expect(result).to_be_visible()
        expect(active).to_be_focused()
        page.wait_for_timeout(320)
        expect(result).to_be_visible()
        page.emulate_media(reduced_motion="reduce")
        page.goto(base + "/?feed=following")
        page.locator('.bottom-nav a[href="/search"]').click()
        home.click()
        expect(page.locator('.home-filters [aria-current]')).to_have_attribute("href", "/?feed=following")
        assert not errors, errors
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

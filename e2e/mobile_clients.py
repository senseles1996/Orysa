"""Two isolated mobile user agents, one local server. Never sign in to production."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def verify(server):
    base = f"http://127.0.0.1:{server.server_port}"
    apple, android = [register(server.server_port, name) for name in ("mobile_apple", "mobile_android")]
    clients = [(apple, "mobile_android", "iPhone OrysaIOS/1"), (android, "mobile_apple", "Android OrysaAndroid/1")]
    for account, peer, _ in clients:
        assert account.post_json(f"/users/{peer}/follow", {})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl"])
        pages = []
        for account, peer, ua in clients:
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                locale="uk-UA", is_mobile=True, user_agent="Mozilla/5.0 Mobile " + ua)
            pages.append(page)
            audio = []
            page.on("request", lambda req, seen=audio: seen.append(req.url)
                    if "arrival.mp3" in req.url else None)
            page.goto(base + "/")
            expect(page.locator("#arrival-title")).to_contain_text("Твій світ.")
            expect(page.locator(".bottom-nav, .collection-preview, .starter-looks, .topbar, .footer")).to_have_count(0)
            assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
            if account is apple:
                page.wait_for_function("""() => document.querySelector("#arrival canvas")?.width > 300""")
            else:
                page.emulate_media(reduced_motion="reduce")
                expect(page.locator("#arrival-title")).to_have_css("animation-name", "none")
            expect(page.locator(".arrival-browse")).to_be_in_viewport(ratio=1)
            assert page.locator("#arrival picture img").evaluate(
                "img => img.naturalWidth > 0 && img.currentSrc.includes('/arrival.webp')")
            assert not audio
            if account is apple:
                toggle = page.locator(".arrival-tools .sound")
                toggle.tap()
                expect(toggle).to_have_attribute("aria-pressed", "true")
                assert audio
                toggle.tap()
                expect(toggle).to_have_attribute("aria-pressed", "false")
            else:
                menu = page.locator(".languages summary")
                menu.tap()
                page.keyboard.press("Escape")
                expect(page.locator(".language-list")).to_be_hidden()
                menu.tap()
                page.locator('a[href="/language/ar"]').tap()
                expect(page.locator("html")).to_have_attribute("dir", "rtl")
                menu.tap()
                page.locator('a[href="/language/auto"]').tap()
                expect(page.locator("html")).to_have_attribute("lang", "uk")
            path = "/login" if account is apple else "/register"
            page.locator(f'#arrival a[href="{path}"]').tap()
            expect(page).to_have_url(base + path)
            expect(page.locator('input[name=password]')).to_be_visible()
            expect(page.locator(".bottom-nav, .collection-preview")).to_have_count(0)
            page.wait_for_function("() => document.querySelector('.entry-scene canvas')?.width > 300")
            if account is apple:
                code = page.locator("input[name=totp_code]")
                expect(code).to_be_hidden()
                page.locator(".entry-help summary").tap()
                expect(code).to_be_visible()
                page.get_by_role("button", name="Резервний код").tap()
                expect(code).to_have_attribute("inputmode", "text")
                page.locator('a[href="/forgot-password"]').tap()
                expect(page.locator('.entry-head a')).to_have_attribute("href", "/login")
            else:
                expect(page.locator("#main")).to_have_css("animation-name", "none")
                page.locator('input[name="rules_accepted"]').tap()
                expect(page.locator('input[name="rules_accepted"]')).to_be_checked()
            page.goto(base + "/messages")
            expect(page.locator('input[name=password]')).to_be_visible()
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in account.cookies.items()])
            for path in ["/", "/me", "/search", "/studio", "/messages", "/messages/" + peer]:
                response = page.goto(base + path)
                assert response.ok and "/login" not in page.url, path
                expect(page.locator("#arrival")).to_have_count(0)
                assert page.evaluate("orysaNativeShell") is True
            assert not page.evaluate("navigator.serviceWorker.getRegistrations().then(r => r.length)")
        for sender, receiver, body in [(pages[0], pages[1], "Вітаю з iOS"), (pages[1], pages[0], "Привіт з Android")]:
            sender.locator("#reply-box").fill(body)
            sender.locator(".message-form button[type=submit]").tap()
            expect(receiver.get_by_text(body, exact=True).first).to_be_visible(timeout=10000)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            verify(server)
        finally:
            server.shutdown()
            server.server_close()

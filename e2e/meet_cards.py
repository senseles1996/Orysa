"""Check the consent screen, shared bio topics and photo cards on a local mobile browser."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def check(port, database):
    def resize(width, height):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function("([w,h]) => innerWidth === w && innerHeight === h", arg=[width,height])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    alice, bob, cara = [register(port, name) for name in ("alice", "bob", "cara")]
    for client in (bob, cara):
        assert client.post_json("/meet", {"choice": "open", "intent": "friends"})[0] == 200
    with social_app.connect(database) as conn:
        conn.executemany("UPDATE users SET bio=? WHERE username=?", [
            ("#Музика #кіно #спорт", "alice"),
            ("Слухаю джаз і дивлюся документальні фільми. #music #кіно #подорожі", "bob"),
            ("#фото", "cara"),
        ])
        conn.execute("INSERT INTO profile_photos(user_id, revision, photo) "
                     "SELECT id, ?, ? FROM users WHERE username='bob'",
                     ("ac" * 16, (ROOT / "static/portrait-card1-ao.jpg").read_bytes()))
    base = f"http://127.0.0.1:{port}"
    sizes = [(320, 568), (390, 844), (844, 390)]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(is_mobile=True, has_touch=True, locale="uk-UA",
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in alice.cookies.items()])
        page.goto(base + "/people", wait_until="domcontentloaded")
        page.locator('.meet-entry a[href="/meet"]').tap()
        page.locator(".meet-cover img").evaluate("el => el.decode()")
        expect(page.locator(".meet-card")).to_have_count(0)
        start = page.locator(".meet-gate button")
        for width, height in sizes:
            resize(width, height)
            assert start.bounding_box()["height"] >= 44
        resize(390, 844)
        page.locator('.meet-gate input[value="friends"]').check()
        start.tap()
        card = page.locator(".meet-card:visible")
        expect(card).to_have_attribute("data-user", "bob")
        expect(card.locator(".meet-interests span")).to_have_text(["#музика", "#кіно"])
        photo = card.locator(".meet-frame img")
        photo.evaluate("el => el.decode()")
        for width, height in sizes:
            resize(width, height)
            page.wait_for_function("""() => {
                const photo = document.querySelector('.meet-frame img');
                return photo.clientWidth >= 250 && photo.clientHeight >= 250;
            }""")
        resize(390, 844)
        page.locator(".meet-pass").tap()
        expect(card).to_have_attribute("data-user", "cara")
        expect(card.locator(".meet-initials")).to_be_visible()
        expect(card.locator(".meet-interests")).to_have_count(0)
        page.locator(".meet-undo").tap()
        expect(card).to_have_attribute("data-user", "bob")
        page.locator(".meet-hide button").tap()
        expect(page.locator(".meet-cover")).to_be_visible()
        expect(page.locator(".meet-card")).to_have_count(0)
        browser.close()
        print("Dating consent, shared interests, large photos, pass, undo and pause passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "meet.db")
        server = social_app.make_server("127.0.0.1", 0, db)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, db)
        finally:
            server.shutdown()
            server.server_close()

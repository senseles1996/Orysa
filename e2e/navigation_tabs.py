"""Verify top and bottom navigation with an isolated server and synthetic accounts."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_tabs(port):
    base = f"http://127.0.0.1:{port}"
    owner, friend = Client(port), Client(port)
    for client, name in ((owner, "lilia_demo"), (friend, "maks_demo")):
        assert client.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    assert friend.post_json("/messages/lilia_demo", {"body": "Побачимось на подіумі?"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":390, "height":844}, locale="uk-UA",
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(8000)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        tabs = page.locator(".bottom-nav a")
        current = page.locator(".bottom-nav a[aria-current]")
        page.goto(base + "/")
        expect(page.locator(".arrival-create")).to_be_in_viewport()
        expect(page.locator("#orysa-world")).to_have_count(0)
        for width, height in [(320, 568), (1440, 900), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator(".arrival-browse")).to_be_in_viewport(ratio=1)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator(".arrival-browse").click()
        expect(page).to_have_url(base + "/?feed=all")
        expect(page.locator("#arrival, form.hero, .collection-preview")).to_have_count(0)
        expect(page.locator(".bottom-nav")).to_be_visible()
        page.go_back()
        expect(page.locator("#arrival")).to_be_visible()
        page.goto(base + "/?feed=all")
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            expect(page.locator(".home-links")).to_be_in_viewport()
            expect(page.locator(".hero-people-head")).to_be_in_viewport()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":390, "height":844})
        shortcuts = page.locator(".home-links a")
        expect(shortcuts).to_have_count(4)
        for path in ("/people", "/watch", "/trending", "/live"):
            with page.expect_navigation() as response:
                shortcuts.and_(page.locator(f'a[href="{path}"]')).click()
            assert response.value.ok and page.url.startswith(base + path), (path, page.url)
            page.go_back()
        expect(page.locator('.topbar a[href="/marketplace"]')).to_have_count(0)
        assert friend.post_json("/posts", {"body":"Весняний образ"})[0] == 201
        page.goto(base + "/?feed=all")
        expect(page.locator("main > h2 + article.post")).to_have_count(1)
        assert len(set(tabs.evaluate_all("as => as.map(a=>a.pathname)"))) == 4
        page.locator('.bottom-nav a[href="/login"]').click()
        expect(page.locator(".entry-head a")).to_have_attribute("href", "/")
        expect(page.locator(".bottom-nav, .collection-preview")).to_have_count(0)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.goto(base + "/")
        expect(page.locator(".feed-sections")).to_be_hidden()
        expect(shortcuts.first).to_be_hidden()
        assert page.locator("article.post").first.bounding_box()["y"] < 180
        filters = page.locator(".feed-tabs a")
        filters.first.press("End")
        expect(filters.last).to_be_focused()
        filters.last.press("ArrowRight")
        expect(filters.first).to_be_focused()
        filters.first.press("ArrowLeft")
        expect(filters.last).to_be_focused()
        filters.last.press("Home")
        expect(filters.first).to_be_focused()
        assert page.url == base + "/"
        assert page.evaluate("""document.querySelector('article.post').getBoundingClientRect().top <
            document.querySelector('.hero-people').getBoundingClientRect().top""")
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width":width, "height":844})
            if width <= 390:
                assert page.locator("article.post").first.bounding_box()["y"] < 410
            # The fixture is a text post. Its body should be readable
            # without a synthetic 3D poster occupying the feed.
            post = page.locator("article.post").first
            expect(post).to_contain_text("Весняний образ")
            expect(post.locator(".post-look-canvas")).to_be_hidden()
            assert post.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
            assert page.evaluate("""[...document.querySelectorAll('.home-filters a')].every(a => {
                const r = a.getBoundingClientRect();
                return r.width >= 44 && r.height >= 44 && r.bottom < innerHeight &&
                  a.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
            })"""), width
        page.set_viewport_size({"width":390, "height":844})
        for source, target in [
            ('.home-filters a[href="/?feed=news"]', '/?feed=news'),
            ('.news-modes a[href="/live"]', '/live'),
            ('.live-switch a[href="/watch"]', '/watch'),
            ('.watch-live', '/live'),
            ('.live-switch a[href="/?feed=news"]', '/?feed=news'),
            ('.home-filters a[href="/?feed=all"]', '/?feed=all'),
        ]:
            page.locator(source).click()
            page.wait_for_url(base + target)
            expect(page.locator(".bottom-nav")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), target
        expect(tabs).to_have_count(4)
        expect(page.locator('.topbar a[href="/shop"], .topbar a[href="/search"]')).to_have_count(0)
        for target in ("/search", "/messages", "/profile/lilia_demo", "/"):
            page.locator(f'.bottom-nav a[href="{target}"]').click()
            page.wait_for_url(base + target)
            expect(current).to_have_attribute("aria-current", "page")
            expect(current).to_have_attribute("href", target)
            for width in (320, 390, 761, 1280):
                page.set_viewport_size({"width":width, "height":844})
                assert page.evaluate("""() => {
                  const anchors = [...document.querySelectorAll('.topbar a:not(.loft-menu a), .bottom-nav a')];
                  return anchors.length === 6 && anchors.every(a => {
                    const r = a.getBoundingClientRect();
                    return r.width >= 44 && r.height >= 44 && r.left >= 0 &&
                      r.right <= innerWidth && r.bottom <= innerHeight &&
                      a.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
                  });
                }"""), (target, width)
            page.set_viewport_size({"width":390, "height":844})
        page.goto(base + "/messages/maks_demo")
        expect(current).to_have_attribute("href", "/messages")
        expect(current).to_have_attribute("aria-current", "location")
        page.locator(".chat-back").click()
        page.wait_for_url(base + "/messages")
        page.goto(base + "/profile/lilia_demo")
        clutter = page.locator(".world-tabs, #world-wardrobe, #world-posts, .badges, article.post:visible, .look-card")
        expect(clutter).to_have_count(0)
        expect(page.locator(".profile-stats a")).to_have_count(3)
        expect(page.locator('.profile-editors a[href="#world-room"]')).to_be_visible()
        expect(page.locator('a.loft-wardrobe[href="#wardrobe"]')).to_be_visible()
        page.locator("[data-account]").click()
        page.locator("[data-edit-profile]").click()
        expect(page.locator('form[action="/profile/edit"]')).to_be_visible()
        page.locator(".profile-edit summary").click()
        page.locator(".profile-options:has(.more-grid) summary").click()
        expect(page.locator('.more-grid a[href="/settings"]')).to_be_visible()
        page.keyboard.press("Escape")
        page.locator('#pm-studio-tab').click()
        expect(page.locator('#portrait-editor')).to_be_visible()
        page.goto(base + "/avatar")
        expect(current).to_have_attribute("href", "/profile/lilia_demo")
        page.goto(base + "/profile/maks_demo")
        expect(clutter).to_have_count(0)
        expect(page.locator('#gallery .loft-tile')).to_have_count(1)
        page.locator('#gallery .loft-tile').click()
        expect(page.locator('dialog[open] article.post')).to_be_visible()
        page.keyboard.press("Escape")
        expect(clutter).to_have_count(0)
        expect(page.locator('.profile-actions a[href="/messages/maks_demo"]')).to_be_visible()
        expect(current).to_have_attribute("href", "/search")
        expect(page.locator("#gifts form")).to_be_hidden()
        page.goto(base + "/profile/maks_demo#gifts")
        expect(page.locator("#gifts form")).to_be_visible()
        page.goto(base + "/profile/maks_demo#block")
        expect(page.locator("#block button")).to_be_in_viewport()
        page.goto(base + "/tryon")
        expect(current).to_have_attribute("href", "/profile/lilia_demo")
        page.goto(base + "/search")
        page.evaluate("document.documentElement.dataset.theme='light'")
        page.evaluate("""() => {
          window.marker=true;
          for (let i=0; i<30; i++) {
            const row = document.createElement("p");
            row.textContent = "Test " + i;
            document.querySelector("main").append(row);
          }
          window.scrollTo({top:500, behavior:"instant"});
        }""")
        assert page.evaluate("scrollY>0")
        current.click()
        assert page.evaluate("window.marker && scrollY===0")
        current.click()
        assert page.evaluate("window.marker")
        page.emulate_media(reduced_motion="no-preference")
        page.locator('.bottom-nav a[href="/messages"]').click()
        page.wait_for_url(base + "/messages")
        page.go_back()
        expect(current).to_have_attribute("href", "/search")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with patch.object(social_app.discovery, "edition", return_value={
                    "items": [], "pending": False, "retryAfter": 1800}):
                check_tabs(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

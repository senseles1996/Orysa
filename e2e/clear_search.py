"""Check discovery visibility and single-layer mobile search on a disposable server."""
from pathlib import Path
from shutil import which
import re
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_app import Client, social_app


def check(port, db):
    url = f"http://127.0.0.1:{port}"
    members = {}
    for handle in ("viewer", "lilia", "blocked", "locked", "followed", "suspended"):
        client = members[handle] = Client(port)
        assert client.request("POST", "/register", data={
            "username": handle, "display_name": "Лілія" if handle == "lilia" else handle,
            "date_of_birth": "1990-01-01", "password": "temporary123",
            "rules_accepted": "1"})[0] == 303
    viewer = members["viewer"]
    with social_app.connect(db) as conn:
        conn.execute("UPDATE users SET is_private=1 WHERE username='locked'")
        conn.execute("INSERT INTO blocks (blocker_id,blocked_id,created_at) "
                     "SELECT u.id,v.id,datetime('now') FROM users u, users v "
                     "WHERE u.username='blocked' AND v.username='viewer'")
        conn.execute("UPDATE users SET banned_until='2099-12-31T00:00:00+00:00' WHERE username='suspended'")
        conn.commit()
    assert viewer.post_json("/users/followed/follow", {})[0] == 200
    assert viewer.post_json("/groups", {"name": "Лілія", "slug": "lilia-art"})[0] == 201
    assert viewer.post_json("/posts", {"body": "Квітка #лілія #квітка"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                has_touch=True, reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in viewer.cookies.items()])
        page.goto(url + "/search")
        faces = page.locator(".search-faces a")
        expect(faces).to_have_count(1)
        expect(faces).to_have_attribute("href", "/profile/lilia")
        expect(page.locator('.search-discovery .rail-card[href="/groups/lilia-art"]')).to_be_visible()
        expect(page.locator(".search-style, .collection-preview, .rail-item")).to_have_count(0)
        expect(page.locator(".search-explore > a")).to_have_count(3)
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 720})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator(".search-explore > a").evaluate_all("""a =>
                new Set(a.map(el => el.offsetTop)).size === 1 &&
                a.every(el => el.offsetHeight >= 44 && el.offsetHeight < 60)""")
        page.goto(url + "/people")
        expect(page.locator('a.person-photo[href="/profile/followed"]')).to_have_count(0)
        page.goto(url + "/people?q=followed")
        expect(page.locator('a.person-photo[href="/profile/followed"]')).to_be_visible()
        # Leaving an empty category for the people directory must retain the
        # exact query and selected category on return, including on mobile.
        page.set_viewport_size({"width": 320, "height": 650})
        previous = url + "/search?q=viewer&tab=posts"
        page.goto(previous)
        page.locator('.search-explore a[href="/people"]').click()
        expect(page.locator(".find-back")).to_be_visible()
        page.locator(".find-back").click()
        expect(page).to_have_url(previous)
        expect(page.locator(".search-form input[name=q]")).to_have_value("viewer")
        expect(page.locator(".feed-tabs a[aria-current]")).to_have_attribute(
            "href", "/search?q=viewer&tab=posts")
        page.locator('.search-explore a[href="/people"]').click()
        meet = page.locator('.meet-entry a[href="/meet"]')
        expect(meet).to_be_visible()
        assert meet.bounding_box()["height"] >= 44
        page.set_viewport_size({"width": 1280, "height": 720})
        page.goto(url + "/search")
        field = page.locator("[data-search-suggest]")
        field.fill("Лілія")
        expect(faces).to_be_hidden()
        field.press("Enter")
        expect(page.locator("main .feed-tabs")).to_be_visible()
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 720})
            assert page.locator("main .feed-tabs a").evaluate_all("""a =>
                new Set(a.map(el => el.offsetTop)).size === 1 &&
                a.every(el => el.scrollWidth <= el.clientWidth + 1)""")
        expect(page.locator("main .toc-rail")).to_have_count(0)
        match = page.locator('main .people-list a[href="/profile/lilia"]')
        expect(match).to_be_visible()
        field.fill("Інша назва")
        expect(match).to_be_hidden()
        expect(page.locator(".feed-tabs")).to_be_hidden()
        page.locator(".find-reset").click()
        expect(faces).to_be_visible()
        page.locator('.search-explore a[href="/people"]').click()
        page.locator('form[action="/people"] input[name=q]').fill("лілія")
        page.locator(".search-form button").click()
        expect(page.locator(".person-card")).to_have_count(1)
        expect(page.locator(".person-photo")).to_have_attribute("href", "/profile/lilia")
        # A query within People has no immediate parent search to restore.
        # The generic link is suppressed while the equivalent dock is visible.
        dock_search = page.locator('body > .bottom-nav a[href="/search"]')
        if dock_search.is_visible():
            expect(page.locator(".find-back")).to_be_hidden()
            dock_search.click()
        else:
            page.locator(".find-back").click()
        expect(faces).to_be_visible()
        # Prefixes choose the initial tab. Both the All chip and the empty
        # category shortcut must broaden the search without losing the query.
        page.set_viewport_size({"width": 320, "height": 650})
        current = page.locator("main .feed-tabs a[aria-current]")
        post = page.locator("main article.post")
        for query, category, action in (
            ("#лілія", "tags", '.feed-tabs a[href$="tab=all"]'),
            ("@квітка", "people", ".find-everywhere"),
        ):
            field.fill(query)
            field.press("Enter")
            expect(current).to_have_attribute("href", re.compile(f"&tab={category}$"))
            expect(post).to_have_count(0)
            page.locator(action).tap()
            expect(current).to_have_attribute("href", re.compile("&tab=all$"))
            expect(field).to_have_value(query)
            expect(post).to_contain_text("Квітка")
            expect(page.locator('main .wardrobe-options a[href^="/tags/"]')).to_contain_text(
                "#" + query[1:])
            if category == "tags":
                expect(match).to_be_visible()
            page.go_back()
            expect(current).to_have_attribute("href", re.compile(f"&tab={category}$"))
            expect(field).to_have_value(query)
        # The all-category empty state comes from the server. A narrower
        # category has a separate explanation and a way to widen the search.
        empty = page.locator(".search-no-results p")
        page.goto(url + "/search?q=missing456")
        expect(empty).to_have_text("Нічого не знайдено. Спробуйте інше слово.")
        assert viewer.post_json("/settings/language", {"language": "en"})[0] == 200
        page.reload()
        expect(empty).to_have_text("No results found. Try another word.")
        expect(field).to_have_attribute("placeholder", "Name, community, tag…")
        page.locator('.feed-tabs a[href$="tab=people"]').tap()
        expect(empty).to_have_text("No matches in this category")
        page.locator(".find-everywhere").tap()
        expect(empty).to_have_text("No results found. Try another word.")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1", 0, path)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, path)
        finally:
            server.shutdown()
            server.server_close()

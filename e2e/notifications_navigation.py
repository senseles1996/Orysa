"""Notification links must open an older post, and return to the exact alert."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, database):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "alert_owner")
    fan = register(port, "alert_fan")
    _, _, result = owner.post_json("/posts", {"body": "Original notification target"})
    post = json.loads(result)["id"]
    assert fan.post_json(f"/posts/{post}/like")[0] == 200
    assert fan.post_json(f"/posts/{post}/comments", {"body": "A comment"})[0] == 201
    assert fan.post_json("/messages/alert_owner", {"body": "A message"})[0] == 201
    with social_app.connect(database) as conn:
        uid = conn.execute("SELECT id FROM users WHERE username='alert_owner'").fetchone()[0]
        conn.executemany("INSERT INTO posts(author_id,body,created_at) VALUES(?,?,?)",
                         [(uid, f"Newer post {i}", social_app.now_iso()) for i in range(25)])
        private_id = conn.execute("INSERT INTO posts(author_id,body,created_at,audience) VALUES(?,?,?,'close')",
                                  (uid, "Do not disclose", social_app.now_iso())).lastrowid
    dest = base + f"/?notice_post={post}#post-{post}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl","--disable-features=BackForwardCache"])
        for n,(w,h,theme) in enumerate(((320,640,"dark"),(390,844,"light"))):
            page = browser.new_page(viewport={"width":w,"height":h}, has_touch=True,
                                    is_mobile=True, locale="uk-UA", reduced_motion="reduce", color_scheme=theme,
                                    service_workers="block")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in owner.cookies.items()] +
                                     [{"name":"orysa_theme","value":theme,"url":base}])
            page.set_default_timeout(6000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "/notifications")
            activity = page.locator(".activity-filters button").nth(1)
            activity.tap()
            rows = page.locator(".activity-list a.dialog:visible")
            expect(rows).to_have_count(2+n)
            # Two notifications for one post intentionally have the same href.
            # A cold return must restore the selected alert, not the first one.
            key = rows.last.get_attribute("data-notice-key")
            target = page.locator(f'.activity-list a[data-notice-key="{key}"]')
            target.tap()
            expect(page.locator(f"article#post-{post}")).to_be_visible()
            expect(page.locator(f"article#post-{post} .post-body")).to_contain_text("Original notification target")
            expect(page).to_have_url(dest)
            expect(page.locator("main article.post")).to_have_count(1)
            expect(page.locator("html")).to_have_attribute("data-theme",theme)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            back = page.locator(".section-back")
            expect(back).to_have_attribute("href","/notifications")
            box = back.bounding_box()
            assert box["height"] >= 44 and box["width"] >= 44
            expect(page.locator('header.topbar .nav a[href="/notifications"]')).to_have_count(0)
            # A fresh notification reorders the rows while we are away.
            assert fan.post_json(f"/posts/{post}/comments", {"body": f"New while away {n}"})[0] == 201
            back.tap()
            expect(page).to_have_url(base + "/notifications")
            expect(activity).to_have_attribute("aria-pressed","true")
            expect(rows).to_have_count(3+n)
            expect(target).to_be_focused()
            # Native forward/back must also retain the same alert.
            page.go_forward()
            expect(page).to_have_url(dest)
            page.go_back()
            expect(target).to_be_focused()
            # Fresh entry never inherits the previous filter or selected alert.
            page.goto(base + "/search")
            page.goto(base + "/notifications")
            expect(page.locator(".activity-filters button").first).to_have_attribute("aria-pressed","true")
            assert not errors, errors
            page.close()
        # A direct URL cannot reveal a post that is invisible to this reader.
        page = browser.new_page(locale="uk-UA")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in fan.cookies.items()])
        response = page.goto(base + f"/?notice_post={private_id}#post-{private_id}")
        assert response.status == 404
        expect(page.locator("main")).not_to_contain_text("Do not disclose")
        expect(page.locator("main article.post")).to_have_count(0)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        database = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1",0,database)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port,database)
            print("Older notification post, exact alert return, filters, privacy and fresh entry passed")
        finally:
            server.shutdown()
            server.server_close()

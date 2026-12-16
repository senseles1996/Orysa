"""Verify studio controls and round-tripping on a disposable local server."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "author_demo", "display_name": "Автор",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844})
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/studio")
        actions = page.locator(".studio-actions")
        create = actions.locator('a[href="/#compose"]')
        expect(page.locator(".studio-start")).to_be_visible()
        for width, theme in ((320, "light"), (390, "dark")):
            page.set_viewport_size({"width": width, "height": 640})
            page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
            expect(create).to_be_in_viewport(ratio=.99)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        create.press("Enter")
        body = page.locator(".composer-form textarea[name=body]")
        expect(body).to_be_focused()
        body.fill("Новий образ")
        page.locator(".composer-more:has(select[name=status]) summary").click()
        page.locator(".composer-form select[name=status]").select_option("draft")
        page.locator(".composer-form button[type=submit]").click()
        page.wait_for_url("**/drafts")
        expect(page.locator(".draft-card")).to_contain_text("Новий образ")
        assert user.post_multipart("/posts", fields={"body": "Вечір біля моря", "image_alt": "Зразок"},
                                   file_field="image", filename="logo.png",
                                   file_bytes=(ROOT / "static/icon-192.png").read_bytes())[0] == 201
        page.goto(base + "/studio")
        expect(page.locator(".studio-start")).to_have_count(0)
        expect(create).to_be_visible()
        actions.locator('a[href="/drafts"]').click()
        expect(page.locator(".draft-card")).to_contain_text("Новий образ")
        page.go_back()
        photo = page.locator(".studio-entry").filter(has_text="Вечір біля моря")
        draft = page.locator(".studio-entry").filter(has_text="Новий образ")
        expect(photo).to_contain_text("Опубліковано")
        expect(draft).to_contain_text("Чернетка")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 760})
            photo.locator("summary").click()
            for name in ("trim_start", "trim_end", "captions", "captions_en", "speed",
                         "avatar_overlay", "overlay_pos", "text_overlay", "cover_at"):
                expect(photo.locator(f"[name={name}]")).to_be_hidden()
            expect(photo.locator("[name=ai_label]")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            photo.locator("summary").click()
        photo.locator(".studio-destination").click()
        page.wait_for_url("**/posts/*/comments")
        expect(page.locator(".comments").first).to_be_in_viewport()
        page.go_back()
        draft.locator(".studio-destination").click()
        page.wait_for_url("**/drafts")
        expect(page.get_by_text("Новий образ").first).to_be_visible()
        page.go_back()
        photo.locator("summary").click()
        photo.locator("[name=filter]").select_option("plum")
        photo.locator("[name=captions]").evaluate("e => e.value='[00:01] Архів'")
        with page.expect_navigation() as saved:
            photo.locator("[data-testid=studio-save]").click()
        assert saved.value.ok
        expect(photo.locator("[name=captions]")).to_have_value("[00:01] Архів")
        expect(photo.locator("[name=filter]")).to_have_value("plum")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "studio.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""The thread uses real posts, current permissions and disposable accounts."""
from pathlib import Path
from shutil import which
import json
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user, friend = register(port, "thread_owner"), register(port, "thread_friend")
    post = json.loads(user.post_json("/posts", {"body": "Hello"})[2])["id"]
    path = f"/posts/{post}/comments"
    assert friend.post_json(path, {"body": "First"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844}, service_workers="block")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.goto(base + "/")
        link = page.locator(f'.post-actions a[href="{path}"]')
        inline = page.locator("article.post > .comment-form input[name=body]").first
        inline.fill("draft")
        link.click()
        sheet = page.locator("dialog.fluid-thread")
        field = sheet.locator(".thread-entry input[name=body]")
        expect(field).to_have_value("draft")
        grip = sheet.locator(".thread-grip")
        grip.press("ArrowUp")
        expect(grip).to_have_attribute("aria-label","Змінити висоту · 96%")
        grip.press("ArrowDown")
        grip.press("ArrowDown")
        expect(grip).to_have_attribute("aria-label","Змінити висоту · 35%")
        field.fill("edited")
        page.keyboard.press("Escape")
        expect(inline).to_have_value("edited")
        link.click()
        expect(field).to_have_value("edited")
        field.press("Enter")
        expect(sheet.locator(".comment")).to_have_count(2)
        expect(link.locator("[data-comment-count]")).to_have_text("2")
        sheet.locator(".reply-box summary").first.click()
        reply = sheet.locator(".reply-box input[name=body]").first
        reply.fill("reply")
        reply.press("Enter")
        expect(sheet.locator('.comment[data-depth="1"]')).to_contain_text("reply")
        sheet.locator(".thread-exit").click()
        expect(inline).to_have_value("")
        expect(page).to_have_url(base + "/")
        page.route("**" + path, lambda route: route.abort())
        link.click()
        expect(sheet.locator("a")).to_have_attribute("href",path)
        page.keyboard.press("Escape")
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

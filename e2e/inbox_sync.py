"""Updates inside the open inbox, including its empty state, using real sessions."""
import json
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    anna, leo = register(port, "anna"), register(port, "leo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 820},
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in anna.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        social_app.APP_VERSION = "1.1.100"
        page.goto(base + "/messages")
        expect(page.locator("main.inbox-first")).to_be_visible()
        expect(page.locator(".saved-shortcut")).to_have_count(0)

        def refresh():
            with page.expect_response("**/api/poll") as response:
                page.evaluate("window.dispatchEvent(new Event('online'))")
            assert response.value.ok and response.value.json()["inbox"]

        # A real version change refreshes an idle inbox exactly once.
        social_app.APP_VERSION = "1.1.101"
        with page.expect_navigation(wait_until="load", timeout=12000):
            page.evaluate("window.dispatchEvent(new Event('online'))")
        expect(page.locator('meta[name="orysa-version"]')).to_have_attribute("content", "1.1.101")
        page.evaluate("window.inboxPage = true")
        assert leo.post_json("/messages/anna", {"body": "Перше повідомлення"})[0] == 201
        refresh()
        thread = page.locator('a.dialog[href="/messages/leo"]')
        badge = page.locator('.bottom-nav a[href="/messages"] .badge')
        expect(thread).to_be_visible()
        expect(thread.locator(".badge")).to_have_text("1")
        expect(badge).to_have_text("1")
        expect(page.locator(".chat-start")).to_be_visible()
        unread = page.locator('[data-filter="unread"]')
        unread.click()
        search = page.locator(".chat-search input[name=q]")
        search.fill("leo")
        # A second release must not drop the current filter or search.
        social_app.APP_VERSION = "1.1.102"
        assert leo.post_json("/messages/anna", {"body": "Друге повідомлення"})[0] == 201
        refresh()
        expect(thread.locator(".badge")).to_have_text("2")
        expect(thread).to_contain_text("Друге повідомлення")
        expect(unread).to_have_attribute("aria-pressed", "true")
        expect(search).to_have_value("leo")
        expect(search).to_be_focused()

        # Another client with the same account reads the conversation.
        assert anna.request("GET", "/messages/leo")[0] == 200
        refresh()
        expect(thread).to_be_hidden()
        expect(badge).to_have_count(0)
        expect(search).to_have_value("leo")
        search.fill("")
        group = json.loads(leo.post_json("/chats", {"title": "Вечір", "usernames": "anna"})[2])["id"]
        path = f"/chats/{group}"
        assert leo.post_json(path + "/messages", {"body": "Тут!"})[0] == 201
        refresh()
        expect(page.locator(f'a.dialog[href="{path}"] .badge')).to_have_text("1")
        expect(unread).to_have_attribute("aria-pressed", "true")
        expect(thread).to_be_hidden()
        mid = json.loads(anna.request("GET", "/messages/leo/poll?after=0")[2])["messages"][0]["id"]
        save = f"/messages/leo/{mid}/save"
        assert anna.post_json(save, {"saved": True})[0] == 200
        refresh()
        expect(page.locator(".saved-shortcut")).to_be_visible()
        assert anna.post_json(save, {"saved": False})[0] == 200
        refresh()
        expect(page.locator(".saved-shortcut")).to_have_count(0)
        assert page.evaluate("window.inboxPage") and not errors, errors
        page.locator(".chat-start").click()
        expect(page.locator("dialog[open]")).to_be_visible()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/inbox.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

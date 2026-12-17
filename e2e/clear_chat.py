"""Check first-use inbox actions, local filtering and keyboard navigation."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "iris_demo")
    contact = register(port, "noah_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                service_workers="block", reduced_motion="reduce")
        page.set_default_timeout(5500)
        page.context.add_cookies([{"name": key, "value": value, "url": base}
                                  for key, value in owner.cookies.items()])
        failures = []
        page.on("pageerror", lambda e: failures.append(str(e)))
        page.goto(base + "/messages")
        trigger = page.locator(".chat-start")
        invite = page.locator(".screen-head .invite-friend")
        expect(trigger).to_have_count(1)
        expect(trigger).to_have_accessible_name("Почати розмову")
        expect(page.locator(".inbox-filters")).to_be_hidden()
        expect(page.locator("main .chat-search")).to_be_hidden()
        expect(invite).to_have_accessible_name("Запросити друга")
        expect(trigger).to_be_in_viewport()
        trigger.click()
        expect(page.locator('.chat-picker input[type="search"]')).to_be_focused()
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()

        assert contact.post_json("/messages/iris_demo", {"body": "Вітаю"})[0] == 201
        page.reload()
        expect(page.locator("main .chat-search")).to_be_visible()
        expect(page.locator(".screen-head .chat-start")).to_have_accessible_name("Новий чат")
        for width, theme in ((320, "light"), (390, "dark"), (768, "light"), (1280, "dark")):
            page.set_viewport_size({"width": width, "height": 720})
            page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            actions = page.locator(".screen-head :is(a,button)")
            expect(actions).to_have_count(3)
            assert actions.evaluate_all("""els => els.every(el => {
                const box = el.getBoundingClientRect();
                return box.width >= 44 && box.height >= 44 &&
                       el.contains(document.elementFromPoint(box.x + box.width/2, box.y + box.height/2))
            })""")
        all_chats = page.locator('[data-filter="all"]')
        unread = page.locator('[data-filter="unread"]')
        all_chats.press("ArrowRight")
        expect(unread).to_be_focused()
        expect(all_chats).to_have_attribute("aria-pressed", "true")
        unread.press("Enter")
        expect(page.locator("a.dialog:visible")).to_have_count(1)
        unread.press("Home")
        expect(all_chats).to_be_focused()
        all_chats.press("End")
        expect(unread).to_be_focused()
        page.locator("a.dialog:visible").click()
        options = page.locator(".chat-options summary")
        expect(options).to_be_visible()
        assert options.bounding_box()["height"] >= 44
        options.press("Enter")
        expect(page.locator(".chat-options[open] .bubble-actions")).to_be_visible()
        assert not failures, failures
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

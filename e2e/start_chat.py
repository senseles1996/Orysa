"""Start a direct chat or a group with disposable users in Chromium."""
import re
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "lilia_demo")
    register(port, "maks_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/messages")
        trigger = page.locator(".chat-start")
        picker = page.locator(".chat-picker")
        field = picker.locator("input[type=search]")
        matches = picker.locator(".chat-people a")
        modes = picker.locator(".chat-modes button")
        title = picker.locator("input[name=title]")
        sent = []
        page.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
        trigger.click()
        expect(field).to_be_focused()
        field.fill("@lilia_demo")
        expect(picker.locator("[role=status]")).to_contain_text("Нікого")
        expect(matches).to_have_count(0)
        field.fill("@maks_demo")
        expect(matches).to_have_count(1)
        expect(matches).to_have_attribute("href", "/messages/maks_demo")
        for width, height in ((320, 568), (390, 844), (768, 460)):
            page.set_viewport_size({"width": width, "height": height})
            page.evaluate("theme => document.documentElement.dataset.theme = theme",
                          "light" if width == 390 else "dark")
            expect(matches).to_be_in_viewport()
            assert picker.evaluate("d => d.scrollWidth <= d.clientWidth")
            modes.last.click()
            expect(title).to_be_focused()
            title.fill("Друзі")
            assert picker.evaluate("d => d.scrollWidth <= d.clientWidth")
            modes.first.click()
            expect(matches).to_have_count(1)
        field.press("Enter")
        expect(matches).to_be_focused()
        matches.press("Enter")
        page.wait_for_url(base + "/messages/maks_demo")
        assert not sent, sent
        page.goto(base + "/messages")
        trigger.click()
        page.route("**/api/search/suggest?*", lambda route: route.abort(), times=1)
        field.fill("maks")
        expect(picker.locator("[role=status]")).to_contain_text("недоступний")
        field.press("Enter")
        expect(matches).to_have_count(1)
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        trigger.click()
        expect(field).to_have_value("")
        expect(matches).to_have_count(0)
        modes.last.click()
        title.fill("Друзі")
        picker.locator("input[name=usernames]").fill("maks_demo")
        picker.locator("button[type=submit]").click()
        page.wait_for_url(re.compile(r"/chats/\d+$"))
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "start_chat.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

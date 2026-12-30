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
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                service_workers="block", reduced_motion="reduce")
        page.set_default_timeout(5500)
        page.context.add_cookies([{"name": key, "value": value, "url": base}
                                  for key, value in owner.cookies.items()])
        failures = []
        page.on("pageerror", lambda e: failures.append(str(e)))
        page.goto(base + "/messages")
        trigger = page.locator(".chat-start")
        invite = page.locator(".chat-picker .invite-friend")
        expect(trigger).to_have_count(1)
        expect(trigger).to_have_accessible_name("Почати розмову")
        expect(page.locator(".inbox-filters")).to_be_hidden()
        expect(page.locator("main .chat-search input[type=search]")).to_be_hidden()
        expect(page.locator("main .chat-search .inbox-folder")).to_be_visible()
        # The primary first-use action follows the same Figma component in
        # both color schemes, even on narrow devices.
        for width, theme in ((320, "light"), (390, "dark"), (430, "light")):
            page.set_viewport_size({"width": width, "height": 720})
            page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
            expect(trigger).to_be_in_viewport()
            expect(trigger).to_have_css("border-radius", "16px")
            expect(trigger).to_have_css("color", "rgb(38, 22, 50)")
            assert trigger.bounding_box()["height"] >= 48
            assert trigger.evaluate("""el => {
                const style = getComputedStyle(el);
                return style.backgroundImage.includes("rgb(171, 152, 255)") &&
                       style.backgroundImage.includes("rgb(255, 185, 191)") &&
                       style.boxShadow === "none";
            }""")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Tab")
        trigger.focus()
        expect(trigger).to_have_css("outline-style", "solid")
        expect(trigger).to_have_css("outline-width", "2px")
        trigger.click()
        expect(invite).to_have_accessible_name("Запросити друга")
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
            if width <= 760:
                active_tab = page.locator("nav.bottom-nav a[aria-current]")
                assert active_tab.evaluate("""el => {
                    const svg = el.querySelector(".bn-icon svg");
                    return svg && getComputedStyle(svg).color === getComputedStyle(el).color;
                }"""), "The selected icon must stay readable on the dark dock in both themes"
            actions = page.locator(".screen-head :is(a,button)")
            expect(actions).to_have_count(4)
            expect(page.locator(".screen-head .moment-stack")).to_have_attribute("aria-controls", "moments")
            expect(page.locator(".screen-head .inbox-play")).to_have_accessible_name("Грати самому")
            assert actions.evaluate_all("""els => els.every(el => {
                const box = el.getBoundingClientRect();
                const style = getComputedStyle(el);
                const glyph = el.querySelector("svg");
                const icon = glyph && glyph.getBoundingClientRect();
                return box.width >= 44 && box.height >= 44 &&
                       style.borderRadius === "22px" && icon &&
                       Math.abs(icon.width - 21) < 1 && Math.abs(icon.height - 21) < 1 &&
                       el.contains(document.elementFromPoint(box.x + box.width/2, box.y + box.height/2))
            })""")
            search = page.locator("main .chat-search input[type=search]")
            page.keyboard.press("Tab")
            search.focus()
            expect(search).to_have_css("outline-style", "solid")
            expect(search).to_have_css("outline-width", "2px")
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

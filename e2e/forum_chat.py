"""Private channels and forum topics on two isolated Chromium clients."""
import os
from pathlib import Path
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
        errors = []

        def session(user, width):
            page = browser.new_page(locale="uk-UA", viewport={"width": width, "height": 800},
                                    reduced_motion="reduce", service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k,v in user.cookies.items()])
            page.set_default_timeout(9000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            return page

        def shot(page, name):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if os.getenv("ORYSA_CHAT_SHOTS"):
                page.screenshot(path=Path(os.environ["ORYSA_CHAT_SHOTS"]) / (name+".png"))

        a, b = session(anna, 390), session(leo, 390)
        a.goto(base + "/messages")
        a.locator(".chat-start").click()
        a.locator(".chat-modes button").last.click()
        form = a.locator(".new-chat-form")
        form.locator("select").select_option("channel")
        form.locator("[name=title]").fill("Книжкові новини")
        form.locator("[name=usernames]").fill("leo")
        shot(a, "new-channel")
        form.locator("button[type=submit]").click()
        field = a.locator(".message-form textarea")
        field.fill("**Книжковий клуб**\nУ суботу о 15:00 читаємо поезію на терасі.")
        field.press("Enter")
        expect(a.locator(".bubble > p")).to_have_count(1)
        b.goto(base + "/messages")
        b.locator('[data-filter="channels"]').click()
        b.locator('a[data-kind="channel"]').click()
        expect(b.locator(".reader-notice")).to_be_visible()
        expect(b.locator(".message-form textarea")).to_be_hidden()
        b.locator(".bubble > p").click()
        expect(b.locator('[data-command="quote"]')).to_have_count(0)
        b.locator(".dm-reactions button").first.click()
        expect(b.locator(".bubble-reactions")).to_contain_text("1")
        field.fill("Після читання оберемо наступну книжку. До зустрічі 📚")
        field.press("Enter")
        expect(b.locator(".bubble > p")).to_have_count(2, timeout=12000)
        shot(b, "channel")
        b.goto(b.url + "?q=книжковий")
        expect(b.locator(".chat-results")).to_be_visible()
        expect(b.locator(".chat-match")).to_have_count(1)
        expect(b.locator(".message-form textarea")).to_be_hidden()
        b.locator(".chat-results-close").click()
        expect(b.locator(".reader-notice")).to_be_visible()
        import json
        group = json.loads(anna.post_json("/chats", {"title":"Книжковий клуб", "usernames":"leo"})[2])["id"]
        url = base + f"/chats/{group}"
        a.goto(url)
        field.fill("Чернетка загальної теми")
        a.locator(".topic-toggle").click()
        a.locator(".topic-add input[name=title]").fill("Зустрічі")
        a.locator(".topic-add button").click()
        expect(a.locator(".topic-toggle")).to_contain_text("Зустрічі")
        expect(field).to_have_value("")
        a.locator(".topic-toggle").click()
        expect(a.locator(".topic-links a").first.locator(".topic-draft")).to_have_text("Чернетка")
        a.locator(".bot-setup summary").click()
        for name, value in [("label","Організатор"),("command","/place"),("response","Чекаємо на терасі біля книгарні ☕")]:
            a.locator(f".bot-setup [name={name}]").fill(value)
        a.locator(".bot-setup button").click()
        a.locator(".topic-toggle").click()
        shot(a, "topics")
        a.on("dialog", lambda d:d.accept())
        a.locator(".bot-api").click()
        expect(a.locator(".bot-token input")).to_be_visible()
        a.locator(".bot-api").click()
        expect(a.locator(".topic-picker")).to_be_hidden()
        a.locator(".topic-toggle").click()
        a.locator("[data-command-text]").click()
        expect(field).to_have_value("/place")
        field.press("Enter")
        expect(a.locator(".bubble > p")).to_have_count(2)
        b.goto(url)
        expect(b.locator(".bubble > p")).to_have_count(0)
        b.locator(".topic-toggle").click()
        expect(b.locator(".topic-links b")).to_have_text("2")
        b.locator(".topic-links a").last.click()
        expect(b.locator(".bubble > p").last).to_contain_text("терасі")
        shot(b, "bot")
        a.locator(".topic-toggle").click()
        a.locator("[name=closed]").click()
        expect(b.locator(".reader-notice")).to_be_visible(timeout=14000)
        a.locator(".topic-toggle").click()
        a.locator(".topic-links a").first.click()
        expect(field).to_have_value("Чернетка загальної теми")
        b.set_viewport_size({"width": 320, "height": 620})
        b.goto(base + "/messages")
        shot(b, "channel-inbox")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/spaces.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

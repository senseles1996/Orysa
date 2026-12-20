"""Formatting, partial quotes and live group changes on isolated user sessions."""
import json
import os
import tempfile
import threading
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "lucia"), register(port, "danilo")
    group = json.loads(a.post_json("/chats", {"title":"Велотур","usernames":"danilo"})[2])["id"]
    group_path = "/chats/" + str(group)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which(
            "google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"), args=["--disable-webgl"])
        errors = []

        def session(actor, width):
            p = browser.new_page(viewport={"width":width,"height":760}, locale="uk-UA",
                                 service_workers="block", reduced_motion="reduce")
            p.context.add_cookies([{"name": k, "value": v, "url": base} for k,v in actor.cookies.items()])
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.set_default_timeout(8500)
            return p

        alice, bob = session(a,390), session(b,1150)
        for left, right in [(group_path,group_path), ("/messages/danilo","/messages/lucia")]:
            alice.goto(base + left)
            bob.goto(base + right)
            field = alice.locator(".message-form textarea[name=body]")
            field.fill("Завтра о 12:00 ||пароль|| <img src=x>")
            field.evaluate("el => el.setSelectionRange(0,6)")
            field.press("Control+b")
            expect(field).to_have_value("**Завтра** о 12:00 ||пароль|| <img src=x>")
            field.press("Enter")
            incoming = bob.locator(".bubble > p").first
            expect(incoming.locator("strong")).to_have_text("Завтра", timeout=13000)
            expect(incoming.locator("img")).to_have_count(0)
            spoiler = incoming.locator(".msg-spoiler")
            expect(spoiler).to_have_text("•••")
            spoiler.click()
            expect(spoiler).to_have_text("пароль")
            spoiler.click()
            incoming.locator("strong").click()
            bob.locator('.dm-more').click()
            bob.locator('[data-command="quote"]').click()
            part = bob.locator(".quote-selection")
            part.evaluate("el => el.setSelectionRange(9,14)")
            bob.locator(".dm-action-form button[type=submit]").click()
            expect(bob.locator(".chat-reply")).to_contain_text("12:00")
            field_b = bob.locator(".message-form textarea[name=body]")
            field_b.fill("Чудово")
            field_b.press("Enter")
            expect(alice.locator(".bubble-quote a")).to_have_text("12:00", timeout=13000)
            alice.reload()
            expect(alice.locator(".bubble-quote a")).to_have_text("12:00")
            alice.locator(".bubble > p").last.click()
            alice.locator('.dm-more').click()
            alice.locator('[data-command="save"]').click()
            expect(alice.locator(".bubble-row").last).to_have_attribute("data-saved","1")
            if left == group_path:
                alice.locator(".bubble > p").last.click()
                alice.locator('.dm-more').click()
                alice.locator('[data-command="pin"]').click()
                expect(bob.locator(".pinned-banner")).to_contain_text("Чудово", timeout=13000)
                bob.locator(".bubble > p").last.click()
                bob.locator('.dm-more').click()
                bob.locator('[data-command="edit"]').click()
                bob.locator(".dm-action-form textarea").fill("Дякую!")
                bob.locator(".dm-action-form button[type=submit]").click()
                expect(alice.locator(".bubble > p").last).to_have_text("Дякую!",timeout=13000)
            assert alice.evaluate("document.documentElement.scrollWidth <= innerWidth")
        alice.goto(base + "/messages")
        alice.locator(".saved-shortcut").click()
        expect(alice.locator(".saved-entry")).to_have_count(2)
        alice.locator(".saved-index input").fill("Дякую")
        expect(alice.locator(".saved-entry:visible")).to_have_count(1)
        alice.locator(".saved-entry:visible").click()
        expect(alice.locator(".bubble-row:target")).to_contain_text("Дякую!")
        # Being in the app or inbox alone should not deliver a message.
        c = register(port, "mira")
        a.post_json("/users/mira/follow")
        c.post_json("/users/lucia/follow")
        mira = session(c, 390)
        mira.goto(base + "/messages")
        alice.goto(base + "/messages/mira")
        draft = alice.locator(".message-form textarea[name=body]")
        draft.fill("Час вирушати")
        alice.locator(".chat-more").click()
        alice.locator(".chat-tools .dm-item").filter(has_text="розкладом").click()
        alice.locator(".dm-schedule button").filter(has_text="відкриє чат").click()
        expect(draft).to_have_value("")
        pending = json.loads(a.request("GET", "/messages/mira/scheduled")[2])
        assert [r["send_at"] for r in pending["scheduled"]] == ["online"]
        expect(alice.locator(".bubble-row")).to_have_count(0)
        mira.goto(base + "/messages/lucia")
        expect(mira.locator(".bubble > p")).to_have_text("Час вирушати", timeout=13000)
        expect(alice.locator(".bubble > p")).to_have_text("Час вирушати", timeout=13000)
        assert json.loads(a.request("GET", "/messages/mira/scheduled")[2])["scheduled"] == []
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/test.db")
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

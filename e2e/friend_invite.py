"""Invite-only signup and chat links on an isolated Orysa instance."""
import os
from pathlib import Path
import secrets
from shutil import which
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import Client, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    admin = Client(port)
    data = {"username":"demo_owner", "display_name":"Owner", "password":"temporary123",
            "date_of_birth":"1990-01-01", "rules_accepted":"1",
            "invite_code":os.environ["BOOTSTRAP_SECRET"]}
    assert admin.request("POST", "/register", data=data)[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        owner, friend = [browser.new_page(viewport={"width":320,"height":700},
                         service_workers="block", locale="uk-UA") for _ in range(2)]
        owner.context.add_cookies([{"name": k, "value": v, "url": base}
                                   for k, v in admin.cookies.items()])
        owner.goto(base + "/messages")
        owner.locator(".invite-friend").click(timeout=7000)
        sheet = owner.locator(".friend-sheet")
        existing = sheet.locator("input").input_value()
        assert existing == base + "/login#chat=demo_owner"
        sheet.locator(".btn-secondary").first.click(timeout=6000)
        expect(sheet.locator(".btn-secondary").first).to_be_hidden()
        url = sheet.locator("input").input_value()
        assert url.startswith(base + "/register#chat=demo_owner&invite=ORYSA-")
        assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth")
        code = url.split("invite=")[1]
        requests = []
        friend.on("request", lambda req: requests.append(req.url))
        friend.goto(url)
        assert friend.url == base + "/register"
        assert friend.locator("[name=invite_code]").input_value() == code
        for name, value in dict(username="demo_friend", display_name="Friend",
                                password="temporary123", date_of_birth="1990-01-01").items():
            friend.locator(f"[name={name}]").fill(value)
        friend.locator("[name=rules_accepted]").check()
        friend.locator("[data-testid=auth-submit]").click()
        open_chat = friend.locator(".friend-open")
        expect(open_chat).to_have_attribute("href", "/messages/demo_owner")
        assert code not in friend.url and not any(code in u for u in requests)
        assert Client(port).request("POST", "/register", data={
            **data, "username":"other_friend", "invite_code":code})[0] != 303
        expect(friend.locator(".friend-actions .btn-secondary")).to_have_attribute(
            "href", "/profile/demo_owner")
        open_chat.click()
        expect(friend.locator("#reply-box")).to_be_visible()
        friend.goto(base + "/messages")
        with friend.expect_response(base + "/beta"):
            friend.locator(".invite-friend").click()
        expect(friend.locator(".friend-sheet .btn-secondary").first).to_be_hidden()
        friend.locator(".friend-sheet .btn-secondary").last.click()
        expect(friend.locator(".friend-sheet input")).to_have_value(base + "/beta")
        friend.locator(".friend-sheet .btn-secondary").last.click()
        expect(friend.locator(".friend-sheet input")).to_have_value(base + "/login#chat=demo_friend")
        friend.goto(existing)
        expect(open_chat).to_have_attribute("href", "/messages/demo_owner")
        friend.goto(base + "/#chat=..%2Fadmin")
        expect(open_chat).to_have_count(0)
        returning = browser.new_page(service_workers="block")
        returning.goto(existing)
        returning.locator("[name=username]").fill("demo_friend")
        returning.locator("[name=password]").fill("temporary123")
        returning.locator("[data-testid=auth-submit]").click()
        expect(returning.locator(".friend-open")).to_have_attribute("href", "/messages/demo_owner")
        with patch.dict(os.environ, {"REGISTRATION_MODE":"open"}):
            owner.goto(base + "/messages")
            owner.locator(".invite-friend").click()
            public_link = base + "/register#chat=demo_owner"
            expect(sheet.locator("input")).to_have_value(public_link)
            guest = browser.new_page(service_workers="block")
            guest.goto(public_link)
            expect(guest.locator("[name=invite_code]")).to_have_count(0)
            guest.locator('.auth-card a[href^="/login"]').click()
            guest.locator('.auth-card a[href^="/register"]').click()
            guest.locator("[name=username]").fill("new_member")
            guest.locator("[name=display_name]").fill("New")
            guest.locator("[name=password]").fill("temporary123")
            guest.locator("[name=date_of_birth]").fill("1990-01-01")
            guest.locator("[name=rules_accepted]").check()
            guest.locator("[data-testid=auth-submit]").click()
            guest.locator(".friend-open").click(timeout=7000)
            expect(guest.locator("#reply-box")).to_be_visible()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
        "REGISTRATION_MODE":"invite", "BOOTSTRAP_SECRET":secrets.token_hex(24)
    }):
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

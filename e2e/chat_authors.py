"""Three isolated mobile sessions exercise author labels and private deletion."""
import json
import tempfile
import threading
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    alice, bob, carol = [register(port, name) for name in ("alice", "bob", "carol")]
    original = json.loads(alice.post_json("/messages/bob", {"body": "Привіт"})[2])["id"]
    carol.post_json("/messages/bob", {"body": "Коли зустрінемось?"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        errors = []

        def session(user, target):
            page = browser.new_page(viewport={"width": 390, "height": 770}, has_touch=True, is_mobile=True,
                                    locale="uk-UA", service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(9500)
            page.goto(base + "/messages/" + target)
            return page

        a, b, c = session(alice, "bob"), session(bob, "alice"), session(carol, "bob")

        def command(row, name):
            row.locator(".bubble > p").tap()
            row.locator(".dm-more").tap()
            row.locator(f'[data-command="{name}"]').tap()

        incoming = b.locator(f"#msg-{original}")
        incoming.locator(".bubble > p").tap()
        b.locator('.dm-quick a[href^="?reply="]').tap()
        expect(b.locator(".chat-reply a")).to_contain_text("alice")
        b.locator("#reply-box").fill("Вітаю!")
        b.locator(".message-form button[type=submit]").tap()
        for page in (b, a):
            expect(page.locator(".quote-author")).to_have_text("alice", timeout=12000)
            expect(page.locator(".bubble-quote a")).to_have_attribute("href", f"#msg-{original}")
        b.reload()
        expect(b.locator(".quote-author")).to_have_text("alice")

        command(incoming, "forward")
        b.locator(".dm-sheet .dm-contact", has_text="carol").tap()
        b.locator(".confirm-sheet .btn-primary").tap()
        expect(c.locator(".forwarded-from")).to_contain_text("alice", timeout=12000)
        c.reload()
        expect(c.locator(".forwarded-from")).to_contain_text("alice")

        command(incoming, "delete-me")
        expect(b.locator('.dm-delete [data-scope="both"]')).to_have_count(0)
        b.locator('.dm-delete [data-scope="me"]').tap()
        expect(incoming).to_have_count(0)
        expect(b.locator(".quote-preview")).to_have_count(0)
        b.reload()
        expect(incoming).to_have_count(0)
        expect(b.locator(".quote-preview")).to_have_count(0)
        expect(a.locator(".quote-author")).to_have_text("alice")

        command(b.locator(".bubble-row.mine"), "delete")
        expect(b.locator('.dm-delete [data-scope="me"]')).to_be_visible()
        b.locator('.dm-delete [data-scope="both"]').tap()
        expect(b.locator(".bubble-row")).to_have_count(0)
        expect(a.locator(".bubble-row")).to_have_count(1, timeout=12000)
        expect(a.locator(f"#msg-{original}")).to_be_visible()
        expect(c.locator(".forwarded-from")).to_contain_text("alice")

        # A mixed selection offers only personal deletion and removes all selected rows.
        command(c.locator(".bubble-row").last, "select")
        c.locator(".bubble-row").first.tap()
        expect(c.locator(".msg-selected")).to_have_count(2)
        c.locator('.msg-select-bar [data-act="delete"]').tap()
        expect(c.locator('.dm-delete [data-scope="both"]')).to_have_count(0)
        c.locator('.dm-delete [data-scope="me"]').tap()
        expect(c.locator(".bubble-row")).to_have_count(0)
        b.goto(base + "/messages/carol")
        expect(b.locator(".bubble-row")).to_have_count(2)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

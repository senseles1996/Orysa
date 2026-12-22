"""Two real browsers, including a committed write whose HTTP reply gets lost."""
from datetime import datetime, timedelta, timezone
import json
import os
import tempfile
import threading
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    alice, bob, carol = [register(port, name) for name in ("alice", "bob", "carol")]
    carol.post_json("/messages/alice", {"body": "Зустріч"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which(
            "google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"), args=["--disable-webgl"])
        errors = []

        def session(user, target, width):
            page = browser.new_page(viewport={"width": width, "height": 720},
                                    locale="uk-UA", service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(8500)
            page.goto(base + "/messages/" + target)
            return page

        a = session(alice, "bob", 390)
        b = session(bob, "alice", 1180)
        field = a.locator("#reply-box")
        endpoint = base + "/messages/bob"
        attempts = []

        def lose_ack(route):
            response = route.fetch()
            assert response.status == 201
            route.abort()

        a.on("request", lambda req: attempts.append(req.post_data_json["client_message_id"])
             if req.method == "POST" and req.url == endpoint else None)
        # Force the manual retry path even when the automatic receipt check is fast.
        a.route(endpoint + "/receipt", lambda route: route.abort("failed"))
        a.route(endpoint, lose_ack, times=1)
        field.fill("Доброго ранку")
        field.press("Enter")
        expect(a.locator(".chat-status")).to_contain_text("не підтверджено")
        a.reload()
        field.press("Enter")
        a.locator(".confirm-sheet .btn-primary").click()
        expect(field).to_have_value("")
        assert len(attempts) == 2 and attempts[0] == attempts[1]
        a.unroute(endpoint + "/receipt")
        expect(b.locator(".bubble-row")).to_have_count(1, timeout=10000)
        a.locator(".bubble > p").click()
        a.locator('.dm-more').click()
        a.locator('[data-command="edit"]').click()
        a.locator(".dm-sheet textarea").fill("Добрий вечір")
        a.locator(".dm-action-form button[type=submit]").click()
        expect(b.locator(".bubble > p")).to_have_text("Добрий вечір", timeout=10000)
        expect(b.locator(".msg-edited")).to_be_visible()
        b.locator(".bubble > p").click(button="right")
        expect(b.locator('[data-command="delete"]')).to_have_count(0)
        b.locator(".dm-reactions button").nth(1).click()
        expect(a.locator(".bubble-reactions")).to_contain_text("🔥", timeout=10000)
        a.locator(".bubble > p").click()
        a.locator('.dm-more').click()
        a.locator('[data-command="pin"]').click()
        expect(b.locator(".pinned-banner")).to_contain_text("Добрий вечір", timeout=10000)
        b.locator(".bubble > p").click()
        b.locator('.dm-more').click()
        b.locator('[data-command="save"]').click()
        expect(b.locator(".bubble-row")).to_have_attribute("data-saved", "1")
        b.locator(".chat-more").click()
        b.locator('.chat-tools a[href$="saved=1"]').click()
        expect(b.locator(".saved-return")).to_be_visible()
        b.locator(".saved-return").click()
        a.locator(".bubble > p").click()
        a.locator('.dm-more').click()
        a.locator('[data-command="forward"]').click()
        a.locator(".dm-sheet .dm-contact", has_text="carol").click()
        a.locator(".confirm-sheet .btn-primary").click()
        expect(a.locator(".dm-sheet")).to_have_count(0)
        messages = json.loads(carol.request("GET", "/messages/alice/poll?after=0")[2])["messages"]
        assert [m["body"] for m in messages] == ["Зустріч", "Добрий вечір"]
        a.set_viewport_size({"width": 320, "height": 568})
        a.evaluate("document.documentElement.dataset.theme = 'light'")
        a.locator(".bubble > p").click()
        assert a.evaluate("document.documentElement.scrollWidth <= innerWidth")
        a.locator('.dm-more').click()
        a.locator('[data-command="delete"]').click()
        a.locator(".confirm-sheet .btn-primary").click()
        expect(b.locator(".bubble-row")).to_have_count(0, timeout=10000)
        expect(b.locator(".pinned-banner")).to_have_count(0)
        field.fill("Побачимося завтра")
        a.locator(".chat-more").click()
        a.locator(".chat-tools .dm-item").filter(has_text="розкладом").click()
        a.locator(".dm-schedule [type=submit]").click()
        expect(field).to_have_value("")
        expect(b.locator(".bubble-row")).to_have_count(0)
        field.fill("Без сповіщення")
        a.locator(".message-form button[type=submit]").click(button="right")
        expect(a.locator(".dm-queue-row")).to_contain_text("Побачимося завтра")
        a.locator(".dm-queue-row button").click()
        a.locator(".confirm-sheet .btn-danger").click()
        expect(a.locator(".dm-queue-row")).to_have_count(0)
        a.locator(".dm-schedule button[data-command=silent]").click()
        expect(b.locator(".bubble > p")).to_have_text("Без сповіщення", timeout=10000)
        due = datetime.now(timezone.utc) + timedelta(seconds=3)
        assert alice.post_json("/messages/bob", {"body": "За розкладом",
                               "send_at": due.isoformat(), "client_message_id": "due"})[0] == 201
        a.close()
        expect(b.locator(".bubble > p").last).to_have_text("За розкладом", timeout=14000)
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

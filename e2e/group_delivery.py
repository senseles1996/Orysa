"""Group drafts, offline sends and lost acknowledgements on a disposable server."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "lilia_demo")
    friend = register(port, "maks_demo")
    register(port, "olena_demo")

    def create(title):
        code, _, body = owner.post_json("/chats", {"title": title, "usernames": "maks_demo"})
        assert code == 201
        return base + "/chats/" + str(json.loads(body)["id"])

    chat = create("Друзі")
    other = create("Родина")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_viewport_size({"width": 320, "height": 568})
        page.goto(chat)
        field = page.locator(".group-composer input[name=body]")
        send = page.locator(".group-composer button[type=submit]")
        status = page.locator(".chat-status")
        confirm = page.locator(".confirm-sheet[open]")
        sent = []
        page.on("request", lambda r: sent.append(r.url) if r.method == "POST"
                and r.url.endswith("/messages") else None)
        field.fill("Текст для друзів")
        page.evaluate("""() => {
          Object.defineProperty(visualViewport, 'height', {value: 340, configurable: true});
          visualViewport.dispatchEvent(new Event('resize'));
        }""")
        assert send.evaluate("b => b.getBoundingClientRect().bottom <= 340")
        page.goto(other)
        expect(field).to_have_value("")
        page.goto(chat)
        expect(field).to_have_value("Текст для друзів")
        page.context.set_offline(True)
        expect(status).to_contain_text("Немає мережі")
        send.click()
        expect(field).to_have_value("Текст для друзів")
        page.context.set_offline(False)
        expect(status).to_be_empty()
        assert not sent

        # The server commits but the browser never receives the acknowledgement.
        def lose_ack(route):
            assert route.fetch().status == 201
            route.abort()
        page.route(chat + "/messages", lose_ack, times=1)
        send.click()
        expect(status).to_contain_text("не підтверджено")
        page.reload()
        expect(status).to_contain_text("не підтверджено")
        expect(page.locator(".mine p")).to_have_text("Текст для друзів")
        field.press("Enter")
        confirm.locator(".btn-secondary").click()
        assert len(sent) == 1
        field.fill("Друге повідомлення")
        for width in (320, 390, 768):
            page.set_viewport_size({"width":width, "height":640})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert send.bounding_box()["width"] >= 44
        with page.expect_navigation():
            send.click()
        expect(field).to_have_value("")
        expect(page.locator(".mine p")).to_have_count(2)
        assert len(sent) == 2
        field.fill("Ще одна чернетка")
        options = page.locator(".group-options")
        page.locator(".chat-more").click()
        expect(options).to_be_visible()
        member = page.locator('form[action$="/members"]')
        member.locator('input[name=username]').fill("olena_demo")
        with page.expect_navigation():
            member.locator("button").click()
        page.locator(".chat-more").click()
        expect(options).to_contain_text("@olena_demo")
        page.keyboard.press("Escape")
        expect(field).to_have_value("Ще одна чернетка")
        page.context.clear_cookies()
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in friend.cookies.items()])
        page.goto(chat)
        expect(field).to_have_value("")
        expect(page.locator(".bubble p")).to_have_count(2)
        page.locator(".chat-more").click()
        expect(member).to_have_count(0)
        options.locator('form[action$="/leave"] button').click()
        expect(confirm).to_be_visible()
        confirm.locator(".btn-secondary").click()
        expect(options).to_be_visible()
        page.keyboard.press("Escape")
        page.locator(".chat-back").click()
        page.wait_for_url(base + "/messages")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "group-delivery.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

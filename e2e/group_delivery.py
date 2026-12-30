"""Group drafts, offline sends and lost acknowledgements on a disposable server."""
import json
import os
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

    def incoming(text):
        assert friend.post_json(chat[len(base):] + "/messages", {"body":text})[0] == 201

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", timezone_id="America/New_York", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_viewport_size({"width": 320, "height": 568})
        page.goto(chat)
        field = page.locator(".group-composer textarea[name=body]")
        refresh = page.get_by_role("button", name="Оновити повідомлення")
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
        expect(refresh).to_be_disabled()
        send.click()
        expect(field).to_have_value("Текст для друзів")
        field.focus()
        incoming("Поки тебе не було")
        incoming("Поки тебе не було")
        rows = page.locator(".bubble-row:not(.mine) p")
        page.context.set_offline(False)
        expect(status).to_be_empty()
        expect(rows).to_have_text(["Поки тебе не було"] * 2)
        expect(field).to_be_focused()
        expect(field).to_have_value("Текст для друзів")
        assert not sent

        # The server commits but the browser never receives the acknowledgement.
        def lose_ack(route):
            assert route.fetch().status == 201
            route.abort()
        page.route(chat + "/messages", lose_ack, times=1)
        send.click()
        expect(status).to_contain_text("не підтверджено")
        expect(page.locator(".mine p")).to_have_text("Текст для друзів")
        expect(field).to_have_value("Текст для друзів")
        # Editing then restoring the same text must not silently permit a
        # duplicate after the server committed but the response was lost.
        field.fill("Текст для друзів!")
        expect(status).to_be_empty()
        field.fill("Текст для друзів")
        expect(status).to_contain_text("не підтверджено")
        field.press("Enter")
        expect(confirm).to_be_visible()
        confirm.locator(".btn-secondary").click()
        assert len(sent) == 1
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
            assert refresh.bounding_box()["width"] >= 44
        page.evaluate("""() => {
            const get = window.fetch;
            window.fetch = async (url, options) => {
              const r = await get(url, options);
              if (options?.method === 'POST' && r.url.endsWith('/messages'))
                await new Promise(done => {
                  window.releasePost = done;
                  document.querySelector('.group-composer').dataset.held = 'yes';
                });
              return r;
            };
        }""")
        field.press("Enter")
        expect(page.locator(".group-composer")).to_have_attribute("data-held", "yes")
        field.fill("Ще одна чернетка")
        page.evaluate("releasePost()")
        expect(page.locator(".mine p")).to_have_count(2)
        expect(field).to_be_focused()
        expect(field).to_have_value("Ще одна чернетка")
        assert page.evaluate("!!window.releasePost")
        assert len(sent) == 2

        # Drop the acknowledgement while the next group draft is being typed.
        page.route(chat + "/messages", lambda r: r.fulfill(status=503, body="Busy"), times=1)
        page.evaluate("window.releasePost = null")
        field.fill("Без підтвердження")
        field.press("Enter")
        page.wait_for_function("() => !!window.releasePost")
        field.fill("Ще одна чернетка")
        page.evaluate("releasePost()")
        expect(status).to_contain_text("попереднього повідомлення")
        expect(field).to_have_value("Ще одна чернетка")
        assert len(sent) == 3
        page.reload()
        expect(field).to_have_value("Ще одна чернетка")
        expect(status).to_be_empty()

        # A transient read failure can use the next successful connectivity
        # probe. Neither that probe nor the manual refresh should repeat a POST.
        page.set_viewport_size({"width": 320, "height": 568})
        def check_local_clock():
            stamp = page.locator(".bubble-time[data-sent-at]").last
            expect(stamp).to_be_attached()
            assert stamp.evaluate("""e => e.textContent === new Intl.DateTimeFormat(
                'uk-UA', {hour:'2-digit',minute:'2-digit'}).format(new Date(e.dataset.sentAt))""")

        incoming("Після відновлення")
        page.route(chat, lambda r: r.fulfill(status=503, body="Busy"), times=1)
        refresh.click()
        expect(status).to_contain_text("Не вдалося оновити")
        page.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        expect(rows.last).to_have_text("Після відновлення")
        check_local_clock()
        expect(status).to_be_empty()
        expect(field).to_have_value("Ще одна чернетка")

        # Reading earlier messages should not be interrupted by new ones.
        for i in range(6):
            incoming(f"{i} " + "я" * 80)
        refresh.click()
        expect(rows).to_have_count(9)
        # On short screens the preceding batch can span multiple viewports.
        # Read it through the latest row before checking a single new arrival.
        page.evaluate("window.scrollTo({top:document.documentElement.scrollHeight, behavior:'instant'})")
        expect(rows.last).to_be_in_viewport()
        expect(page.locator(".chat-jump")).to_be_hidden()
        assert rows.last.evaluate("""row => row.getBoundingClientRect().bottom <=
            document.querySelector('.group-composer').getBoundingClientRect().top + 1""")
        page.evaluate("window.scrollTo({top:0, behavior:'instant'})")
        incoming("<b>Останнє</b>")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        jump = page.locator(".chat-jump")
        expect(jump).to_contain_text("Нові повідомлення")
        expect(jump).to_be_in_viewport()
        assert page.evaluate("scrollY === 0 && document.documentElement.scrollWidth <= innerWidth")
        jump.click()
        expect(rows.last).to_be_in_viewport()
        expect(rows.last).to_have_text("<b>Останнє</b>")
        expect(rows.last.locator("b")).to_have_count(0)
        expect(field).to_have_value("Ще одна чернетка")
        assert len(sent) == 3
        options = page.locator(".group-options")
        page.locator(".chat-more").click()
        expect(options).to_be_visible()
        member = page.locator('form[action$="/members"]')
        member.locator('input[name=username]').fill("olena_demo")
        with page.expect_navigation():
            member.locator("button").click()
        expect(rows.last).to_be_in_viewport(ratio=.99)
        assert rows.last.evaluate("""row => row.getBoundingClientRect().bottom <=
            document.querySelector('.group-composer').getBoundingClientRect().top""")
        page.locator(".chat-more").click()
        expect(options).to_contain_text("@olena_demo")
        page.keyboard.press("Escape")
        expect(field).to_have_value("Ще одна чернетка")
        page.context.clear_cookies()
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in friend.cookies.items()])
        # Same URL, different signed-in user. Do not import their view.
        refresh.click()
        expect(status).to_contain_text("Не вдалося оновити")
        expect(page.locator(".mine p")).to_have_count(2)
        expect(field).to_have_value("Ще одна чернетка")
        page.goto(chat)
        expect(field).to_have_value("")
        expect(page.locator(".bubble p")).to_have_count(12)
        check_local_clock()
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

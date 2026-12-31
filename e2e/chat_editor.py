"""Check multiline editing, delivery and touch input against a real test server."""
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
    user = register(port, "sky_demo")
    other = register(port, "nova_demo")
    code, _, result = user.post_json("/chats", {"title": "Друзі", "usernames": "nova_demo"})
    assert code == 201
    direct = base + "/messages/nova_demo"
    group = base + "/chats/" + str(json.loads(result)["id"])
    for i in range(14):
        assert other.post_json("/messages/sky_demo", {"body": f"Кадр {i}"})[0] == 201

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--disable-webgl"])
        failures = []

        def open_page(**options):
            page = browser.new_page(locale="uk-UA", reduced_motion="reduce",
                                    service_workers="block", **options)
            page.set_default_timeout(6000)
            page.on("pageerror", lambda e: failures.append(str(e)))
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in user.cookies.items()])
            return page

        page = open_page(viewport={"width": 390, "height": 780})
        field = page.locator(".message-form textarea[name=body]")
        toggle = page.locator(".emoji-toggle")
        picker = page.locator(".chat-emoji")
        for url in [direct, group]:
            page.goto(url)
            radio = page.locator(".conversation-head .chat-radio")
            expect(radio).to_be_visible()
            page.set_viewport_size({"width": 320, "height": 780})
            expect(radio).to_be_hidden()
            # On very narrow phones the same radio action is in the options
            # sheet, leaving more space for the contact and call controls.
            if url == direct:
                assert page.locator(".conversation-head .author-name").bounding_box()["width"] >= 75
                for control in (".chat-call", ".chat-video"):
                    target = page.locator(control)
                    expect(target).to_be_visible()
                    assert target.bounding_box()["width"] >= 44
                    assert target.bounding_box()["height"] >= 44
            else:
                topic = page.locator(".topic-toggle")
                assert topic.bounding_box()["height"] >= 44
                topic.click()
                expect(page.locator(".topic-picker")).to_be_visible()
                page.keyboard.press("Escape")
                expect(page.locator(".topic-picker")).to_be_hidden()
            page.locator(".chat-more").click()
            page.locator("dialog[open] .radio-shortcut").click()
            expect(page.locator(".radio-sheet")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator(".radio-sheet")).to_be_hidden()
            page.set_viewport_size({"width": 390, "height": 780})
            expect(radio).to_be_visible()
            expect(field).to_have_value("")
            initial = field.bounding_box()["height"]
            field.fill("Привіт!")
            field.press("Shift+Enter")
            page.keyboard.insert_text("До зустрічі")
            expect(field).to_have_value("Привіт!\nДо зустрічі")
            assert field.bounding_box()["height"] > initial
            field.evaluate("el => el.setSelectionRange(6, 7)")
            toggle.click()
            expect(picker).to_be_visible()
            picker.get_by_text("💜", exact=True).click()
            expect(field).to_be_focused()
            expect(picker).to_be_hidden()
            body = "Привіт💜\nДо зустрічі"
            expect(field).to_have_value(body)
            assert field.evaluate("el => el.selectionStart === 8 && el.selectionEnd === 8")
            page.reload()
            expect(field).to_have_value(body)
            assert field.bounding_box()["height"] > initial
            field.focus()
            # An IME's Enter confirms the current character, never the message.
            assert field.evaluate("""el => el.dispatchEvent(new KeyboardEvent('keydown',
                {key:'Enter', isComposing:true, cancelable:true, bubbles:true}))""")
            expect(page.locator(".bubble-mine")).to_have_count(0)
            field.press("Enter")
            expect(field).to_have_value("")
            expect(field).to_be_focused()
            assert field.bounding_box()["height"] == initial
            delivered = page.locator(".bubble-mine > p")
            expect(delivered).to_have_count(1)
            assert delivered.text_content() == body
            page.reload()
            assert delivered.text_content() == body
            assert delivered.evaluate("e => getComputedStyle(e).whiteSpace") == "pre-wrap"
            expect(field).to_have_value("")

        # The menu no longer offers a room shortcut. Existing cards still work.
        page.goto(direct)
        field.fill("До вечора!")
        page.locator(".chat-more").click()
        expect(page.locator(".chat-tools .world-invite, .chat-tools .world-strip, .chat-tools .share-world")).to_have_count(0)
        expect(page.locator('.chat-tools a[href$="#block"]')).to_be_visible()
        page.keyboard.press("Escape")
        expect(field).to_have_value("До вечора!")
        assert user.post_json("/messages/nova_demo", {"share_world": True})[0] == 201
        page.reload()
        card = page.locator(".conversation .world-invite")
        expect(card).to_have_attribute("href", "/profile/sky_demo#world-room")
        expect(field).to_have_value("До вечора!")
        page.reload()
        expect(card).to_have_count(1)
        expect(card).to_be_visible()
        assert card.bounding_box()["height"] <= 66
        card.locator(".world-enter").click()
        expect(page).to_have_url(base + "/profile/sky_demo#world-room")
        page.goto(direct)
        expect(field).to_have_value("До вечора!")
        page.context.set_offline(True)
        video = page.locator(".chat-video")
        expect(video).to_have_attribute("aria-disabled", "true")
        assert video.get_attribute("href") is None
        page.context.set_offline(False)
        expect(video).to_have_attribute("href", "/calls/nova_demo?mode=video")
        for client, peer in [(user, "nova_demo"), (other, "sky_demo")]:
            assert client.post_json("/users/" + peer + "/follow", {})[0] == 200
        page.add_init_script("""
            window.captureCalls = 0;
            navigator.mediaDevices.getUserMedia = () => {
              window.captureCalls++;
              return new Promise(() => {});
            };
        """)
        video.click()
        # Проміжної сторінки немає: відеодзвінок стартує одразу при
        # завантаженні й сам запитує камеру/мікрофон.
        expect(page.locator("#call-hangup")).to_be_visible()
        # Cancel is available during POST /calls. Media capture only starts
        # when the server has confirmed the new call.
        page.wait_for_function("window.captureCalls > 0")
        assert page.evaluate("window.captureCalls") == 1
        page.goto(direct)
        expect(field).to_have_value("До вечора!")
        field.fill("")
        page.close()

        phone = open_page(**pw.devices["Pixel 5"])
        phone.set_viewport_size({"width": 320, "height": 568})
        phone.goto(direct)
        phone.evaluate("document.documentElement.dataset.theme = 'light'")
        text = phone.locator("#reply-box")
        send = phone.locator(".message-form button[type=submit]")
        emoji = phone.locator(".emoji-toggle")
        panel = phone.locator(".chat-emoji")
        phone.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        text.tap()
        phone.keyboard.insert_text("Перший")
        text.press("Enter")
        phone.keyboard.insert_text("Другий")
        expect(text).to_have_value("Перший\nДругий")
        emoji.tap()
        expect(panel).to_be_in_viewport(ratio=.99)
        panel.get_by_text("✨", exact=True).tap()
        expect(text).to_have_value("Перший\nДругий✨")
        expect(text).to_be_focused()
        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # A confirmed text must render without a second round trip, even
        # when history temporarily fails. Reloading must not duplicate it.
        phone.route(direct + "/poll?*", lambda route: route.fulfill(status=503, json={}))
        send.tap()
        expect(text).to_have_value("")
        sent_text = phone.locator(".bubble-mine > p:not(:has(.world-invite))")
        expect(sent_text).to_have_count(2)
        assert sent_text.last.text_content() == "Перший\nДругий✨"
        phone.unroute(direct + "/poll?*")
        phone.reload()
        expect(sent_text).to_have_count(2)
        phone.evaluate("document.documentElement.dataset.theme = 'light'")
        short_width = text.bounding_box()["width"]
        text.fill("Я" * 999)
        assert text.bounding_box()["width"] > short_width + 60
        assert text.evaluate("el => el.clientHeight < el.scrollHeight && el.clientHeight <= 160")
        expect(phone.locator(".chat-remaining")).to_contain_text("1")
        phone.evaluate("""() => {
          Object.defineProperty(visualViewport, "height", {value: 337, configurable: true});
          visualViewport.dispatchEvent(new Event("resize"));
        }""")
        assert send.bounding_box()["y"] + send.bounding_box()["height"] <= 337
        phone.wait_for_function("""() => document.querySelector('.bubble-row:last-of-type')
            .getBoundingClientRect().bottom <= document.querySelector('.message-form').getBoundingClientRect().top""",
            timeout=1500)
        assert text.evaluate("el => el.scrollTop + el.clientHeight >= el.scrollHeight - 1")
        emoji.tap()
        expect(panel.get_by_text("💜", exact=True)).to_be_disabled()
        phone.keyboard.press("Escape")
        expect(panel).to_be_hidden()
        expect(text).to_be_focused()
        expect(text).to_have_value("Я" * 999)
        expect(send).to_be_in_viewport(ratio=.99)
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

"""Exercise missing responses after real writes to a temporary local chat."""
import base64
import io
from pathlib import Path
from shutil import which
import tempfile
import threading
import wave

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def audio_note():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(16000))
    return buffer.getvalue()


def test_recovery(port):
    base = f"http://127.0.0.1:{port}"
    sender = register(port, "sender_demo")
    recipient = register(port, "recipient_demo")
    path = base + "/messages/recipient_demo"
    for n in range(28):
        assert recipient.post_json("/messages/sender_demo", {"body": f"Кадр {n}"})[0] == 201

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 360, "height": 720}, locale="uk-UA",
                                has_touch=True, reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in sender.cookies.items()])
        errors, writes, checks = [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def observe(request):
            if request.method == "POST":
                if request.url in (path, path + "/attach", path + "/voice"):
                    writes.append(request.url)
                if request.url == path + "/receipt":
                    checks.append(request.post_data_json)

        def lose_response(route):
            assert route.fetch().status == 201
            route.abort("failed")

        page.on("request", observe)
        page.goto(path)
        jump = page.locator(".chat-jump")
        expect(jump).to_be_visible()
        # The latest row is still hidden behind the composer here. The
        # second tap must remain available even if the browser scrolls first.
        page.evaluate("""() => {
          const end = document.querySelector(".conversation").getBoundingClientRect().bottom;
          const top = document.querySelector(".message-form").getBoundingClientRect().top;
          window.scrollBy({top:end-top-60, behavior:"instant"});
          return new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        }""")
        expect(jump).to_be_visible()
        rect = jump.bounding_box()
        page.touchscreen.tap(rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2)
        expect(jump).to_be_hidden()
        text = page.locator("#reply-box")
        send = page.locator(".message-form button[type=submit]")
        status = page.locator(".chat-status")

        # A committed text with a lost response is reconciled on reload.
        page.route(path + "/receipt", lambda route: route.abort("failed"))
        page.route(path, lose_response, times=1)
        text.fill("Один раз")
        send.click()
        expect(status).to_contain_text("не підтверджено")
        expect(text).to_have_value("Один раз")
        page.unroute(path + "/receipt")
        page.reload()
        expect(text).to_have_value("")
        expect(status).to_be_empty()
        expect(page.locator(".mine p", has_text="Один раз")).to_have_count(1)
        assert writes == [path]

        # A positive acknowledgement should dismiss a now-obsolete retry
        # prompt before a second write can be submitted.
        deferred = []
        page.route(path + "/receipt", lambda route: deferred.append(route), times=1)
        page.route(path, lose_response, times=1)
        text.fill("Затримка відповіді")
        send.click()
        expect(page.locator(".chat-status[data-checking]")).to_be_visible()
        send.click()
        expect(page.locator(".confirm-sheet")).to_be_visible()
        deferred.pop().continue_()
        expect(page.locator(".confirm-sheet")).to_have_count(0)
        expect(text).to_have_value("")
        assert writes == [path, path]

        # Delay a receipt until after the sender starts another draft and
        # scrolls back to read earlier messages. Neither should be disturbed.
        page.route(path + "/receipt", lambda route: deferred.append(route), times=1)
        page.route(path, lose_response, times=1)
        text.fill("Інше повідомлення")
        send.click()
        expect(page.locator(".chat-status[data-checking]")).to_be_visible()
        expect(page.locator(".mine p", has_text="Інше повідомлення")).to_have_count(1)
        draft = "Нова чернетка"
        text.fill(draft)
        page.evaluate("window.scrollTo(0,0)")
        deferred.pop().continue_()
        expect(page.locator(".chat-status[data-checking]")).to_have_count(0)
        expect(text).to_have_value(draft)
        assert page.evaluate("window.scrollY") == 0

        # Failed acknowledgements on both upload paths should resolve without
        # uploading the file again or touching the separate text draft.
        page.route(path + "/attach", lose_response, times=1)
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        page.locator(".attach-menu .attach-input").first.set_input_files(
            {"name": "photo.png", "mimeType": "image/png", "buffer": png})
        review = page.locator(".attachment-review")
        review.locator("footer button").last.click()
        expect(review).to_be_hidden()
        expect(page.locator(".mine img.chat-photo")).to_have_count(1)
        expect(text).to_have_value(draft)

        page.route(path + "/voice", lose_response, times=1)
        page.locator(".chat-audio").click()
        voice = page.locator(".voice-form")
        voice.locator("input[type=file]").set_input_files(
            {"name": "note.wav", "mimeType": "audio/wav", "buffer": audio_note()})
        voice.locator("button[type=submit]").click()
        expect(voice).to_be_hidden()
        expect(page.locator(".mine audio")).to_have_count(1)
        expect(text).to_have_value(draft)
        page.reload()
        expect(text).to_have_value(draft)
        expect(page.locator(".bubble-row.mine")).to_have_count(5)
        assert writes == [path, path, path, path + "/attach", path + "/voice"]

        # If reconciliation is itself unreachable, reconnecting must never
        # replay a write. One explicit retry reuses the original upload ID.
        page.route(path + "/receipt", lambda route: route.abort("failed"))
        page.route(path + "/attach", lose_response, times=1)
        page.locator(".attach-menu .attach-input").first.set_input_files(
            {"name": "retry.png", "mimeType": "image/png", "buffer": png})
        retry = review.locator("footer button").last
        retry.click()
        expect(review.locator("p")).to_contain_text("не підтверджено")
        expect(retry).to_have_text("Повторити")
        page.context.set_offline(True)
        expect(retry).to_be_disabled()
        page.context.set_offline(False)
        expect(retry).to_be_enabled()
        assert writes.count(path + "/attach") == 2
        with page.expect_response(lambda r: r.url == path + "/attach") as replay:
            retry.click()
        assert replay.value.status == 200 and replay.value.json()["replayed"]
        expect(review).to_be_hidden()
        page.reload()
        expect(text).to_have_value(draft)
        expect(page.locator(".mine img.chat-photo")).to_have_count(2)
        assert writes.count(path + "/attach") == 3
        assert {check["kind"] for check in checks} == {"dm", "attach", "voice"}
        assert all(set(check) == {"kind", "client_message_id"} for check in checks)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            test_recovery(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

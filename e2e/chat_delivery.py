"""Verify explicit refusals, uncertain retries and in-flight edits on mobile."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check_voice_privacy(page):
    page.locator(".chat-audio").click()
    record = page.locator("#voice-record")
    submit = page.locator(".voice-form [type=submit]")
    page.evaluate("""() => {
        const devices = navigator.mediaDevices;
        const capture = devices.getUserMedia.bind(devices);
        window.streams = [];
        devices.getUserMedia = async options => {
            const stream = await capture(options);
            streams.push(stream);
            if (streams.length === 1) await new Promise(resolve => window.grant = resolve);
            return stream;
        };
        window.visibility = hidden => {
            Object.defineProperty(document, 'hidden', {configurable: true, value: hidden});
            document.dispatchEvent(new Event('visibilitychange'));
        };
    }""")
    # Permission arrives after switching away and returning to the chat.
    record.click()
    page.wait_for_function("() => !!window.grant")
    page.evaluate("visibility(true); visibility(false); grant()")
    page.wait_for_function("() => streams[0].getAudioTracks()[0].readyState === 'ended'")
    expect(submit).to_be_hidden()
    record.click()
    expect(record).to_contain_text("Зупинити")
    page.wait_for_timeout(600)
    page.evaluate("visibility(true)")
    assert page.evaluate("streams[1].getAudioTracks()[0].readyState === 'ended'")
    page.evaluate("visibility(false)")
    expect(page.locator(".voice-form audio")).to_be_visible()
    expect(submit).to_be_visible()
    assert page.evaluate("streams.length === 2")
    page.locator(".voice-form audio").evaluate("player => player.play()")
    page.wait_for_function("() => document.querySelector('.voice-form audio').currentTime > 0")
    # Offline submission must not navigate away and lose the local recording.
    uploads = []
    page.on("request", lambda r: uploads.append(r.url)
            if r.method == "POST" and r.url.endswith("/voice") else None)
    preview = page.locator(".voice-form audio")
    original = preview.get_attribute("src")
    notice = page.locator(".voice-form [role=status]")
    page.context.set_offline(True)
    expect(submit).to_be_disabled()
    expect(notice).to_contain_text("мережі")
    expect(notice).to_be_in_viewport()
    assert submit.evaluate("""button => {
        const event = new Event('submit', {cancelable: true, bubbles: true});
        return !button.form.dispatchEvent(event);
    }""")
    page.context.set_offline(False)
    expect(submit).to_be_enabled()
    expect(notice).to_be_empty()
    expect(preview).to_have_attribute("src", original)
    assert not uploads
    reason = "Аудіо не прийнято."
    page.route("**/messages/maks_demo/voice", lambda route: route.fulfill(
        status=403, json={"ok": False, "error": reason}), times=1)
    submit.click()
    expect(notice).to_have_text(reason)
    expect(preview).to_have_attribute("src", original)
    assert len(uploads) == 1
    uploads.clear()
    # Lose both the upload response and the follow-up receipt, so the
    # sender can still exercise manual replay with the same client ID.
    page.route("**/messages/maks_demo/receipt", lambda route: route.abort("failed"))
    page.evaluate("""() => {
        const originalFetch = window.fetch;
        window.voicePosts = 0;
        window.fetch = async (url, options) => {
            if (!String(url).endsWith('/voice')) return originalFetch(url, options);
            voicePosts++;
            const result = await originalFetch(url, options);
            if (voicePosts === 1) {
                window.voiceStatus = result.status;
                await new Promise(resolve => window.loseAck = resolve);
                throw new TypeError('connection lost');
            }
            return result;
        };
    }""")
    submit.click()
    page.wait_for_function("() => !!window.loseAck")
    assert page.evaluate("voiceStatus === 201")
    expect(submit).to_be_disabled()
    expect(page.locator(".voice-discard")).to_be_disabled()
    submit.evaluate("button => button.form.requestSubmit()")
    assert page.evaluate("voicePosts === 1")
    page.evaluate("loseAck()")
    expect(notice).to_contain_text("не підтверджено")
    expect(preview).to_have_attribute("src", original)
    expect(submit).to_have_text("Повторити")
    with page.expect_response(lambda r: r.url.endswith("/voice")) as retried:
        submit.click()
    assert retried.value.status == 200 and retried.value.json()["replayed"]
    expect(preview).to_be_hidden()
    expect(page.locator(".mine audio")).to_have_count(1, timeout=10000)

    # Both discard paths must release capture and leave the text draft alone.
    page.locator(".chat-audio").click()
    discard = page.locator(".voice-discard")
    progress = page.locator(".voice-progress")
    for stop_first in (False, True):
        record.click()
        expect(progress).to_be_visible()
        expect(page.locator(".voice-clock")).to_contain_text("/ 2:00")
        expect(page.locator(".voice-form label")).to_be_hidden()
        expect(submit).to_be_hidden()
        if stop_first:
            page.wait_for_timeout(600)
            record.click()
            expect(record).to_be_hidden()
            expect(preview).to_be_visible()
            expect(submit).to_be_in_viewport(ratio=.99)
            expect(progress).to_be_hidden()
        expect(discard).to_be_in_viewport(ratio=.99)
        discard.click()
        assert page.evaluate("streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))")
        expect(record).to_be_focused()
        expect(record.locator("svg")).to_be_visible()
        expect(submit).to_be_hidden()
        expect(preview).to_be_hidden()
        expect(discard).to_be_hidden()
        expect(page.locator(".voice-form input[type=file]")).to_have_value("")
        expect(page.locator("#voice-seconds")).to_have_value("0")
    assert len(uploads) == 2 and page.evaluate("voicePosts") == 2
    page.keyboard.press("Escape")


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "lilia_demo")
    register(port, "maks_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--disable-webgl", "--use-fake-device-for-media-stream",
                  "--use-fake-ui-for-media-stream"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        path = base + "/messages/maks_demo"
        page.set_viewport_size({"width": 320, "height": 568})
        page.goto(path)
        field = page.locator("#reply-box")
        send = page.locator(".message-form button[type=submit]")
        status = page.locator(".chat-status")
        confirm = page.locator(".confirm-sheet[open]")
        sent = []
        page.on("request", lambda r: sent.append(r.url) if r.method == "POST" and r.url == path else None)
        reason = "Спілкування з цим користувачем недоступне."
        def refuse(route):
            route.fulfill(status=403, json={"ok": False, "error": reason})

        page.route(path, refuse, times=1)
        field.fill("Привіт")
        send.click()
        expect(status).to_have_text(reason)
        expect(field).to_have_value("Привіт")
        expect(send).to_be_in_viewport(ratio=.99)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.reload()
        expect(status).to_be_empty()
        expect(field).to_have_value("Привіт")
        # A 503 is inconclusive even when the response is JSON.
        page.route(path, lambda r: r.fulfill(status=503, json={"ok": False, "error": "Busy"}), times=1)
        send.click()
        expect(status).to_contain_text("не підтверджено")
        page.route(path, refuse, times=1)
        send.click()
        confirm.locator(".btn-primary").click()
        expect(send).to_be_enabled()
        expect(status).to_contain_text("не підтверджено")
        page.reload()
        send.click()
        expect(confirm).to_be_visible()
        confirm.locator(".btn-secondary").click()
        assert len(sent) == 3

        def delay_confirmation():
            page.evaluate("""path => {
              const fetchNow = window.fetch;
              window.fetch = async (url, options) => {
                const response = await fetchNow(url, options);
                if (url === path && options?.method === "POST") {
                  await new Promise(done => { window.deliver = done; });
                }
                return response;
              };
            }""", "/messages/maks_demo")

        # Let the server commit, but withhold the response until the next edit.
        delay_confirmation()
        field.fill("Так")
        initial = send.bounding_box()
        send.click()
        page.wait_for_function("() => !!window.deliver")
        expect(send).to_be_disabled()
        expect(send.locator("svg")).to_be_hidden()
        assert send.bounding_box() == initial
        assert send.evaluate("b => getComputedStyle(b, '::after').animationName") == "none"
        page.emulate_media(reduced_motion="no-preference")
        assert send.evaluate("""b => {
            const ring = getComputedStyle(b, '::after');
            return ring.width === ring.height && ring.marginInlineStart === '0px';
        }""")
        field.press("Enter")
        assert len(sent) == 4
        field.fill("")
        field.fill("Так")
        page.evaluate("window.deliver()")
        expect(send).to_be_enabled()
        expect(field).to_have_value("Так")
        expect(send.locator("svg")).to_be_visible()
        page.reload()
        expect(field).to_have_value("Так")
        expect(status).to_be_empty()
        expect(page.locator(".mine p", has_text="Так")).to_have_count(1)
        assert len(sent) == 4

        # A phone can discard the page after a committed POST, before JS gets
        # the response. A retyped, still-pending draft needs confirmation.
        page.evaluate("""() => {
            const get = window.fetch;
            window.fetch = async (url, options) => {
              const r = await get(url, options);
              if (r.url.endsWith('/messages/maks_demo') && options?.method === 'POST') {
                document.body.dataset.committed = String(r.status);
                await new Promise(() => {});
              }
              return r;
            };
        }""")
        # Simulate both a lost POST response and a receipt service outage.
        # When a receipt does arrive, chat_recovery.py checks that the
        # obsolete retry prompt is dismissed and no duplicate is sent.
        page.route(path + "/receipt", lambda route: route.abort("failed"))
        field.fill("Вже вдома")
        send.click()
        expect(page.locator("body")).to_have_attribute("data-committed", "201")
        field.fill("Інший текст")
        assert not page.evaluate("Object.values(sessionStorage).includes('Вже вдома')")
        field.fill(" Вже вдома ")
        expect(status).to_be_empty()
        page.reload()
        expect(page.locator(".mine p", has_text="Вже вдома")).to_have_count(1)
        expect(status).to_contain_text("не підтверджено")
        field.press("Enter")
        expect(confirm).to_be_visible()
        confirm.locator(".btn-secondary").click()
        assert len(sent) == 5
        page.unroute(path + "/receipt")
        field.fill("Нова чернетка")
        page.reload()
        expect(status).to_be_empty()
        expect(field).to_have_value("Нова чернетка")

        # Compose a second quoted reply while the first is still sending.
        def quote_message(text):
            row = page.locator(".bubble-row").filter(has=page.locator(".bubble > p", has_text=text))
            row.locator("summary").click()
            row.locator("a[href^='?reply=']").click()

        preview = page.locator(".chat-reply")
        quote_message("Так")
        field.fill("Перша відповідь")
        delay_confirmation()
        send.click()
        page.wait_for_function("() => !!window.deliver")
        field.fill("Друга відповідь")
        quote_message("Вже вдома")
        expect(preview).to_contain_text("Вже вдома")
        field.press("Enter")
        expect(send).to_be_disabled()
        page.evaluate("window.deliver()")
        expect(send).to_be_enabled()
        expect(preview).to_contain_text("Вже вдома")
        expect(field).to_have_value("Друга відповідь")
        page.locator(".chat-call").click()
        page.wait_for_url(base + "/calls/maks_demo")
        page.goto(path)
        expect(field).to_have_value("Друга відповідь")
        expect(preview).to_contain_text("Вже вдома")
        expect(page.locator(".mine .bubble-quote")).to_have_text("Так")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert len(sent) == 6
        # A delayed failure describes the previous send, not the next draft.
        page.route(path, lambda r: r.fulfill(status=503, body="Busy"), times=1)
        delay_confirmation()
        send.click()
        page.wait_for_function("() => !!window.deliver")
        field.fill("Наступний текст")
        page.evaluate("window.deliver()")
        expect(status).to_contain_text("попереднього повідомлення")
        expect(field).to_have_value("Наступний текст")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.context.set_offline(True)
        expect(status).to_contain_text("попереднього повідомлення")
        page.context.set_offline(False)
        field.fill("Друга відповідь")
        expect(status).to_have_text("Надсилання не підтверджено. Перевірте чат.")
        field.press("Enter")
        expect(confirm).to_be_visible()
        confirm.locator(".btn-secondary").click()
        assert len(sent) == 7
        check_voice_privacy(page)
        expect(field).to_have_value("Друга відповідь")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "delivery.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

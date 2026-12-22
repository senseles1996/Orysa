"""Two phones in one DM. All effects are local and driven by existing chat state."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    a, b = (register(port, name) for name in ("mira_chat", "andrii_chat"))
    for client, other in ((a, "andrii_chat"), (b, "mira_chat")):
        assert client.post_json(f"/users/{other}/follow")[0] == 200
    assert a.post_json("/messages/andrii_chat", {"body": "Хто знову сховав мій капець?"})[0] == 201
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])

        def chat(client, other, width):
            page = browser.new_page(viewport={"width": width, "height": 680}, locale="uk-UA",
                                    has_touch=True, is_mobile=True, service_workers="block")
            page.set_default_timeout(15000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.add_init_script("""document.addEventListener('animationstart', e => {
                if (e.animationName.startsWith('moment-')) document.body.setAttribute("data-" + e.animationName, "seen");
            });""")
            page.goto(base + "/messages/" + other)
            expect(page.locator("main.moments-ready")).to_be_visible()
            return page

        one = chat(a, "andrii_chat", 320)
        two = chat(b, "mira_chat", 390)
        light = "getComputedStyle(document.querySelector('main'), '::before').animationName"
        assert one.evaluate(light) != "moment-light"
        two.locator("#reply-box").fill("Місо")
        expect(one.locator(".peer-typing")).to_be_visible(timeout=10000)
        one.locator("#reply-box").fill("Шукаю")
        expect(one.locator("body[data-moment-spark]")).to_have_count(1)
        expect(two.locator("body[data-moment-spark]")).to_have_count(1)
        two.locator(".chat-options summary").first.click()
        two.locator(".dm-reactions button").nth(2).tap()
        expect(one.locator(".reaction-chip")).to_have_text("😂 1", timeout=10000)
        expect(one.locator("body[data-moment-grin]")).to_have_count(1)
        one.reload()
        expect(one.locator(".reaction-chip")).to_have_text("😂 1")
        expect(one.locator(".moment-smile")).to_have_count(0)
        peek = one.locator('.moment-peek[data-pet="miso"]')
        expect(peek).to_be_in_viewport(timeout=16000)
        assert peek.evaluate("""el => getComputedStyle(el).pointerEvents === 'none' &&
            getComputedStyle(el, '::before').backgroundImage.includes('miso.webp') &&
            el.getBoundingClientRect().right <= el.parentElement.getBoundingClientRect().left + 1 &&
            document.documentElement.scrollWidth <= innerWidth""")
        one.locator(".chat-more").tap()
        one.locator(".together-open:visible").tap()
        one.locator('[data-activity="radio"]').tap()
        one.locator('[data-station="dusk"]').tap()
        one.locator(".together-invite").tap()
        two.locator(".together-join").tap()
        expect(one.locator(".together-play")).to_be_visible(timeout=12000)
        assert one.evaluate(light) != "moment-light"
        one.locator(".together-play").tap()
        for page in (one, two):
            expect(page.locator("body[data-moment-light]")).to_have_count(1, timeout=12000)
            assert page.evaluate(light) == "moment-light"
        two.emulate_media(reduced_motion="reduce")
        expect(two.locator(".moments-ready")).to_have_count(0)
        assert two.evaluate(light) != "moment-light"
        expect(two.locator(".chat-moment")).to_have_count(0)
        two.locator(".together-play").tap()
        expect(one.locator(".pair-playing")).to_have_count(0, timeout=12000)
        assert one.evaluate(light) != "moment-light"
        expect(two.locator("#reply-box")).to_have_value("Місо")
        one.evaluate("document.querySelector('.conversation').dispatchEvent(new Event('chatdenied'))")
        expect(one.locator("main.moments-ready, .chat-moment")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

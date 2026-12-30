"""The Together sheet returns to a visible chat opener on mobile dismissals."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner, peer = (register(port, name) for name in ("focus_owner", "focus_peer"))
    assert peer.post_json("/messages/focus_owner", {"body": "https://youtu.be/OrysaTest01"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for width in (320, 390):
            page = browser.new_page(viewport={"width": width, "height": 740}, has_touch=True,
                                    is_mobile=True, locale="uk-UA", reduced_motion="reduce",
                                    service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in owner.cookies.items()])
            errors, writes = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            # Typing is a pre-existing transient presence signal, not a message.
            page.on("request", lambda req: writes.append(req.url)
                    if req.method == "POST" and not req.url.endswith("/typing") else None)
            page.context.route("**/*", lambda route: route.continue_()
                               if route.request.url.startswith(base + "/") else route.abort())
            page.goto(base + "/messages/focus_peer")
            text = page.locator("#reply-box")
            draft = "Моя чернетка"
            text.fill(draft)
            hub = page.locator("dialog.together-hub")
            more = page.locator(".chat-more")
            attach = page.locator(".attach-plus")

            more.tap()
            row = page.locator(".chat-tools .pair-actions")
            expect(row.locator("button:visible")).to_have_count(3)
            assert row.evaluate("""e => [...e.querySelectorAll('button')].every(b => {
                const r=b.getBoundingClientRect();
                return r.width>=44 && r.height>=44 && r.left>=0 && r.right<=innerWidth;
            })""")
            row.locator(".pair-watch").tap()
            expect(hub.locator(".together-url")).to_be_visible()
            page.keyboard.press("Escape")
            expect(more).to_be_focused()
            expect(text).to_have_value(draft)
            more.tap()
            page.locator(".chat-tools .together-open").tap()
            expect(hub).to_be_visible()
            expect(hub.locator('[data-activity="radio"]')).to_be_in_viewport(ratio=1)
            expect(hub.locator('[data-activity="youtube"]')).to_be_in_viewport(ratio=1)
            expect(page.locator("dialog.chat-tools")).to_be_hidden()
            hub.locator(".pair-top button").last.tap()
            expect(hub).to_be_hidden()
            expect(more).to_be_focused()
            # The blurred backdrop is another normal way out of the sheet.
            more.tap()
            page.locator(".chat-tools .together-open").tap()
            expect(hub).to_be_visible()
            rectangle = hub.bounding_box()
            assert rectangle and rectangle["y"] > 2
            page.touchscreen.tap(width / 2, rectangle["y"] / 2)
            expect(hub).to_be_hidden()
            expect(more).to_be_focused()

            attach.focus()
            attach.press("Enter")
            page.locator(".attach-menu .together-open").press("Enter")
            expect(hub).to_be_visible()
            hub.locator('[data-activity="youtube"]').tap()
            expect(hub.locator(".together-url")).to_be_visible()
            page.keyboard.press("Escape")
            expect(hub).to_be_hidden()
            expect(attach).to_be_focused()

            inline = page.locator(".bubble-row .pair-invite")
            inline.tap()
            expect(hub.locator(".together-url")).to_have_value("https://youtu.be/OrysaTest01")
            hub.locator(".pair-top button").last.tap()
            expect(hub).to_be_hidden()
            expect(inline).to_be_focused()
            expect(text).to_have_value(draft)
            expect(page).to_have_url(base + "/messages/focus_peer")
            assert not errors and not writes, (errors,writes)
            # An intentional transfer to a game must not steal its focus.
            more.tap()
            page.locator(".chat-tools .together-open").tap()
            hub.locator('[data-activity="four"]').tap()
            game = page.locator("dialog.four-panel")
            expect(game).to_be_visible()
            expect(hub).to_be_hidden()
            expect(more).not_to_be_focused()
            assert game.evaluate("el=>el.contains(document.activeElement)"), "Game must retain its focus"
            page.close()
            print(f"Together focus restoration and game handoff at {width}px", flush=True)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

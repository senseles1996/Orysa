"""Check inbox pinning, notification controls and conversation-menu hit areas."""
import tempfile
import threading
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    me, first, other = [register(port, name) for name in ("chat_me", "vika", "sofia")]
    for sender in (first, other):
        assert sender.post_json("/messages/chat_me", {"body":"До зустрічі!"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":320, "height":568},is_mobile=True,
                                has_touch=True,locale="uk-UA",service_workers="block")
        page.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in me.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/messages")
        thread = page.locator('a.dialog[href="/messages/vika"]')
        top = page.locator("a.dialog").first
        expect(top).to_have_attribute("href", "/messages/sofia")
        thread.locator("+ .inbox-star + .inbox-more").tap()
        page.locator('.inbox-choice[data-action=pin]').tap()
        expect(top).to_have_attribute("href", "/messages/vika")
        expect(thread.locator(".chat-flag.pin")).to_be_visible()
        thread.tap()
        page.locator(".chat-more").tap()
        dialog = page.locator("dialog.chat-tools")
        expect(dialog.locator(".world-invite")).to_have_count(0)
        expect(dialog.locator(".dm-contact-actions button")).to_have_count(3)
        row = dialog.locator(".chat-manage-row")
        for action, next_action in [("mute","unmute"), ("unpin","pin")]:
            row.locator(f"[data-action={action}]").tap()
            expect(row.locator(f"[data-action={next_action}]")).to_be_visible()
        for width,height in [(320,568),(740,360),(390,844)]:
            page.set_viewport_size({"width":width, "height":height})
            block = dialog.locator('a[href$="#block"]')
            block.scroll_into_view_if_needed()
            expect(block).to_be_in_viewport(ratio=1)
            assert dialog.evaluate("""d=>{
              const b=d.querySelector('a[href$="#block"]'), r=b.getBoundingClientRect();
              return d.scrollWidth<=d.clientWidth+1 && r.height>=44 && r.bottom<=innerHeight-6 &&
                b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }""")
        page.keyboard.press("Escape")
        page.goto(base + "/messages")
        expect(top).to_have_attribute("href", "/messages/sofia")
        expect(thread.locator(".chat-flag.mute")).to_be_visible()
        expect(thread.locator(".chat-flag.pin")).to_have_count(0)
        thread.tap()
        page.locator(".chat-more").tap()
        row.locator("[data-action=hide]").tap()
        page.wait_for_url(base + "/messages")
        expect(thread).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/inbox.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

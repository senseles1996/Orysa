"""Verify one invitation and both sides of each decision on a small phone."""
import os
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "decide_a"), register(port, "decide_b")
    assert b.post_json("/messages/decide_a", {"body": "Hello!"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or which("chromium") or which("google-chrome"),
            args=["--disable-webgl"])
        errors = []

        def visit(client, peer):
            page = browser.new_page(viewport={"width": 320, "height": 640}, locale="uk-UA",
                                    is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.set_default_timeout(11000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "/messages/" + peer)
            expect(page.locator('script[src*="/chat-resolve.js"]')).to_have_count(1)
            return page

        first, second = visit(a, "decide_b"), visit(b, "decide_a")
        first.locator(".message-form .attach-plus").tap()
        first.locator(".message-form .duel-option").tap()
        first.locator('[data-activity="resolve"]').tap()
        for game in ("matches", "coin", "rps"):
            sheet = first.locator("dialog.resolve-sheet")
            expect(sheet).to_be_visible()
            assert sheet.evaluate("s=>s.scrollWidth <= s.clientWidth")
            sheet.locator(f'[data-resolve="{game}"]').tap()
            panel = f'.ob-panel[data-game="{game}"]'
            ours, theirs = first.locator(panel), second.locator(panel)
            expect(ours).to_be_visible(timeout=12000)
            expect(theirs).to_be_visible(timeout=12000)
            if game == "matches":
                expect(theirs.locator(".resolve-hidden")).to_have_count(2)
            ours.locator("button.resolve-pick").first.tap()
            expect(theirs).to_have_attribute("data-revision","1",timeout=12000)
            if game == "rps":
                expect(theirs.locator(".resolve-selected")).to_have_count(0)
                expect(theirs.locator(".resolve-pick:enabled")).to_have_count(3)
            else:
                expect(theirs.locator(".resolve-pick:enabled")).to_have_count(1)
            theirs.locator(".resolve-pick:enabled").last.tap()
            for card in (ours, theirs):
                expect(card).to_have_attribute("data-status","complete",timeout=12000)
                expect(card.locator(".resolve-revealed .resolve-selected")).to_have_count(1)
                assert card.evaluate("s=>s.scrollWidth <= s.clientWidth")
            assert ours.locator(".resolve-selected span").last.inner_text() == theirs.locator(".resolve-selected span").last.inner_text()
            if game != "rps":
                ours.locator(".ob-again").tap()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/decisions.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

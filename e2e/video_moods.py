"""Exercise Watch preferences and channel handoff without third-party requests."""
from shutil import which
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from channel_player import check_layout, clip, discovery, register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    edition = {"items": [clip(1, "nature"), clip(2, "science"),
                         dict(clip(3, "world"), moods=["curious"])],
               "pending": False, "retryAfter": 1800}
    errors = []
    with patch.object(discovery, "video_edition", return_value=edition), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(has_touch=True, is_mobile=True, locale="uk-UA", service_workers="block",
                                viewport={"width": 320, "height": 568}, reduced_motion="reduce")
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("https://**/*", lambda route: route.fulfill(body="", content_type="text/html"))
        page.goto(base + "/watch")
        button = page.locator(".mood-open")
        check_layout(page, ".mood-open")
        button.tap()
        check_layout(page, ".mood-close, .mood-choice")
        page.set_viewport_size({"width": 320, "height": 568})
        page.locator('.mood-choice[data-mood="curious"]').tap()
        expect(page.locator(".slide").first).to_have_id("slide-orysa-lunar-passage")
        expect(page.locator(".film-more")).to_have_count(0)
        page.locator('.watch-tabs a[href*="mode=channels"]').tap()
        expect(button).to_have_attribute("data-mood", "curious")
        cards = page.locator(".channel-card")
        expect(cards.first).to_contain_text(edition["items"][2]["title"])
        check_layout(page, ".mood-open, .channel-card:first-child")
        page.set_viewport_size({"width": 320, "height": 568})
        page.evaluate("window.orysaWatchTogether = details => {window.picked = details; return false}")
        cards.first.tap()
        expect(page.locator(".channel-dialog iframe")).to_be_visible()
        check_layout(page, ".channel-together, .channel-link, .channel-next")
        page.locator(".channel-next").tap()
        page.locator(".channel-together").tap()
        assert page.evaluate("window.picked") == {
            "kind": "youtube", "title": edition["items"][1]["title"], "url": edition["items"][1]["link"]}
        expect(page.locator(".channel-dialog")).to_be_visible()
        page.evaluate("window.orysaWatchTogether = () => true")
        page.locator(".channel-together").tap()
        expect(page.locator(".channel-dialog")).to_be_hidden()
        button.tap()
        page.locator('.mood-choice[data-mood=""]').tap()
        expect(cards.first).to_contain_text(edition["items"][0]["title"])
        page.locator('[data-topic="science"]').tap()
        button.tap()
        page.locator('.mood-choice[data-mood="calm"]').tap()
        expect(cards).to_have_count(1)
        expect(cards.first).to_contain_text(edition["items"][1]["title"])
        expect(page.locator('.watch-tabs a[href*="mode=foryou"]')).to_have_attribute(
            "href", "/watch?mode=foryou&mood=calm")
        page.locator('.watch-tabs a[href="/watch?mode=latest"]').tap()
        expect(button).to_have_count(0)
        # Use the real signed-in picker without sending an invitation.
        member = register(port, "mood_test")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in member.cookies.items()])
        page.set_viewport_size({"width": 320, "height": 568})
        page.goto(base + "/watch?mode=channels&mood=curious")
        cards.first.tap()
        page.locator(".channel-together").tap()
        expect(page.locator(".watch-friends .wf-title")).to_have_text(edition["items"][2]["title"])
        expect(page.locator(".channel-dialog")).to_be_hidden()
        expect(page.locator(".channel-dialog iframe")).to_have_count(0)
        page.locator(".wf-close").tap()
        page.goto(base + "/live")
        expect(page.locator(".channel-together")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, folder + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

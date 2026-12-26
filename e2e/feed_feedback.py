"""Two-way For You controls tested with local accounts and native mobile taps."""
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    viewer, author = (register(port, name) for name in ("ff_reader", "ff_writer"))
    for writer, text in ((author, "Місто"), (viewer, "Мій допис"), (author, "Подорож")):
        assert writer.post_json("/posts", {"body": text})[0] == 201
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568}, has_touch=True,
                                is_mobile=True, reduced_motion="reduce", service_workers="block")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.context.add_cookies([{"name": name, "value": value, "url": base}
                                  for name, value in viewer.cookies.items()])
        page.set_default_timeout(7000)
        page.goto(base + "/?feed=foryou")
        sheet = page.locator(".feed-feedback[open]")
        cards = page.locator("article.post:has(.feed-options):visible")
        expect(cards).to_have_count(2)
        expect(page.locator(".feed-owner .why")).to_have_count(1)
        expect(page.locator("article.post > .why")).to_have_count(0)
        cards.first.locator(".feed-options").tap()
        expect(sheet).to_be_visible()
        sheet.locator(".why summary").tap()
        expect(sheet.locator(".why li").first).to_be_visible()
        assert sheet.evaluate("d => d.scrollWidth <= d.clientWidth")
        page.keyboard.press("Escape")
        expect(sheet).to_have_count(0)
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-post").tap()
        expect(cards).to_have_count(1)
        undo = page.locator(".feed-undo button")
        expect(undo).to_be_in_viewport(ratio=0.95)
        undo.tap()
        expect(cards).to_have_count(2)
        page.reload()
        expect(cards).to_have_count(2)
        page.set_viewport_size({"width":568, "height":320})
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-author").tap()
        expect(cards).to_have_count(0)
        expect(undo).to_be_visible()
        undo.tap()
        expect(cards).to_have_count(2)
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-post").tap()
        expect(cards).to_have_count(1)
        page.reload()
        expect(cards).to_have_count(1)
        page.goto(base + "/?feed=all")
        expect(page.locator(".feed-options")).to_have_count(0)
        expect(page.locator("article.post")).to_have_count(3)
        page.goto(base + "/settings#interests")
        restore = page.locator('form[action="/settings/interests/restore"] button')
        expect(restore).to_be_visible()
        with page.expect_response("**/settings/interests/restore") as response:
            restore.tap()
            page.locator(".confirm-sheet .btn-danger").tap()
        assert response.value.status in (200, 303)
        page.goto(base + "/?feed=foryou")
        expect(cards).to_have_count(2)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/feedback.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

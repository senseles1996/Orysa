"""Two-way For You controls tested with local accounts and native mobile taps."""
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, db):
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
        # A real mobile viewport, not just a successful page response.
        with page.expect_response("**/feed/views") as view:
            page.goto(base + "/?feed=foryou")
            first = page.locator("article.post:has(.feed-options):visible").first
            first.evaluate("el => el.scrollIntoView({block:'center'})")
        assert view.value.status == 200
        reported = view.value.request.post_data_json["views"]
        with social_app.connect(db) as conn:
            rows = conn.execute("SELECT post_id, mode FROM post_impressions").fetchall()
            assert rows and all(r["mode"] == "foryou" for r in rows)
            assert any(r["post_id"] == item["id"] for r in rows for item in reported)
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
        # An unreachable server must not strand keyboard focus outside the
        # sheet or make a successful retry appear to hide more than intended.
        trigger = cards.first.locator(".feed-options")
        trigger.focus()
        trigger.press("Enter")
        action = sheet.locator(".ff-post")
        def fail_write(route):
            route.fulfill(status=503, content_type="application/json",
                          body='{"error":"Unavailable"}')
        held = []
        def hold_write(route):
            held.append(route)
        page.route("**/show-less", hold_write)
        action.focus()
        action.press("Enter")
        expect(action).to_have_attribute("aria-disabled", "true")
        expect(action).to_be_focused()
        action.press("Enter")
        page.keyboard.press("Escape")
        expect(sheet).to_be_visible()
        assert len(held) == 1
        fail_write(held[0])
        expect(sheet.locator(".ff-status")).to_contain_text("Не вдалося")
        expect(action).to_be_focused()
        expect(cards).to_have_count(2)
        page.unroute("**/show-less", hold_write)
        action.press("Enter")
        expect(cards).to_have_count(1)
        undo = page.locator(".feed-undo button")
        expect(undo).to_be_in_viewport(ratio=0.95)
        expect(undo).to_be_focused()
        page.route("**/show-less", fail_write)
        undo.press("Enter")
        expect(page.locator(".feed-undo [role=status]")).to_contain_text("Не вдалося")
        expect(undo).to_be_focused()
        page.unroute("**/show-less", fail_write)
        undo.press("Enter")
        expect(cards).to_have_count(2)
        expect(cards.first.locator(".feed-options")).to_be_focused()
        page.reload()
        expect(cards).to_have_count(2)
        page.set_viewport_size({"width":568, "height":320})
        # Removing the post exclusion cannot show content while the author
        # exclusion is active. Keep the remaining Undo reachable and focused.
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-post").tap()
        expect(cards).to_have_count(1)
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-author").tap()
        expect(cards).to_have_count(0)
        expect(undo).to_have_count(2)
        undo.first.focus()
        undo.first.press("Enter")
        expect(undo).to_have_count(1)
        expect(cards).to_have_count(0)
        expect(undo).to_be_focused()
        undo.press("Enter")
        expect(cards).to_have_count(2)
        # The reverse order keeps the other post excluded, and a keyboard
        # user who moved focus elsewhere during Undo shouldn't be scrolled.
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-post").tap()
        expect(cards).to_have_count(1)
        cards.first.locator(".feed-options").tap()
        sheet.locator(".ff-author").tap()
        expect(cards).to_have_count(0)
        expect(undo).to_have_count(2)
        undo.last.focus()
        undo.last.press("Enter")
        expect(cards).to_have_count(1)
        expect(undo).to_have_count(1)
        expect(cards.first.locator(".feed-options")).to_be_focused()
        held.clear()
        page.route("**/show-less", hold_write)
        undo.focus()
        undo.press("Enter")
        expect(undo).to_have_attribute("aria-disabled","true")
        undo.press("Enter")
        tab = page.locator('.home-filters a[href="/?feed=foryou"]')
        tab.focus()
        assert len(held) == 1
        held[0].continue_()
        expect(cards).to_have_count(2)
        expect(tab).to_be_focused()
        page.unroute("**/show-less", hold_write)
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
            check(server.server_port, tmp + "/feedback.db")
        finally:
            server.shutdown()
            server.server_close()

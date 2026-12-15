"""Exercise chat with two temporary accounts, a real server and Chromium."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def register(port, username):
    user = Client(port)
    status, _, _ = user.request("POST", "/register", data={
        "username": username, "display_name": username, "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303
    return user


def test_chat(port):
    base = f"http://127.0.0.1:{port}"
    a = register(port, "lilia_demo")
    b = register(port, "maks_demo")
    for i in range(12):
        assert b.post_json("/messages/lilia_demo", {"body": f"Кадр {i+1}"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 780}, locale="uk-UA",
                                has_touch=True, reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(15000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        path = base + "/messages/maks_demo"
        page.goto(path)
        text = page.locator("#reply-box")
        send = page.locator(".message-form button[type=submit]")
        jump = page.locator(".chat-jump")
        page.evaluate("window.scrollTo(0,0)")
        assert b.post_json("/messages/lilia_demo", {"body": "Сукня чи худі?"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(jump).to_be_visible()
        assert page.evaluate("scrollY") < 5
        jump.click()
        expect(jump).to_be_hidden()
        expect(page.get_by_text("Сукня чи худі?", exact=True)).to_be_in_viewport()
        text.fill("Моя чернетка")
        assert page.evaluate("Object.values(sessionStorage).includes('Моя чернетка')")
        posts = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url == path else None)
        page.reload()
        expect(text).to_have_value("Моя чернетка")
        page.route(path, lambda r: r.fulfill(status=503, json={"ok": False}), times=1)
        send.click()
        expect(page.locator(".chat-status")).not_to_be_empty()
        expect(text).to_have_value("Моя чернетка")
        page.evaluate("window.originalDocument = true")
        text.fill("Приміряймо худі ✨")
        send.click()
        expect(text).to_have_value("")
        expect(page.locator(".mine p", has_text="Приміряймо худі")).to_have_count(1)
        assert page.evaluate("window.originalDocument")
        assert len(posts) == 2, posts
        page.reload()
        expect(text).to_have_value("")
        expect(page.locator(".mine p", has_text="Приміряймо худі")).to_have_count(1)
        for width in (320, 390):
            page.set_viewport_size({"width": width, "height": 780})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        original = page.get_by_text("Сукня чи худі?", exact=True)
        original.scroll_into_view_if_needed()
        text.fill("Обираю худі")
        preview = page.locator(".chat-reply")
        touch = page.context.new_cdp_session(page)
        for distance in (30, 96):
            rect = original.bounding_box()
            for kind, dx in (("touchStart", 0), ("touchMove", distance), ("touchEnd", None)):
                points = [] if dx is None else [{"x":rect["x"]+25+dx, "y":rect["y"]+8}]
                touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
            if distance == 30:
                expect(preview).to_be_hidden()
        for width in (320, 390):
            page.set_viewport_size({"width":width, "height":780})
            expect(preview).to_contain_text("Сукня чи худі?")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        preview.locator("button").click()
        expect(preview).to_be_hidden()
        expect(text).to_have_value("Обираю худі")
        row = original.locator("xpath=../..")
        row.locator("summary").click()
        row.locator("a[href^='?reply=']").click()
        page.reload()
        expect(preview).to_contain_text("Сукня чи худі?")
        expect(text).to_have_value("Обираю худі")
        page.evaluate("window.originalDocument = true")
        send.click()
        expect(preview).to_be_hidden()
        expect(page.locator(".mine .bubble-quote")).to_have_text("Сукня чи худі?")
        assert page.evaluate("window.originalDocument")
        assert "reply=" not in page.url
        page.reload()
        expect(page.locator(".mine .bubble-quote")).to_have_text("Сукня чи худі?")
        page.goto(path + "?q=худі")
        count = page.locator(".bubble-row").count()
        assert b.post_json("/messages/lilia_demo", {"body": "Інша тема"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_timeout(300)
        expect(page.locator(".bubble-row")).to_have_count(count)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            test_chat(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

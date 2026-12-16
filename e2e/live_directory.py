"""Check /live with an isolated server and temporary users."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from live_room import Client, social_app


def directory(port):
    url = f"http://127.0.0.1:{port}"
    viewer = Client(port)

    def register(client, username):
        assert client.request("POST", "/register", data={
            "username": username, "display_name": "Софія", "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303

    register(viewer, "viewer_live")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width":390, "height":844},
                                service_workers="block", reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k,v in viewer.cookies.items()])
        page.goto(url + "/live")
        expect(page.locator(".live-grid .empty-state")).to_be_visible()
        start = page.locator(".live-open")
        start.click()
        sheet = page.locator(".live-setup")
        expect(sheet).to_be_visible()
        sheet.locator("input[name=title]").fill("Мій перший ефір")
        page.keyboard.press("Escape")
        expect(sheet).to_be_hidden()
        for i, title in enumerate(["Вечірній стрим", "Нова колекція весни", "А"*80, "Мій світ"]):
            host = Client(port)
            register(host, f"artist_{i}")
            assert host.post_json("/live/start", {"title":title})[0] == 201
        page.reload()
        expect(page.locator(".live-rings")).to_have_count(0)
        expect(page.locator(".live-card")).to_have_count(4)
        expect(page.locator(".live-chat-count").first).to_have_text("0")
        for width in [320,768,390]:
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            expect(start).to_be_in_viewport(ratio=1)
            assert page.locator(".live-card").first.bounding_box()["width"] < width / 2
        page.evaluate("document.documentElement.dataset.theme = 'light'")
        expect(page.locator(".live-card a").first).to_have_accessible_name("Мій світ, Софія, @artist_3 · 0 повідомлень у чаті")
        page.locator(".live-card a").first.click()
        page.wait_for_url(url + "/live/artist_3")
        page.goto(url + "/live")
        start.click()
        sheet.locator("input[name=title]").fill("Мій перший ефір")
        sheet.locator("button[type=submit]").click()
        page.wait_for_url(url + "/live/viewer_live")
        page.goto(url + "/live")
        start.click()
        expect(sheet.locator('a[href="/live/viewer_live"]')).to_be_visible()
        sheet.locator('form[action="/live/stop"] button').click()
        expect(page.locator('form[action="/live/start"]')).to_have_count(1)
        page.context.clear_cookies()
        page.goto(url + "/live")
        expect(start).to_have_count(0)
        expect(page.locator(".live-card")).to_have_count(4)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            directory(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

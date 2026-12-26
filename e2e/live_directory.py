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
                                has_touch=True, is_mobile=True,
                                service_workers="block", reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k,v in viewer.cookies.items()])
        page.goto(url + "/live")
        expect(page.locator(".live-grid .empty-state")).to_be_visible()
        start = page.locator(".live-open")
        start.tap()
        sheet = page.locator("#new-live.live-setup")
        expect(sheet).to_be_visible()
        sheet.locator("input[name=title]").fill("Мій перший ефір")

        def refresh():
            with page.expect_response("**/live?directory=1") as response:
                page.evaluate("dispatchEvent(new Event('online'))")
            assert response.value.ok and "no-store" in response.value.headers["cache-control"]
            return response.value.json()

        assert "items" not in refresh()
        for i, title in enumerate(["Вечірній стрим", "Нова колекція весни", "А"*80, "Мій світ"]):
            host = Client(port)
            register(host, f"artist_{i}")
            assert host.post_json("/live/start", {"title":title})[0] == 201
        data = refresh()
        assert "csrf_token" not in data["items"] and "live/start" not in data["items"]
        expect(page.locator("[data-live-total]")).to_have_text("4 в ефірі")
        expect(sheet).to_be_visible()
        expect(sheet.locator("input[name=title]")).to_have_value("Мій перший ефір")
        page.keyboard.press("Escape")
        expect(sheet).to_be_hidden()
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
        first = page.locator('.live-card a[href="/live/artist_3"]')
        first.focus()
        first.evaluate("link => window.originalPoster = link.querySelector('canvas')")
        room = page.locator(".live-card").first.get_attribute("data-room")
        assert viewer.post_json(f"/live/{room}/chat", {"body": "Вітаю"})[0] == 201
        refresh()
        expect(first.locator(".live-chat-count")).to_have_text("1")
        expect(first).to_have_accessible_name("Мій світ, Софія, @artist_3 · 1 повідомлення у чаті")
        expect(first).to_be_focused()
        assert first.evaluate("link => link.querySelector('canvas') === originalPoster")

        # Adding a full row above a scrolled list keeps the same link in view.
        page.set_viewport_size({"width": 390, "height": 560})
        page.evaluate("scrollTo({top:200, behavior:'instant'})")
        assert page.evaluate("scrollY > 80")
        position = first.bounding_box()["y"]
        extra = [Client(port), Client(port)]
        for i, client in enumerate(extra):
            register(client, f"extra_{i}")
            assert client.post_json("/live/start", {"title":"Ефір"})[0] == 201
        refresh()
        expect(page.locator(".live-card")).to_have_count(6)
        assert abs(first.bounding_box()["y"] - position) < 2
        for client in extra:
            assert client.post_json("/live/stop", {})[0] == 200
        refresh()
        expect(page.locator(".live-card")).to_have_count(4)
        assert abs(first.bounding_box()["y"] - position) < 2

        # Losing access removes the card at the next refresh. A returning
        # host must not trigger a page load or steal the current selection.
        assert viewer.post_json("/users/artist_0/block", {})[0] == 200
        assert "artist_0" not in refresh()["items"]
        expect(page.locator(".live-card")).to_have_count(3)
        assert viewer.post_json("/users/artist_0/block", {})[0] == 200
        refresh()
        expect(page.locator(".live-card")).to_have_count(4)
        expect(first).to_be_focused()
        first.click()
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
        # No network while hidden or offline. A visible guest should see a
        # stopped room disappear, then another appear on the normal timer.
        guest = browser.new_page(locale="uk-UA", service_workers="block")
        guest.on("pageerror", lambda e: errors.append(str(e)))
        guest.clock.install()
        polls = []
        guest.on("request", lambda r: polls.append(r) if r.url.endswith("?directory=1") else None)
        guest.goto(url + "/live")
        guest.evaluate("""() => {
            Object.defineProperty(document, "hidden", {value:true, configurable:true});
            document.dispatchEvent(new Event("visibilitychange"));
        }""")
        assert host.post_json("/live/stop", {})[0] == 200
        guest.clock.fast_forward(50000)
        assert not polls
        with guest.expect_response("**/live?directory=1"):
            guest.evaluate("""() => {
                delete document.hidden;
                document.dispatchEvent(new Event("visibilitychange"));
            }""")
        expect(guest.locator(".live-card")).to_have_count(3)
        guest.context.set_offline(True)
        guest.clock.fast_forward(50000)
        assert len(polls) == 1
        with guest.expect_response("**/live?directory=1"):
            guest.context.set_offline(False)
        assert host.post_json("/live/start", {"title":"<b>Нове</b>"})[0] == 201
        guest.wait_for_timeout(100)
        guest.clock.fast_forward(16000)
        expect(guest.locator(".live-card")).to_have_count(4)
        expect(guest.locator(".live-card .author-name").first).to_have_text("<b>Нове</b>")
        expect(guest.locator(".live-card b")).to_have_count(0)
        assert len(polls) == 3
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

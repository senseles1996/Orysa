"""Check guest and member actions on real empty Watch responses."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_app import Client, social_app


def check_bounds(page):
    for width, height in ((320, 640), (568, 320), (844, 390), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        expect(page.locator(".watch-feed")).to_have_js_property("clientHeight", height)
        assert page.evaluate("""() => {
          const panel = document.querySelector('.watch-empty');
          return panel.scrollWidth <= panel.clientWidth && panel.scrollHeight <= panel.clientHeight &&
            [...panel.querySelectorAll('a')].every(link => {
              const r = link.getBoundingClientRect();
              return r.height >= 44 && r.left >= 0 && r.right <= innerWidth &&
                link.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
            });
        }"""), (width, height)


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "reader_demo", "display_name": "Орися", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", service_workers="block", reduced_motion="reduce")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "/watch")
        expect(page.locator("[data-studio-film] video").first).to_be_visible()
        expect(page.locator(".watch-world,.slide img.post-image")).to_have_count(0)
        page.goto(base + "/watch?mode=latest")
        actions = page.locator(".watch-empty a")
        expect(actions).to_have_text(["Знайти людей", "Увійти"])
        check_bounds(page)
        expect(page.locator(".pager .feed-end")).to_have_count(0)
        for index, path in enumerate(("/people", "/login")):
            actions.nth(index).click()
            page.wait_for_url(base + path)
            page.go_back()
        page.context.add_cookies([{"name": "lang", "value": "en", "url": base}])
        page.goto(base + "/watch?mode=latest")
        expect(actions).to_have_text(["Find people", "Log in"])
        check_bounds(page)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in {**user.cookies, "lang": "uk"}.items()])
        page.goto(base + "/watch?mode=following")
        expect(actions).to_have_text(["Знайти людей"])
        # The extra signed-in tab must not push Live beyond the clipped row.
        for width in (320, 350, 375, 390, 430):
            page.set_viewport_size({"width": width, "height": 640})
            tabs = page.locator(".watch-tabs")
            assert tabs.evaluate("""nav => {
                const box = nav.getBoundingClientRect();
                return nav.scrollWidth <= nav.clientWidth + 1 && [...nav.querySelectorAll("a")].every(a => {
                    const r = a.getBoundingClientRect();
                    return r.width >= 44 && r.height >= 44 && r.left >= box.left - 1 &&
                        r.right <= box.right + 1 && a.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
                });
            }"""), width
        page.locator('.watch-tabs a[href="/watch?mode=foryou"]').click()
        page.wait_for_url(base + "/watch?mode=foryou")
        expect(page.locator("[data-studio-film] video").first).to_be_visible()
        page.locator('.watch-tabs [href$="mode=latest"]').click()
        expect(actions).to_have_text(["Створити допис", "Знайти людей"])
        check_bounds(page)
        page.locator(".watch-empty .btn").click()
        expect(page.locator("details.composer textarea[name=body]")).to_be_focused()
        page.goto(base + "/watch?mode=latest&page=9")
        actions.first.click()
        page.wait_for_url(base + "/watch?mode=latest")
        assert user.post_json("/posts", {"body": "Привіт"})[0] == 201
        page.reload()
        expect(page.locator(".watch-empty")).to_be_visible()
        expect(page.locator(".slide-body")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

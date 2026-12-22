"""Check header hit areas, create sheet and the feed on a disposable profile."""
from shutil import which
import tempfile
import threading
import time
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
import discovery


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "profile_test")
    discovery._next = time.monotonic() + 600
    discovery._cards = [{"title": "Space & Earth", "link": "https://www.nasa.gov/",
                         "date": "2026-10-11T00:00:00Z", "video": False}]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":390, "height":844}, has_touch=True,
                                is_mobile=True, locale="uk-UA", service_workers="block")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6000)
        page.goto(base + "/profile/profile_test")
        expect(page.locator(".loft-post-add")).to_have_count(0)
        expect(page.locator(".radio-launch")).to_be_visible()
        for w in [320, 360, 375, 390, 414, 430, 768]:
            page.set_viewport_size({"width":w, "height":844})
            page.wait_for_timeout(180)
            tabs, radio, logo = [page.locator(x).first.bounding_box() for x in
                                 [".pm-switch", ".radio-launch", ".topbar .logo"]]
            print(w, tabs, radio, logo, flush=True)
            assert tabs["x"]+tabs["width"] <= radio["x"]+1
            assert logo["x"]+logo["width"] <= tabs["x"]+1
            assert page.locator(".profile-picture").bounding_box()["width"] >= 52
        for index in [0, 1]:
            page.locator(".loft-story-add").tap()
            with page.expect_file_chooser() as chooser:
                page.locator(".loft-create button").nth(index).tap()
            assert chooser.value.element.evaluate("e=>e.form.action").endswith(["/posts","/stories"][index])
            chooser.value.set_files([])
            page.keyboard.press("Escape")
        page.goto(base + "/")
        expect(page.locator(".edition-news h2")).to_have_text("Space & Earth")
        expect(page.locator(".edition-film video")).to_have_attribute("preload", "none")
        page.goto(base + "/?feed=following")
        expect(page.locator(".orysa-editions")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

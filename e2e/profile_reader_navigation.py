"""Phone Back and deep links return to the correct profile reader entry."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "reader_navigation")
    visitor = register(port, "reader_visitor")
    ids = []
    for word, audience in (("First public post", "public"),
                           ("Second public post", "public"),
                           ("Private close-friends post", "close")):
        code, _, raw = owner.post_json("/posts", {"body": word, "audience": audience})
        assert code == 201, raw
        ids.append(json.loads(raw)["id"])

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 320, "height": 640}, has_touch=True,
                                is_mobile=True, locale="uk-UA", reduced_motion="reduce",
                                service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in visitor.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6000)
        start = base + "/messages"
        profile = base + "/profile/reader_navigation"
        gallery_url = profile + "#gallery"
        article_url = profile + f"#post-{ids[0]}"
        page.goto(start)
        page.goto(profile)
        page.locator(".loft-count").tap()
        expect(page).to_have_url(gallery_url)
        tile = page.locator('#gallery .loft-tile[aria-label*="First public post"]')
        reader = page.locator("dialog.loft-reader")
        article = reader.locator(f"article#post-{ids[0]}")
        tile.tap()
        expect(article).to_be_visible()
        # The ordinary Back gesture must close this reader, not leave the profile
        # or traverse the previous gallery anchor. Forward re-opens that post.
        page.go_back()
        expect(reader).to_be_hidden()
        expect(page).to_have_url(gallery_url)
        expect(tile).to_be_focused()
        page.go_forward()
        expect(page).to_have_url(article_url)
        expect(article).to_be_visible()
        page.keyboard.press("Escape")
        expect(page).to_have_url(gallery_url)
        expect(reader).to_be_hidden()
        expect(tile).to_be_focused()
        page.go_back()
        expect(page).to_have_url(profile)
        page.go_back()
        expect(page).to_have_url(start)

        # A cold #post link may display only an already-authorized profile card.
        page.goto(article_url)
        expect(article).to_be_visible()
        reader.locator(".loft-close").tap()
        expect(page).to_have_url(profile)
        expect(reader).to_be_hidden()
        expect(tile).to_be_focused()
        page.goto(profile + f"#post-{ids[2]}")
        expect(reader).to_be_hidden()
        expect(page.locator(f"article#post-{ids[2]}")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            print("Profile reader Back, Forward, Escape, deep links and privacy verified")
        finally:
            server.shutdown()
            server.server_close()

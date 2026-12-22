"""Exercise the gallery, feed, and history without posting or calling remote services."""
import sys
import tempfile
import threading
from pathlib import Path
from shutil import which
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))
import app
from test_app import Client


def run(port):
    base = f"http://127.0.0.1:{port}"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "smoketest", "display_name": "Test", "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, locale="uk-UA", service_workers="block")
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for path in ["/?feed=foryou", "/?feed=all", "/?feed=following"]:
            page.goto(base + path, wait_until="domcontentloaded")
            count = int("following" not in path)
            expect(page.locator(".edition-studio video")).to_have_count(count)
            expect(page.locator(".edition-news a")).to_have_count(count)
            expect(page.locator(".feed-actions")).to_be_hidden()
            if count:
                expect(page.locator(".edition-studio video")).to_have_attribute("preload", "none")
                page.locator(".orysa-editions button").first.tap()
                expect(page.locator(".composer-form textarea[name=body]")).to_be_visible()
        page.goto(base + "/profile/smoketest", wait_until="domcontentloaded")
        with page.expect_file_chooser() as gallery:
            page.locator(".loft-post-add").tap()
        gallery.value.set_files([])
        expect(page.locator("#profile-publish")).to_be_visible()
        page.locator("#profile-publish header button").tap()
        expect(page.locator(".profile-picture")).to_be_visible()
        page.locator(".profile-picture").tap(trial=True)
        with page.expect_file_chooser() as story:
            page.locator(".loft-story-add").tap()
        story.value.set_files([])
        for path in ["/search", "/messages", "/settings", "/shop", "/people", "/"]:
            page.goto(base + path, wait_until="domcontentloaded")
            expect(page.locator("main")).to_be_visible()
        page.go_back(wait_until="domcontentloaded")
        expect(page.locator("main")).to_be_visible()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    fixture = {"items":[dict(url="https://www.nasa.gov/", title="Orbit", source="NASA", published=1800000000)]}
    with tempfile.TemporaryDirectory() as folder, patch("news_digest.snapshot", return_value=fixture):
        server = app.make_server("127.0.0.1", 0, folder+"/test.db", folder+"/media")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

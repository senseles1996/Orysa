"""Verify starter portraits and retry after a failed 3D load on a temporary server."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def member(port, key):
    client = Client(port)
    name = "poster_" + (key or "custom")
    assert client.request("POST", "/register", data={
        "username": name, "display_name": name, "starter_look": key,
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    return client, name


def check(port):
    base = f"http://127.0.0.1:{port}"
    errors, writes = [], []

    def signed_in(browser, client, locale="uk-UA"):
        page = browser.new_page(locale=locale, viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in client.cookies.items()])
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        return page

    with sync_playwright() as pw:
        offline = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        for key in social_app.STARTER_LOOKS:
            client, name = member(port, key)
            page = signed_in(offline, client)
            # The software renderer still works without WebGL. Simulate a missing model.
            page.route("**/static/models/body-*.glb*", lambda route: route.abort())
            for path in ("/welcome", f"/profile/{name}#world-room"):
                page.goto(base + path)
                poster = page.locator(".hero-preview")
                image = poster.locator(".hero-still")
                expect(image).to_be_visible()
                assert f"/static/starter-{key}.webp" in image.get_attribute("src")
                expect(image).to_have_js_property("naturalWidth", 432)
                expect(poster.get_by_role("status")).to_have_text("3D недоступне")
                retry = poster.get_by_role("button", name="Повторити 3D")
                expect(retry).to_be_visible()
                for width, height in ((320, 568), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    retry.scroll_into_view_if_needed()
                    assert retry.evaluate("""b => {
                        const r = b.getBoundingClientRect();
                        return document.documentElement.scrollWidth <= innerWidth &&
                            r.height >= 44 && document.elementFromPoint(r.x+r.width/2,r.y+r.height/2) === b;
                    }""")
                retry.click()
                expect(retry).to_be_enabled()
                expect(poster.get_by_role("status")).to_have_text("3D недоступне")
                expect(poster.locator("button")).to_have_count(1)
                expect(image).to_be_visible()
                if path != "/welcome":
                    expect(page.locator("#world-room .world-skyline")).to_have_count(1)
                    expect(page.locator("#world-room .avatar-hint")).to_be_hidden()
            page.close()

        # Even a one-field difference must not show an unrelated portrait.
        custom, _ = member(port, "")
        cfg = dict(social_app.STARTER_LOOKS["ocean"], eye_color="#3b2314")
        assert custom.post_json("/avatar/save", {"avatar": cfg})[0] == 200
        page = signed_in(offline, custom, "en-US")
        page.route("**/static/models/body-*.glb*", lambda route: route.abort())
        page.goto(base + "/welcome")
        expect(page.locator(".hero-preview button")).to_have_text("Retry 3D")
        expect(page.locator(".hero-preview img")).to_have_count(0)
        page.close()
        offline.close()

        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = signed_in(browser, client)
        for path in ("/welcome", f"/profile/{name}#world-room"):
            attempts = []

            def pause(route):
                attempts.append(route)
                if len(attempts) == 1:
                    route.abort()

            page.route("**/avatar3d.js*", pause)
            page.goto(base + path, wait_until="domcontentloaded")
            retry = page.locator(".hero-preview button")
            expect(retry).to_be_visible()
            with page.expect_request("**/avatar3d.js*"):
                retry.press("Enter")
            expect(retry).to_be_disabled()
            retry.press("Enter")
            assert len(attempts) == 2
            attempts[-1].continue_()
            canvas = page.locator(".avatar-stage canvas[data-avatar-hero]")
            expect(canvas).to_have_attribute("data-avatar3d-ready", "1", timeout=60000)
            expect(retry).to_be_hidden()
            expect(canvas).to_be_focused()
            expect(page.locator(".avatar-stage .hero-preview")).to_have_count(1)
            if path != "/welcome":
                expect(page.locator("#world-room .world-skyline")).to_have_count(1)
                expect(page.locator("#world-room .wardrobe-camera")).to_have_count(1)
            page.unroute("**/avatar3d.js*", pause)
        assert not errors, errors
        assert not writes, writes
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

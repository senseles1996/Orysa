"""Starter profiles avoid the mannequin. A saved studio portrait can retry in place."""
import json
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def member(port, key):
    client = Client(port)
    name = "poster_" + key
    assert client.request("POST", "/register", data={
        "username": name, "display_name": name, "starter_look": key,
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    # Populated profiles used to mount an offscreen 3D model for text posts.
    assert client.post_json("/posts", {"body": "A first post"})[0] == 201
    return client, name


def check(port):
    base = f"http://127.0.0.1:{port}"
    errors, writes, classic = [], [], []

    def observe(request):
        path = urlsplit(request.url).path
        if request.method == "POST":
            writes.append(path)
        if path in ("/static/avatar3d.js", "/static/face-morphs.js") or path.startswith(
                ("/static/models/body-", "/static/models/top-", "/static/models/hair-",
                 "/static/models/bottoms-", "/static/models/shoes", "/static/starter-")):
            classic.append(path)

    def visit(browser, client=None):
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        if client:
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in client.cookies.items()])
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", observe)
        return page

    def check_room(page, owner):
        room = page.locator("#world-room")
        if owner:
            expect(room.locator(".loft-identity span")).to_be_hidden()
            expect(room.locator(".profile-picture")).to_be_visible()
            expect(room.locator(".loft-world-portrait")).to_be_visible()
        else:
            expect(room.locator(".loft-identity span")).to_be_visible()
            expect(room.locator(".loft-world-portrait")).to_have_count(0)
        expect(room.locator(".world-room")).to_be_visible()
        expect(page.locator("[data-avatar-hero], .hero-preview, .post-look")).to_have_count(0)
        expect(room.locator(".loft-choose")).to_have_count(int(owner))
        if owner:
            expect(room.locator(".loft-choose")).to_be_visible()
        else:
            expect(page.locator("[data-collection], .profile-wardrobe")).to_have_count(0)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        for key in social_app.STARTER_LOOKS:
            client, name = member(port, key)
            page = visit(browser, client)
            page.goto(base + "/welcome")
            start = page.locator('#welcome-panel-0 a[href="/me?tab=wardrobe"]')
            expect(start).to_be_visible()
            expect(page.locator("[data-avatar-hero], .hero-preview")).to_have_count(0)
            page.locator("#welcome-tab-1").click()
            expect(page.locator("#welcome-panel-1")).to_be_visible()
            page.goto(base + f"/profile/{name}")
            check_room(page, True)
            page.locator('.loft-actions a[href="#world-room"]').click()
            expect(page.locator("body.in-loft")).to_be_visible()
            page.set_viewport_size({"width": 320, "height": 568})
            expect(page.locator("#world-room .pm-poster .pm-figure img")).to_be_visible()
            page.locator(".loft-room-closet").click()
            expect(page.locator(".profile-wardrobe")).to_be_visible()
            expect(page.locator(".wc-logo")).to_contain_text("@" + name)
            expect(page.locator(".wc-create")).to_be_visible(timeout=10000)
            chosen = page.locator(".wc-rack [data-model][aria-pressed=true]").get_attribute("data-model")
            preview = page.locator(".wc-studio-host .pm-poster .pm-figure img")
            expect(preview).to_be_visible()
            assert urlsplit(preview.get_attribute("src")).path == f"/static/portrait-{chosen}.webp"
            expect(page.locator(".wc-create")).to_have_attribute("href", f"/me?tab=studio&look={chosen}")
            expect(page.locator(".wc-display canvas[data-avatar-editor]")).to_have_count(0)
            page.close()
            visitor = visit(browser)
            visitor.goto(base + f"/profile/{name}#world-room")
            check_room(visitor, False)
            visitor.close()
        browser.close()
        assert not classic, classic

        # Fail the selected GLB request once,
        # preserving the corresponding photo and the user's saved camera.
        settings = dict(social_app.model_studio.DEFAULT, active=1, model=15, frame=2, angle=-17)
        assert client.post_json("/model/save", {"settings": settings, "revision": 1})[0] == 200
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = visit(browser, client)
        attempts = []

        def pause(route):
            attempts.append(route)
            if len(attempts) == 1:
                route.abort()

        sheet = "**/static/models/marta.glb*"
        page.route(sheet, pause)
        page.goto(base + f"/profile/{name}#world-room", wait_until="domcontentloaded")
        room = page.locator("#world-room.pm-active")
        figure = room.locator(".pm-figure")
        image = figure.locator("img")
        retry = room.locator(".pm-state button")
        expect(retry).to_be_visible(timeout=20000)
        expect(room.locator(".loft-identity")).to_be_hidden()
        expect(room.locator(".pm-set")).to_have_attribute("data-frame", "0")
        expect(image).to_be_visible()
        image.evaluate("img => img.decode()")
        picture = image.get_attribute("src")
        assert urlsplit(picture).path == "/static/portrait-15.webp"
        with page.expect_request(sheet):
            retry.press("Enter")
        expect(figure).to_have_attribute("aria-busy", "true")
        expect(retry).to_have_count(0)
        expect(image).to_be_visible()
        expect(image).to_have_attribute("src", picture)
        assert len(attempts) == 2
        attempts[1].continue_()
        expect(room.locator(".pm-figure.live canvas")).to_be_visible(timeout=60000)
        expect(image).to_be_hidden()
        expect(room.locator(".pm-set")).to_have_attribute("data-frame", "0")
        page.locator("[data-loft-back]").click()
        expect(room.locator(".pm-set")).to_have_attribute("data-frame", "2")
        expect(room.locator(".pm-touch")).to_have_attribute("aria-valuenow", "-17")
        assert json.loads(room.get_attribute("data-portrait")) == settings
        assert len(attempts) == 2
        browser.close()
        assert not errors, errors
        assert not writes, writes
        assert not classic, classic


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

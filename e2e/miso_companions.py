"""Exercise companion selection through the owner UI using an isolated account."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(pw, server, gpu):
    url = f"http://127.0.0.1:{server.server_port}"
    user = register(server.server_port, "friend_live" if gpu else "friend_poster")
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
        args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] if gpu else ["--disable-webgl"])
    context = browser.new_context(is_mobile=True, has_touch=True, locale="uk-UA", reduced_motion="reduce",
                                  viewport={"width": 390, "height": 664}, service_workers="block")
    context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
    requests, errors = [], []
    context.on("weberror", lambda event: errors.append(str(event.error)))
    page = context.new_page()
    page.set_default_timeout(35000)
    page.on("request", lambda r: requests.append(r.post_data_json)
            if r.url.endswith("/world/daily") and r.method == "POST" else None)
    pet = page.locator("dialog.miso")
    cat = pet.locator(".miso-cat")
    picker = pet.locator(".pet-picker")
    balance = pet.locator("header strong")
    care = pet.locator(".miso-routine b")
    heart = pet.locator(".miso-cuddle")
    feed = pet.locator(".miso-feed")

    def ready():
        expect(pet).not_to_have_attribute("aria-busy", "true", timeout=20000)

    def visit():
        page.goto(url + "/me?tab=world&pet=miso")
        expect(pet).to_be_visible(timeout=30000)
        expect(cat).to_be_enabled(timeout=35000)
        ready()

    def switch(key, name, count):
        picker.tap()
        ready()
        choice = pet.locator(f".pet-friend[data-companion='{key}']")
        expect(choice.locator(".pet-check b")).to_have_text(f"{count}/4")
        choice.tap()
        expect(picker).to_have_text(name, timeout=12000)
        ready()
        expect(cat.locator(".miso-view")).to_have_attribute("data-companion", key)
        expect(pet.locator(".miso-field")).to_be_visible()
        expect(care).to_contain_text(f"{count}/4")

    try:
        visit()
        expect(picker).to_have_text("Місо")
        expect(heart).to_contain_text("70%")
        for width, height in ((390, 664), (320, 568), (412, 839), (740, 360), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for action in pet.locator(".miso-care button").all():
                box = action.bounding_box()
                assert box["width"] >= 44 and box["height"] >= 44, box
                expect(action).to_be_in_viewport(ratio=1)
            assert pet.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        if gpu:
            # A new visitor affects love once, regardless of the number of strokes.
            for index, partner in enumerate(("15", "17"), 1):
                button = pet.locator(f"[data-partner='{partner}']")
                button.tap()
                expect(cat).to_have_attribute("data-pet-with", partner, timeout=35000)
                expect(heart).to_contain_text(f"{70+8*index}%", timeout=20000)
                expect(button).to_have_attribute("aria-pressed", "true")
                ready()
                assert abs(cat.bounding_box()["width"]-pet.locator(".miso-field").bounding_box()["width"]) < 1
                cat.tap()
                assert sum(r["action"] == "pet" for r in requests) == index
        else:
            expect(pet.locator(".pet-stroke")).to_be_hidden()
            cat.tap()
        expect(care).to_contain_text("1/4")
        feed.tap()
        expect(balance).to_have_text("5 OC")
        ready()
        expect(pet.locator("[data-pet-with]")).to_have_count(0)
        switch("luna", "Луна", 0)
        expect(heart).to_contain_text("70%")
        expect(feed).to_be_enabled()
        feed.tap()
        expect(care).to_contain_text("1/4")
        ready()
        expect(balance).to_have_text("5 OC")
        assert requests[-1]["action"] == "snack"
        pet.locator(".miso-play").tap()
        for _ in range(3):
            pet.locator(".miso-ball").tap()
        expect(balance).to_have_text("10 OC")
        ready()
        expect(pet.locator(".miso-bond progress")).to_have_attribute("value", "1")
        pet.locator(".miso-nap").tap()
        expect(pet.locator(".miso-field[data-asleep]")).to_be_visible()
        ready()
        switch("leo", "Лео", 0)
        expect(pet.locator(".miso-field[data-asleep]")).to_have_count(0)
        expect(pet.locator(".miso-bond progress")).to_have_attribute("value", "0")
        pet.locator(".pet-rank summary").tap()
        pet.locator(".pet-favorite").tap()
        expect(pet.locator(".night[data-game=express] .pet-player[data-pet=leo]")).to_be_visible(timeout=15000)
        pet.locator(".night-back").tap()
        switch("luna", "Луна", 2)
        expect(pet.locator(".miso-field[data-asleep]")).to_be_visible()
        visit()
        expect(picker).to_have_text("Луна")
        expect(pet.locator(".miso-field[data-asleep]")).to_be_visible()
        switch("miso", "Місо", 2)
        expect(balance).to_have_text("10 OC")
        expect(heart).to_contain_text("86%" if gpu else "70%")
        expect(pet.locator(".miso-bond progress")).to_have_attribute("value", "0")
        assert all("companion" in r and "companionRevision" in r for r in requests)
        assert not errors, errors
        print("Companion round trip passed", "WebGL" if gpu else "poster", flush=True)
    finally:
        browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"), str(Path(tmp) / "media"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for gpu in (False, True):
                check(pw, server, gpu)
        finally:
            server.shutdown()
            server.server_close()

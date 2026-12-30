"""Phone Back closes companion care without leaving Aura or losing the launcher."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "companion_back_owner")
    cfg = dict(social_app.model_studio.DEFAULT, active=1, model=14, tone=3, motion=2, angle=10)
    assert owner.post_json("/model/save", {"settings": cfg, "revision": 0})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl", "--disable-features=BackForwardCache"])
        for name, width, height in (("iPhone 13", 390, 844), ("Pixel 7", 915, 412)):
            page = browser.new_page(**{**pw.devices[name], "viewport": {"width": width, "height": height}},
                                    locale="uk-UA", reduced_motion="reduce", service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
            page.set_default_timeout(8000)
            errors, actions = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: actions.append(req.post_data_json["action"])
                    if req.method == "POST" and req.url.endswith("/world/daily") else None)
            profile = base + "/profile/companion_back_owner"
            page.goto(profile)
            page.goto(base + "/me?tab=world&room=aura")
            room_url = page.url
            floor = page.locator(".miso-floor")
            launch = page.locator(".miso-open")
            pet = page.locator("dialog.miso")
            expect(floor).to_be_visible()
            expect(launch).to_be_visible()
            length = page.evaluate("history.length")
            floor.tap()
            expect(pet).to_be_visible()
            expect(pet).not_to_have_attribute("aria-busy", "true")
            page.evaluate("history.back()")
            expect(pet).to_be_hidden()
            expect(page).to_have_url(room_url)
            expect(floor).to_be_focused()
            page.evaluate("history.forward()")
            expect(pet).to_be_visible()
            expect(pet).not_to_have_attribute("aria-busy", "true")
            assert page.evaluate("history.length") == length + 1
            pet.locator(".miso-x").tap()
            expect(pet).to_be_hidden()
            expect(floor).to_be_focused()
            page.wait_for_function("history.state?.orysaCompanionCare == null")

            launch.tap()
            expect(pet).to_be_visible()
            expect(pet).not_to_have_attribute("aria-busy", "true")
            pet.locator(".pet-picker").tap()
            expect(pet.locator(".pet-friends")).to_be_visible()
            expect(pet).not_to_have_attribute("aria-busy", "true")
            page.keyboard.press("Escape")
            expect(pet.locator(".pet-friends")).to_be_hidden()
            expect(pet).to_be_visible()
            expect(pet.locator(".pet-picker")).to_be_focused()
            page.keyboard.press("Escape")
            expect(pet).to_be_hidden()
            expect(launch).to_be_focused()
            page.wait_for_function("history.state?.orysaCompanionCare == null")
            expect(page).to_have_url(room_url)
            assert page.evaluate("history.length") == length + 1

            launch.tap()
            expect(pet).to_be_visible()
            page.reload()
            expect(pet).to_be_visible()
            expect(pet).not_to_have_attribute("aria-busy", "true")
            pet.locator(".miso-x").tap()
            expect(pet).to_be_hidden()
            expect(launch).to_be_focused()
            page.wait_for_function("history.state?.orysaCompanionCare == null")
            assert page.evaluate("history.length") == length + 1
            page.evaluate("history.back()")
            expect(page).to_have_url(profile)

            # The compact companion on the profile has a deliberate
            # "View in room" route. It must replace the care step, not
            # race a history traversal back to the profile.
            expect(floor).to_be_visible()
            floor.tap()
            expect(pet).not_to_have_attribute("aria-busy", "true")
            pet.locator(".ch-more").tap()
            pet.locator(".miso-tabs button").last.tap()
            pet.locator(".award-room").tap()
            expect(pet).to_be_hidden()
            expect(page).to_have_url(profile + "#world-room")
            expect(launch).to_be_visible()
            page.wait_for_function("history.state?.orysaCompanionCare == null")
            page.evaluate("history.back()")
            expect(page).to_have_url(profile)
            assert set(actions) == {"state"} and not errors, (actions, errors)
            print(f"Companion care navigation passed at {width}x{height}", flush=True)
            page.close()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

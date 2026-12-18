"""Exercise the owner's quick outfit preview and explicit save in My World."""
import json
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    path = "/profile/loft_owner"
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "loft_owner", "display_name": "Орися", "starter_look": "onyx",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303

    def current():
        status, _, body = owner.request("GET", "/api/avatar/loft_owner")
        assert status == 200, body
        return json.loads(body)["avatar"]

    # Check that committing a shirt preserves previously customized features.
    initial = dict(current(), face_width=1.03, build=0.97)
    assert owner.post_json("/avatar/save", {"avatar": initial})[0] == 200
    errors, writes = [], []

    def owner_page(browser, locale):
        page = browser.new_page(locale=locale, viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in owner.cookies.items()])
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: writes.append(req.post_data_json)
                if req.method == "POST" and req.url.endswith("/avatar/save") else None)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + path + "#world-room", wait_until="domcontentloaded")
        return page

    with sync_playwright() as pw:
        offline = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = owner_page(offline, "en-US")
        expect(page.locator(".loft-closet a")).to_have_text("Fitting")
        expect(page.locator(".loft-closet a")).to_have_attribute("href", "/avatar")
        expect(page.locator(".loft-save")).to_be_disabled()
        expect(page.locator(".loft-tops button:enabled")).to_have_count(0)
        guest = offline.new_page(service_workers="block")
        guest.goto(url + path + "#world-room", wait_until="domcontentloaded")
        expect(guest.locator(".loft-closet")).to_have_count(0)
        offline.close()

        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = owner_page(browser, "uk-UA")
        tray = page.locator(".loft-closet")
        save = tray.locator(".loft-save")
        status = tray.get_by_role("status")
        options = tray.locator(".loft-tops button")
        expect(options).to_have_count(4)
        expect(options.first).to_be_enabled(timeout=90000)
        expect(options.first).to_have_attribute("aria-pressed", "true")
        expect(save).to_be_disabled()
        for width, height in ((320, 568), (390, 844), (768, 900), (1280, 900)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function("w=>innerWidth===w",arg=width)
            page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            assert options.evaluate_all("""buttons => buttons.every(b => {
              const r = b.getBoundingClientRect();
              const hit = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
              return r.width >= 44 && r.height >= 44 && r.x >= 0 && r.right <= innerWidth &&
                b.contains(hit);
            })""")
        page.set_viewport_size({"width": 390, "height": 844})
        canvas = page.locator("#world-room [data-avatar-hero]")
        canvas.evaluate("""c => {
            window.applied = [];
            const viewer = c.orysaViewer;
            const apply = viewer.setConfig.bind(viewer);
            viewer.setConfig = cfg => { window.applied.push({...cfg}); return apply(cfg); };
        }""")
        options.first.press("End")
        expect(options.last).to_be_focused()
        expect(save).to_be_disabled()
        options.last.press("Enter")
        expect(options.last).to_have_attribute("aria-pressed", "true")
        expect(save).to_be_enabled()
        assert page.evaluate("window.applied.at(-1)") == dict(initial, top="orysa_grid",top_color="#7b5cd6")
        page.evaluate("location.hash = ''")
        expect(tray).to_be_hidden()
        assert page.evaluate("window.applied.at(-1)") == initial
        page.evaluate("location.hash = '#world-room'")
        expect(tray).to_be_visible()
        expect(options.first).to_have_attribute("aria-pressed", "true")
        assert not writes and current() == initial

        # A failed request must retain the draft, and retry must save only once.
        options.nth(1).click()
        page.route("**/avatar/save", lambda route: route.fulfill(
            status=503, json={"ok": False, "error": "unavailable"}), times=1)
        save.click()
        expect(status).to_have_text("Спробуйте ще")
        expect(save).to_be_enabled()
        assert len(writes) == 1 and current() == initial
        save.evaluate("el => { el.click(); el.click(); }")
        expect(status).to_have_text("Збережено")
        expect(save).to_be_disabled()
        updated = dict(initial, top="orysa_loop", top_color="#ffffff")
        assert len(writes) == 2 and current() == updated
        assert writes[-1]["avatar"] == updated
        assert json.loads(canvas.get_attribute("data-avatar-3d")) == updated

        # A newer draft saved in another tab must not be overwritten.
        other = dict(updated, build=1.04)
        assert owner.post_json("/avatar/save", {"avatar": other})[0] == 200
        options.last.click()
        save.click()
        expect(status).to_have_text("Оновіть сторінку")
        assert len(writes) == 2 and current() == other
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

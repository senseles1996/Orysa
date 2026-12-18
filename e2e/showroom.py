"""Preview the unlocked wardrobe without saving to the profile."""
import re
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_showroom(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "camera_3d", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                has_touch=True, color_scheme="dark", service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/avatar", wait_until="domcontentloaded", timeout=90000)
        trigger = page.locator(".showroom-open")
        expect(trigger).to_be_visible(timeout=30000)
        editor = page.locator("canvas[data-avatar-editor]")
        expect(editor).to_have_accessible_name(re.compile("Футболка"))
        original = page.evaluate("JSON.stringify(editorConfig)")
        changes = []
        page.on("request", lambda r: changes.append(r.url) if "/avatar/save" in r.url else None)
        dialog = page.locator("dialog.showroom")
        rack = dialog.locator(".sr-rack")
        action = dialog.locator(".btn-primary")
        preview = dialog.locator("canvas")
        trigger.click()
        expect(rack).to_be_visible()
        inventory = page.locator('.garment-strip button[data-locked="0"]').all_text_contents()
        assert rack.locator("button").evaluate_all("bs => bs.map(b=>b.getAttribute('aria-label'))") == [x.strip() for x in inventory]
        expect(dialog.locator("h2")).to_have_text("Футболка")
        rack.press("ArrowRight")
        expect(dialog.locator("h2")).to_have_text("Сорочка")
        action.click()
        expect(preview).to_have_attribute("data-avatar3d-ready", "1", timeout=30000)
        expect(preview).to_have_attribute("data-avatar-config", re.compile('"top":"shirt"'))
        assert page.evaluate("JSON.stringify(editorConfig)") == original
        expect(editor).to_have_attribute("aria-label", re.compile("Футболка"))
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        assert page.evaluate("JSON.stringify(editorConfig)") == original
        page.set_viewport_size({"width":320,"height":568})
        page.evaluate("document.documentElement.dataset.theme='light'")
        trigger.click()
        expect(rack).to_be_visible()
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight")
        touch = page.context.new_cdp_session(page)
        y = rack.bounding_box()["y"] + rack.bounding_box()["height"]/2
        def swipe(kind, points):
            touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
        swipe("touchStart", [{"x":255,"y":y}])
        for x in range(240,55,-15):
            swipe("touchMove", [{"x":x,"y":y}])
            page.wait_for_timeout(40)
        swipe("touchEnd", [])
        expect(dialog.locator("h2")).to_have_text("Сорочка")
        action.click()
        expect(preview).to_have_attribute("data-avatar3d-ready", "1", timeout=30000)
        expect(preview).to_have_attribute("data-avatar-config", re.compile('"top":"shirt"'))
        dialog.locator(".sr-next").click()
        expect(preview).to_have_attribute("data-avatar-config", re.compile('"bottoms":"jeans"'))
        expect(preview).to_have_attribute("data-avatar-config", re.compile('"top":"orysa_loop"'))
        dialog.locator(".sr-prev").click()
        expect(preview).to_have_attribute("data-avatar-config", re.compile('"top":"shirt"'))
        action.click()
        expect(trigger).to_be_focused()
        assert page.evaluate("editorConfig.top") == "shirt"
        expect(editor).to_have_accessible_name(re.compile("Сорочка"))
        page.locator(".compact-picker").get_by_role("button", name="Взуття").click()
        trigger.click()
        expect(dialog.locator("h2")).to_have_text("Кросівки")
        page.set_viewport_size({"width":720,"height":375})
        expect(dialog.locator(".sr-rack [aria-current=true]")).to_be_in_viewport()
        action.click()
        expect(preview).to_have_attribute("data-avatar3d-ready", "1", timeout=30000)
        expect(preview).to_have_attribute("data-avatar-config", re.compile('"top":"shirt"'))
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight")
        expect(action).to_be_in_viewport(ratio=.99)
        dialog.locator(".btn-secondary").click()
        expect(rack).to_be_focused()
        dialog.locator(".sr-close").click()
        expect(trigger).to_be_focused()
        assert page.evaluate("editorConfig.top") == "shirt"
        assert not changes and not errors, (changes, errors)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_showroom(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

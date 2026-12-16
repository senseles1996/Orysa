"""Exercise wardrobe camera presets on the editor page."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_camera(port):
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
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/avatar", wait_until="domcontentloaded", timeout=90000)
        buttons = page.locator(".wardrobe-camera button")
        expect(buttons).to_have_count(4, timeout=120000)
        picker = page.locator(".compact-picker")
        tags = picker.locator("button:visible")
        expect(tags).to_have_text(["Верх", "Низ", "Взуття", "Ще"])
        # Move through the strips without changing the draft until activation.
        page.set_viewport_size({"width": 540, "height": 844})
        palette = page.locator(".fabric-strip:visible button")
        garments = page.locator(".garment-strip:visible button")
        original = page.evaluate("JSON.stringify(editorConfig)")
        for strip in (garments, palette):
            strip.first.press("End")
            expect(strip.last).to_be_focused()
            strip.last.press("ArrowRight")
            expect(strip.first).to_be_focused()
            strip.first.press("ArrowLeft")
            expect(strip.last).to_be_focused()
            assert page.evaluate("JSON.stringify(editorConfig)") == original
        palette.last.press("Enter")
        expect(palette.last).to_have_attribute("aria-pressed", "true")
        tags.first.focus()
        for width in (320, 390):
            page.set_viewport_size({"width": width, "height": 844})
            page.wait_for_function("""() => {
              const selected = document.querySelector('.fabric-strip [data-avatar-field=top_color].selected');
              const r = selected.getBoundingClientRect(), row = selected.parentElement.getBoundingClientRect();
              return r.width >= 44 && r.left >= row.left - 1 && r.right <= row.right + 1;
            }""", timeout=4000)
        palette.last.press("Home")
        expect(palette.first).to_be_focused()
        expect(palette.last).to_have_attribute("aria-pressed", "true")
        tags.last.click()
        expect(picker.get_by_role("button", name="Зачіска")).to_be_visible()
        picker.get_by_role("button", name="Зачіска").click()
        expect(tags).to_have_text(["Верх", "Низ", "Зачіска", "Ще"])
        expect(page.locator('[data-avatar-field="hair_style"]').first).to_be_visible()
        tags.first.click()
        expect(tags).to_have_text(["Верх", "Низ", "Взуття", "Ще"])
        expect(page.locator(".wardrobe-controls [data-avatar-field=top].locked svg").first).to_be_visible()
        toggle = page.locator(".studio-zoom")
        reset = page.locator(".studio-reset")
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(page.locator(".garment-photo")).to_have_count(16)
        expect(page.locator(".studio-heading h1")).to_be_visible()
        expect(page.locator(".studio-links a")).to_have_count(3)
        for index, count in enumerate((6, 5, 5)):
            tags.nth(index).click()
            expect(page.locator(".garment-strip:visible button")).to_have_count(count)
        tags.first.click()
        page.locator('.garment-strip [data-avatar-value="shirt"]').click()
        page.locator('.fabric-strip [data-avatar-field="top_color"][data-swatch="#ffffff"]').click()
        with page.expect_response("**/avatar/save") as saved:
            page.locator("#avatar-save").click()
        assert saved.value.ok
        page.reload()
        expect(toggle).to_be_visible(timeout=60000)
        assert page.evaluate('editorConfig.top === "shirt" && editorConfig.top_color === "#ffffff"')
        original = page.evaluate("JSON.stringify(editorConfig)")
        for level in (1, 3, 2, 1):
            toggle.click()
            button = buttons.nth(level - 1)
            button.focus()
            page.keyboard.press("Enter")
            expect(button).to_have_attribute("aria-pressed", "true")
            assert page.evaluate("Math.abs(editorViewer.camera.position.z - 3.45/" + str(level) + ") < 0.001")
            assert page.evaluate("JSON.stringify(editorConfig)") == original
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            if level == 3:
                assert page.evaluate("editorViewer.camera.position.y > 1.4")
        shoes = page.get_by_role("button", name="Взуття", exact=True, include_hidden=True).and_(buttons)
        toggle.click()
        shoes.press("Enter")
        expect(shoes).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("editorViewer.camera.position.y < 0.8 && editorViewer.camera.position.z < 2")
        assert page.evaluate("JSON.stringify(editorConfig)") == original
        page.locator("[data-avatar-editor]").press("ArrowRight")
        page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        assert page.evaluate("Math.abs(editorViewer.group.rotation.y) > 0.1")
        reset.click()
        page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        assert page.evaluate("Math.abs(editorViewer.group.rotation.y) < 0.001")
        expect(toggle).to_have_text("1×")
        assert page.evaluate("editorViewer.camera.position.z > 3")
        assert page.evaluate("JSON.stringify(editorConfig)") == original
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width":width,"height":760})
            assert tags.evaluate_all("""tags=>tags.every(el=>{
                const r=el.getBoundingClientRect();
                return r.left>=0 && r.right<=innerWidth && r.height>=44 && r.width>=44;
            })""")
            assert page.evaluate("""() => {
                const a = document.querySelector(".wardrobe-stage").getBoundingClientRect();
                const b = document.querySelector(".wardrobe-picker").getBoundingClientRect();
                return a.bottom <= b.top || a.right <= b.left;
            }"""), width
            toggle.click()
            assert buttons.evaluate_all("""bs => bs.every(b => {
              const r = b.getBoundingClientRect();
              return r.width >= 44 && r.height >= 44 && r.left >= 0 && r.right <= innerWidth &&
                document.elementFromPoint(r.x + r.width/2, r.y + r.height/2) === b;
            })""")
            buttons.nth(2).click()
            expect(buttons.nth(2)).to_have_attribute("aria-pressed", "true")
            toggle.click()
            buttons.first.click()
            expect(buttons.first).to_have_attribute("aria-pressed", "true")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(url + "/profile/camera_3d#world-room")
        stage = page.locator("#world-room .avatar-stage")
        model = stage.locator("canvas[data-avatar3d-ready]")
        expect(model).to_be_visible(timeout=30000)
        expect(buttons).to_have_count(4)
        assert stage.locator("img.world-skyline").evaluate("img => img.complete && img.naturalWidth > 0")
        model.focus()
        model.press("ArrowLeft")
        for width, height in ((390, 844), (320, 640), (768, 900), (1280, 900)):
            page.set_viewport_size({"width": width, "height": height})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert tags.evaluate_all("""tags=>tags.every(el=>{
                const r=el.getBoundingClientRect();
                return r.left>=0 && r.right<=innerWidth && r.height>=44 && r.width>=44;
            })""")
            assert buttons.evaluate_all("""bs => bs.every(b => {
                const rect = b.getBoundingClientRect();
                return rect.top >= b.closest('.avatar-stage').querySelector('canvas').getBoundingClientRect().bottom
                    && rect.left >= 0 && rect.right <= innerWidth;
            })""")
            shoes.click()
            expect(shoes).to_have_attribute("aria-pressed", "true")
            buttons.first.click()
        page.set_viewport_size({"width": 320, "height": 640})
        page.locator(".world-customize").click()
        page.wait_for_url(url + "/avatar#room")
        expect(tags).to_have_text(["Верх", "Низ", "Кімната", "Ще"], timeout=60000)
        expect(tags.nth(2)).to_have_attribute("aria-pressed", "true")
        room = page.locator('button[data-avatar-field="scene"][aria-pressed="true"]')
        expect(room).to_be_visible()
        catalog = page.locator(".room-catalog summary")
        locked = page.locator('.room-catalog [data-locked="1"]').first
        expect(locked).to_be_hidden()
        catalog.press("Enter")
        expect(locked).to_be_visible()
        before = page.evaluate("JSON.stringify(editorConfig)")
        locked.click()
        assert page.evaluate("JSON.stringify(editorConfig)") == before
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        catalog.click()
        expect(locked).to_be_hidden()
        page.goto(url + "/profile/camera_3d")
        page.locator('.profile-editors a[href="/avatar"]').click()
        expect(tags.first).to_have_attribute("aria-pressed", "true", timeout=60000)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_camera(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

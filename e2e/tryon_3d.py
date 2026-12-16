"""Exercise local accessories, clothing and shoes in the fitting UI."""
from hashlib import sha256
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_models(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "fit_3d", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors, unexpected = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: unexpected.append(r.url)
                if r.method != "GET" or not r.url.startswith((url + "/", "blob:" + url + "/")) else None)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/tryon")
        mode = page.locator(".tryon-mode")
        expect(mode).to_have_text("2D")
        mode.click()
        expect(mode).to_have_text("3D", timeout=30000)
        overlay = page.locator("#tryon-overlay")

        def capture():
            image = overlay.evaluate("""async c => {
              await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
              return c.toDataURL();
            }""")
            assert len(image) > 10000
            return sha256(image.encode()).digest()

        page.click(".tryon-adjust summary")
        # Hold colour, camera, scale and shoulders constant. Only the sleeve
        # joints change. A missing arm must retain its rest pose.
        assert page.evaluate("""async () => {
          const renderer = OrysaAvatar3D.createTryOnRenderer();
          try {
            await renderer.prepareGarment("hoodie", "/static/models/top-hoodie.glb");
            const render = arms => renderer.render("hoodie", "#8568ee", 0, arms).toDataURL();
            const rest = render();
            const left = [{upper:-.25,lower:1.2},{}];
            const right = [{},{upper:.25,lower:-1.2}];
            const a = render(left), b = render(right);
            return rest !== a && rest !== b && a !== b && render(left) === a && render() === rest;
          } finally { renderer.dispose(); }
        }""")
        snapshots = set()
        for kind in ("glasses", "cap", "headphones", "hoodie", "sneakers", "earrings", "necklace", "sunglasses"):
            choice = page.locator(f'.tryon-choices button[value="{kind}"]')
            choice.click()
            expect(choice).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#tryon-item")).to_have_value(kind)
            expect(mode).to_have_text("3D", timeout=30000)
            for angle in ("0", "35"):
                page.fill("#tryon-yaw", angle)
                shot = capture()
                assert shot not in snapshots
                snapshots.add(shot)
                expect(mode).to_have_text("3D")
            page.fill("#tryon-color", "#8455fd")
            assert capture() != shot
            page.fill("#tryon-color", "#22252a")
        for jewel in ("earrings", "necklace"):
            page.click(f'.tryon-choices button[value="{jewel}"]')
            expect(mode).to_have_text("3D")
            crystal = capture()
            mode.click()
            expect(mode).to_have_text("2D")
            assert capture() != crystal
            mode.click()
            expect(mode).to_have_text("3D")
            assert capture() == crystal
        page.click('.tryon-choices button[value="sunglasses"]')
        expect(mode).to_be_visible()
        assert capture() == shot
        mode.click()
        expect(mode).to_have_text("2D")
        assert capture() != shot
        mode.click()
        expect(mode).to_have_text("3D")
        assert capture() == shot
        photo = overlay.evaluate("""async c => {
          const blank = document.createElement("canvas");
          blank.width = 90; blank.height = 120;
          blank.getContext("2d").fillRect(0,0,90,120);
          const blob = await new Promise(done => blank.toBlob(done));
          return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        page.locator("#tryon-file").set_input_files(
            {"name": "test.png", "mimeType": "image/png", "buffer": bytes(photo)})
        expect(page.locator("#tryon-photo")).to_be_visible()
        current = capture()
        assert current != shot
        page.locator("#tryon-compare").fill("50")
        partial = capture()
        assert partial != current
        with page.expect_download() as saved:
            page.click("#tryon-photo")
        from base64 import b64encode
        encoded = b"data:image/png;base64," + b64encode(saved.value.path().read_bytes())
        assert sha256(encoded).digest() == current
        assert capture() == partial
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(url + "/marketplace?cat=items")
        stage = page.locator(".basic3d-stage").first
        stage.scroll_into_view_if_needed()
        rect = stage.bounding_box()
        x, y = rect["x"] + rect["width"]/2, rect["y"] + rect["height"]/2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x+20, y, steps=5)
        page.mouse.up()
        expect(page.locator("dialog.item-viewer")).to_have_count(0)
        stage.click()
        details = page.locator("dialog.item-viewer[open]")
        expect(details).to_be_visible()
        page.mouse.click(2, 2)
        expect(details).to_have_count(0)
        page.locator(".item-expand").first.click()
        details.locator(".item-tryon").click()
        expect(page.locator("#tryon-item")).to_have_value("sneakers")
        expect(page.locator("#tryon-color")).to_have_value("#f2f0ea")
        expect(mode).to_have_text("2D")
        mode.click()
        expect(mode).to_have_text("3D", timeout=30000)
        fitted_shoes = capture()
        mode.click()
        expect(mode).to_have_text("2D")
        assert capture() != fitted_shoes
        page.click(".tryon-back")
        page.wait_for_url(url + "/marketplace?cat=items")
        expect(page.locator(".item-expand").first).to_be_focused()
        page.set_viewport_size({"width": 390, "height": 844})
        for kind, tint in (("dress", "#c96f8a"), ("jacket", "#5a6b8c")):
            card = page.locator(".basic3d-card").filter(has=page.locator(f'canvas[data-item-3d*="{kind}.glb"]'))
            card.locator(".item-expand").click()
            details.locator(".item-tryon").click()
            expect(page.locator("#tryon-item")).to_have_value(kind)
            expect(page.locator("#tryon-color")).to_have_value(tint)
            expect(mode).to_have_text("2D")
            flat = capture()
            mode.click()
            expect(mode).to_have_text("3D", timeout=30000)
            fitted = capture()
            assert fitted != flat
            page.click(".tryon-adjust summary")
            expect(page.get_by_label("Поворот речі")).to_be_visible()
            page.fill("#tryon-yaw", "30")
            assert capture() != fitted
            page.fill("#tryon-yaw", "0")
            page.fill("#tryon-color", "#825afe")
            assert capture() != fitted
            page.click(".tryon-back")
            page.wait_for_url(url + "/marketplace?cat=items")
            expect(card.locator(".item-expand")).to_be_focused()
            expect(card).to_be_in_viewport(ratio=.95)
            expect(details).to_have_count(0)
        page.route("**/models/item-dress.glb*", lambda route: route.abort(), times=1)
        page.goto(url + "/tryon#item=dress&color=%23c96f8a&from=market")
        before = capture()
        mode.click()
        expect(page.locator(".tryon-notice")).to_contain_text("3D недоступне")
        assert capture() == before
        mode.click()
        expect(mode).to_have_text("3D", timeout=30000)
        assert capture() != before
        page.goto(url + "/avatar")
        # Simulate a locally equipped hoodie without assigning items to the account.
        page.evaluate("""() => {
            editorConfig.top = 'hoodie';
            editorConfig.accessory = 'none';
            document.querySelector('[data-avatar-field="top_color"][data-avatar-value="#3fae6a"]').click();
        }""")
        page.locator('[data-testid="tryon-link"]').click()
        expect(page.locator("#tryon-item")).to_have_value("hoodie")
        expect(page.locator("#tryon-color")).to_have_value("#3fae6a")
        page.route("**/models/top-hoodie.glb*", lambda route: route.abort(), times=1)
        before = capture()
        mode.click()
        expect(page.locator(".tryon-notice")).to_contain_text("3D недоступне")
        assert capture() == before
        mode.click()
        expect(mode).to_have_text("3D", timeout=30000)
        assert capture() != before
        expect(page.locator(".tryon-choices button")).to_have_count(10)
        for button in page.locator(".tryon-choices button").all():
            button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#tryon-item")).to_have_value(button.get_attribute("value"))
        page.locator(".tryon-adjust summary").click()
        expect(page.locator("#tryon-yaw")).to_be_visible()
        page.locator(".tryon-adjust summary").click()
        expect(page.locator("#tryon-yaw")).to_be_hidden()
        page.click(".tryon-back")
        page.wait_for_url(url + "/avatar")
        green = page.locator('[data-avatar-field="top_color"][data-avatar-value="#3fae6a"]')
        expect(green).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("editorConfig.top !== 'hoodie'")  # simulated locked item
        page.locator(".compact-picker button:visible").nth(2).click()
        red = page.locator('[data-avatar-field="shoe_color"][data-avatar-value="#d64545"]')
        red.click()
        page.locator('[data-testid="tryon-link"]').click()
        expect(page.locator("#tryon-item")).to_have_value("sneakers")
        expect(page.locator("#tryon-color")).to_have_value("#d64545")
        page.go_back()
        expect(red).to_have_attribute("aria-pressed", "true")
        expect(green).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("editorConfig.shoe_color === '#d64545' && !history.state?.wardrobeReturn")
        expect(page.locator("#avatar-status")).to_contain_text("незбережені")
        page.reload()
        expect(red).to_have_attribute("aria-pressed", "false")
        assert not errors and not unexpected, (errors, unexpected)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_models(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

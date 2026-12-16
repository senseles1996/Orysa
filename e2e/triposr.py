"""Compare the shipped TripoSR example on a small phone."""
import base64
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import social_app


def check(port):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                service_workers="block", reduced_motion="reduce")
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: requests.append(req.url))
        page.goto(f"http://127.0.0.1:{port}/marketplace?cat=items")
        jacket = page.locator('.basic3d-card:has(canvas[data-item-3d*="item-jacket.glb"]) .item-expand')
        jacket.click()
        dialog = page.locator("dialog.item-viewer[open]")
        dialog.get_by_role("button", name="Зображення").click()
        expect(dialog.locator(".item-source")).to_be_visible()
        fit = dialog.locator(".item-tryon")
        expect(fit).to_be_hidden()
        assert not any("triposr-jacket" in url for url in requests)
        sample = dialog.get_by_role("button", name="TripoSR")
        sample.click()
        view = dialog.locator('canvas[data-item-3d*="triposr"][data-item3d-ready="1"]')
        expect(view).to_be_visible(timeout=30000)
        controls = dialog.locator(".item-turn:visible")
        expect(controls).to_have_count(1)
        right = controls.get_by_role("button", name="Повернути праворуч")
        expect(right).to_be_in_viewport(ratio=.99)
        def angle():
            page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
            return view.screenshot()
        right.press("Home")
        front = angle()
        right.press("ArrowRight")
        assert angle() != front
        right.press("Home")
        assert angle() == front
        right.click()
        assert angle() != front
        controls.get_by_role("button", name="Початковий ракурс").click()
        expect(sample).to_have_attribute("aria-pressed", "true")
        expect(fit).to_be_in_viewport(ratio=.99)
        assert "item=triposr" in fit.get_attribute("href")
        assert dialog.evaluate("el => el.scrollHeight <= el.clientHeight")
        guide = dialog.locator('a[href$="/tools/triposr"]')
        expect(guide).to_be_visible()
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth")
        dialog.get_by_role("button", name="Каталог").click()
        expect(view).to_be_hidden()
        expect(controls).to_have_count(1)
        expect(guide).to_have_count(0)
        expect(fit).to_be_visible()
        assert "item=jacket" in fit.get_attribute("href")
        page.keyboard.press("Escape")
        expect(jacket).to_be_focused()
        expect(page.locator(".basic3d-stage .item-turn")).to_have_count(0)
        jacket.click()
        sample.press("Enter")
        expect(view).to_be_visible()
        expect(controls).to_have_count(1)
        assert sum("triposr-jacket" in url for url in requests) == 1
        fit.click()
        expect(page.locator(".fit-return strong")).to_have_text("Куртка TripoSR")
        page.fill("input[name=username]", "sample_fit")
        page.fill("input[name=password]", "temporary123")
        page.click("[data-testid=auth-submit]")
        item = page.locator("#tryon-item")
        expect(item).to_have_value("triposr")
        mode = page.locator(".tryon-mode")
        expect(mode).to_have_text("3D", timeout=30000)
        expect(page.locator(".tryon-name")).to_have_text("Куртка TripoSR")
        assert page.evaluate("!document.querySelector('video').srcObject")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#tryon-color").evaluate("el => el.parentElement.hidden")
        def pixels():
            return page.locator("#tryon-overlay").evaluate("""async c => {
                await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                return c.toDataURL();
            }""")
        reconstruction = pixels()
        page.locator('.tryon-choices button[value="jacket"]').click()
        expect(mode).to_have_text("3D", timeout=30000)
        assert not page.locator("#tryon-color").evaluate("el => el.parentElement.hidden")
        assert pixels() != reconstruction
        page.locator('.tryon-choices button[value="triposr"]').click()
        assert pixels() == reconstruction
        mode.click()
        expect(mode).to_have_text("2D")
        expect(page.locator(".tryon-name")).to_contain_text("2D-силует")
        assert pixels() != reconstruction
        mode.click()
        expect(mode).to_have_text("3D", timeout=30000)
        assert pixels() == reconstruction
        # Failed sample fetch must not silently show a catalogue model.
        page.route("**/triposr-jacket.glb*", lambda route: route.fulfill(status=503))
        page.reload()
        expect(page.locator(".tryon-notice")).to_contain_text("3D недоступне", timeout=30000)
        expect(page.locator(".tryon-name")).to_contain_text("2D-силует")
        expect(mode).to_have_text("2D")
        page.unroute("**/triposr-jacket.glb*")
        mode.click()
        expect(mode).to_have_text("3D", timeout=30000)
        expect(page.locator(".tryon-name")).to_have_text("Куртка TripoSR")
        assert pixels() == reconstruction
        # Use a blank photo so the test needs no personal images.
        photo = page.evaluate("""() => {
            const c = document.createElement('canvas');
            c.width = 180; c.height = 240;
            const ctx = c.getContext('2d');
            ctx.fillStyle = '#f0ebf5'; ctx.fillRect(0,0,180,240);
            return c.toDataURL().split(',')[1];
        }""")
        page.locator("#tryon-file").set_input_files(
            {"name":"background.png","mimeType":"image/png","buffer":base64.b64decode(photo)})
        align = page.locator("#tryon-align")
        overlay = page.locator("#tryon-overlay")
        tilt = page.locator("#tryon-roll")
        expect(align).to_be_visible()
        initial = pixels()
        # Preview both before setting the first pair of shoulder points.
        page.locator('.tryon-choices button[value="jacket"]').click()
        expect(mode).to_have_text("3D", timeout=30000)
        page.locator('.tryon-choices button[value="triposr"]').click()
        align.click()
        overlay.click(position={"x":40, "y":74})
        overlay.click(position={"x":130, "y":90})
        expect(tilt).to_have_value("10")
        adjusted = pixels()
        assert not errors, errors
        assert adjusted != initial
        page.locator('.tryon-choices button[value="jacket"]').click()
        expect(tilt).to_have_value("10")
        expect(mode).to_have_text("3D", timeout=30000)
        assert pixels() != adjusted
        page.locator("#tryon-reset").click()
        expect(tilt).to_have_value("0")
        page.locator('.tryon-choices button[value="triposr"]').click()
        expect(tilt).to_have_value("10")
        assert pixels() == adjusted
        with page.expect_download() as output:
            page.locator("#tryon-photo").click()
        assert output.value.path().read_bytes() == base64.b64decode(adjusted.split(",")[1])
        page.locator("#tryon-reset").click()
        assert pixels() == initial
        page.locator('.tryon-choices button[value="jacket"]').click()
        expect(tilt).to_have_value("0")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            from chat_flow import register
            register(server.server_port, "sample_fit")
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

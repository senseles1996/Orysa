"""Compare the shipped TripoSR example on a small phone."""
import json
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
        expect(fit).to_be_hidden()
        wear = dialog.locator(".wear-jacket")
        expect(wear).to_be_in_viewport(ratio=.99)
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
        wear.click()
        expect(page.locator(".fit-return strong")).to_have_text("Куртка TripoSR")
        page.fill("input[name=username]", "sample_fit")
        page.fill("input[name=password]", "temporary123")
        page.click("[data-testid=auth-submit]")
        preview = page.locator(".jacket-preview")
        avatar = preview.locator("canvas[data-avatar3d-ready='1']")
        expect(avatar).to_be_visible(timeout=30000)
        expect(avatar).to_have_attribute("data-jacket-fit", "skinned")
        assert json.loads(avatar.get_attribute("data-avatar-config"))["top"] == "jacket"
        assert not any("/tryon" in u for u in requests)
        assert any("/api/avatar/sample_fit" in u for u in requests)
        assert preview.evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight")
        camera_views = preview.locator(".wardrobe-camera button")
        expect(camera_views).to_have_count(4)
        camera_views.nth(1).click()
        expect(camera_views.nth(1)).to_have_attribute("aria-pressed","true")
        original, fitted = preview.locator(".jacket-compare button").all()
        node = avatar.element_handle()
        original.click()
        expect(avatar).to_have_attribute("data-jacket-fit","original")
        assert json.loads(avatar.get_attribute("data-avatar-config"))["top"] == "tshirt"
        fitted.press("Enter")
        expect(avatar).to_have_attribute("data-jacket-fit","skinned")
        expect(camera_views.nth(1)).to_have_attribute("aria-pressed","true")
        assert node.evaluate("el => el.isConnected")
        assert sum("/api/avatar/sample_fit" in u for u in requests) == 1
        page.keyboard.press("Escape")
        expect(preview).to_have_count(0)
        expect(jacket).to_be_focused()
        jacket.click()
        sample.click()
        # Closing the dialog cancels a stalled profile request.
        page.evaluate("""() => {
          const fetch = window.fetch;
          window.fetch = (url, opts) => {
            if (!String(url).startsWith("/api/avatar/")) return fetch(url, opts);
            window.fetch = fetch;
            window.profileSignal = opts.signal;
            return new Promise((resolve, reject) => opts.signal.addEventListener("abort",
              () => reject(opts.signal.reason), {once:true}));
          };
        }""")
        wear.click()
        page.wait_for_function("!!window.profileSignal")
        page.keyboard.press("Escape")
        page.wait_for_function("window.profileSignal.aborted")
        expect(wear).to_be_focused()
        page.route("**/api/avatar/sample_fit", lambda route: route.fulfill(status=503), times=1)
        wear.click()
        # Retrying fetches the current profile, including changed body and hair.
        page.route("**/api/avatar/sample_fit", lambda route: route.fulfill(json={
            "avatar":{"body":"female","hair_style":"bob","top":"jacket","top_color":"#884482"}
        }), times=1)
        page.evaluate("""() => {
          const original = window.OrysaApplyFaceShape;
          window.OrysaApplyFaceShape = (viewer, config) => {
            original(viewer, config);
            window.inspectViewer = viewer;
            const top = viewer.group.children.find(part => part.userData.file === "top-jacket");
            top.traverse(mesh => {
              if (!mesh.isSkinnedMesh) return;
              const a = mesh.geometry.attributes;
              window.boundJacket = !!mesh.skeleton.getBoneByName("upperarm_l") &&
                a.skinWeight.count === a.position.count && a.color.count === a.position.count &&
                mesh.material.vertexColors && new Set(a.color.array).size > 3;
            });
          };
        }""")
        preview.locator(".btn").click()
        expect(avatar).to_be_visible(timeout=30000)
        config = json.loads(avatar.get_attribute("data-avatar-config"))
        assert (config["body"], config["hair_style"], config["top"]) == ("female","bob","jacket")
        assert page.evaluate("window.boundJacket")
        # The original jacket shares the template URL, but not its geometry.
        def visible_jacket():
            return page.evaluate("""() => {
                const tops = window.inspectViewer.group.children.filter(part =>
                    part.visible && part.userData.file === "top-jacket");
                const state = [];
                for (const top of tops) top.traverse(m => {
                    if (m.isSkinnedMesh) state.push([m.uuid, m.material.vertexColors,
                        m.material.userData.printStyle.value, m.material.color.getHex()]);
                });
                return state;
            }""")
        before = visible_jacket()
        assert before and all(row[1:] == [True,0,0xffffff] for row in before)
        page.route("**/static/models/top-jacket.glb", lambda route: route.abort("internetdisconnected"), times=1)
        original.click()
        expect(preview.locator("[role=status]")).to_contain_text("Спробуйте ще раз")
        expect(fitted).to_have_attribute("aria-pressed","true")
        assert visible_jacket() == before
        original.click()
        expect(original).to_have_attribute("aria-pressed","true")
        assert visible_jacket() and visible_jacket()[0][0] != before[0][0]
        fitted.click()
        expect(fitted).to_have_attribute("aria-pressed","true")
        assert visible_jacket() == before
        page.keyboard.press("Escape")
        expect(wear).to_be_focused()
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

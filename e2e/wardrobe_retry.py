"""Check small screens and retrying a failed 3D download in the wardrobe."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_retry(port):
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
        page.route("**/avatar3d.js*", lambda route: route.abort(), times=1)
        page.goto(url + "/avatar", wait_until="domcontentloaded", timeout=90000)
        retry = page.locator(".avatar-poster button")
        expect(retry).to_be_visible()
        showroom = page.locator(".showroom-open")
        expect(showroom).to_be_hidden()
        save = page.locator("#avatar-save")
        shirt = page.locator('[data-avatar-field="top"][data-avatar-value="shirt"]')
        row = page.locator(".wardrobe-picker")
        def settle():
            page.evaluate("""async () => {
              await new Promise(requestAnimationFrame);
              await Promise.allSettled(document.getAnimations()
                .filter(a=>a.effect.getTiming().iterations !== Infinity).map(a=>a.finished));
            }""")
        settle()
        before = row.bounding_box()["y"]
        shirt.click()
        expect(announcer := page.locator("#avatar-status")).to_contain_text("незбережені")
        assert abs(row.bounding_box()["y"] - before) < 1, (before, row.bounding_box(), announcer.bounding_box())
        for width, height in ((320,568), (320,640), (375,667), (360,720), (375,721),
                              (390,760), (390,812), (390,844), (430,932), (540,810)):
            page.set_viewport_size({"width": width, "height": height})
            for size in (16, 20):
                page.evaluate("s => document.documentElement.style.fontSize = s+'px'", size)
                settle()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.evaluate("""() => {
                  const rect = sel => document.querySelector(sel).getBoundingClientRect();
                  return rect(".studio-links").bottom <= rect(".bottom-nav").top;
                }"""), (width,height,size)
                for control in (retry, save):
                    expect(control).to_be_in_viewport(ratio=.99)
                    assert control.evaluate("""b => {
                      const r = b.getBoundingClientRect();
                      return document.elementFromPoint(r.x+r.width/2, r.y+r.height/2) === b;
                    }""")
        page.set_viewport_size({"width": 390, "height": 844})
        page.evaluate("document.documentElement.style.fontSize = ''")
        retry.press("Enter")
        expect(page.locator("canvas[data-avatar3d-ready]")).to_be_visible(timeout=60000)
        expect(page.locator(".wardrobe-stage .avatar-stage")).to_have_count(1)
        expect(retry).to_be_hidden()
        expect(showroom).to_be_visible()
        expect(shirt).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("editorConfig.top === 'shirt'")
        expect(announcer).to_contain_text("незбережені")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_retry(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

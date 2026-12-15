"""Exercise registration hints and server validation using disposable accounts."""
from datetime import date, timedelta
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
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width":390, "height":844},
                                reduced_motion="reduce", service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{port}/register")
        name = page.locator("input[name=username]")
        status = page.locator("label:has(input[name=username]) .field-hint")
        choices = page.locator(".username-choices button")
        # A delayed response cannot restore the result after a name is erased.
        page.evaluate("""() => {
            const fetch = window.fetch;
            window.requestStarted = new Promise(resolve => window.ready = resolve);
            window.fetch = (url, ...args) => url.endsWith('u=delayed_name')
              ? new Promise(resolve => {
                  window.finishCheck = () => resolve(Response.json({ok:true, available:true}));
                  window.ready();
                })
              : fetch(url, ...args);
        }""")
        name.fill("delayed_name")
        page.evaluate("""Promise.race([window.requestStarted,
          new Promise((_, fail) => setTimeout(() => fail("No name check"), 5000))])""")
        name.fill("a")
        page.evaluate("window.finishCheck()")
        expect(status).not_to_contain_text("@delayed_name")
        name.fill("orysa")
        expect(choices.first).to_be_visible()
        selected = choices.first.inner_text()[1:]
        for width in (320, 390):
            page.set_viewport_size({"width":width, "height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        choices.first.click()
        expect(name).to_have_value(selected)
        expect(name).to_be_focused()
        expect(choices).to_have_count(0)
        expect(status).to_contain_text("✓ @" + selected)
        password = page.locator("input[name=password]")
        password.fill("abc")
        expect(page.locator(".auth-password .field-hint")).to_contain_text("5")
        password.fill("🌸" * 4)
        assert not password.evaluate("e => e.checkValidity()")
        password.fill("temporary123")
        expect(page.locator(".auth-password .field-hint")).to_contain_text("✓")
        page.fill("input[name=display_name]", "Орися")
        birth = page.locator("input[name=date_of_birth]")
        latest = date.fromisoformat(birth.get_attribute("max"))
        birth.fill((latest + timedelta(days=1)).isoformat())
        assert not birth.evaluate("e => e.checkValidity()")
        birth.scroll_into_view_if_needed()
        assert birth.evaluate("""e => {
            const r=e.getBoundingClientRect();
            return document.elementFromPoint(r.left+r.width/2,r.top+r.height/2) === e;
        }""")
        birth.fill(latest.isoformat())
        assert birth.evaluate("e => e.checkValidity()")
        birth.fill("1990-01-01")
        page.check("input[name=rules_accepted]")
        page.click("[data-testid=auth-submit]")
        page.wait_for_url("**/welcome", timeout=10000)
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

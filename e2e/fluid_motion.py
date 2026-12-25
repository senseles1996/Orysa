"""Orysa Fluid timing is chosen on this device and survives a reload."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "fluid_owner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block")
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in user.cookies.items()])
        page.goto(base + "/settings")
        page.evaluate("localStorage.setItem('orysa-fluid','off')")
        page.reload()
        expect(page.locator(".clear-settings .settings-group")).to_have_count(5)
        expect(page.locator("html")).to_have_attribute("data-fluid", "off")
        sheet = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--fluid-sheet').trim()")
        assert sheet == "0ms", sheet
        find = page.locator(".settings-search")
        find.fill("fluid")
        expect(page.locator("#motion > summary")).to_be_visible()
        expect(page.locator("#appearance")).to_be_hidden()
        page.goto(base + "/settings#motion")
        lively = page.locator('#motion input[value="lively"]')
        expect(lively).to_be_visible()
        lively.check()
        expect(page.locator("html")).to_have_attribute("data-fluid", "lively")
        expect(page.locator("#motion .setting-note")).to_have_text("Жваво")
        timing = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--fluid-sheet').trim()")
        assert timing == "220ms", timing
        lively_sheet = page.evaluate("""() => {
          const sheet = document.createElement("dialog");
          sheet.className = "confirm-sheet";
          sheet.setAttribute("open", "");
          document.body.append(sheet);
          const duration = getComputedStyle(sheet).animationDuration;
          sheet.remove();
          return duration;
        }""")
        assert lively_sheet in ("0.22s", "220ms"), lively_sheet
        preview = page.evaluate("getComputedStyle(document.querySelector('#motion .fluid-preview i')).animationDuration")
        assert preview in ("0.22s", "220ms"), preview
        page.reload()
        expect(page.locator("html")).to_have_attribute("data-fluid", "lively")
        expect(page.locator('#motion input[value="lively"]')).to_be_checked()
        page.locator('#motion input[value="system"]').check()
        assert page.evaluate("document.documentElement.getAttribute('data-fluid')") is None
        stored = page.evaluate("localStorage.getItem('orysa-fluid')")
        assert stored == "system", stored
        calm = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--fluid-sheet').trim()")
        assert calm == "350ms", calm
        system_sheet = page.evaluate("""() => {
          const sheet = document.createElement("dialog");
          sheet.className = "confirm-sheet";
          sheet.setAttribute("open", "");
          document.body.append(sheet);
          const duration = getComputedStyle(sheet).animationDuration;
          sheet.remove();
          return duration;
        }""")
        assert system_sheet in ("0.35s", "350ms"), system_sheet
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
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

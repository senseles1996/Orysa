"""Verify the real profile → room transition without changing the saved look."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "room_owner")
    register(port, "room_friend")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                reduced_motion="no-preference", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url)
                if r.method == "POST" and r.url.endswith("/avatar/save") else None)
        page.add_init_script("""
            addEventListener("animationend", e => {
                if (e.animationName.startsWith("orysa-")) {
                    document.documentElement[e.animationName] = Math.round(e.elapsedTime * 1000);
                }
            });
            addEventListener("transitionend", e => {
                if (e.target.matches(".loft-tops button[aria-pressed=true]") &&
                    e.propertyName === "opacity" && e.pseudoElement === "::after") {
                    document.documentElement.checkTime = Math.round(e.elapsedTime * 1000);
                }
            });
        """)
        page.goto(base + "/profile/room_owner")
        link = page.locator('#world-room a[href="#world-room"]')
        canvas = page.locator("#world-room [data-avatar-hero]")
        tray = page.locator(".loft-closet")
        tiles = tray.locator(".loft-tops button")
        expect(tiles.first).to_be_enabled(timeout=90000)
        expect(tray).to_be_hidden()
        link.press("Enter")
        expect(page.locator("[data-loft-back]")).to_be_focused()
        html = page.locator("html")
        expect(html).to_have_js_property("orysa-room-light", 360)
        expect(html).to_have_js_property("orysa-room-title", 220)
        expect(html).to_have_js_property("orysa-closet-in", 240)
        expect(canvas).to_have_css("animation-name", "none")
        expect(canvas).to_have_css("transform", "none")
        assert canvas.evaluate("""c => {
            const r = c.getBoundingClientRect();
            return c.orysaViewer && document.elementFromPoint(r.x+r.width/2, r.y+r.height/2) === c;
        }""")
        tiles.first.press("ArrowRight")
        expect(tiles.nth(1)).to_be_focused()
        expect(tiles.first).to_have_attribute("aria-pressed", "true")
        tiles.nth(1).press("Enter")
        expect(html).to_have_js_property("checkTime", 120)
        expect(tiles.nth(1)).to_have_attribute("aria-pressed", "true")
        expect(tray.locator("[role=status]")).to_be_empty()
        expect(tray.locator(".loft-save")).to_be_enabled()
        assert page.evaluate("scrollY === 0")
        page.keyboard.press("Escape")
        expect(link).to_be_focused()
        page.emulate_media(reduced_motion="reduce")
        link.click()
        expect(tiles.first).to_have_attribute("aria-pressed", "true")
        expect(tray).to_have_css("animation-name", "none")
        expect(page.locator(".loft-title")).to_have_css("animation-name", "none")
        assert canvas.evaluate("c => getComputedStyle(c.parentNode,'::after').animationName === 'none'")
        tiles.nth(2).click()
        assert tiles.nth(2).evaluate("""b => getComputedStyle(b,'::after').opacity === '1' &&
            getComputedStyle(b,'::after').transitionProperty !== 'opacity'""")
        page.emulate_media(reduced_motion="no-preference")
        page.goto(base + "/profile/room_friend#world-room")
        expect(page.locator(".loft-title")).to_be_visible()
        expect(page.locator(".loft-title")).to_have_css("animation-name", "none")
        expect(tray).to_have_count(0)
        expect(page.locator(".world-customize")).to_have_count(0)
        assert not writes and not errors, (writes, errors)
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

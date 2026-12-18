"""Measure actual cross-document transitions on a disposable Orysa account."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


# Sample before a slow test runner can miss the short transition. No sleeps, no
# simulated navigation events and no changes to animation speed or preferences.
PROBE = """
addEventListener('pagereveal', event => {
  const vt = event.viewTransition;
  document.documentElement.motionReady = false;
  const record = animations => {
    window.motion = animations;
    document.documentElement.motionReady = true;
  };
  if (!vt) { record([]); return; }
  vt.ready.then(() => {
    record(document.getAnimations()
      .filter(a => a.effect.pseudoElement?.startsWith("::view-transition"))
      .map(a => [a.effect.pseudoElement, a.animationName, a.effect.getTiming().duration]));
  }, () => { record([]); });
});
"""


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "motion_owner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        for width, lang, theme in [(390, "uk", "dark"), (320, "ar", "light")]:
            page = browser.new_page(viewport={"width": width, "height": 780}, locale=lang,
                                    reduced_motion="no-preference", service_workers="block")
            page.set_default_timeout(8000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            cookies = dict(user.cookies, lang=lang, orysa_theme=theme)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in cookies.items()])
            page.add_init_script(PROBE)
            page.goto(base + "/")
            expect(page.locator("html")).to_have_attribute("dir", "rtl" if lang == "ar" else "ltr")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            active = page.locator("nav.bottom-nav a[aria-current]")
            baseline = active.bounding_box()["y"]
            start = page.locator("main .empty-state .btn-primary").first
            start.hover()
            page.mouse.down()
            expect(start).to_have_css("transform", "matrix(0.97, 0, 0, 0.97, 0, 0)")
            page.mouse.move(1, 1)
            page.mouse.up()
            for path in ("/search", "/messages", "/profile/motion_owner", "/"):
                tab = page.locator(f'nav.bottom-nav a[href="{path}"]')
                tab.click()
                page.wait_for_url(base + path)
                expect(active).to_have_attribute("href", path)
                expect(page.locator("html")).to_have_js_property("motionReady", True)
                motion = page.evaluate("window.motion")
                assert ["::view-transition-image-pair(nav-pill)", "orysa-glide", 220] in motion, motion
                assert any(el == "::view-transition-group(nav-pill)" and ms == 220
                           for el, _, ms in motion), motion
                assert any(el == "::view-transition-new(root)" and ms == 180
                           for el, _, ms in motion), motion
                assert not any(name and name.startswith("ios-") for _, name, _ in motion), motion
                box = active.bounding_box()
                assert box["y"] == baseline and min(box["width"], box["height"]) >= 44, box
                expect(page.locator("nav.bottom-nav")).to_have_css("transition-property", "none")
                assert active.evaluate("""a => getComputedStyle(a, '::before').display !== 'none' &&
                    getComputedStyle(a.querySelector('.bn-icon')).viewTransitionName === 'none'""")
                if path == "/messages":
                    page.locator('.screen-head a[href="/calls"]').click()
                    page.wait_for_url(base + "/calls")
                    expect(page.locator("html")).to_have_js_property("motionReady", True)
                    detail = page.evaluate("window.motion")
                    assert any(name == "ios-push-in" for _, name, _ in detail), detail
                    assert not any(name == "orysa-glide" for _, name, _ in detail), detail
                    page.go_back()
                    expect(active).to_have_attribute("href", "/messages")
            button = page.locator(".feed-sections")
            button.focus()
            page.keyboard.down("Space")
            expect(button).to_have_css("transform", "matrix(0.97, 0, 0, 0.97, 0, 0)")
            page.keyboard.up("Space")
            expect(button).to_have_css("transform", "none")
            page.emulate_media(reduced_motion="reduce", forced_colors="active")
            button.focus()
            page.keyboard.down("Space")
            expect(button).to_have_css("transform", "none")
            page.keyboard.up("Space")
            page.locator('nav.bottom-nav a[href="/search"]').click()
            page.wait_for_url(base + "/search")
            expect(page.locator("html")).to_have_js_property("motionReady", True)
            assert not page.evaluate("window.motion")
            expect(active).to_have_css("outline-style", "solid")
            assert active.evaluate("a => getComputedStyle(a, '::before').viewTransitionName === 'none'")
            assert not errors, errors
            page.close()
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

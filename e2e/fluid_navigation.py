"""Run against disposable data. Opening the create sheet must not publish."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app



def check_scroll_motion(port, browser, user):
    # Both returning to Home and tapping the active filter explicitly scroll
    # to the top. Cover JS-triggered scrolling, not just CSS animation timing.
    base = f"http://127.0.0.1:{port}"
    author = register(port, "motion_writer")
    assert user.post_json("/users/motion_writer/follow", {})[0] == 200
    for n in range(15):
        assert author.post_json("/posts", {"body": f"Sample {n} " + "motion " * 35})[0] == 201

    for mode, os_preference, expected in [
        ("off", "no-preference", "instant"),
        ("system", "reduce", "instant"),
        ("system", "no-preference", "smooth"),
    ]:
        # Fresh context: independent navigation history and device-local mode.
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 700},
                                has_touch=True, is_mobile=True, service_workers="block",
                                reduced_motion=os_preference)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.set_default_timeout(7000)
        page.add_init_script(f"localStorage.setItem('orysa-fluid', {mode!r})")
        page.goto(base + "/?feed=following")
        page.wait_for_function("() => !!window.orysaFluidStill")
        assert page.evaluate("orysaFluidStill()") == (expected == "instant")
        page.evaluate("""() => {
          const native = window.scrollTo;
          window.testScrollCalls = [];
          window.scrollTo = function(...args) {
            const before = scrollY;
            const result = native.apply(window, args);
            window.testScrollCalls.push({top:args[0]?.top, behavior:args[0]?.behavior,
                                        before, after:scrollY});
            return result;
          };
        }""")

        def verify_return(trigger):
            page.evaluate("window.testScrollCalls = []")
            trigger.tap()
            # Record the actual native position synchronously so an assertion
            # doesn't accidentally wait for an unwanted smooth animation.
            entry = page.evaluate("window.testScrollCalls.find(e => e.top === 0)")
            assert entry and entry["behavior"] == expected, (mode, os_preference, entry)
            assert entry["before"] > 100, entry
            if expected == "instant":
                assert entry["after"] == 0, entry
            else:
                assert entry["after"] > 0, entry
            page.wait_for_function("() => scrollY < 20")

        page.evaluate("scrollTo({top:1200,behavior:'instant'})")
        page.wait_for_function("() => scrollY > 1000")
        verify_return(page.locator('.bottom-nav a[href="/"]'))
        page.evaluate("scrollTo({top:1500,behavior:'instant'})")
        page.wait_for_function("() => scrollY > 1400")
        # Let the prior scroll event dispatch before revealing the controls.
        page.evaluate("() => new Promise(requestAnimationFrame)")
        filters = page.locator(".home-filters")
        expect(page.locator(".home-filters.feed-away")).to_have_count(1)
        for offset in (1492, 1480, 1498, 1468):
            page.evaluate("""y => {
                scrollTo({top:y, behavior:'instant'});
                return new Promise(requestAnimationFrame);
            }""", offset)
            expect(page.locator(".home-filters.feed-away")).to_have_count(1)
        page.evaluate("scrollTo({top:800,behavior:'instant'})")
        page.wait_for_function("() => document.querySelector('.home-filters.feed-return')")
        page.evaluate("scrollTo({top:820,behavior:'instant'})")
        expect(filters).to_have_css("opacity", "1")
        assert 44 <= filters.bounding_box()["height"] <= 46
        assert filters.evaluate("el => el.getBoundingClientRect().top >= document.querySelector('.topbar').getBoundingClientRect().bottom - 1")
        verify_return(page.locator(".home-filters a[aria-current=page]"))
        expect(page).to_have_url(base + "/?feed=following")
        page.close()

def check_stalled_tab(page, base):
    """A stalled browser snapshot must release the whole dock, including Create."""
    page.set_viewport_size({"width": 393, "height": 852})
    page.emulate_media(reduced_motion="no-preference")
    page.goto(base + "/messages")
    page.add_init_script("""addEventListener("pagereveal", event => {
      const vt = event.viewTransition;
      if (!vt || location.pathname !== "/profile/nav_demo") return;
      vt.ready.then(() => {
        for (const animation of document.getAnimations()) {
          if (animation.effect?.pseudoElement?.startsWith("::view-transition")) animation.pause();
        }
      }, () => {});
    })""")
    page.locator('.bottom-nav a[href="/profile/nav_demo"]').click()
    page.wait_for_url(base + "/profile/nav_demo", wait_until="domcontentloaded")
    page.wait_for_function("""() => {
      const items = document.querySelectorAll('nav.bottom-nav > a, nav.bottom-nav .fluid-plus');
      return items.length === 5 && [...items].every(item => {
        const r = item.getBoundingClientRect();
        return item.contains(document.elementFromPoint(r.x + r.width/2, r.y + r.height/2));
      });
    }""", timeout=3000)
    page.locator(".bottom-nav .fluid-plus").click()
    expect(page.locator("#fluid-create[open]")).to_be_visible()
    page.keyboard.press("Escape")
    page.locator('.bottom-nav a[href="/search"]').click()
    page.wait_for_url(base + "/search", wait_until="domcontentloaded")


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "nav_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 640},
                                service_workers="block")
        page.set_default_timeout(6000)
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" and
                r.url.endswith(("/stories", "/posts", "/live/start")) else None)
        trigger = page.locator(".fluid-plus")
        sheet = page.locator("#fluid-create")
        page.goto(base + "/login")
        expect(trigger).to_have_count(0)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.goto(base + "/search")
        for width in [320, 390, 761, 1280]:
            page.set_viewport_size({"width": width, "height": 680})
            assert page.evaluate("""() => [...document.querySelectorAll('.bottom-nav > *')].every(a=>{
              const b=a.getBoundingClientRect();
              return b.width>=44 && b.height>=44 && b.left>=0 && b.right<=innerWidth &&
                a.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
            })"""), width
        page.set_viewport_size({"width": 320, "height": 600})
        trigger.click()
        expect(sheet.locator("[data-create]")).to_have_count(3)
        expect(sheet.locator("[data-create=video]")).to_have_count(0)
        expect(sheet.locator(".create-workshop")).to_have_count(0)
        assert sheet.evaluate("s=>s.scrollWidth <= s.clientWidth + 1")
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()

        def choose(key):
            trigger.click()
            sheet.locator(f'[data-create="{key}"]').click()

        with page.expect_file_chooser() as picker:
            choose("story")
        picker.value.set_files(str(Path(__file__).resolve().parents[1] / "static/icon-192.png"))
        expect(page.locator("dialog.story-review")).to_be_visible()
        page.keyboard.press("Escape")
        choose("post")
        expect(page.locator("details.composer textarea[name=body]")).to_be_visible()
        expect(page.locator("details.composer [data-record-video]")).to_be_visible()
        # Full editor remains available in Studio, separate from the unified post.
        page.goto(base + "/studio")
        page.locator('main nav a[href="/video-editor"]').first.click()
        expect(page).to_have_url(base + "/video-editor")
        with page.expect_file_chooser() as picker:
            page.locator(".studio-compose .file-btn").click()
        accepts = "video/mp4,video/webm"
        if picker.value.element.get_attribute("data-local-mov"):
            accepts += ",video/quicktime,.mov"
        assert picker.value.element.get_attribute("accept") == accepts
        picker.value.set_files([])
        choose("post")
        body = page.locator("details.composer textarea[name=body]")
        body.fill("Тест чернетки")
        choose("post")
        expect(body).to_have_value("Тест чернетки")
        page.goto(base + "/messages")
        choose("live")
        expect(page.locator("#new-live.live-setup")).to_be_visible()
        page.keyboard.press("Escape")
        page.emulate_media(reduced_motion="reduce")
        choose("post")
        expect(body).to_be_visible()
        page.goto(base + "/profile/" + page.locator('.bottom-nav a[href^="/profile/"]').get_attribute("href").split("/")[-1])
        page.locator(".loft-menu summary").first.click()
        expect(page.locator('.loft-panel a[href="/studio"]')).to_be_visible()
        expect(page.locator('.loft-panel a[href="/model"]')).to_have_count(0)
        page.keyboard.press("Escape")
        page.locator("#pm-studio-tab").click()
        expect(page.locator("#portrait-editor")).to_be_visible()
        page.locator("#pm-profile-tab").click()
        page.locator(".loft-style .loft-store").click()
        page.wait_for_url(base + "/shop")
        page.locator('.shop-personal a[href="/me?tab=studio"]').click()
        expect(page.locator("#portrait-editor")).to_be_visible()
        editor = page.locator("#portrait-editor")
        editor.locator('[data-tab="style"]').click()
        expect(editor.locator(".pm-garments")).to_have_count(1)
        editor.locator(".pm-garments").click()
        expect(page.locator("dialog.profile-wardrobe")).to_be_visible()
        page.locator(".wc-close").click()
        expect(editor.locator('[data-tab="style"]')).to_have_attribute("aria-selected", "true")
        page.goto(base + "/model")
        expect(trigger).to_have_count(0)
        check_stalled_tab(page, base)
        assert not errors and not writes, (errors, writes)
        check_scroll_motion(port, browser, user)
        # Sound preferences, semantic motion gates and versioned offline shell
        # are part of the same device-local navigation contract.
        from four_foundations import check as check_foundations
        check_foundations(browser, port)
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

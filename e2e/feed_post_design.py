"""One set of Figma controls for timeline and notification-focused posts."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright, TimeoutError as PlaywrightTimeout
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "feed_author")
    reader = register(port, "feed_reader")
    body = "Довгий допис для читання без обрізання. " * 9
    status, _, raw = owner.post_json("/posts", {"body": body})
    assert status == 201
    post_id = json.loads(raw)["id"]
    status, _, raw = owner.post_json("/posts", {"body":"Private focused post", "audience":"close"})
    assert status == 201
    private_id = json.loads(raw)["id"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for width, height, theme in ((320, 640, "dark"), (390, 844, "light")):
            page = browser.new_page(viewport={"width":width, "height":height}, has_touch=True,
                                    is_mobile=True, locale="uk-UA", reduced_motion="reduce",
                                    color_scheme=theme, service_workers="block")
            page.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in reader.cookies.items()] +
                                     [{"name":"orysa_theme", "value":theme, "url":base}])
            page.set_default_timeout(6000)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("https://**/*", lambda route: route.abort())
            for focused in (False, True):
                page.goto(base + (f"/?notice_post={post_id}#post-{post_id}" if focused else "/"))
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                post = page.locator(f"article#post-{post_id}")
                expect(post).to_be_visible()
                portrait = post.locator(".feed-portrait")
                expect(portrait).to_have_attribute("href", base + "/profile/feed_author")
                expect(portrait).to_have_accessible_name("feed_author")
                assert portrait.evaluate("e=>e.offsetHeight >= 44 && e.offsetWidth >= 44")
                caption = post.locator(".post-body")
                if focused:
                    expect(post.locator(".feed-read")).to_have_count(0)
                    expect(page.locator("main article.post")).to_have_count(1)
                    expect(page.locator(".section-back")).to_have_attribute("href", "/notifications")
                    expect(page.locator(".feed-density")).to_have_count(0)
                    assert caption.evaluate("e=>e.scrollHeight <= e.clientHeight + 2")
                    expect(post.locator('.post-actions > a[href$="#gifts"]')).to_be_visible()
                else:
                    more = post.locator(".feed-read")
                    expect(more).to_be_visible()
                    assert more.evaluate("e=>e.offsetHeight >= 44 && e.offsetWidth >= 44")
                    more.tap()
                    expect(more).to_have_attribute("aria-expanded", "true")
                    assert caption.evaluate("e=>e.scrollHeight <= e.clientHeight + 2")
                    more.tap()
                    expect(more).to_have_attribute("aria-expanded", "false")

                actions = post.locator(".post-actions")
                actions.scroll_into_view_if_needed()
                expect(actions.locator("> button[data-bookmark]")).to_be_visible()
                expect(actions.locator("> .reaction-menu > summary")).to_be_visible()
                expect(actions.locator("> .share-menu > summary")).to_be_visible()
                # Confirm all controls have touch targets and stay on-screen.
                assert actions.evaluate("""bar=>[...bar.querySelectorAll(':scope > :is(button,a), :scope > details > summary')]
                  .filter(e => getComputedStyle(e).display !== 'none')
                  .every(e => {const r=e.getBoundingClientRect();return r.width >= 43.9 && r.height >= 43.9 &&
                    r.left >= -1 && r.right <= innerWidth + 1;})""")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                send = post.locator(".btn-send")
                assert send.evaluate("e=>e.offsetHeight >= 44 && e.offsetWidth >= 44")
                for cls in ("reaction-menu", "share-menu"):
                    summary = actions.locator(f"> .{cls} > summary")
                    summary.tap()
                    panel = actions.locator(f"> .{cls} > div")
                    expect(panel).to_be_visible()
                    # Pass a function (not a string expression evaluated as code)
                    # so the production CSP remains enabled in Chromium.
                    page.wait_for_function(
                        "selector => document.querySelector(selector)?.style.getPropertyValue('--menu-height')",
                        arg=f"article#post-{post_id} .post-actions .{cls}[open]",
                    )
                    if cls == "share-menu" and not focused:
                        # Shift the entire card without resizing the action bar.
                        post.evaluate("""el => {
                            const spacer = document.createElement("div");
                            spacer.id = "late-shelf";
                            spacer.style.height = "54px";
                            el.before(spacer);
                        }""")
                    in_bounds = """e => {
                        const r=e.getBoundingClientRect();
                        const top = Math.max(0, document.querySelector('.topbar').getBoundingClientRect().bottom);
                        const bottom = document.querySelector('.bottom-nav').getBoundingClientRect().top;
                        return r.left >= -1 && r.right <= innerWidth+1 &&
                            r.top >= top-1 && r.bottom <= bottom+1;
                    }"""
                    # Placement is coalesced to an animation frame after a
                    # tap/scroll. Require the same strict bounds once settled;
                    # a menu that stays outside still fails this scenario.
                    try:
                        page.wait_for_function(in_bounds, arg=panel.element_handle(), timeout=1500)
                    except PlaywrightTimeout:
                        pass
                    assert panel.evaluate(in_bounds), (theme, focused, cls, panel.bounding_box(),
                        panel.evaluate("e => ({top:e.style.top,maxHeight:e.style.maxHeight,scrollY,computed:getComputedStyle(e).top})"))
                    page.keyboard.press("Escape")
                    expect(panel).not_to_be_visible()
                    expect(summary).to_be_focused()
                    if cls == "share-menu" and not focused:
                        page.locator("#late-shelf").evaluate("el=>el.remove()")
                if focused:
                    actions.locator("> .reaction-menu > summary").tap()
                    reaction = actions.locator(".reaction-btn").first
                    reaction.tap()
                    expect(reaction).to_have_attribute("aria-pressed","true")
                    page.reload()
                    expect(actions.locator(".reaction-btn").first).to_have_attribute("aria-pressed","true")
                    actions.locator("> .reaction-menu > summary").tap()
                    actions.locator(".reaction-btn").first.tap()
                    expect(actions.locator(".reaction-btn").first).to_have_attribute("aria-pressed","false")
                assert not errors, errors
            response = page.goto(base + f"/?notice_post={private_id}#post-{private_id}")
            assert response.status == 404
            expect(page.locator("main")).not_to_contain_text("Private focused post")
            expect(page.locator(".reaction-menu")).to_have_count(0)
            page.close()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1", 0, db)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            print("Timeline and focused reading: shared controls, full caption, menus, light/dark passed")
        finally:
            server.shutdown()
            server.server_close()

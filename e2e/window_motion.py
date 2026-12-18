"""Watch → author's room → Watch, with two posts by the same author."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


# Sample the actual cross-document transition, even under a slow test runner.
PROBE = """
addEventListener("pagereveal", event => {
  const vt = event.viewTransition;
  window.roomMotion = null;
  if (!vt) { window.roomMotion = []; return; }
  vt.ready.then(() => {
    window.roomMotion = document.getAnimations().filter(a =>
      a.effect.pseudoElement === "::view-transition-group(orysa-window)"
    ).map(a => ({
      duration: a.effect.getTiming().duration,
      frames: a.effect.getKeyframes().map(k => [parseFloat(k.width), parseFloat(k.height)]),
      targets: [...document.querySelectorAll(".watch-world img,.world-skyline")].filter(
        el => getComputedStyle(el).viewTransitionName === "orysa-window"
      ).map(el => el.closest(".slide")?.id || el.className)
    }));
  }, () => { window.roomMotion = []; });
});
"""


def motion(page):
    page.wait_for_function("Array.isArray(window.roomMotion)")
    result = page.evaluate("window.roomMotion")
    page.wait_for_function("""() => !document.getAnimations().some(a =>
        a.effect.pseudoElement?.startsWith("::view-transition"))""")
    assert page.locator('[style*="view-transition-name: orysa-window"]').count() == 0
    return result


def check(port):
    base = f"http://127.0.0.1:{port}"
    author = register(port, "frame_author")
    viewer = register(port, "frame_viewer")
    for index in range(3):
        assert author.post_json("/posts", {"body": f"Кадр {index}"})[0] == 201
    target = base + "/profile/frame_author#world-room"
    url = base + "/watch?mode=latest"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        for lang, preference in (("uk", "no-preference"), ("ar", "no-preference"), ("uk", "reduce")):
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale=lang,
                                    reduced_motion=preference, service_workers="block")
            page.set_default_timeout(8000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in dict(viewer.cookies, lang=lang).items()])
            page.add_init_script(PROBE)
            page.goto(url)
            photos = page.locator(".watch-world")
            expect(photos).to_have_count(3)
            expect(page.locator("html")).to_have_attribute("dir", "rtl" if lang == "ar" else "ltr")
            link = photos.nth(1)
            slide = link.evaluate("""a => {
                const slide = a.closest(".slide");
                slide.scrollIntoView({behavior:"instant"});
                return slide.id;
            }""")
            expect(link).to_be_in_viewport()
            expect(link).to_have_attribute("href", "/profile/frame_author#world-room")
            link.press("Enter")
            page.wait_for_url(target)
            expect(page.locator(".loft-title")).to_be_visible()
            expect(page.locator("[data-loft-back]")).to_be_focused()
            opened = motion(page)
            page.go_back()
            page.wait_for_url(url)
            closed = motion(page)
            expect(link).to_be_in_viewport()
            assert abs(page.locator("#" + slide).bounding_box()["y"]) <= 1
            if preference == "reduce":
                assert not opened and not closed
            else:
                assert len(opened) == len(closed) == 1, (opened, closed)
                assert opened[0]["targets"] == ["world-skyline"]
                assert closed[0]["targets"] == [slide]
                assert opened[0]["duration"] == closed[0]["duration"] == 300
                small, large = opened[0]["frames"]
                assert small[0] < 80 and large[0] == 390 and large[1] > 700, opened
                assert closed[0]["frames"] == [large, small], closed
            page.locator(".slide .author-name").nth(1).click()
            page.wait_for_url(base + "/profile/frame_author")
            assert not motion(page)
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

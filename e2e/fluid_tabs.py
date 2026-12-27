"""The same tab track on the feed, chats, watch and the bottom dock."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def paint(page, selector):
    return page.evaluate("""sel => {
      const el = document.querySelector(sel);
      if (!el) return null;
      const box = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      const after = getComputedStyle(el, "::after");
      const before = getComputedStyle(el, "::before");
      return {
        bg: style.backgroundColor, after: after.content, before: before.content,
        deco: style.textDecorationLine, w: box.width, h: box.height,
        right: box.right
      };
    }""", selector)


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "tab_owner")
    friend = register(port, "tab_friend")
    assert friend.post_json("/messages/tab_owner", {"body": "Привіт"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block")
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.goto(base + "/")
        feed = paint(page, ".home-filters a.selected")
        assert feed and feed["after"] in ("none", "normal") and feed["h"] >= 43.5, feed
        assert feed["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), feed
        dock = paint(page, ".bottom-nav a[aria-current]")
        assert dock and dock["before"] == "none" and dock["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), dock
        for width in (320, 390, 430):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("""() => {
              const root = document.documentElement;
              const tabs = [...document.querySelectorAll(".home-filters a")];
              return root.scrollWidth <= innerWidth && tabs.every(a => {
                const r = a.getBoundingClientRect();
                return r.width >= 43.5 && r.height >= 43.5 && r.right <= innerWidth + 1 &&
                  a.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
              });
            }"""), width
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base + "/search?q=образ&tab=people")
        found = paint(page, ".feed-tabs a[aria-current]")
        assert found and found["after"] in ("none", "normal") and found["h"] >= 43.5, found
        page.goto(base + "/messages")
        inbox = paint(page, ".inbox-filters button[aria-pressed=true]")
        assert inbox and inbox["after"] == "none" and inbox["h"] >= 43.5, inbox
        page.goto(base + "/watch")
        expect(page.locator(".watch-tabs a.selected")).to_be_visible()
        watch = paint(page, ".watch-tabs a.selected")
        assert watch and watch["after"] == "none" and "underline" not in watch["deco"], watch
        assert watch["h"] >= 44 and watch["bg"] not in ("rgba(0, 0, 0, 0)", "transparent"), watch
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for path in ("/watch", "/", "/search", "/messages", "/messages/tab_friend", "/profile/tab_owner"):
            page.goto(base + path)
            expect(page.locator(".bottom-nav .fluid-plus")).to_be_visible()
            for width in (320, 390, 430):
                page.set_viewport_size({"width": width, "height": 844})
                page.wait_for_function("""() => {
                  const bar = document.querySelector("nav.bottom-nav");
                  const b = bar.getBoundingClientRect();
                  return Math.abs(b.bottom - innerHeight) < 1 && b.left === 0 &&
                    b.width === innerWidth && b.height === 58 &&
                    [...bar.querySelectorAll(":scope > a")].every(a => {
                      const r = a.getBoundingClientRect();
                      const label = a.lastElementChild.getBoundingClientRect();
                      return r.height >= 44 && r.width >= 44 && label.height > 0 &&
                        label.bottom <= b.bottom && label.top >= b.top &&
                        a.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                    });
                }""", timeout=3500)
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

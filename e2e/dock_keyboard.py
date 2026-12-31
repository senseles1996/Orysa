"""Exercise fixed mobile tabs and synthetic visual viewport changes on a real local site."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import sync_playwright
from chat_flow import register, social_app


def viewport(page, height=None, offset=0):
    page.evaluate("""([height, offset]) => {
      const view = visualViewport;
      for (const [key,value] of [['height',height],['offsetTop',offset]]) {
        if (height === null) delete view[key];
        else Object.defineProperty(view, key, {value,configurable:true});
      }
      view.dispatchEvent(new Event('resize'));
      view.dispatchEvent(new Event('scroll'));
      return new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done())));
    }""", [height, offset])


def dock(page):
    return page.locator("body > nav.bottom-nav").evaluate("""bar => {
      const css = getComputedStyle(bar), box = bar.getBoundingClientRect();
      if (css.position !== 'fixed' || box.bottom !== innerHeight ||
          box.width !== innerWidth || bar.children.length !== 5) throw Error("Dock shifted");
      const items = [...bar.children].map(item => {
        const r = item.getBoundingClientRect();
        if (r.height < 44 || r.width < 44 || r.top < box.top || r.bottom > box.bottom)
          throw Error("Dock control clipped");
        return [item.pathname || '+',r.x,r.y,r.width,r.height];
      });
      return [css.backgroundColor,css.filter,css.backdropFilter,items];
    }""")


def check(port):
    base = f"http://127.0.0.1:{port}"
    alice, bob = [register(port, name) for name in ("alice", "bob")]
    for client, name in ((alice, "bob"), (bob, "alice")):
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200
    status, _, data = alice.post_json("/chats", {"title": "Команда", "usernames": "bob"})
    assert status == 201
    group = "/chats/" + str(json.loads(data)["id"])
    for i in range(16):
        for target in ("/messages/alice", group + "/messages"):
            assert bob.post_json(target, {"body": f"Рядок {i}"})[0] == 201

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(is_mobile=True, has_touch=True, locale="uk-UA",
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in alice.cookies.items()])
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.route("**/api/search/suggest?*", lambda route: route.fulfill(json={"suggestions": [
            {"type": "user", "label": f"Bob {i}", "url": "/profile/bob", "hint": "bob"}
            for i in range(10)
        ]}))
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        expected = {}
        sizes = [(320, 568), (390, 844), (844, 390)]
        for path in ("/", "/watch", "/profile/alice", "/messages", "/people", "/search"):
            page.goto(base + path, wait_until="domcontentloaded")
            page.locator(".bottom-nav .fluid-plus").wait_for()
            assert "resizes-visual" in page.locator('meta[name=viewport]').get_attribute("content")
            for width, height in sizes:
                page.set_viewport_size({"width": width, "height": height})
                viewport(page)
                state = dock(page)
                assert state == expected.setdefault(width, state), (path, width, state, expected[width])
                if path == "/watch":
                    button = page.locator(".watch-fit").first
                    button.evaluate("el => el.click()")
                    assert dock(page) == state
                    button.evaluate("el => el.click()")
                if path == "/messages":
                    # A transient oversized visual viewport must not shift the bar offscreen.
                    viewport(page, height + 24)
                    assert dock(page) == state
                if path in ("/people", "/search"):
                    field = page.locator(".search-form input[name=q]")
                    field.fill("bob")
                    if path == "/search":
                        page.locator(".search-matches a").last.wait_for()
                    for offset in (0, 42):
                        viewport(page, height // 2, offset)
                        assert dock(page) == state
                        assert page.evaluate("""() => {
                          const v = visualViewport, f = document.querySelector('.search-form').getBoundingClientRect();
                          const list = document.querySelector('.search-matches');
                          if (f.top < v.offsetTop - 1 || f.bottom > v.height + v.offsetTop) return false;
                          if (!list) return true;
                          const r = list.getBoundingClientRect();
                          list.scrollTop = list.scrollHeight;
                          return r.top >= f.bottom && r.bottom <= v.height + v.offsetTop &&
                            list.lastElementChild.getBoundingClientRect().bottom <= r.bottom + 1;
                        }"""), (width, path, offset)
                    field.blur()
                viewport(page)
                assert dock(page) == state

        page.locator('.bottom-nav a[href="/messages"]').click()
        page.wait_for_url(base + "/messages")
        page.go_back(wait_until="domcontentloaded")
        assert dock(page) == expected[sizes[-1][0]]

        for path in ("/messages/bob", group):
            page.goto(base + path, wait_until="domcontentloaded")
            for width, height in sizes:
                page.set_viewport_size({"width": width, "height": height})
                page.locator(".message-form textarea").focus()
                viewport(page, height // 2, 42)
                for edge in (0, 1):
                    assert page.evaluate("""edge => {
                      window.scrollTo({top:edge * document.documentElement.scrollHeight,behavior:'instant'});
                      const header = document.querySelector('.conversation-head').getBoundingClientRect();
                      const form = document.querySelector('.message-form').getBoundingClientRect();
                      const v = visualViewport;
                      return Math.abs(header.top - v.offsetTop) <= 1 && form.top > header.bottom &&
                        Math.abs(form.bottom - v.offsetTop - v.height) <= 1;
                    }""", edge), (path, width, edge)
                viewport(page)
        browser.close()
        assert not errors, errors
        print("Dock geometry, Back, video framing, search, direct and group chat passed on three layouts")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

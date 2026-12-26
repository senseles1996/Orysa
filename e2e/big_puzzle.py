"""Two real mobile chat clients, local photos and the existing upload confirmation."""
import os
from pathlib import Path
import re
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app

PHOTO = Path(__file__).resolve().parents[1] / "static/world-loft.webp"


def run(port):
    base = f"http://127.0.0.1:{port}"
    owner, friend = [register(port, user) for user in ("photoalba", "photosol")]
    for client, other in ((owner, "photosol"), (friend, "photoalba")):
        assert client.post_json(f"/users/{other}/follow")[0] == 200
    errors, uploads = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                    args=["--disable-webgl"])

        def client_page(client, other, w, h):
            page = browser.new_page(viewport={"width": w, "height": h}, is_mobile=True,
                                    has_touch=True, locale="uk-UA", service_workers="block")
            page.set_default_timeout(11000)
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in client.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base+"/") else r.abort())
            page.on("request", lambda r: uploads.append(r.url) if r.url.endswith("/attach") else None)
            page.goto(f"{base}/messages/{other}")
            return page

        def capture(page, name):
            if os.getenv("PUZZLE_SCREEN_DIR"):
                page.wait_for_timeout(200)
                page.screenshot(path=str(Path(os.environ["PUZZLE_SCREEN_DIR"])/f"pz-{name}.png"))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert not errors, errors

        def select(page, size, solo=False):
            page.locator(".chat-more").tap()
            page.locator(".chat-tools .together-open").tap()
            if solo:
                page.locator(".ob-practice-menu").tap()
            page.locator('.pair-grid [data-activity="puzzle"]').tap()
            page.locator(f'.pz-count [data-size="{size}"]').tap()
            page.locator(".pz-options .pz-file").set_input_files(PHOTO)
            expect(page.locator(".pz-phone")).to_have_attribute("aria-pressed", "true")
            capture(page, "choose")

        def shot(page, selector, action):
            with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/board")
                                      and r.request.post_data_json.get("action") == action) as sent:
                page.locator(selector).tap()
            assert sent.value.ok, sent.value.text()
            return sent.value

        def ready(page, n, revision=0):
            expect(page.locator(".arena-room[open]")).to_have_attribute("data-revision", str(revision), timeout=12000)
            expect(page.locator(".pz-board.pz-loaded .pz-face")).to_have_count(n)
            assert page.locator(".pz-board").evaluate("""board=>Array.from(board.querySelectorAll("canvas"))
                .every(c=>c.getContext("2d").getImageData(2,2,1,1).data[3]>0)""")
            assert not errors, errors

        a = client_page(owner, "photosol", 390, 790)
        b = client_page(friend, "photoalba", 320, 642)
        select(a, 40)
        a.locator(".ob-start").tap()
        expect(a.locator(".attachment-review[open]")).to_be_visible()
        assert not uploads
        a.locator(".attachment-review footer button").first.tap()
        expect(a.locator(".pz-phone")).to_have_attribute("aria-pressed", "true")
        assert not uploads
        a.locator(".ob-start").tap()
        with a.expect_response(lambda r: r.url.endswith("/attach")) as uploaded:
            a.locator(".attachment-review footer button").last.tap()
        assert uploaded.value.ok and len(uploads) == 1
        photo = uploaded.value.json()["id"]
        expect(a.locator(f'.ob-choice[aria-pressed=true] img[src="/attach/{photo}"]')).to_be_visible()
        expect(a.locator('.pz-count [data-size="40"]')).to_have_attribute("aria-pressed", "true")
        expect(b.locator(".ob-panel[data-game=puzzle]")).to_have_count(0)
        s = shot(a, ".ob-start", "invite").json()["board"]
        assert s["board"]["photo"] == photo and len(s["board"]["tiles"]) == 40
        ready(a, 40)
        b.locator(f'#msg-{s["id"]} .ob-open').tap()
        ready(b, 40)
        capture(a, "shared")
        capture(b, "small")
        b.locator(".pz-preview").tap()
        expect(b.locator(".pz-board")).to_have_class(re.compile("pz-show"))
        capture(b, "preview")
        b.locator(".pz-preview").tap()
        b.locator(".pz-zoom-in").tap()
        b.locator(".pz-numbers").tap()
        b.locator(".pz-pan").tap()
        expect(b.locator(".pz-board")).to_have_class(re.compile("pz-panning"))
        b.locator(".pz-pan").tap()
        assert b.locator(".pz-window").evaluate("p=>p.scrollHeight>p.clientHeight")
        capture(b, "zoom")
        b.locator(".pz-zoom-out").tap()
        b.locator(".pz-numbers").tap()
        b.locator(".pz-hint").tap()
        expect(b.locator(".pz-cell.pz-pair")).to_have_count(2)
        shot(b, '.pz-pair[aria-pressed="false"]', "move")
        for page in (a, b):
            ready(page, 40, 1)
        first, second = a.locator(".pz-cell:enabled").all()[:2]
        x, y = first.bounding_box(), second.bounding_box()
        a.mouse.move(x["x"]+x["width"]/2, x["y"]+x["height"]/2)
        a.mouse.down()
        a.mouse.move(y["x"]+y["width"]/2, y["y"]+y["height"]/2, steps=6)
        expect(second).to_have_class(re.compile("pz-target"))
        capture(a, "drag")
        a.mouse.up()
        for page in (a, b):
            ready(page, 40, 2)
        b.locator(".arena-size").tap()
        expect(b.locator(".arena-room")).to_have_class(re.compile("arena-half"))
        capture(b, "half")
        b.locator(".arena-size").tap()
        b.set_viewport_size({"width": 700, "height": 320})
        capture(b, "landscape")
        a.locator(".arena-back").tap()
        select(a, 50, solo=True)
        reply = shot(a, ".ob-solo", "solo")
        assert reply.request.post_data_json["options"] == {"image": "local", "size": 50}
        ready(a, 50)
        capture(a, "solo")
        a.locator(".pz-cell[data-slot='0']").tap()
        shot(a, ".pz-cell[data-slot='1']", "solo-move")
        ready(a, 50, 1)
        assert len(uploads) == 1
        ready(b, 40, 2)
        assert not errors, errors
        print("OK photo review, two-seat 40-piece drag, tap, hint, preview, zoom and local 50-piece solo")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"chat.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""Practice requests should not post to the conversation. Test with a local iframe fixture."""
from pathlib import Path
from shutil import which
import os
import threading
import tempfile
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    user, other = (register(port, name) for name in ("olena", "oleh"))
    user.post_json("/users/oleh/follow")
    other.post_json("/users/olena/follow")
    errors, opened, sent = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                is_mobile=True, service_workers="block")
        page.set_default_timeout(8500)
        page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in user.cookies.items()])
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: sent.append(req.post_data_json["action"]) if
                req.method == "POST" and req.url.endswith("/board") else None)

        def stub(route):
            opened.append(route.request.url)
            route.fulfill(content_type="text/html", body="<body style='margin:0;background:midnightblue'>Test video</body>")

        page.route("https://www.youtube-nocookie.com/embed/**", stub)
        page.goto(base + "/messages/oleh")
        room = page.locator(".arena-room")
        for game in ("hockey", "tennis", "penalty", "tower", "pool", "puzzle", "race", "fleet",
                     "sketch", "detective", "deberts", "durak"):
            page.locator(".pair-gamepad").tap()
            page.locator(".ob-practice-menu").tap()
            page.locator('[data-activity="'+game+'"]').tap()
            if game == "hockey":
                message = "Live games are temporarily unavailable."
                page.route("**/messages/oleh/board", lambda route: route.fulfill(
                    status=409, json={"ok": False, "error": message}), times=1)
                page.locator(".ob-solo").tap()
                expect(page.get_by_text(message, exact=True)).to_be_visible()
                expect(page.locator(".ob-solo")).to_be_enabled()
                assert sent == ["solo"]
                sent.clear()
            page.locator(".ob-solo").tap()
            expect(room).to_be_visible()
            expect(room).to_have_attribute("data-solo", "true")
            assert not errors, errors
            if game in ("hockey", "tennis"):
                expect(room).to_have_attribute("data-connection", "live")
            if game in ("hockey", "tennis", "penalty", "tower", "pool", "puzzle"):
                room.locator(".arena-video").tap()
                link = room.locator(".arena-link")
                link.fill("https://youtube.com.invalid/watch?v=OrysaTest01")
                room.locator(".arena-load").tap()
                expect(room.locator("iframe")).to_have_count(0)
                link.fill("https://youtu.be/OrysaTest01?si=hidden")
                room.locator(".arena-load").tap()
                expect(room.locator("iframe")).to_be_visible()
                for w, h in [(390, 844), (320, 600), (690, 320)]:
                    page.set_viewport_size({"width": w, "height": h})
                    page.wait_for_timeout(200)
                    fit = room.evaluate("""n=>{
                      const slot=n.querySelector('iframe'),stage=n.querySelector('.arena-stage');
                      const a=slot.getBoundingClientRect(),b=stage.getBoundingClientRect();
                      return [a.width,a.height,b.width,b.height,stage.scrollWidth-stage.clientWidth,
                              stage.scrollHeight-stage.clientHeight,n.scrollHeight-n.clientHeight,
                              n.scrollWidth-n.clientWidth,Math.min(a.bottom-b.top,a.right-b.left)];
                    }""")
                    if os.getenv("ARENA_SHOTS"):
                        page.screenshot(path=str(Path(os.environ["ARENA_SHOTS"])/f"solo-{game}-{w}.png"))
                    assert min(fit[:2]) >= 200 and min(fit[2:4]) >= 180 and max(fit[4:]) <= 1, (game,w,fit)
                page.set_viewport_size({"width": 390, "height": 844})
                room.locator(".arena-video").tap()
                expect(room.locator("iframe")).to_have_count(0)
                if game in ("pool", "tower", "penalty"):
                    room.locator({"pool":".pool-shoot","tower":".tw-drop","penalty":".op-confirm"}[game]).tap()
                    expect(room).to_have_attribute("data-revision", "1")
                    if game == "pool":
                        expect(room).to_have_attribute("data-revision", "2")
            else:
                expect(room.locator(".arena-classic .ob-body > *").first).to_be_visible()
            room.locator(".arena-back").tap()
            expect(room).to_be_hidden()
            assert not errors, errors
            print(game, "OK", flush=True)
        assert len(opened) == 6 and all(url.split("?")[0].endswith("/OrysaTest01") and "hidden" not in url for url in opened)
        assert sent.count("solo") == 12 and all(action.startswith("solo") for action in sent), sent
        expect(page.locator(".ob-panel")).to_have_count(0)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

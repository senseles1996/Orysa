"""Launch the 16 solo activities on two touch layouts with disposable accounts."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


GAMES = ("pool", "hockey", "tennis", "tower", "penalty", "puzzle", "race", "fleet",
         "detective", "sketch", "durak", "deberts", "sky", "catapult", "four", "duel")


def exercise(browser, profile, user, base, width, height):
    page = browser.new_page(**{**profile, "viewport": {"width": width, "height": height},
                               "screen": {"width": width, "height": height}, "locale": "uk-UA", "has_touch": True,
                               "is_mobile": True, "service_workers": "block"})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(12000)
    page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in user.cookies.items()])
    page.goto(base+"/play")
    expect(page.locator(".ob-goal")).to_have_count(len(GAMES))
    expect(page.locator(".ob-rank-count")).to_have_text("0 / 48")
    room = page.locator(".arena-room[open]")
    for game in GAMES:
        print("Opening", width, height, game, flush=True)
        if game == "pool":
            page.locator(".ob-collection-head").tap()
            page.locator(".ob-goal").first.tap()
            page.locator('.pool-mode[data-mode="free"]').tap()
            with page.expect_response(lambda r: r.url == base+"/play" and r.request.method == "POST") as response:
                page.locator(".ob-solo").tap()
            assert response.value.json()["board"]["board"]["mode"] == "free"
        elif game == "catapult":
            page.locator('[data-cat-play="catapult"]').tap()
        elif game in ("four", "duel"):
            page.locator('[data-activity="'+game+'"]').tap()
            expect(room.locator(".practice-choice option")).to_have_count(3)
            room.locator(".practice-choice").select_option(index=1)
        else:
            selector = '[data-cat-play="sky"]' if game == "sky" else '[data-activity="'+game+'"]'
            page.locator(selector).tap()
            page.locator(".ob-solo").tap()
        expect(room).to_have_attribute("data-game", game)
        expect(room).to_have_attribute("data-solo", "true")
        if game in ("hockey", "tennis"):
            expect(room).to_have_attribute("data-connection", "live", timeout=12000)
        stage = room.locator('.arena-stage, .arena-classic')
        expect(stage).to_be_visible()
        page.wait_for_function("""() => {
          const stage = document.querySelector('.arena-room[open] .arena-stage, .arena-room[open] .arena-classic');
          return stage && stage.childElementCount && stage.clientWidth>100 && stage.clientHeight>60;
        }""")
        for btn in [room.locator(".arena-back"), room.locator(".arena-help")]:
            if btn.is_visible():
                rect = btn.bounding_box()
                assert (rect["x"] >= -1 and rect["y"] >= -1
                        and rect["x"]+rect["width"] <= width+1
                        and rect["y"]+rect["height"] <= height+1), (game, rect)
        assert not errors, (game, errors)
        room.locator(".arena-back").tap()
        expect(room).to_have_count(0)
    assert not errors, errors
    print(f"All 16 activities opened and closed at {width}x{height}", flush=True)
    page.context.close()


def run(port):
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for name, width, height, user in [("iPhone 13", 390, 844, "archallone"),
                                          ("Pixel 7", 915, 412, "archalltwo")]:
            exercise(browser, pw.devices[name], register(port, user), base, width, height)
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

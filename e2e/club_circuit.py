"""Touch menus, game tickets, cosmetics isolated by account, reload and rotation.

For reward tests the local server fast-forwards at a known score boundary.
Unmodified rallies, the 120 Hz physics and socket persistence run separately.
"""
from pathlib import Path
from shutil import which
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
import chat_live_physics as physics


def run(port, browser):
    base = f"http://127.0.0.1:{port}"
    user, peer = register(port, "clubsports"), register(port, "secondclub")
    page = browser.new_page(viewport={"width": 320, "height": 568}, is_mobile=True,
                            has_touch=True, locale="uk-UA", service_workers="block")
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    locate = page.locator
    room = locate(".arena-room[open]")

    def login(client):
        page.context.clear_cookies()
        page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in client.cookies.items()])
        page.goto(base + "/play")

    def pick(game):
        locate(f'[data-activity="{game}"]').tap()
        expect(locate(".club-scene canvas")).to_be_visible()

    def finish(game, level, won, skin, reward=False):
        locate(f'.club-tier[data-level="{level}"]').tap()
        expected = 11 if game == "tennis" else 5
        with page.expect_response(lambda r: r.url == base+"/play" and r.request.method == "POST") as response:
            locate(".ob-solo").tap()
        ticket = response.value.json()["board"]["board"]
        assert (ticket["level"], ticket["limit"]) == (level, expected)
        expect(room).to_have_attribute("data-connection", "complete")
        expect(locate(".arena-stage")).to_have_attribute("data-skin", skin)
        expect(locate(".club-equip")).to_have_count(int(reward))
        expect(locate(".arena-score")).to_have_text(f"{expected} : 2" if won else f"2 : {expected}")
        if reward:
            locate(".club-equip").tap()
            expect(locate(".club-equip")).to_be_disabled()
        locate(".arena-back").tap()
        expect(room).to_have_count(0)

    # Keep genuine UI, sockets and storage. Only the end-of-match score
    # is scripted here. No parameter sent by a browser awards a point.
    def point(state, seconds, targets, bot=None):
        winner = 1 if state["game"] == "hockey" else 0
        state["scores"][1-winner] = 2
        state["scores"][winner] = state["limit"] - 1
        physics._point(state, winner)

    login(user)
    pick("tennis")
    for w, h in ((320, 568), (568, 320), (700, 350), (844, 390), (390, 844)):
        page.set_viewport_size(dict(width=w, height=h))
        locate(".club-format button").last.tap()
        locate('.club-skin[data-skin=solar]').tap()
        expect(locate('.club-skin[data-skin=classic]')).to_have_attribute("aria-pressed", "true")
        expect(locate(".club-menu")).to_have_attribute("data-preview", "solar")
        expect(locate(".ob-solo")).to_be_in_viewport(ratio=.99)
        expect(locate("body > nav.bottom-nav")).to_be_hidden()
        expect(locate("body > header.topbar")).to_be_hidden()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    with patch.object(physics, "step", point):
        finish("tennis", "rookie", True, "classic", True)
        page.reload()
        pick("tennis")
        expect(locate(".club-progress")).to_have_text("1 / 3")
        expect(locate(".club-menu")).to_have_attribute("data-preview", "aurora")
        finish("tennis", "rookie", True, "aurora")
        pick("tennis")
        expect(locate(".club-progress")).to_have_text("1 / 3")
        finish("tennis", "club", True, "aurora")
        pick("tennis")
        finish("tennis", "master", True, "aurora", True)
        pick("hockey")
        expect(locate(".club-progress")).to_have_text("0 / 3")
        expect(locate(".club-format")).to_have_count(0)
        finish("hockey", "master", False, "classic")
        pick("hockey")
        expect(locate(".club-progress")).to_have_text("0 / 3")
        login(peer)
        pick("tennis")
        expect(locate(".club-progress")).to_have_text("0 / 3")
        expect(locate(".club-menu")).to_have_attribute("data-preview", "classic")
    login(user)
    pick("tennis")
    expect(locate(".club-progress")).to_have_text("3 / 3")
    expect(locate(".club-menu")).to_have_attribute("data-preview", "solar")
    locate(".ob-solo").tap()
    expect(room).to_have_attribute("data-connection", "live")
    expect(locate(".arena-stage")).to_have_attribute("data-skin", "solar")
    expect(locate(".live-court canvas")).to_be_visible()
    locate(".arena-help").tap()
    expect(locate(".arena-instructions")).to_contain_text("10–10")
    locate(".arena-back").tap()
    assert not errors, errors
    print("Club menus, locked previews, 3 levels, 2 accounts, duplicate wins, losses and both skins passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        try:
            run(server.server_port, browser)
        finally:
            browser.close()
            server.shutdown()
            server.server_close()

"""Launch the 16 solo activities on two touch layouts with disposable accounts."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


GAMES = ("pool", "hockey", "tennis", "tower", "penalty", "puzzle", "race", "fleet",
         "detective", "sketch", "durak", "deberts", "sky", "catapult", "four", "duel")


def check_taps(page, room, game, base):
    # No mouse events, drags or sustained touches. Inspect actual moves at the
    # server boundary so cached highlights alone cannot satisfy the tests.
    def move(action):
        with page.expect_response(lambda r: r.url == base+"/play" and r.request.method == "POST"
                                  and r.request.post_data_json["action"] == "solo-move") as reply:
            action()
        assert reply.value.ok, reply.value.status
        return reply.value.request.post_data_json["move"]

    def tap_at(target, x, y):
        box = target.bounding_box()
        page.touchscreen.tap(box["x"]+box["width"]*x, box["y"]+box["height"]*y)

    if game == "sketch":
        room.locator(".ob-nodes").tap()
        paper = room.locator(".ob-paper")
        for x, y in [(.15, .6), (.42, .2), (.59, .7), (.86, .4)]:
            tap_at(paper, x, y)
        room.locator(".ob-undo").tap()
        expect(room.locator(".ob-help")).to_contain_text("3/16")
        room.locator(".ob-redo").tap()
        expect(room.locator(".ob-help")).to_contain_text("4/16")
        expect(room.locator(".ob-redo")).to_be_disabled()
        room.locator(".ob-undo").tap()
        points = move(room.locator(".ob-commit").tap)["points"]
        assert len(points) == 18 and all(0 <= v <= 255 for v in points), points
    elif game == "puzzle":
        expect(room.locator(".pz-loaded")).to_be_visible()
        room.locator(".pz-zoom-in").tap()
        room.locator(".pz-zoom-in").tap()
        overview = room.locator(".pz-map")
        expect(overview.locator("canvas")).to_be_visible()
        tap_at(overview, .07, .07)
        window = room.locator(".pz-window")
        start = window.evaluate("el=>el.scrollLeft+el.scrollTop")
        tap_at(overview, .93, .93)
        assert window.evaluate("el=>el.scrollLeft+el.scrollTop") > start + 20
        room.locator(".pz-zoom-out").tap()
        room.locator(".pz-zoom-out").tap()
        expect(overview).to_be_hidden()
        pieces = room.locator(".pz-cell:enabled")
        pieces.first.tap()
        expect(room.locator('.pz-cell[aria-pressed="true"]')).to_have_count(1)
        move(pieces.nth(1).tap)
    elif game == "four":
        room.locator(".practice-column").nth(3).tap()
        expect(room.locator('.practice-disc[data-side="1"]')).to_have_count(1)
    elif game == "race":
        choice = room.locator(".adv-bonus")
        pick = int(choice.get_attribute("data-slot"))
        assert move(choice.tap) == {"pick": pick}
        expect(room.locator(".adv-note")).to_contain_text("траса +1")
    elif game == "detective":
        room.locator(".adv-object").first.tap()
        expect(room.locator(".adv-note").last).to_contain_text("/2")
        expect(room.locator(".adv-inspected")).to_have_count(1)
        room.locator(".adv-clue").tap()
        expect(room.locator(".adv-inspected")).to_have_count(0)
        expect(room.locator(".adv-match")).to_have_count(2)
    elif game == "fleet":
        precise = room.locator(".fleet-precision")
        precise.tap()
        cells = room.locator(".fleet-cell:enabled")
        cells.nth(2).tap()
        expect(precise).to_have_text("Вогонь C1")
        expect(room.locator(".fleet-bearing")).to_have_count(11)
        cells.nth(2).tap()
        expect(room.locator(".fleet-locked")).to_have_count(0)
        expect(room.locator(".fleet-bearing")).to_have_count(0)
        cells.nth(7).tap()
        expect(precise).to_have_text("Вогонь B2")
        assert move(precise.tap) == {"cell": 7}
    elif game in ("deberts", "durak"):
        # A defender with no legal cover has to take the trick first.
        expect(room.locator(".oc-study, .oc-actions button.oc-option").first).to_be_visible()
        if not room.locator(".oc-study").count():
            assert move(room.locator(".oc-actions button.oc-option").first.tap)["play"] in ("take", "pass")
            return
        room.locator(".oc-study").tap()
        first = room.locator(".oc-hand button:enabled").first
        first.tap()
        expect(room.locator(".oc-picked")).to_have_count(1)
        expect(first).to_have_attribute("aria-pressed", "true")
        first.tap()
        expect(room.locator(".oc-confirm")).to_be_hidden()
        first.tap()
        label = first.get_attribute("aria-label")
        code = label[:-1].replace("10", "T") + "CDHS"["♣♦♥♠".index(label[-1])]
        assert move(room.locator(".oc-confirm").tap) == {"play": code}


def check_return_context(page):
    """Keep the same shelf control after setup Back and Escape from a round."""
    def position(control):
        # Use explicit instant positioning rather than Playwright's auto-scroll: on
        # short touch viewports it can start a smooth scroll that is still
        # moving after a subsequent scrollIntoView call. Capture the actual
        # settled launch position, not a transient position in that animation.
        # Recheck placement as the details element expands and changes height.
        expect(control).to_be_visible()
        before = control.evaluate("""el => new Promise((resolve,reject) => {
            let previous, stable=0, frames=0;
            function check() {
                const r=el.getBoundingClientRect(), scrolling=document.scrollingElement;
                const top=Math.max(0,Math.min(scrolling.scrollHeight-scrolling.clientHeight,
                    scrollY+r.top+(r.height-innerHeight)/2));
                const current=[scrollY,r.x,r.y,r.width,r.height].join(',');
                if(Math.abs(scrollY-top)>1) {
                    window.scrollTo({top,behavior:'instant'});
                    stable=0;
                } else stable=current===previous ? stable+1 : 0;
                previous=current;
                if(stable>=6)resolve(scrollY);
                else if(++frames>=120)reject(Error('Launch position did not settle'));
                else requestAnimationFrame(check);
            }
            requestAnimationFrame(check);
        })""")
        expect(control).to_be_in_viewport(ratio=1)
        return before

    def tap_visible(control):
        box = control.bounding_box()
        page.touchscreen.tap(box["x"]+box["width"]/2, box["y"]+box["height"]/2)

    back = page.locator(".practice-hall .pair-top a")
    card = page.locator('[data-activity="deberts"]')
    before = position(card)
    card.evaluate("el=>el.focus({preventScroll:true})")
    page.keyboard.press("Enter")
    expect(page.locator(".ob-solo")).to_be_visible()
    expect(back).to_be_focused()
    page.keyboard.press("Enter")
    expect(card).to_be_focused()
    after = page.evaluate("scrollY")
    assert abs(after - before) <= 3, ("setup return", before, after)

    # The medal list launches the game card internally, but returning must
    # restore the visible medal row, not replace it with the hidden shelf.
    summary = page.locator(".ob-collection-head")
    position(summary)
    tap_visible(summary)
    row = page.locator('[data-goal="deberts"]')
    before = position(row)
    assert before > 0
    # A real touch at the already-visible row must not trigger another
    # automatic scroll between recording the position and launching.
    tap_visible(row)
    expect(back).to_be_focused()
    page.locator(".ob-solo").tap()
    room = page.locator(".arena-room[open]")
    expect(room).to_have_attribute("data-game", "deberts")
    page.keyboard.press("Escape")
    expect(room).to_have_count(0)
    expect(page.locator(".ob-collection")).to_have_attribute("open", "")
    expect(row).to_be_focused()
    after = page.evaluate("scrollY")
    assert abs(after - before) <= 3, ("medal return", before, after)
    page.locator(".ob-collection-head").tap()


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
    check_return_context(page)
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
        check_taps(page, room, game, base)
        for btn in [room.locator(".arena-back"), room.locator(".arena-help")]:
            if btn.is_visible():
                rect = btn.bounding_box()
                assert (rect["x"] >= -1 and rect["y"] >= -1
                        and rect["x"]+rect["width"] <= width+1
                        and rect["y"]+rect["height"] <= height+1), (game, rect)
        assert not errors, (game, errors)
        room.locator(".arena-back").tap()
        expect(room).to_have_count(0)
        selector = ('[data-goal="pool"]' if game == "pool"
                    else '[data-cat-play="'+game+'"]' if game in ("sky", "catapult")
                    else '[data-activity="'+game+'"]')
        expect(page.locator(selector)).to_be_focused()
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

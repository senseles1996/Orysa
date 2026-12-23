"""Exercise real mobile pointer capture on the classic boards and local games."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    client = register(port, "fingerplay")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                is_mobile=True, service_workers="block")
        page.set_default_timeout(8000)
        page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in client.cookies.items()])
        errors, moves = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def collect(req):
            if req.method == "POST" and req.url == base+"/play":
                data = req.post_data_json
                if data["action"] == "solo-move":
                    moves.append(data["move"])

        page.on("request", collect)
        page.goto(base+"/play")
        touch = page.context.new_cdp_session(page)
        room = page.locator(".arena-room")

        def point(locator, x=.5, y=.5):
            rect = locator.bounding_box()
            return dict(x=rect["x"]+rect["width"]*x, y=rect["y"]+rect["height"]*y)

        def finger(event, position=None):
            touch.send("Input.dispatchTouchEvent", dict(type="touch"+event,
                       touchPoints=[] if position is None else [position]))
            if position is None:
                # Chromium filters new taps during its fling window.
                page.wait_for_timeout(380)

        def slide(origin, end):
            finger("Start", origin)
            for n in (1, 2, 3):
                finger("Move", {k: origin[k]+(end[k]-origin[k])*n/3 for k in origin})
                page.wait_for_timeout(36)

        def shot(name):
            if os.environ.get("CLASSIC_SHOTS"):
                page.screenshot(path=Path(os.environ["CLASSIC_SHOTS"])/(name+".png"))

        def start(game):
            page.locator('[data-activity="'+game+'"]').tap()
            if game not in ("four", "duel"):
                page.locator(".ob-solo").tap()
            expect(room).to_have_attribute("data-game", game)
            expect(room).to_be_visible()
            page.wait_for_timeout(250)
            moves.clear()

        def back():
            room.locator(".arena-back").tap()
            expect(room).to_be_hidden()
            assert not errors, errors

        def commit(expected):
            with page.expect_response(lambda res: res.url == base+"/play"
                                      and res.request.post_data_json["action"] == "solo-move") as event:
                finger("End")
            assert event.value.ok
            page.wait_for_timeout(140)
            assert moves == [expected], moves
            moves.clear()

        start("four")
        columns = room.locator(".practice-column")
        for event in ("Cancel", "End"):
            slide(point(columns.first), point(columns.nth(4)))
            expect(columns.nth(4).locator(".disc-landing")).to_have_count(1)
            shot("disc")
            finger(event)
            expect(room.locator(".disc-landing")).to_have_count(0)
            if event == "Cancel":
                expect(room.locator(".practice-disc")).to_have_count(0)
        expect(columns.nth(4).locator('.practice-disc[data-side="1"]')).to_have_count(1)
        assert not moves
        back()

        start("fleet")
        cells = room.locator(".fleet-cell")
        for event in ("Cancel", "End"):
            slide(point(cells.nth(2)), point(cells.nth(25)))
            expect(room.locator(".fleet-aim")).to_have_text("B5")
            shot("fleet")
            if event == "Cancel":
                finger(event)
                expect(room.locator(".fleet-aim")).to_be_hidden()
                assert not moves
            else:
                commit({"cell": 25})
        back()

        start("race")
        track = room.locator(".adv-track")
        for i, target in enumerate(((.84, .5), (.5, .82), (.5, .18))):
            slide(point(track), point(track, *target))
            expect(room.locator(f'.adv-pick[data-slot="{i}"]')).to_be_visible()
            shot("race")
            commit({"pick": i})
        back()

        start("detective")
        evidence = room.locator(".adv-object")
        slide(point(evidence.first), point(evidence.nth(2)))
        finger("End")
        expect(evidence.nth(2)).to_have_attribute("aria-pressed", "true")
        assert not moves
        lens = room.locator(".adv-lens")
        lens.tap()
        expect(room.locator(".adv-match")).to_have_count(2)
        slide(point(lens), point(room.locator('.adv-options [data-slot="3"]')))
        expect(room.locator(".adv-pick")).to_have_count(1)
        shot("case")
        commit({"pick": 3})
        back()

        start("deberts")
        card = room.locator(".oc-hand button:enabled").first
        expect(card).to_be_visible()
        # Let the bot’s opening lead land before checking the drag preview.
        expect(room.locator(".oc-fly")).to_have_count(0)
        label = card.get_attribute("aria-label")
        code = label[:-1].replace("10", "T") + "CDHS"["♣♦♥♠".index(label[-1])]
        for event in ("Cancel", "End"):
            slide(point(card), point(room.locator(".oc-felt")))
            expect(room.locator(".oc-ready")).to_have_count(1)
            expect(room.locator(".oc-fly")).to_be_visible()
            shot("cards")
            if event == "Cancel":
                finger(event)
                expect(room.locator(".oc-fly")).to_have_count(0)
                assert not moves
            else:
                commit({"play": code})
        back()

        start("duel")
        aim = room.locator(".practice-aim")
        expect(aim).to_be_visible()
        slide(point(aim), point(aim, .2, .33))
        shot("duel")
        finger("End")
        expect(room.locator(".arena-stage")).to_have_attribute("data-turn", "bot", timeout=13000)
        assert not moves
        back()
        browser.close()
        print("Classic touch gestures, previews, cancellation and single legal moves verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""Real touch input on game invitations, inline boards and the surrounding chat."""
import json
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def check(port):
    viewer = register(port, "card_viewer")
    friend = register(port, "card_friend")
    chat = "/messages/card_friend"
    reverse = "/messages/card_viewer"

    def invite(client, kind, **data):
        route = (chat if client is viewer else reverse) + "/" + kind
        code, _, body = client.post_json(route, {
            "action": "invite", "client_message_id": data.get("game", kind), **data})
        assert code == 201, body
        return json.loads(body)["id"]

    assert friend.post_json(reverse, {"body": "Починаємо?"})[0] == 201
    duel = invite(viewer, "duel")
    four = invite(friend, "four")
    tower = invite(viewer, "board", game="tower", options={"quick": True})
    puzzle = invite(friend, "board", game="puzzle", options={"size": 3, "image": "journey"})
    assert viewer.post_json(chat, {"body": "Готово!"})[0] == 201
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", is_mobile=True, has_touch=True, service_workers="block",
                                viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in viewer.cookies.items()])
        errors, reactions = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: reactions.append(request.url)
                if request.method == "POST" and request.url.endswith("/react") else None)
        page.goto(base + chat)
        touch = page.context.new_cdp_session(page)
        sheet = page.locator(".dm-popover[open]")
        dialogs = page.locator("dialog[open]")
        expect(page.locator(".conversation .ob-panel")).to_have_count(2)

        def hold(point):
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
            page.wait_for_timeout(600)
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

        def exercise(mid, target):
            row = page.locator(f"#msg-{mid}")
            node = row.locator(target)
            node.evaluate("n => n.scrollIntoView({block:'center',behavior:'instant'})")
            point, outside = node.evaluate("""n => {
                const r = n.getBoundingClientRect();
                const y = r.top + r.height / 2, x = r.left + r.width / 2;
                const box = n.closest('.bubble').getBoundingClientRect();
                const side = box.left > innerWidth - box.right ? box.left - 3 : box.right + 3;
                if (!n.contains(document.elementFromPoint(x,y)) ||
                    document.elementFromPoint(side,y)?.closest('.bubble')) throw Error('Unexpected hit target');
                return [{x,y},{x:side,y}];
            }""")
            # Pressing next to a card must leave both neighbors alone.
            page.touchscreen.tap(outside["x"], outside["y"])
            expect(dialogs).to_have_count(0)
            hold(outside)
            expect(dialogs).to_have_count(0)
            hold(point)
            expect(sheet.locator(".dm-reactions button").first).to_be_visible()
            expect(dialogs).to_have_count(1)
            sheet.locator(".dm-reactions button").first.tap()
            expect(sheet).to_have_count(0)
            expect(row.locator(".reaction-chip")).to_have_count(1)
            assert reactions[-1].endswith(f"/{mid}/react"), reactions
            return node

        exercise(duel, ".duel-card strong").tap()
        expect(page.locator(".duel-offer")).to_be_visible()
        page.locator(".duel-dismiss").tap()
        exercise(four, ".four-mini").tap()
        page.locator(".four-column").first.tap()
        expect(page.locator(".four-card")).to_have_attribute("data-revision", "1")
        page.locator(".four-dismiss").tap()
        page.set_viewport_size({"width": 320, "height": 640})
        exercise(tower, ".arena-card .arena-copy").tap()
        expect(page.locator(".arena-room")).to_have_attribute("data-game", "tower")
        page.locator(".arena-back").tap()
        fold = exercise(puzzle, ".ob-fold")
        fold.tap()
        expect(fold).to_have_attribute("aria-expanded", "false")
        fold.tap()
        panel = page.locator(f"#msg-{puzzle} .ob-panel")
        panel.locator(".ob-preview").tap()
        expect(panel.locator(".ob-show")).to_have_count(1)
        panel.locator(".ob-stop").tap()
        panel.locator(".ob-keep").tap()
        expect(panel.locator(".ob-end")).to_have_count(0)
        expect(dialogs).to_have_count(0)
        assert len(reactions) == 4, reactions
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/chat.db", tmp + "/media")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

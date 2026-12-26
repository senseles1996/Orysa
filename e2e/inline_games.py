"""Two narrow touch clients. Only the external YouTube iframe is simulated."""
from pathlib import Path
from shutil import which
import json
import os
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from chat_together import PLAYER


def run(port):
    base = f"http://127.0.0.1:{port}"
    owner, peer = (register(port, name) for name in ("andrii", "mariia"))
    for client, other in ((owner, "mariia"), (peer, "andrii")):
        assert client.post_json(f"/users/{other}/follow")[0] == 200
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        def capture(page, name):
            if os.environ.get("BOARD_SHOTS"):
                page.screenshot(path=os.path.join(os.environ["BOARD_SHOTS"], name+".png"))

        def chat(client, other, w, h):
            page = browser.new_page(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True,
                                    locale="uk-UA", service_workers="block", color_scheme="dark")
            page.set_default_timeout(12000)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            def intercept(route):
                if route.request.url.startswith(base + "/"):
                    route.continue_()
                elif route.request.url.startswith("https://www.youtube-nocookie.com/embed/"):
                    route.fulfill(content_type="text/html", body=PLAYER)
                else:
                    errors.append(route.request.url)
                    route.abort()
            page.route("**/*", intercept)
            page.goto(base + "/messages/" + other)
            return page

        a = chat(owner, "mariia", 320, 680)
        b = chat(peer, "andrii", 390, 844)
        pages = (a,b)
        a.locator(".chat-more").tap()
        a.locator(".chat-tools .together-open").tap()
        expect(a.locator(".pair-grid button")).to_have_count(14)
        # Check actual raster output even with WebGL disabled.
        def rendered(page, selector, count=1):
            page.wait_for_function("""([selector, count]) => {
                const models=[...document.querySelectorAll(selector)];
                return models.length===count && models.every(c=>{
                    if (!c.clientWidth || !c.clientHeight) return false;
                    const data=c.getContext("2d").getImageData(0,0,c.width,c.height).data;
                    return data.some((value,i)=>i%4===3 && value!==0);
                });
            }""", arg=[selector, count])
        rendered(a,".pair-grid .game-miniature",14)
        a.locator(".pair-top button:visible").last.tap()
        draft = "Уже бачу, де твій шматочок!"
        a.locator("#reply-box").fill(draft)
        expect(a.locator(".message-form .pair-gamepad")).to_have_count(0)

        def select(page, activity):
            page.locator(".chat-more").tap()
            page.locator(".together-open:visible").tap()
            expect(page.locator(".pair-grid [data-activity]")).to_have_count(14)
            assert page.locator(".together-hub").evaluate("n=>n.scrollWidth<=n.clientWidth+1")
            if activity == "puzzle":
                page.wait_for_timeout(350)
                capture(page, "menu")
            page.locator(f'[data-activity="{activity}"]').tap()

        def post(page, target, action, kind="board"):
            def match(res):
                return res.request.method=="POST" and res.url.endswith("/"+kind) and res.request.post_data_json["action"]==action
            with page.expect_response(match) as r:
                page.locator(target).first.tap()
            assert r.value.ok, (r.value.status, r.value.text())
            return r.value.json()[kind]

        def synced(game, rev, mid):
            for page in pages:
                sel = f'.conversation #msg-{mid} .ob-panel[data-game="{game}"][data-revision="{rev}"]'
                expect(page.locator(sel)).to_have_count(1, timeout=12000)
                assert page.locator(sel).evaluate("""p => !p.closest('dialog') &&
                    p.scrollWidth <= p.clientWidth+1 && document.documentElement.scrollWidth <= innerWidth"""), game
                assert not errors, errors

        def invite(game):
            select(a,game)
            result = post(a,".ob-start","invite")
            synced(game,0,result["id"])
            return result

        def solve(start):
            s = start
            while s["status"] == "active":
                tiles = s["board"]["tiles"]
                idx = next(i for i,tile in enumerate(tiles) if tile != i)
                current = pages[s["revision"] % 2]
                current.locator(f'.ob-panel[data-status=active] button[data-slot="{idx}"]').tap()
                s = post(current, f'.ob-panel[data-status=active] button[data-slot="{tiles.index(idx)}"]', "move")
                synced("puzzle",s["revision"],s["id"])
            assert s["status"] == "complete" and sum(s["board"]["scores"]) == len(tiles)
            expect(a.locator("#reply-box")).to_have_value(draft)

        select(a,"youtube")
        a.locator(".together-url").fill("https://youtu.be/AbCdE12345_")
        post(a,".together-invite","invite","together")
        post(b,".together-join","join","together")
        post(a,".together-play","play","together")
        players = [p.frame_locator("iframe.together-youtube").locator("body") for p in pages]
        for player in players:
            expect(player).to_have_attribute("data-state","playing")
        initial = [p.get_attribute("data-started") for p in players]
        start = invite("puzzle")
        for page, name in zip(pages, ("narrow","wide")):
            page.wait_for_timeout(450)
            capture(page,name)
            expect(page.locator(".ob-puzzle .ob-solid .ob-face")).to_have_count(9)
            board = page.locator(".ob-puzzle").bounding_box()
            video = page.locator("iframe.together-youtube").bounding_box()
            composer = page.locator("#reply-box").bounding_box()
            assert video["height"] >= 200 and video["y"] >= 0 and video["y"]+video["height"] <= board["y"]+1
            assert board["y"]+board["height"] <= composer["y"] and board["width"] >= 160
        b.locator(".ob-preview").tap()
        expect(b.locator(".ob-show")).to_have_count(1)
        b.locator(".ob-preview").tap()
        # Drag the correct piece home and verify a single synchronized swap.
        b.locator(".ob-fold").tap()
        b.locator(".chat-more").tap()
        b.locator(".chat-tools .together-open").tap()
        expect(b.locator(".ob-resume-btn")).to_have_count(1)
        b.locator('[data-activity="puzzle"]').tap()
        expect(b.locator(".ob-fold")).to_have_attribute("aria-expanded","true")
        idx = start["board"]["tiles"].index(0)
        with b.expect_response(lambda r: r.request.method=="POST" and r.url.endswith("/board")) as result:
            b.locator(f'.ob-tile[data-slot="{idx}"]').drag_to(b.locator('.ob-tile[data-slot="0"]'))
        first = result.value.json()["board"]
        assert first["board"]["tiles"][0] == 0
        synced("puzzle",1,start["id"])
        solve(first)
        for page in pages:
            expect(page.locator(".ob-again")).to_have_css("color","rgb(21, 21, 48)")
        for player,stamp in zip(players,initial):
            expect(player).to_have_attribute("data-state","playing")
            expect(player).to_have_attribute("data-started",stamp)
        print("Puzzle solved by both without restarting either player", flush=True)
        a.locator(".together-end").tap()
        post(a,".together-confirm","end","together")
        select(a,"radio")
        a.locator(".radio-send-link").tap()
        a.locator('[data-station="dusk"]').tap()
        post(a,".together-invite","invite","together")
        post(b,".together-join","join","together")
        post(b,".together-play","play","together")
        for page in pages:
            expect(page.locator(".pair-playing")).to_have_count(1,timeout=12000)
        # Use a real photo already present in this test chat.
        from test_chat_attach import PNG_1PX
        code, _, raw = owner.post_multipart("/messages/mariia/attach", file_field="file", file_bytes=PNG_1PX)
        assert code == 201, raw
        photo = json.loads(raw)["id"]
        expect(a.locator(".mine img.chat-photo")).to_be_visible(timeout=12000)
        select(a,"puzzle")
        a.locator(".ob-sizes button").last.tap()
        a.locator(".ob-images button").last.tap()
        start = post(a,".ob-start","invite")
        assert start["board"]["photo"] == photo and len(start["board"]["tiles"]) == 16
        synced("puzzle",0,start["id"])
        assert owner.post_json(f"/messages/mariia/{photo}/delete",{"scope":"both"})[0] == 200
        for page in pages:
            expect(page.locator(f'.ob-crop[src="/attach/{photo}"]')).to_have_count(0, timeout=12000)
        solve(start)
        for page in pages:
            expect(page.locator(".pair-playing")).to_have_count(1)
        print("Photo puzzle, photo deletion and music continuity verified", flush=True)
        sketch = invite("sketch")
        for rev, page in enumerate([a, b], 1):
            result = post(page,".ob-paper","move")
            synced("sketch",rev,sketch["id"])
            assert len(result["board"]["lines"]) == rev
        rendered(a,".ob-paper")
        a.locator(".ob-angle").tap()
        expect(a.locator(".ob-angle")).to_have_attribute("aria-pressed","true")
        a.locator(".ob-paper").tap()
        capture(a,"relief")
        expect(b.locator(".ob-angle")).to_have_attribute("aria-pressed","false")
        a.locator(".ob-angle").tap()
        synced("sketch",2,sketch["id"])
        print("Two drawing turns synced and tilt stays local", flush=True)
        for game, button in (("fleet",".fleet-cell:enabled"),("race",".adv-options button"),
                            ("detective",".adv-options button"),("durak",".oc-card:enabled"),("deberts",".oc-card:enabled")):
            start = invite(game)
            current = pages[start["board"].get("turn",1)] if game in ("durak","deberts") else b
            target = f'.ob-panel[data-game="{game}"] '
            rendered(current,target+"canvas")
            if os.environ.get("BOARD_SHOTS"):
                current.locator(target.strip()).scroll_into_view_if_needed()
                current.wait_for_timeout(500)
                capture(current,game)
            if game=="race":
                expect(current.locator(target+".adv-route span")).to_have_count(6)
            if game=="detective":
                current.locator(target+"button.adv-clue").tap()
                expect(current.locator(target+".adv-match")).to_have_count(2)
                expect(a.locator(target+".adv-match")).to_have_count(0)
            post(current,target+button,"move")
            synced(game,1,start["id"])
            if game in ("race","detective"):
                post(a,target+button,"move")
                synced(game,2,start["id"])
            a.locator(target+".ob-stop").tap()
            post(a,target+".ob-end","close")
            expect(b.locator(target.strip())).to_have_attribute("data-status","closed",timeout=12000)
            expect(a.locator("#reply-box")).to_have_value(draft)
        assert not errors, errors
        print("Five further games accepted moves and closed on both clients", flush=True)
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

"""Two authenticated mobile players using the real chat, renderer and board API."""
from pathlib import Path
from shutil import which
import json
import os
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    people = ["mariia", "andrii"]
    users = [register(port, name) for name in people]
    for i, client in enumerate(users):
        assert client.post_json("/users/" + people[1-i] + "/follow")[0] == 200
    assert users[1].post_json("/settings/language", {"language": "en"})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        pages, errors = [], []
        streams = [[], []]
        targets = []

        def record_target(payload):
            sample = json.loads(payload)
            if isinstance(sample, list):  # ignore keepalives and the handshake
                targets.append(sample)

        def stream(socket, index):
            if socket.url.endswith("/api/arena"):
                if index == 0:
                    socket.on("framesent", record_target)
                socket.on("framereceived",lambda payload: streams[index].append(json.loads(payload)))
        for i, user in enumerate(users):
            p = browser.new_page(viewport={"width": [390,320][i], "height": [844,600][i]},
                                 has_touch=True, is_mobile=True, service_workers="block",
                                 reduced_motion=["no-preference","reduce"][i])
            p.set_default_timeout(12000)
            p.on("pageerror", lambda error: errors.append(str(error)))
            p.on("websocket", lambda socket, index=i: stream(socket,index))
            p.context.add_cookies([dict(name=k,value=v,url=base) for k,v in user.cookies.items()])
            p.goto(base+"/messages/"+people[1-i])
            pages.append(p)
        a,b = pages

        def capture(p, name):
            if os.environ.get("ARENA_SHOTS"):
                p.screenshot(path=str(Path(os.environ["ARENA_SHOTS"])/(name+".png")))

        def synced(game, revision):
            for p in pages:
                shell=p.locator(f'.arena-room[open][data-game="{game}"]')
                expect(shell).to_have_attribute("data-revision",str(revision),timeout=14000)
                assert shell.evaluate("""d=>d.scrollWidth<=d.clientWidth+1 &&
                    d.scrollHeight<=d.clientHeight+1 && document.documentElement.scrollWidth<=innerWidth"""), game
            assert not errors, errors

        def play(p, button):
            with p.expect_response(lambda r:r.url.endswith("/board") and
                    r.request.method=="POST" and r.request.post_data_json["action"]=="move") as result:
                p.locator(".arena-room "+button).tap()
            assert result.value.ok, result.value.status
            return result.value.json()["board"]

        def connected(page, status):
            expect(page.locator(".arena-room[open]")).to_have_attribute("data-connection", status)

        def live_round(game):
            for p in pages:
                connected(p, "live")
                expect(p.locator(".arena-stage .live-court canvas")).to_be_visible()
                expect(p.locator(".rally-hit,.rally-style")).to_have_count(0)
            court = a.locator(".live-court").bounding_box()
            touch = a.context.new_cdp_session(a)
            targets.clear()
            # No motion leaks to the server during preview or on cancellation.
            touch.send("Input.dispatchTouchEvent", dict(type="touchStart", touchPoints=[
                dict(id=11, x=court["x"]+court["width"]*.25, y=court["y"]+court["height"]*.76)]))
            a.wait_for_timeout(75)
            touch.send("Input.dispatchTouchEvent", dict(type="touchCancel", touchPoints=[]))
            a.wait_for_timeout(60)
            assert not targets, targets
            # A single tap chooses an absolute spot. A flick produces one
            # additional destination regardless of how many samples it contains.
            a.touchscreen.tap(court["x"]+court["width"]*.58, court["y"]+court["height"]*.78)
            a.wait_for_timeout(170)
            assert len(targets)==1 and 0 < targets[0][0] < 1 and 0 <= targets[0][1] <= 1, targets
            for i in range(8):
                x = court["x"]+court["width"]*(.50+.032*i)
                y = court["y"]+court["height"]*(.81-.017*i)
                touch.send("Input.dispatchTouchEvent",dict(type="touchMove" if i else "touchStart",
                           touchPoints=[dict(id=11,x=x,y=y)]))
            touch.send("Input.dispatchTouchEvent",dict(type="touchEnd",touchPoints=[]))
            touch.detach()
            b.locator(".live-court").focus()
            b.keyboard.down("ArrowRight")
            b.wait_for_timeout(260)
            b.keyboard.up("ArrowRight")
            a.wait_for_timeout(280)
            assert len(targets)==2 and targets[1][0] > targets[0][0], targets
            # Both clients receive one shared court. "Right" is opposite
            # world X for the player at the far end.
            for snapshots in streams:
                body = snapshots[-1]["frame"]
                assert body["tick"] > 0 and body["game"] == game
                assert body["players"][0]["x"] > .25 and body["players"][1]["x"] < -.25, body
            # Sliding the bat itself is continuous and does not wait for
            # finger-up. Start on its projected centre, clear of either edge.
            import math
            w,h = court["width"],court["height"]
            angle = min(math.asin(max(0.,min(1.,(7.48*h/w-1.45)/12))),
                        math.radians(65 if game=="hockey" else 54))
            angle = max(angle,math.radians(27))
            k = min(w/7.48,h/(12*math.sin(angle)+2.6*math.cos(angle)+.4))
            height = .31 if game=="hockey" else .87
            dy = k*(math.sin(angle)*4.08-math.cos(angle)*height)
            y = court["y"]+.46*h+dy/(1-.215*dy/h)
            x = court["x"]+.5*w
            a.touchscreen.tap(x,y)
            a.wait_for_timeout(260)
            targets.clear()
            drag=a.context.new_cdp_session(a)
            for off in (0.,-.11,-.19):
                drag.send("Input.dispatchTouchEvent", dict(
                    type="touchMove" if off else "touchStart",
                    touchPoints=[dict(id=15,x=x+w*off,y=y)]))
                a.wait_for_timeout(110)
            assert len(targets)>=2 and targets[-1][0]<targets[0][0]<0, targets
            assert streams[0][-1]["frame"]["players"][0]["x"]<-.35
            n=len(targets)
            drag.send("Input.dispatchTouchEvent", dict(type="touchEnd", touchPoints=[]))
            a.wait_for_timeout(100)
            assert len(targets)==n, targets
            drag.detach()
            b.locator(".arena-back").tap()
            connected(a,"waiting")
            paused = streams[0][-1]["frame"]
            a.wait_for_timeout(350)
            assert streams[0][-1]["frame"] == paused
            b.locator('.ob-panel[data-game="'+game+'"] .ob-open').tap()
            for p in pages:
                connected(p,"live")
            resumed = streams[0][-1]["frame"]
            assert resumed["countdown"] > 0 and resumed["tick"] >= paused["tick"]
            assert resumed["scores"] == paused["scores"]
            # Saves are emitted on point boundaries, never for paddle motion.
            synced(game,sum(paused["scores"]))
            print(game,"touch, keyboard, two live streams and reconnect OK",flush=True)

        draft = "До наступної партії!"
        a.locator("#reply-box").fill(draft)
        for game, button in (("tennis",None), ("hockey",None), ("pool",".pool-shoot"),
                             ("penalty",".op-confirm"), ("tower",".tw-drop")):
            a.locator(".chat-more").tap()
            a.locator(".together-open:visible").tap()
            expect(a.locator(".pair-grid .game-miniature")).to_have_count(14)
            a.locator('[data-activity="'+game+'"]').tap()
            a.locator(".ob-start").tap()
            if not button:
                connected(a,"waiting")
            b.locator('.ob-panel[data-game="'+game+'"] .ob-open').tap()
            synced(game,0)
            a.locator(".arena-help").tap()
            expect(a.locator(".arena-instructions")).to_be_visible()
            a.locator(".arena-help").tap()
            b.locator(".arena-audio").tap()
            expect(b.locator(".arena-audio")).to_have_attribute("aria-pressed","true")
            for size in ({"width":690,"height":320},{"width":320,"height":600}):
                b.set_viewport_size(size)
                b.wait_for_timeout(235)
                assert b.locator(".arena-stage").evaluate("""s=>{
                  const r=s.getBoundingClientRect();
                  return r.left>=-1 && r.top>=0 && r.bottom<=innerHeight+1 &&
                    s.scrollWidth<=s.clientWidth+1 && s.scrollHeight<=s.clientHeight+1 &&
                    [...s.querySelectorAll('canvas')].some(c=>c.width>0&&c.height>0&&c.clientWidth>60)
                }"""),(game,size)
                if not button:
                    assert b.locator(".live-court canvas").evaluate(
                        "c=>Math.abs(c.width/c.height-c.clientWidth/c.clientHeight)<.01"), (game,size)
                capture(b,game+str(size["width"]))
            if not button:
                live_round(game)
            else:
                result = play(b,button)
                synced(game,1)
                assert result["revision"] == 1
                if game=="penalty":
                    assert result["board"]["last"] is None
                    assert play(a,button)["board"]["last"]
                elif game=="tower":
                    assert result["board"]["parallel"] and result["board"]["count"] == 1
                    play(a,button)
                else:
                    assert result["board"]["turn"]==0
                    play(a,button)
                synced(game,2)
            for p in pages:
                p.locator(".arena-back").tap()
                expect(p.locator(".arena-stage")).to_have_count(0)
            expect(a.locator("#reply-box")).to_have_value(draft)
            print(game,"rotation, return and draft OK",flush=True)
        b.reload()
        b.locator(".chat-more").tap()
        b.locator(".chat-tools .together-open").tap()
        b.locator('[data-activity=tower]').tap()
        expect(b.locator(".arena-room")).to_have_attribute("data-revision","2")
        b.evaluate("document.dispatchEvent(new Event('orysa:chat-locked'))")
        expect(b.locator(".arena-room,.ob-panel,.together-hub")).to_have_count(0)
        assert not errors,errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"),str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

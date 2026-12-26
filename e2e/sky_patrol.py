"""Verify solo play, cancellation, sealed volleys and a shared replay with real touch."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    people = ["skyone", "skytwo"]
    clients = [register(port, name) for name in people]
    for i, user in enumerate(clients):
        assert user.post_json("/users/" + people[1-i] + "/follow")[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        pages, errors = [], []
        for i, user in enumerate(clients):
            page = browser.new_page(viewport=dict(width=390 if not i else 320, height=844 if not i else 620),
                                    is_mobile=True, has_touch=True, service_workers="block")
            page.context.add_cookies([dict(name=k, value=v, url=base) for k,v in user.cookies.items()])
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.set_default_timeout(8500)
            pages.append(page)
        a,b = pages

        def grab(page, name):
            if os.getenv("ARENA_SHOTS"):
                page.screenshot(path=os.path.join(os.environ["ARENA_SHOTS"],name+".png"))

        def swipe(page, cancel=False, quick=False):
            field = page.locator(".sky-field")
            r = field.bounding_box()
            assert r["height"] > 70 and r["width"] > 200
            touch = page.context.new_cdp_session(page)
            samples=1 if quick else 5
            for n in range(samples+1):
                i=5*n/samples
                dx = .19+i*.048
                p = dict(x=r["x"]+r["width"]*(dx if page==a else 1-dx),y=r["y"]+r["height"]*.63-i*9, id=5)
                touch.send("Input.dispatchTouchEvent",dict(type="touchMove" if i else "touchStart",touchPoints=[p]))
            if cancel:
                grab(page,"sky-aim")
            elif not quick:
                page.wait_for_timeout(260)
            touch.send("Input.dispatchTouchEvent",dict(type="touchCancel" if cancel else "touchEnd",touchPoints=[]))
            touch.detach()

        a.goto(base+"/play")
        grab(a,"hall")
        a.locator("[data-cat-play=sky]").tap()
        a.locator(".ob-solo").tap()
        expect(a.locator(".sky-fire")).to_be_enabled()
        a.locator(".sky-choice").nth(1).tap()
        a.locator(".sky-switch").tap()
        swipe(a,True)
        expect(a.locator(".arena-room")).to_have_attribute("data-revision","0")
        swipe(a)
        expect(a.locator(".arena-room")).to_have_attribute("data-revision","0")
        a.locator(".sky-more").last.tap()
        power = int(a.locator(".sky-power").inner_text().strip("%"))
        expect(a.locator(".sky-fire")).to_be_enabled()
        with a.expect_response(lambda r:r.url.endswith("/play") and r.request.method=="POST") as res:
            a.locator(".sky-fire").tap()
        assert res.value.request.post_data_json["move"]["power"] == power
        data=res.value.json()["board"]["board"]
        assert len(data["last"]["flights"])==2 and data["last"]["flights"][0]["kind"]==1
        expect(a.locator(".sky-repeat")).to_be_enabled(timeout=6000)
        grab(a,"sky-after")
        a.locator(".sky-repeat").tap()
        a.set_viewport_size(dict(width=708,height=320))
        a.wait_for_timeout(260)
        grab(a,"sky-replay")
        expect(a.locator(".sky-fire")).to_be_enabled(timeout=6000)
        # A deliberate flick must also work without the confirmation button.
        with a.expect_response(lambda r:r.url.endswith("/play") and r.request.method=="POST") as flick:
            swipe(a,quick=True)
        assert flick.value.ok
        expect(a.locator(".arena-room")).to_have_attribute("data-revision","2")
        a.locator(".arena-back").tap()
        a.set_viewport_size(dict(width=390,height=844))
        for i,p in enumerate(pages):
            p.goto(base+"/messages/"+people[1-i])
        a.locator(".chat-more").tap()
        a.locator(".chat-tools .together-open").tap()
        grab(a,"sky-chat")
        a.locator("[data-cat-play=sky]").tap()
        a.locator(".ob-start").tap()
        b.locator(".ob-panel[data-game=sky] .ob-open").tap()
        b.locator(".sky-choice").nth(2).tap()
        a.locator(".sky-field").tap(position=dict(x=240,y=100))
        a.locator(".sky-more").first.tap()
        a.locator(".sky-power").tap()
        expect(a.locator(".arena-room")).to_have_attribute("data-revision","0")
        a.locator(".sky-fire").tap()
        for p in pages:
            expect(p.locator(".arena-room")).to_have_attribute("data-revision","1",timeout=14000)
        expect(b.locator(".sky-choice").nth(2)).to_have_attribute("aria-pressed","true")
        expect(a.locator(".sky-fire")).to_be_disabled()
        with b.expect_response(lambda r:r.url.endswith("/board") and r.request.post_data_json.get("action")=="move") as res:
            b.locator(".sky-field").tap(position=dict(x=90,y=130))
            b.locator(".sky-less").first.tap()
            b.locator(".sky-fire").tap()
        assert res.value.ok
        assert res.value.json()["board"]["board"]["last"]["flights"][1]["kind"]==2
        for p in pages:
            expect(p.locator(".arena-room")).to_have_attribute("data-revision","2",timeout=14000)
            expect(p.locator(".sky-fire")).to_be_enabled(timeout=6000)
            assert p.locator(".arena-room").evaluate("d=>d.scrollWidth<=d.clientWidth+1&&d.scrollHeight<=d.clientHeight+1")
        assert a.locator(".arena-score").inner_text().split()==b.locator(".arena-score").inner_text().split()[::-1]
        assert not errors,errors
        print("Sky Patrol solo and two players, touch, cancellation, rotate and sealed choices OK")
        browser.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"),str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

"""Real touch on the 3D table and crane, no joystick or controls required."""
import math
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    client = register(port, "touchsports")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        page = browser.new_page(viewport=dict(width=390, height=844),is_mobile=True,has_touch=True)
        page.set_default_timeout(8000)
        errors, moves = [], []
        page.on("pageerror", lambda err:errors.append(str(err)))
        page.context.add_cookies([dict(name=k, value=v, url=base) for k,v in client.cookies.items()])
        page.goto(base+"/play")
        page.on("request", lambda r:moves.append(r.post_data_json["move"])
                if r.url.endswith("/play") and r.method=="POST" and r.post_data_json["action"]=="solo-move" else None)
        touch=page.context.new_cdp_session(page)

        def drag(game, cancel=False, return_to_ball=False):
            r=page.locator(".pool-canvas" if game=="pool" else ".tw-frame").bounding_box()
            if game=="pool":
                # Home z=315. Project from the physical table plane, including
                # the camera elevation and the position of the cue ball centre.
                width,height=page.locator(".pool-canvas").evaluate("c=>[c.width/2,c.height/2]")
                wide = width > height
                lift = 9.4*math.cos(math.radians(70))
                x,y = ((.5-105/width,.5-lift/height) if wide else
                       (.5,.5+(105*math.sin(math.radians(70))-lift)/height))
                dx,dy = (-.13,0) if wide else (0,.14)
            else:
                x,y,dx,dy=.46,.37,.145,.03
            for index,i in enumerate([0,.25,.5,1]+([.35,0] if return_to_ball else [])):
                p = dict(x=r["x"]+r["width"]*(x+i*dx), y=r["y"]+r["height"]*(y+i*dy), id=7)
                touch.send("Input.dispatchTouchEvent",dict(type="touchStart" if not index
                           else "touchMove",touchPoints=[p]))
            touch.send("Input.dispatchTouchEvent",dict(type="touchCancel" if cancel else "touchEnd",touchPoints=[]))

        for game in ("pool","tower"):
            for size in [(390,844),(700,350)]:
                moves.clear()
                page.set_viewport_size(dict(width=size[0],height=size[1]))
                page.locator(f'[data-activity="{game}"]').tap()
                page.locator(".ob-solo").tap()
                expect(page.locator(".arena-room")).to_be_visible()
                page.wait_for_timeout(240)
                drag(game,True)
                if game=="pool":
                    drag(game,return_to_ball=True)
                assert not moves
                drag(game)
                expect(page.locator(".arena-room")).to_have_attribute("data-revision","1")
                assert len(moves)==1,moves
                if game=="pool":
                    assert (moves[0]["angle"]<10 or moves[0]["angle"]>3590) and 55<moves[0]["power"]<=100,moves
                else:
                    assert 45<=moves[0]["nudge"]<=75,moves
                print(game,size,moves,flush=True)
                page.locator(".arena-back").tap()
                expect(page.locator(".arena-room")).to_be_hidden()
        assert not errors,errors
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

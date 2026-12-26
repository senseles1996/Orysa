"""Miso's flight on touch and keyboard. Run with PYTHONPATH=e2e."""
import json
import math
import os
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def run(port):
    person = register(port, "adventure")
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                is_mobile=True, service_workers="block")
        page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in person.cookies.items()])
        errors, requests = [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: requests.append(urlsplit(req.url).path)
                if req.method == "POST" else None)
        page.set_default_timeout(5200)
        page.goto(base+"/play")
        page.locator('[data-cat-play="catapult"]').tap()
        arena = page.locator("dialog.arena-room")
        stage = arena.locator(".arena-stage")
        canvas = stage.locator(".mflight-canvas")
        expect(arena).to_have_attribute("data-game", "catapult")
        expect(stage).to_have_attribute("data-level", "1")

        def capture(tag):
            if os.environ.get("FLIGHT_SHOTS"):
                page.screenshot(path=Path(os.environ["FLIGHT_SHOTS"])/(tag+".png"))

        def resize(w, h, tag):
            page.set_viewport_size(dict(width=w, height=h))
            page.wait_for_timeout(160)
            assert stage.evaluate("""s=>s.scrollHeight<=s.clientHeight+1 &&
                s.scrollWidth<=s.clientWidth+1 && s.getBoundingClientRect().bottom<=innerHeight+1""")
            capture(tag)

        resize(390, 844, "flight-portrait")
        resize(690, 320, "flight-land")
        resize(320, 568, "flight-small")
        arena.evaluate("""m=>{m.classList.add("arena-with-video");
           m.querySelector(".arena-film").hidden=false;}""")
        resize(320, 568, "flight-video")
        resize(690, 320, "flight-video-land")
        arena.evaluate("""m=>{m.classList.remove("arena-with-video");
           m.querySelector(".arena-film").hidden=true;}""")
        resize(390, 844, "flight-ready")
        stage.locator(".mflight-map").tap()
        expect(stage.locator(".mflight-level")).to_have_count(60)
        expect(stage.locator(".mflight-level:disabled")).to_have_count(59)
        capture("flight-map")
        stage.locator(".mflight-primary").tap()
        # All campaign shots must be selectable with the actual dial width.
        # Quantize tap locations to whole pixels as on a narrow display, then
        # trim any remaining error with the step buttons. No simulator writes.
        resize(320,568,"flight-short")
        solutions = json.loads((Path(__file__).with_suffix(".cjs")).read_text()
                               .split("const solutions=",1)[1].split(";",1)[0])
        assert len(solutions) == 60
        settings = set((angle,speed) for level in solutions for speed,angle,*_ in level)
        for name, low, high, choices, ratio in [
            ("angle", -23, 142, sorted({a for a,_ in settings}), 1.8/math.pi),
            ("speed", 68, 574, sorted({v for _,v in settings}), 100/574),
        ]:
            shown = stage.locator(".mflight-"+name).evaluate("""(dial, {low,high,choices}) => {
                const box = dial.getBoundingClientRect();
                return choices.map(target=>{
                    const clientX = Math.round(box.left+box.width*(target-low)/(high-low));
                    dial.dispatchEvent(new MouseEvent('click',{detail:1,clientX}));
                    const value = Math.round(low+(high-low)*(clientX-box.left)/box.width);
                    const trim = dial.parentElement.querySelector(target<value?'.mflight-less':'.mflight-more');
                    for(let i=0;i<Math.abs(target-value);i++)trim.click();
                    return parseFloat(dial.textContent.split(' ').at(-1));
                });
            }""",dict(low=low, high=high, choices=choices))
            assert all(abs(actual-target*ratio)<.051 for actual,target in zip(shown, choices))
        expect(stage).to_have_attribute("data-shots", "0")
        stage.locator(".mflight-reset").tap()
        resize(390,844,"flight-tap-ready")
        arena.locator(".arena-audio").tap()
        expect(arena.locator(".arena-audio")).to_have_attribute("aria-pressed", "true")
        client = page.context.new_cdp_session(page)
        box = canvas.bounding_box()

        def touch(event, dx=0, dy=0):
            x = box["x"] + box["width"] * .4 + dx
            y = box["y"] + box["height"] * .5 + dy
            points = [] if event in ("touchCancel", "touchEnd") else [{"x": x, "y": y}]
            client.send("Input.dispatchTouchEvent", {"type": event, "touchPoints": points})

        touch("touchStart")
        touch("touchMove", -40, 31)
        expect(stage).to_have_attribute("data-phase", "aim")
        touch("touchCancel")
        expect(stage).to_have_attribute("data-shots", "0")
        touch("touchStart")
        touch("touchMove", -box["width"] * .121, box["width"] * .050)
        expect(stage).to_have_attribute("data-phase", "aim")
        capture("flight-aim")
        touch("touchEnd")
        expect(stage).to_have_attribute("data-shots", "1")
        expect(stage.locator(".mflight-stars")).to_have_text("★★★")
        capture("flight-result")
        stage.locator(".mflight-replay").first.tap()
        # Only separated taps from this point through the complete first level.
        lamp=dict(x=box["width"]*516/720,y=box["height"]*.72+(363-380*.72)*box["width"]/720)
        canvas.tap(position=lamp)
        expect(stage).to_have_attribute("data-phase", "aim")
        angle = stage.locator(".mflight-angle").inner_text()
        stage.locator(".mflight-more").first.tap()
        assert stage.locator(".mflight-angle").inner_text()!=angle
        stage.locator(".mflight-less").first.tap()
        stage.locator(".mflight-more").last.tap()
        expect(stage.locator(".mflight-angle")).to_have_text(angle)
        touch("touchStart")
        touch("touchMove",-40,31)
        touch("touchCancel")
        expect(stage.locator(".mflight-angle")).to_have_text(angle)
        expect(stage).to_have_attribute("data-shots","0")
        capture("flight-tap-aim")
        stage.locator(".mflight-fly").tap()
        expect(stage).to_have_attribute("data-shots","1")
        expect(stage.locator(".mflight-stars")).to_have_text("★★★")
        capture("flight-tap-result")
        stage.locator(".mflight-primary").tap()
        expect(stage).to_have_attribute("data-level", "2")
        arena.locator(".arena-back").tap()
        page.reload()
        page.locator('[data-cat-play="catapult"]').tap()
        expect(stage).to_have_attribute("data-level", "2")
        stage.locator(".mflight-choice").nth(1).tap()
        canvas.press("ArrowUp")
        canvas.press("Space")
        expect(stage).to_have_attribute("data-phase", "flight")
        touch("touchStart")
        # A mid-air skill applies immediately, before the release, only once.
        expect(stage.locator(".mflight-ready")).to_have_count(0)
        touch("touchEnd")
        expect(stage).to_have_attribute("data-shots","1")
        stage.locator(".mflight-reset").tap()
        expect(stage).to_have_attribute("data-shots", "0")
        stage.locator(".mflight-choice").nth(2).tap()
        canvas.press("Space")
        stage.locator(".mflight-ready").tap()
        arena.locator(".arena-back").tap()
        expect(stage).to_have_count(0)
        assert not requests, requests
        assert not errors, errors
        browser.close()
        print("Miso in Flight: tap-only win, all campaign angle/power settings, flick, keyboard, skills, stars, rotation and video slot OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

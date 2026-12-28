"""Private radio on mobile with real audio decoding and no external traffic."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app

STREAM = "https://radio.midnightradio.cloud/listen/midnight-radio/radio.mp3"
STATION = {"name": "Radio <b>Test</b>", "country": "UA", "tags": "rock",
           "id": "01234567-89ab-cdef-0123-456789abcdef"}


def run(port):
    base = f"http://127.0.0.1:{port}"
    a, b = [register(port, name) for name in ("radio_owner", "radio_friend")]
    assert b.post_json("/messages/radio_owner", {"body": "Привіт!"})[0] == 201
    audio = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i",
                                     "sine=frequency=220:duration=60","-f","mp3","pipe:1"])
    requests, errors = [], []
    deny = False

    def intercept(route):
        url = route.request.url
        if url.startswith(base + "/"):
            return route.continue_()
        if url != STREAM:
            errors.append("Unexpected request")
            return route.abort()
        requests.append(route.request.headers)
        if deny:
            return route.abort()
        return route.fulfill(content_type="audio/mpeg",body=audio)

    with sync_playwright() as pw, patch("radio_directory.directory") as directory, \
            patch("radio_directory.now_playing",return_value={"title":"Night walk"}) as now:
        directory.return_value = {"stations":[STATION],"stale":False}
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":390,"height":844}, has_touch=True, device_scale_factor=3,color_scheme="dark",
                                is_mobile=True, locale="uk-UA", service_workers="block", reduced_motion="no-preference")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in a.cookies.items()])
        page.context.route("**/*", intercept)
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_default_timeout(10000)
        page.goto(base + "/")
        mini = page.locator(".radio-mini")
        sheet = page.locator(".radio-sheet")
        close = sheet.locator(".radio-titlebar button").last
        play = sheet.locator(".radio-toggle")
        page.locator(".radio-launch").tap()
        expect(sheet).to_be_visible()
        assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth+1")
        assert not requests and not now.called and not directory.called
        Path('review').mkdir(exist_ok=True)
        eq=sheet.locator(".radio-eq")
        sheet.locator('.radio-star[data-id="hitua"]').tap()
        expect(sheet.locator('.radio-star[data-id="hitua"]')).to_have_attribute("aria-pressed","true")
        play.tap()
        expect(mini).to_have_attribute("data-state","playing")
        def capture(name):
            page.wait_for_timeout(450)
            page.screenshot(path="review/"+name+".png",scale="css")
        eq.evaluate('e=>e.scrollIntoView({block:"center"})')
        capture('Classic')
        page.evaluate("window.firstAudio=document.querySelector('.radio-audio')")
        for i,offset in enumerate([132,-132]):
            rect=eq.bounding_box()
            session=page.context.new_cdp_session(page)
            for j in range(13):
                pos={"x":rect["x"]+rect["width"]/2+offset*(.5-j/12),"y":rect["y"]+22}
                session.send("Input.dispatchTouchEvent",{"type":"touchMove" if j else "touchStart","touchPoints":[pos]})
                page.wait_for_timeout(24)
            page.wait_for_timeout(100)
            session.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
            session.detach()
            capture("Swipe"+str(i))
            assert page.evaluate("firstAudio===document.querySelector('.radio-audio') && !firstAudio.paused")
            print(eq.evaluate('e=>[e.scrollLeft,e.clientWidth,e.clientHeight,e.querySelector("[aria-pressed=true]").dataset.eq]'),flush=True)
        eq.locator('[data-eq="wings"]').tap()
        capture("Wings")
        for width in [320,430]:
            page.set_viewport_size({"width":width,"height":760})
            capture(str(width))
            assert eq.evaluate("e=>e.clientHeight<=50")
            assert sheet.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        close.tap()
        page.reload()
        expect(page.locator('.radio-sky')).to_have_attribute("data-eq","wings")
        assert not errors, errors
        browser.close()
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"chat.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

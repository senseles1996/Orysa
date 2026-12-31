"""Private radio on mobile with real audio decoding and no external traffic."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from radio_stations import STATIONS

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
        if url not in (STREAM, STATIONS["hitua"]["stream"]):
            errors.append("Unexpected request")
            return route.abort()
        requests.append(route.request.headers)
        if deny:
            return route.abort()
        return route.fulfill(content_type="audio/mpeg",body=audio)

    with sync_playwright() as pw, patch("radio_directory.directory") as directory, \
            patch("radio_directory.now_playing",return_value={"title":"Night walk"}) as now:
        directory.return_value = {"stations":[
            dict(STATION, station="https://untrusted.example/invalid"),
            dict(STATION, id="11234567-89ab-cdef-0123-456789abcdef", name="Хіт", station="hitua", tags="pop"),
            dict(STATION, id="21234567-89ab-cdef-0123-456789abcdef", name="Хіт HD", station="hitua", tags="pop"),
            dict(STATION, id="31234567-89ab-cdef-0123-456789abcdef", name="Midnight", station="midnight", tags="house"),
        ],"stale":False}
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
        page = browser.new_page(viewport={"width":320,"height":660}, has_touch=True,
                                is_mobile=True, locale="uk-UA", service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in a.cookies.items()])
        page.context.route("**/*", intercept)
        page.add_init_script("""if(!localStorage.getItem('orysa:eq:/profile/radio_owner'))
            localStorage.setItem('orysa:eq:/profile/radio_owner','bars')""")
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
        eq=sheet.locator(".radio-eq")
        expect(sheet.locator('.radio-moods,[data-sound],[data-eq="bars"]')).to_have_count(0)
        expect(eq.locator('[data-eq="classic"]')).to_have_attribute("aria-pressed","true")
        assert page.evaluate("localStorage.getItem('orysa:eq:/profile/radio_owner')")=="classic"
        heart=sheet.locator('.radio-star[data-id="hitua"]')
        # Read the full station name before starting an external stream.
        expect(heart).to_be_enabled()
        for width in (320, 375, 390):
            page.set_viewport_size({"width": width, "height": 660})
            assert sheet.locator('.radio-pick[data-station="hitua"] strong').evaluate(
                "e => e.clientWidth >= e.scrollWidth - 1 && e.clientHeight >= e.scrollHeight - 1"), width
            assert sheet.locator('.radio-tab').evaluate_all(
                "tabs => tabs.every(t => t.getBoundingClientRect().height >= 44)"), width
        page.set_viewport_size({"width": 320, "height": 660})
        heart.tap()
        expect(heart).to_have_attribute("aria-pressed","true")
        assert not requests and not now.called
        play.tap()
        expect(mini).to_have_attribute("data-state","playing")
        expect(sheet.locator(".radio-track")).to_have_text("Night walk")
        page.wait_for_function("() => document.querySelector('.radio-audio').currentTime > .1")
        sky=page.locator(".radio-sky")
        eq.evaluate('e=>e.scrollIntoView({block:"center"})')
        assert eq.evaluate("e=>e.scrollWidth>e.clientWidth && e.clientHeight<=50")
        page.evaluate("window.firstAudio=document.querySelector('.radio-audio')")
        rect=eq.bounding_box()
        touch=page.context.new_cdp_session(page)
        for i in range(13):
            point={"x":rect["x"]+rect["width"]*.8-10*i,"y":rect["y"]+22}
            touch.send("Input.dispatchTouchEvent",{"type":"touchMove" if i else "touchStart","touchPoints":[point]})
            page.wait_for_timeout(20)
        touch.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
        touch.detach()
        expect(sky).not_to_have_attribute("data-eq","classic")
        expect(sheet.locator(".radio-track")).to_have_text("Night walk")
        assert page.evaluate("firstAudio===document.querySelector('.radio-audio') && !firstAudio.paused")
        eq.locator('[aria-pressed="true"]').press("Home")
        expect(sky).to_have_attribute("data-eq","dots")
        eq.locator('[aria-pressed="true"]').press("ArrowRight")
        expect(sky).to_have_attribute("data-eq","thread")
        for style in ("thread","classic","dots","silk","aurora","infinity","spectrum","wings"):
            eq.locator('[data-eq="'+style+'"]').tap()
            expect(sky).to_have_attribute("data-eq",style)
            expect(eq.locator('[aria-pressed="true"]')).to_have_attribute("data-eq",style)
            assert eq.evaluate("""e=>{
                const r=e.getBoundingClientRect(),b=e.querySelector('[aria-pressed=true]').getBoundingClientRect();
                return Math.abs(r.left+r.right-b.left-b.right)<4 && e.clientHeight<=50;
            }""")
            assert sheet.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
            if style!="classic":
                expect(sky).to_have_css("height","12px")
            expect(page.locator(".radio-audio")).to_have_count(1)
        sheet.locator(".radio-browse").tap()
        results=page.locator(".radio-results")
        expect(results.locator(".radio-row")).to_have_count(3)
        expect(results.locator("a")).to_have_count(0)
        expect(page.locator(".radio-results b")).to_have_count(0)
        bookmark=results.locator('.radio-star[data-kind="bookmark"]')
        expect(bookmark.locator("..")).to_contain_text("ефір недоступний")
        before=len(requests)
        bookmark.locator("..").locator(".radio-row").tap()
        expect(bookmark).to_have_attribute("aria-pressed","true")
        assert len(requests)==before and len(page.context.pages)==1
        expect(mini).to_have_attribute("data-state","playing")
        query = page.locator(".radio-search")
        query.fill("jazz")
        expect(results.locator(".radio-row")).to_have_count(0)
        query.fill("rock")
        expect(results.locator(".radio-row")).to_have_count(1)
        query.fill("Хіт FM")
        expect(results.locator('.radio-star[data-id="hitua"]')).to_have_count(1)
        query.fill("Radio Black")
        expect(results.locator('.radio-star[data-id="black"]')).to_be_visible()
        assert len(requests)==before
        directory.assert_called_once_with("UA")
        for station in ("hitua","midnight"):
            query.fill("")
            save=results.locator('.radio-star[data-id="'+station+'"]')
            expect(save).to_have_attribute("aria-pressed",str(station=="hitua").lower())
            save.locator("..").locator(".radio-row").tap()
            expect(mini).to_have_attribute("data-state","playing")
            expect(page.locator(".radio-audio")).to_have_attribute("src",STATIONS[station]["stream"])
            expect(sheet.locator('.radio-pick[data-station="'+station+'"]')).to_have_count(1)
            expect(sheet.locator(".radio-lib-list a")).to_have_count(0)
            expect(sheet.locator(".radio-favorite")).to_be_enabled()
            assert len(page.context.pages)==1
            sheet.locator(".radio-browse").tap()
            expect(results.locator(".radio-row")).to_have_count(3)
        directory.return_value = {"stations":[],"stale":True}
        page.locator(".radio-country").select_option("PL")
        expect(page.locator(".radio-retry")).to_be_visible()
        expect(results.locator(".radio-row")).to_have_count(0)
        page.locator(".radio-country").select_option("UA")
        expect(page.locator(".radio-retry")).to_be_visible()
        query.fill("Українські хіти")
        fallback=results.locator('.radio-star[data-id="hitua"]')
        expect(fallback).to_have_attribute("aria-pressed","true")
        fallback.locator("..").locator(".radio-row").tap()
        expect(page.locator(".radio-audio")).to_have_attribute("src",STATIONS["hitua"]["stream"])
        expect(mini).to_have_attribute("data-state","playing")
        close.tap()
        page.set_viewport_size({"width":390, "height":740})
        for selector in ('.bottom-nav a[href="/messages"]','a.dialog[href="/messages/radio_friend"]'):
            with page.expect_navigation():
                page.locator(selector).tap()
            expect(mini).to_have_attribute("data-state","playing")
            expect(page.locator(".radio-audio")).to_have_count(1)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert all("referer" not in headers and "cookie" not in headers for headers in requests)
        page.wait_for_function("() => window.OrysaRadio && document.querySelector('.radio-mini')?.dataset.state === 'playing'")
        expect(sky).to_have_attribute("data-eq","wings")
        page.locator(".chat-radio").tap()
        expect(sheet).to_be_visible()
        sheet.locator('[data-tab="favorites"]').tap()
        expect(sheet.locator('.radio-pick[data-station="hitua"]')).to_have_count(1)
        saved=sheet.locator('.radio-lib-list .radio-star[data-kind="bookmark"]')
        expect(saved).to_have_count(1)
        saved.tap()
        expect(saved).to_have_count(0)
        close.tap()
        page.locator("#reply-box").fill("Моя чернетка")
        page.evaluate('document.dispatchEvent(new Event("orysa:ring"))')
        expect(mini).to_have_attribute("data-state","paused")
        expect(page.locator(".radio-audio")).to_have_count(0)
        deny = True
        page.locator(".radio-mini-toggle").tap()
        expect(mini).to_have_attribute("data-state","error")
        page.locator(".radio-remove").tap()
        expect(mini).to_be_hidden()
        page.locator(".chat-more").tap()
        page.locator(".radio-shortcut").tap()
        deny=False
        play.tap()
        expect(mini).to_have_attribute("data-state","playing")
        close.tap()
        page.locator(".chat-more").tap()
        page.locator(".together-open:visible").tap()
        page.locator("[data-activity=radio]").tap()
        expect(sheet).to_be_visible()
        close.tap()
        expect(page.locator("#reply-box")).to_have_value("Моя чернетка")
        page.evaluate('document.querySelector(".voice-form input[type=file]").dispatchEvent(new Event("recordstart"))')
        expect(mini).to_have_attribute("data-state","paused")
        page.locator(".radio-mini-toggle").tap()
        expect(mini).to_have_attribute("data-state","playing")
        page.evaluate('document.dispatchEvent(new Event("orysa:chat-locked"))')
        expect(mini).to_be_hidden()
        expect(page.locator(".radio-audio")).to_have_count(0)
        assert not errors, errors
        browser.close()
        print("Radio consent, audio, search, navigation, failures, chat, calls and lock verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"chat.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

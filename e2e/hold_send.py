"""Native mobile pointer sequences against the app with synthetic camera and mic."""
import json
import os
from pathlib import Path
from shutil import which
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port,"gesture_a"), register(port,"gesture_b")
    for who, partner in [(a,"gesture_b"), (b,"gesture_a")]:
        who.post_json(f"/users/{partner}/follow",{})
    b.post_json("/messages/gesture_a",{"body":"Ок"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--disable-webgl","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        page = browser.new_page(locale="uk-UA",is_mobile=True,has_touch=True,
            viewport={"width":390,"height":844},service_workers="block")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in a.cookies.items()])
        errors, writes = [], []
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:writes.append(r.url) if r.method=="POST" and r.url.endswith(("/voice","/attach")) else None)
        page.set_default_timeout(7000)
        page.goto(base+"/messages/gesture_b")
        page.evaluate("""() => {
            const dev = navigator.mediaDevices, get = dev.getUserMedia.bind(dev);
            window.streams = [];
            window.pulses = [];
            Object.defineProperty(navigator,"vibrate",{value:ms => pulses.push(ms)});
            const timer = window.setTimeout;
            window.setTimeout = (fn,ms,...rest) => {
                if (ms === window.testLimit) window.hitLimit = fn;
                return timer(fn,ms,...rest);
            };
            dev.getUserMedia = async opts => {
                const stream = await get(opts);
                streams.push(stream);
                if (window.pending) await new Promise(resolve => window.allow = resolve);
                return stream;
            };
        }""")
        touch = page.context.new_cdp_session(page)
        def point(kind, x=None, y=None):
            pts = [] if x is None else [{"x":x,"y":y}]
            touch.send("Input.dispatchTouchEvent",{"type":"touch"+kind,"touchPoints":pts})
        def begin(selector):
            bounds = page.locator(selector).first.bounding_box()
            x,y = bounds["x"]+bounds["width"]/2, bounds["y"]+bounds["height"]/2
            point("Start",x,y)
            return x,y
        def released():
            page.wait_for_function("() => streams.length && streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))")
        mic,video = ".message-form .chat-audio","#circle-record"
        # A second tap on the timestamp of a short message is still a heart.
        x,y = begin(".bubble .chat-options summary")
        point("End")
        page.wait_for_timeout(100)
        point("Start",x,y)
        point("End")
        expect(page.locator(".reaction-chip")).to_have_text("❤️ 1")
        expect(page.locator("dialog[open]")).to_have_count(0)
        for selector, live, endpoint, sent in [
            (mic, "#voice-record[data-recording]", "/voice", ".mine audio"),
            (video, ".note-studio[data-phase=recording]", "/attach", ".mine video.chat-circle-video"),
        ]:
            before = len(writes)
            page.evaluate("window.pending=true; window.allow=null")
            begin(selector)
            page.wait_for_function("() => !!window.allow")
            point("End")
            page.evaluate("window.pending=false; allow()")
            released()
            expect(page.locator("dialog[open]")).to_have_count(0)
            for gesture in ("left","cancel","lock","interrupted","timeout","offline","send"):
                page.evaluate("ms => {window.testLimit = ms; window.hitLimit = null}", 60000 if selector == video else 120000)
                page.evaluate("pulses.length = 0")
                x,y = begin(selector)
                expect(page.locator(live)).to_have_count(1)
                expect(page.locator(".hold-instruction")).to_contain_text("надіслати")
                hint = page.locator(".hold-instruction")
                assert hint.bounding_box()["height"] <= 30
                assert hint.evaluate("h=>getComputedStyle(h).backgroundColor") == "rgba(0, 0, 0, 0)"
                page.wait_for_timeout(1000)
                assert len(writes) == before
                if gesture == "left":
                    point("Move",x-112,y)
                    expect(page.locator(".hold-instruction")).to_contain_text("скасувати")
                    point("End")
                elif gesture == "cancel":
                    point("Cancel")
                elif gesture in ("interrupted","timeout","offline"):
                    if gesture == "offline":
                        page.context.set_offline(True)
                        point("End")
                    elif gesture == "timeout":
                        page.evaluate("hitLimit()")
                    else:
                        page.evaluate("streams.at(-1).getAudioTracks()[0].dispatchEvent(new Event('ended'))")
                    preview = page.locator(".note-studio[data-phase=preview]" if selector == video else ".voice-form audio")
                    send = page.locator(".note-primary" if selector == video else ".voice-form [type=submit]")
                    expect(preview).to_be_visible()
                    expect(page.locator("dialog[data-holding]")).to_have_count(0)
                    if gesture == "offline":
                        expect(send).to_be_disabled()
                        page.context.set_offline(False)
                    else:
                        point("End")
                    expect(send).to_be_enabled()
                    expect(preview).to_be_visible()
                    page.keyboard.press("Escape")
                elif gesture == "lock":
                    point("Move",x,y-110)
                    expect(hint).to_have_attribute("data-mode","lock")
                    assert not page.evaluate("pulses.length")
                    point("End")
                    expect(page.locator("[data-holding]")).to_have_count(0)
                    expect(page.locator(live)).to_be_visible()
                    page.keyboard.press("Escape")
                else:
                    with page.expect_response(lambda r:r.request.method=="POST" and r.url.endswith(endpoint),timeout=18000) as pending:
                        point("End")
                    assert pending.value.status == 201, pending.value.text()
                    expect(page.locator(sent)).to_have_count(1,timeout=12000)
                    before += 1
                released()
                expect(page.locator("dialog[open]")).to_have_count(0)
                assert len(writes) == before, writes
                assert page.evaluate("pulses") == ([9] if gesture in ("lock","send") else []), gesture
        gid = json.loads(a.post_json("/chats", {"title":"Друзі","usernames":"gesture_b"})[2])["id"]
        assert b.post_json(f"/chats/{gid}/messages",{"body":"Гарного дня"})[0] == 201
        page.goto(base+f"/chats/{gid}")
        text = page.locator(".bubble > p").last
        for _ in range(2):
            with page.expect_response(lambda r:r.url.endswith("/react")):
                text.tap()
                text.tap()
            expect(page.locator(".bubble-reactions").last).to_have_text("❤️ 1",timeout=12000)
        assert len(writes)==2 and not errors, (writes,errors)
        touch.detach()
        browser.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"hold.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

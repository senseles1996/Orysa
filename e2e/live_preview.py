"""Launch from an isolated preview. Switch rooms without reusing a camera grant."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from relay_peer import install_peer


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner, viewer, other, third = (register(port, name) for name in
                                  ("lens_owner", "lens_viewer", "lens_other", "lens_third"))
    for user in (third, other):
        assert user.post_json("/live/start", {"title":"Концерт"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        errors = []
        def enter(user):
            page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844}, is_mobile=True,
                                    has_touch=True, service_workers="block", reduced_motion="reduce")
            install_peer(page, False)
            page.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in user.cookies.items()])
            page.on("pageerror",lambda error: errors.append(str(error)))
            page.on("crash",lambda _: errors.append("page crash"))
            page.add_init_script("""window.tracks = [];
                const media = navigator.mediaDevices, get = media.getUserMedia.bind(media);
                media.getUserMedia = async opts => {
                    const stream = await get(opts);
                    tracks.push(...stream.getTracks());
                    return stream;
                };""")
            return page

        a = enter(owner)
        starts = []
        a.on("request",lambda r: starts.append(r.url) if r.url == base+"/live/start" else None)
        a.goto(base + "/live#new-live")
        button = a.locator('#new-live form button[type=button]')
        a.locator("#new-live input[name=title]").fill("Вечір")
        assert not a.evaluate("tracks.length")
        button.tap()
        go = a.locator(".live-preview-start")
        expect(go).to_be_enabled()
        assert not starts and a.evaluate("tracks.every(t => t.kind === 'video')")
        mic = a.locator(".live-mic-check")
        mic.tap()
        expect(mic).to_have_attribute("aria-pressed","true")
        mic.tap()
        assert a.evaluate("tracks.some(t => t.kind === 'audio' && t.readyState === 'ended')")
        a.keyboard.press("Escape")
        a.wait_for_function("tracks.length && tracks.every(t => t.readyState === 'ended')")
        button.tap()
        expect(go).to_be_enabled()
        for w,h in ((320,568),(740,360),(390,844)):
            a.set_viewport_size({"width":w,"height":h})
            go.scroll_into_view_if_needed()
            expect(go).to_be_in_viewport(ratio=1)
        go.tap()
        a.wait_for_url(base+"/live/lens_owner")
        expect(a.locator(".live-video")).to_be_visible(timeout=18000)
        assert len(starts) == 1 and a.evaluate("tracks.length && tracks.every(t => t.kind === 'video')")
        expect(a.locator(".live-sound")).to_have_attribute("aria-pressed","false")
        b = enter(viewer)
        b.goto(base+"/live/lens_owner")
        expect(b.locator(".live-camera")).to_be_visible()
        expect(a.locator(".live-video")).to_be_visible()
        assert b.evaluate("tracks.length === 0")
        touch = b.context.new_cdp_session(b)
        def swipe(dy):
            for ev, y in (("touchStart",275),("touchMove",275+dy//2),("touchMove",275+dy),("touchEnd",0)):
                touch.send("Input.dispatchTouchEvent", {"type":ev,"touchPoints":
                    [{"id":1,"x":188,"y":y}] if y else []})
        b.locator(".broadcast-actions input[name=body]").fill("Не надсилати")
        b.locator(".broadcast-actions input[name=body]").blur()
        swipe(-125)
        b.wait_for_timeout(250)
        assert b.url.endswith("/lens_owner")
        b.locator(".broadcast-actions input[name=body]").fill("")
        b.locator(".broadcast-actions input[name=body]").blur()
        swipe(-125)
        b.wait_for_url(base+"/live/lens_other")
        expect(b.locator(".live-camera")).to_be_visible()
        expect(b.locator(".live-camera")).to_have_attribute("aria-pressed","false")
        b.locator(".live-camera").tap()
        b.locator(".live-watch-swipes input").check()
        b.locator("dialog[open] .btn-primary").tap()
        expect(b.locator(".live-camera")).to_have_attribute("aria-pressed","true")
        swipe(125)
        b.wait_for_url(base+"/live/lens_owner")
        expect(b.locator(".live-camera")).to_be_visible()
        expect(b.locator(".live-camera")).to_have_attribute("aria-pressed","true")
        assert b.evaluate("tracks.length === 0")
        b.reload()
        expect(b.locator(".live-camera")).to_have_attribute("aria-pressed","false")
        a.reload()
        expect(a.locator(".live-camera")).to_have_attribute("aria-pressed","false")
        assert not a.evaluate("tracks.length")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

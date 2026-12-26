"""Two private sessions and stubbed external providers. Never send a real invite."""
from pathlib import Path
from shutil import which
import os
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(server):
    base = f"http://127.0.0.1:{server.server_port}"
    users = [register(server.server_port, name) for name in ("jam_host", "jam_guest")]
    for client, peer in zip(users, ("jam_guest","jam_host")):
        assert client.post_json(f"/users/{peer}/follow", {})[0] == 200
    jam = "https://open.spotify.com/socialsession/ExampleSession01234?si=foobaz"
    apple = "https://music.apple.com/ua/album/example/123456?i=987654&at=tracking"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                    args=["--disable-webgl"])
        a,b = [browser.new_page(viewport={"width":width,"height":690},locale="uk-UA",is_mobile=True,
                                has_touch=True,service_workers="block") for width in (320,390)]
        errors, external = [], []
        def isolate(route):
            url = route.request.url
            if url.startswith(base+"/"):
                return route.continue_()
            external.append(url)
            if url.startswith("https://embed.music.apple.com/"):
                return route.fulfill(content_type="text/html",body="<p>Apple player fixture</p>")
            if url == "https://js-cdn.music.apple.com/musickit/v3/musickit.js":
                return route.fulfill(content_type="application/javascript", body="""
                  window.MusicKit = {configure:async options => {
                    if (options.developerToken !== "fixture.only.test") throw Error();
                    return {authorize(){this.isAuthorized=true},unauthorize(){this.isAuthorized=false},
                      api:{music:async ()=>({data:{results:{songs:{data:[{attributes:{name:"Song",artistName:"Artist",
                         url:"https://music.apple.com/ua/song/example/456"}}]}}}})}};
                  }};
                  document.dispatchEvent(new Event("musickitloaded"));
                """)
            return route.abort()
        for page, client, peer in zip((a,b),users,("jam_guest","jam_host")):
            page.context.route("**/*",isolate)
            page.on("pageerror",lambda err:errors.append(str(err)))
            page.set_default_timeout(9000)
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in client.cookies.items()])
            page.goto(base+"/messages/"+peer)
        def menu():
            a.locator(".attach-plus").tap()
            a.locator(".song-option").tap()
            expect(a.locator(".music-share")).to_be_visible()
        a.locator("#reply-box").fill("Чернетка")
        menu()
        field = a.locator(".music-url")
        send = a.locator(".music-send")
        for bad in ["https://spotify.link.invalid/examplelink","https://spotify.link@invalid.org/examplelink",
                    "https://open.spotify.com/track/examplelink","http://spotify.link/examplelink",
                    "https://open.spotify.com/socialsession/not enough","javascript:alert(1)"]:
            field.fill(bad)
            expect(send).to_be_disabled()
        field.fill(jam)
        send.tap()
        link = b.locator(".music-spotify a")
        expect(link).to_have_attribute("href",jam,timeout=10000)
        expect(link).to_have_attribute("rel","noopener noreferrer")
        expect(a.locator("#reply-box")).to_have_value("Чернетка")
        menu()
        a.locator(".music-choice").last.tap()
        expect(a.locator(".music-find")).to_have_attribute("href","https://music.apple.com/")
        for bad in ["https://music.apple.com.attacker.invalid/ua/song/t/12",
                    "https://music.apple.com/us/album/x/31?i=not-an-id","https://music.apple.com/us/artist/x/32"]:
            field.fill(bad)
            expect(send).to_be_disabled()
        a.locator(".music-choice").first.tap()
        field.evaluate("""(el,text) => {
            const dt = new DataTransfer();
            dt.setData("text/plain","Music "+text);
            el.dispatchEvent(new ClipboardEvent("paste",{clipboardData:dt,bubbles:true,cancelable:true}));
        }""",apple)
        expect(field).to_have_value(apple)
        expect(a.locator(".music-find")).to_have_attribute("href","https://music.apple.com/")
        send.tap()
        expect(b.locator(".music-apple")).to_be_visible(timeout=10000)
        assert not external, external
        b.locator(".music-apple .music-open").tap()
        frame = b.frame_locator(".music-card iframe")
        expect(frame.locator("p")).to_have_text("Apple player fixture")
        for width in (320,390):
            b.set_viewport_size({"width":width,"height":690})
            assert b.locator(".music-card iframe").evaluate("""frame => {
                const outer = frame.closest('.bubble').getBoundingClientRect();
                const rect = frame.getBoundingClientRect();
                return rect.left >= outer.left && rect.right <= outer.right &&
                  rect.width >= 245 && document.documentElement.scrollWidth <= innerWidth;
            }""")
        assert external == ["https://embed.music.apple.com/ua/album/example/123456?i=987654"], external
        b.locator(".music-apple .music-open").tap()
        expect(b.locator("iframe")).to_have_count(0)
        b.locator("#reply-box").fill("https://spotify.link/sampleCode123")
        b.locator(".message-form button[type=submit]").tap()
        expect(a.locator(".music-spotify a").last).to_have_attribute("href","https://spotify.link/sampleCode123")
        b.reload()
        expect(b.locator(".music-card")).to_have_count(3)
        assert len(external) == 1
        a.locator(".apple-guide-open").tap()
        expect(a.locator(".apple-guide a")).to_have_attribute("href",apple.split("&at=")[0])
        a.locator(".apple-guide .music-cancel").tap()
        assert len(external) == 1
        first, second = a.locator(".music-apple"), b.locator(".music-apple")
        first.locator(".apple-duo").tap()
        expect(first).to_have_attribute("data-phase","waiting")
        expect(second).to_have_attribute("data-phase","invite",timeout=8500)
        expect(second.locator("iframe")).to_have_count(0)
        expect(first.locator(".apple-duo")).to_be_disabled()
        second.locator(".apple-duo").tap()
        for card in [first, second]:
            expect(card).to_have_attribute("data-phase","count")
            expect(card.locator("iframe")).to_be_visible()
        expect(first).to_have_attribute("data-phase","now",timeout=7500)
        expect(second).to_have_attribute("data-phase","now",timeout=1200)
        second.locator(".music-open").tap()
        expect(first).to_have_attribute("data-phase","",timeout=8000)
        first.locator(".music-open").tap()
        expect(first.locator(".apple-duo")).to_be_enabled()
        assert users[0].request("GET","/music/apple")[0] == 404
        with patch.dict(os.environ,APPLE_MUSIC_DEVELOPER_TOKEN="fixture.only.test"):
            a.reload()
            menu()
            a.locator(".music-choice").last.tap()
            with a.context.expect_page() as opened:
                a.locator(".music-find").tap()
            picker = opened.value
            picker.set_default_timeout(8000)
            picker.locator("main > button").click()
            expect(picker.locator("main > button")).to_have_text("Від’єднати Apple Music")
            picker.locator("input").fill("example")
            picker.locator("form button").click()
            picker.locator("section button").click()
            expect(field).to_have_value("https://music.apple.com/ua/song/example/456")
            expect(b.locator(".music-card")).to_have_count(3)
            send.tap()
            expect(b.locator(".music-card")).to_have_count(4,timeout=10000)
        orig = a.locator(".music-apple").first
        new = a.locator(".music-apple").last
        orig.locator(".apple-duo").tap()
        expect(orig).to_have_attribute("data-phase","waiting")
        new.locator(".apple-duo").tap()
        expect(orig.locator("iframe")).to_have_count(0)
        expect(orig.locator(".apple-duo")).to_be_enabled()
        expect(new).to_have_attribute("data-phase","waiting")
        expect(b.locator(".music-apple").last).to_have_attribute("data-phase","invite")
        b.reload()
        expect(b.locator(".music-apple").last).to_have_attribute("data-phase","invite")
        expect(b.locator("iframe")).to_have_count(0)
        new.locator(".music-open").tap()
        expect(b.locator(".music-apple").last).to_have_attribute("data-phase","")
        assert not errors,errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,APPLE_MUSIC_DEVELOPER_TOKEN=""):
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server)
        finally:
            server.shutdown()
            server.server_close()

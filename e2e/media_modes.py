from chat_together import PLAYER
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    owner, peer = (register(port, name) for name in ("pair_owner", "pair_guest"))
    for client, other in ((owner, "pair_guest"), (peer, "pair_owner")):
        assert client.post_json(f"/users/{other}/follow")[0] == 200
    errors, requests = [], {"pair_owner": [], "pair_guest": []}
    draft = "Це моя чернетка 🎧"
    video_id = "OrysaTest01"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        import subprocess
        tone = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=220:duration=50","-f","mp3","pipe:1"])
        def chat(user, other, width):
            page = browser.new_page(viewport={"width": width, "height": 680}, has_touch=True,
                                    locale="uk-UA", is_mobile=True, reduced_motion="reduce", service_workers="block")
            page.set_default_timeout(15000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])

            def intercept(route):
                url = route.request.url
                if url.startswith(base + "/"):
                    return route.continue_()
                if url.startswith("https://www.youtube-nocookie.com/embed/"):
                    requests[other].append((url, route.request.headers.get("referer")))
                    return route.fulfill(content_type="text/html", body=PLAYER.replace("<body ",'<body style="background:#23163d" '))
                if route.request.resource_type=="media":
                    return route.fulfill(content_type="audio/mpeg",body=tone)
                errors.append(f"Unexpected external request to {urlsplit(url).netloc}")
                route.abort()

            page.context.route("**/*", intercept)
            page.goto(base + "/messages/" + other)
            return page

        def choose(page, activity, trigger=".chat-more"):
            page.locator(trigger).tap()
            page.locator(".together-open:visible").tap()
            hub = page.locator("dialog.together-hub")
            expect(hub).to_be_visible()
            assert hub.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            hub.locator(f'[data-activity="{activity}"]').tap()

        def submit(page, selector, action, key="together"):
            def matches(response):
                req = response.request
                return (req.method == "POST" and response.url.endswith("/" + key)
                        and req.post_data_json.get("action") == action)

            with page.expect_response(matches) as event:
                page.locator(selector + ":visible").tap()
            res = event.value
            assert res.ok, (action, res.status, res.text())
            return res.json()[key]

        a = chat(owner, "pair_guest", 320)
        b = chat(peer, "pair_owner", 390)
        text = a.locator("#reply-box")
        a.locator(".chat-more").tap()
        a.locator(".radio-shortcut:visible").first.tap()
        a.locator(".radio-toggle").tap()
        a.locator(".radio-titlebar button").last.tap()
        choose(a, "youtube")
        a.locator(".together-url").fill(f"https://youtube.com.invalid/watch?v={video_id}")
        a.locator(".together-invite").tap()
        expect(a.locator(".pair-warning")).not_to_be_empty()
        a.locator(".together-url").fill(f"https://youtu.be/{video_id}?t=43&si=remove-me")
        assert not any(requests.values())
        video = submit(a, ".together-invite", "invite")
        assert video["video"] == video_id and video["position"] == 43000
        expect(b.locator(".together-join:visible")).to_be_visible(timeout=12000)
        assert not requests["pair_owner"]
        assert submit(b, ".together-join", "join")["peerJoined"]
        for page, other in ((a, "pair_guest"), (b, "pair_owner")):
            frame = page.locator("iframe.together-youtube")
            expect(frame).to_be_visible()
            expect(frame.content_frame.locator("body")).to_have_attribute("data-ready", "yes")
            assert frame.evaluate("el=>el.clientHeight>=200 && el.clientWidth>=200")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            [(url, referer)] = requests[other]
            assert referer == base + "/" and "remove-me" not in url
            assert urlsplit(url).path == "/embed/" + video_id
            params = parse_qs(urlsplit(url).query)
            assert params["origin"] == [base] and params["autoplay"] == ["0"] and params["start"] == ["43"]
        Path("review").mkdir(exist_ok=True)
        a.screenshot(path="review/initial.png")
        a.emulate_media(reduced_motion="no-preference")
        cdp = a.context.new_cdp_session(a)
        def check(mode):
            a.wait_for_timeout(380)
            a.screenshot(path=f"review/{mode}.png")
            expect(a.locator(".together-bar")).to_have_attribute("data-view",mode)
            assert a.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert len(requests["pair_guest"]) == 1
        def swipe(x,y):
            r = a.locator(".view-handle").bounding_box()
            cx,cy = r["x"]+r["width"]/2,r["y"]+14
            for event,points in [("touchStart",[dict(x=cx,y=cy)]),("touchMove",[dict(x=cx+x,y=cy+y)]),("touchEnd",[])]:
                cdp.send("Input.dispatchTouchEvent",{"type":event,"touchPoints":points})
        check("mini")
        swipe(55,0)
        a.wait_for_timeout(450)
        a.screenshot(path="review/swapped.png")
        expect(a.locator(".view-swap")).to_be_visible()
        assert a.locator(".radio-mini").bounding_box()["x"] > a.locator(".pair-line").bounding_box()["x"]
        for mode in ("wide","cinema","full"):
            swipe(0,48)
            check(mode)
        a.locator(".view-write").tap()
        a.wait_for_timeout(280)
        a.screenshot(path="review/open.png")
        assert a.locator(".view-write").get_attribute("aria-expanded")=="true"
        expect(text).to_be_in_viewport(ratio=1)
        text.fill("Світлячки!")
        a.screenshot(path="review/write.png")
        a.locator(".message-form button[type=submit]").tap()
        expect(b.locator(".bubble > p",has_text="Світлячки!")).to_be_visible(timeout=10000)
        expect(a.locator(".view-lines")).to_contain_text("Світлячки!")
        a.screenshot(path="review/sent.png")
        text.fill(draft)
        a.locator(".view-write").tap()
        a.wait_for_timeout(280)
        expect(a.locator(".together-bar")).to_have_attribute("data-view","full")
        a.locator(".view-float").tap()
        check("float")
        stage = a.locator(".together-bar .view-stage").bounding_box()
        assert 0 <= stage["x"] and stage["x"] + stage["width"] <= a.viewport_size["width"], stage
        assert 0 <= stage["y"] and stage["y"] + stage["height"] <= a.viewport_size["height"], stage
        grip = a.locator(".view-grip span").bounding_box()
        x,y = grip["x"]+6,grip["y"]+6
        for event,points in [("touchStart",[dict(x=x,y=y)]),("touchMove",[dict(x=x-65,y=y-70)]),("touchEnd",[])]:
            cdp.send("Input.dispatchTouchEvent",{"type":event,"touchPoints":points})
        assert a.locator(".view-grip span").bounding_box()["x"] < grip["x"]-40
        a.locator(".view-return").tap()
        a.wait_for_timeout(300)
        expect(text).to_have_value(draft)
        a.locator(".view-expand").tap()
        check("full")
        a.locator(".view-expand").tap()
        check("mini")
        submit(a, ".together-play", "play")
        for tab in (a,b):
            expect(tab.frame_locator("iframe.together-youtube").locator("body")).to_have_attribute("data-state", "playing", timeout=12000)
        check("cinema")
        swipe(0,-45)
        check("wide")
        assert not errors,errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

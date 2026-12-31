"""Native tap-to-play, sharing and independent clips on a temporary home feed."""
import json
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, root):
    base = f"http://127.0.0.1:{port}"
    account = register(port, "clip_artist")
    source = root / "preview.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=12:duration=14", "-vf",
                    "drawbox=w=iw:h=ih:color=black:t=fill:enable='lt(t,0.6)'", "-c:v", "libvpx",
                    "-threads", "1", str(source)], check=True)
    for i in range(8):
        assert account.post_json("/posts", {"body":f"Текст {i}"})[0] == 201
    for heading in ("Вечір біля моря", "Погляд на гори"):
        code, _, body = account.post_multipart("/posts", fields={"body":heading}, file_field="image",
                                              filename=source.name, file_bytes=source.read_bytes(),
                                              file_type="video/webm")
        assert code == 201
    post = json.loads(body)
    assert account.request("POST", f"/studio/edit/{post['id']}", {
        "csrf_token":account.csrf(), "trim_start":"1", "trim_end":"13", "speed":"1.5"})[0] == 303
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def open_feed(save_data):
            page = browser.new_page(has_touch=True, is_mobile=True, locale="uk-UA",
                                    viewport={"width":320,"height":844},
                                    service_workers="block", reduced_motion="reduce")
            page.set_default_timeout(9000)
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in account.cookies.items()])
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.add_init_script("Object.defineProperty(navigator,'connection',{value:" +
                                 json.dumps({"saveData":save_data,"effectiveType":"4g"}) + "})")
            requests = []
            page.on("request",lambda r: requests.append(r.url))
            page.goto(base+"/?feed=all")
            return page, requests

        follower = register(port, "clip_follower")
        assert follower.post_json("/users/clip_artist/follow", {})[0] == 200
        follow = browser.new_page(has_touch=True, is_mobile=True, service_workers="block",
                                  viewport={"width": 390, "height": 900}, reduced_motion="reduce")
        follow.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in follower.cookies.items()])
        follow.goto(base + "/?feed=following")
        original = follow.locator(".feed-clip video").nth(1)
        original.scroll_into_view_if_needed()
        follow.wait_for_function("""()=>document.querySelectorAll(".feed-clip video")[1]?.poster.startsWith("data:image/jpeg")""")
        # The frame at t=0 is fully black. The automatic preview should show
        # the actual clip without moving the user's playhead.
        assert original.evaluate("""async video => {
            const cover = new Image();
            cover.src = video.poster;
            await cover.decode();
            const ctx = document.createElement("canvas").getContext("2d");
            ctx.drawImage(cover, 0, 0, 8, 8);
            return video.paused && !video.currentTime && !video.played.length &&
              ctx.getImageData(0, 0, 8, 8).data.some((channel, i) => i % 4 !== 3 && channel > 70);
        }""")
        follow.close()

        page, _ = open_feed(False)
        covers = page.locator(".feed-clip")
        first, second = covers.first, covers.nth(1)
        videos = covers.locator("video")
        expect(first.locator(".clip-duration")).to_have_text("0:08")
        expect(second.locator(".clip-duration")).to_have_text("0:14")
        for width, height in ((320,568),(640,320),(390,844)):
            page.set_viewport_size({"width":width,"height":height})
            assert first.evaluate("""f => {
              const play=f.querySelector('.clip-play').getBoundingClientRect();
              const invite=f.querySelector('.clip-together').getBoundingClientRect();
              return play.width>=44 && play.height>=44 && invite.height>=44 && invite.right<=innerWidth &&
                (play.right<=invite.left || invite.bottom<=play.top) &&
                document.documentElement.scrollWidth<=innerWidth;
            }""")
        first.locator(".clip-together").tap()
        expect(page.locator(".wf-title")).to_have_text("Погляд на гори")
        page.locator(".wf-close").tap()
        # Measure once. Resolving a locator and waiting for layout between taps
        # can push a real double tap outside the gesture window on slow runners.
        videos.first.scroll_into_view_if_needed()
        rect = videos.first.bounding_box()
        for _ in range(2):
            page.touchscreen.tap(rect["x"] + 51, rect["y"] + 72)
        expect(page.locator(f"#post-{post['id']} button[data-like]")).to_have_attribute("aria-pressed","true")
        assert videos.first.evaluate("v=>v.paused && !v.currentTime && !v.played.length")
        first.locator(".clip-play").tap()
        page.wait_for_function("""()=>{const v=document.querySelector('.feed-clip video');
            return v.playsInline && v.controls && !v.paused && v.playbackRate===1.5 && v.currentTime>1;}""")
        expect(first.locator(".clip-play")).to_be_hidden()
        second.locator(".clip-play").focus()
        page.keyboard.press("Enter")
        page.wait_for_function("""()=>{const [a,b]=document.querySelectorAll('.feed-clip video');
            return a.paused && !b.paused && b.controls;}""")
        page.evaluate("scrollTo({top:document.body.scrollHeight,behavior:'instant'})")
        page.wait_for_function("()=>[...document.querySelectorAll('.feed-clip video')].every(v=>v.paused)")
        page.close()

        page, requests = open_feed(True)
        expect(page.locator(".clip-play").first).to_be_visible()
        video = page.locator(".feed-clip video").first
        assert video.evaluate("v=>v.preload==='none' && !v.poster && v.paused")
        assert base + post["image_url"] not in requests
        page.locator(".clip-play").first.tap()
        page.wait_for_function("()=>document.querySelector('.feed-clip video').currentTime>1")
        card = page.locator(f"#post-{post['id']}")
        card.locator(".share-menu > summary").tap()
        card.locator(".share-menu-body .clip-together").tap()
        expect(page.locator(".wf-title")).to_have_text("Погляд на гори")
        assert video.evaluate("v=>v.paused")
        # Shared viewing closes the disclosure containing its opener. The
        # visible disclosure summary, not the hidden invite button or page
        # body, is the correct return focus target on both touch and Escape.
        summary = card.locator(".share-menu > summary")
        expect(card.locator(".share-menu")).not_to_have_attribute("open", "")
        page.locator(".wf-close").tap()
        expect(page.locator(".watch-friends")).to_have_count(0)
        expect(summary).to_be_focused()
        page.keyboard.press("Enter")
        invite = card.locator(".share-menu-body .clip-together")
        invite.focus()
        page.keyboard.press("Enter")
        expect(page.locator(".wf-title")).to_have_text("Погляд на гори")
        page.keyboard.press("Escape")
        expect(page.locator(".watch-friends")).to_have_count(0)
        expect(summary).to_be_focused()
        expect(card.locator(".share-menu")).not_to_have_attribute("open", "")
        page.close()

        # The Studio tile and a post may both fit without any scrolling.
        # Supply the same local WebM so the test doesn't require an H.264 decoder.
        page, _ = open_feed(False)
        page.set_viewport_size({"width": 390, "height": 2350})
        page.goto(base + "/?feed=foryou")
        expect(page.locator("main > .orysa-editions, .hero-people")).to_have_count(0)
        page.locator(".fluid-plus").tap()
        page.locator('[data-create="post"]').tap()
        page.locator(".post-idea > summary").tap()
        film = page.locator(".edition-film")
        movie = film.locator("video")
        movie.evaluate("(v, src) => {v.src=src}", post["image_url"])
        clip = page.locator(".feed-clip video").first
        page.locator(".clip-play").first.tap()
        expect(clip).to_have_js_property("paused", False)
        film.locator("button:not(.film-back)").tap()
        expect(movie).to_have_js_property("paused", False)
        expect(clip).to_have_js_property("paused", True)
        clip.evaluate("v => v.play()")
        expect(movie).to_have_js_property("paused", True)
        film.locator(".film-back").tap()
        expect(film.locator("button:not(.film-back)")).to_be_visible()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp+"/app.db", tmp+"/uploads")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, Path(tmp))
        finally:
            server.shutdown()
            server.server_close()

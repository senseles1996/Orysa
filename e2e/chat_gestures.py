"""Exercise real touch gestures on media, text and the reaction sheet."""
from pathlib import Path
from shutil import which
import json
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "tap_owner")
    peer = register(port, "tap_friend")
    for user, name in [(owner,"tap_friend"), (peer,"tap_owner")]:
        assert user.post_json(f"/users/{name}/follow", {})[0] == 200
    dest = "/messages/tap_owner"
    assert peer.post_json(dest, {"body":"Утримайте повідомлення"})[0] == 201
    image = (Path(__file__).resolve().parents[1]/"static/icon-192.png").read_bytes()
    assert peer.post_multipart(dest+"/attach",file_field="file",filename="test.png",
                               file_type="image/png",file_bytes=image)[0] == 201
    clip = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i","color=s=240x240:d=6",
        "-f","lavfi","-i","sine=d=6","-c:v","libx264","-c:a","aac","-movflags","frag_keyframe+empty_moov",
        "-f","mp4","pipe:1"])
    assert peer.post_multipart(dest+"/attach",fields={"circle":"1"},file_field="file",
                               filename="clip.mp4",file_type="video/mp4",file_bytes=clip)[0] == 201
    gid = json.loads(peer.post_json("/chats", {"title":"Група", "usernames":"tap_owner"})[2])["id"]
    assert peer.post_json(f"/chats/{gid}/messages",{"body":"Текст у групі"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", is_mobile=True, has_touch=True, viewport={"width":390,"height":844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(7000)
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in owner.cookies.items()])
        errors, posts = [], []
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("request",lambda r: posts.append(r.url) if r.method=="POST" and r.url.endswith("/react") else None)
        page.goto(base+"/messages/tap_friend")
        touch = page.context.new_cdp_session(page)
        def point(kind,x=None,y=None):
            touch.send("Input.dispatchTouchEvent", {"type":"touch"+kind,"touchPoints":[] if x is None else [{"x":x,"y":y}]})
        def start(node, reveal=True):
            if reveal:
                node.scroll_into_view_if_needed()
            rect = node.bounding_box()
            x,y = rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2
            point("Start",x,y)
            return x,y
        sheet = page.locator(".dm-sheet[open]")
        def hold(node, reveal=True):
            start(node, reveal)
            page.wait_for_timeout(650)
            point("End")
            expect(sheet).to_be_visible()
            expect(sheet.locator(".dm-reactions button")).to_have_count(6)
            assert not page.evaluate("getSelection().toString()")
            expect(sheet.locator(".dm-extra")).to_be_hidden()
            expect(sheet).to_be_in_viewport(ratio=.99)
            assert sheet.bounding_box()["height"] < 150
            assert sheet.evaluate("""d => {
                const strip = d.querySelector('.dm-reactions');
                const r = strip.getBoundingClientRect();
                const q = d.querySelector('.dm-quick').getBoundingClientRect();
                return r.bottom < q.top && r.width <= 355 && r.width >= 205 && d.querySelector(".dm-rail").clientWidth >= 290 &&
                    parseFloat(getComputedStyle(strip).borderRadius) >= 30 &&
                    [...d.querySelectorAll('.dm-quick .dm-item')].every(
                        b => b.scrollWidth <= b.clientWidth+1 && b.clientHeight <= 46);
            }""")
            expect(page.locator(".message-form")).to_be_visible()
        text_sample = page.locator(".bubble > p").first
        hold(text_sample)
        dots = sheet.locator(".dm-more")
        expect(sheet.locator(".dm-rail > .dm-more:first-child")).to_have_count(1)
        x,y = start(dots)
        page.wait_for_timeout(400)
        point("Move",330,y)
        point("End")
        expect(sheet.locator(".dm-rail > .dm-more:last-child")).to_have_count(1)
        expect(sheet.locator(".dm-extra")).to_be_hidden()
        page.keyboard.press("Escape")
        page.reload()
        hold(text_sample)
        expect(sheet.locator(".dm-rail > .dm-more:last-child")).to_have_count(1)
        for mode in ("both","left","auto"):
            dots.first.tap()
            sheet.locator(".dm-side").select_option(mode)
            sheet.locator(".dm-back").tap()
            expect(dots).to_have_count(2 if mode=="both" else 1)
            expect(sheet.locator(".dm-rail > .dm-more:first-child")).to_have_count(1)
        page.keyboard.press("Escape")
        video = page.locator(".note-disc video")
        for selector in (".chat-photo", ".note-disc .note-playback", ".bubble > p"):
            node = page.locator(selector).first
            row = node.locator("xpath=ancestor::div[contains(@class,'bubble-row')]")
            chip = row.locator(".reaction-chip")
            before = len(posts)
            node.tap()
            page.wait_for_timeout(240)
            node.tap()
            expect(chip).to_have_text("❤️ 1")
            page.wait_for_timeout(410)
            assert len(posts) == before + 1
            expect(page.locator("dialog[open]")).to_have_count(0)
            assert video.evaluate("v => v.paused && v.currentTime === 0")
            hold(node)
            sheet.locator(".dm-reactions button").nth(1).tap()
            expect(chip).to_have_text("🔥 1")
            chip.tap()
            expect(chip).to_have_count(0)
        photo = page.locator(".chat-photo")
        photo.tap()
        expect(page.locator(".chat-photo-viewer")).to_be_visible()
        page.keyboard.press("Escape")
        playback = page.locator(".note-disc .note-playback")
        playback.tap()
        expect(video).to_have_js_property("paused",False)
        playback.tap()
        playback.tap()
        expect(page.locator(".reaction-chip")).to_have_text("❤️ 1")
        page.wait_for_timeout(420)
        expect(video).to_have_js_property("paused",False)
        playback.tap()
        expect(video).to_have_js_property("paused",True)
        page.locator(".bubble:has(.note-disc) summary").tap()
        expect(sheet).to_be_visible()
        page.keyboard.press("Escape")
        before = len(posts)
        start(photo)
        point("Cancel")
        page.wait_for_timeout(580)
        expect(page.locator("dialog[open]")).to_have_count(0)
        assert len(posts)==before
        # Dragging across a message must not select text or trigger a reaction.
        text = page.locator(".bubble > p").first
        x,y = start(text)
        point("Move",x+36,y)
        page.wait_for_timeout(510)
        point("End")
        expect(sheet).to_have_count(0)
        assert len(posts)==before
        # A desktop pointer should reach the same actions without a native selection.
        text.hover()
        page.mouse.down()
        page.wait_for_timeout(540)
        page.mouse.up()
        expect(sheet.get_by_text("Копіювати", exact=True)).to_be_visible()
        assert not page.evaluate("getSelection().toString()")
        page.keyboard.press("Escape")
        photo.dblclick()
        expect(page.locator(".bubble:has(.chat-photo) .reaction-chip")).to_have_text("❤️ 1")
        expect(page.locator(".chat-photo-viewer")).to_have_count(0)
        assert len(posts)==before+1
        for selector in (".chat-photo",".note-disc"):
            bubble = page.locator(".bubble:has("+selector+")")
            assert bubble.evaluate("""b => {
                const face = b.querySelector(".media-reactions svg").getBoundingClientRect();
                const stamp = b.querySelector(".bubble-time");
                const pad = parseFloat(getComputedStyle(stamp).paddingRight);
                return [stamp,...b.querySelectorAll(".reaction-chip")].every(el => {
                    const r = el.getBoundingClientRect();
                    return r.right - (el === stamp ? pad : 0) <= face.left || r.bottom <= face.top;
                });
            }""")
        # Move the finger from one emoji to another. Cancel outside the strip.
        hold(photo)
        buttons = sheet.locator(".dm-reactions button")
        before = len(posts)
        x,y = start(buttons.first)
        point("Move",x,y+85)
        point("End")
        expect(sheet).to_be_visible()
        assert len(posts) == before
        x,y = start(buttons.first)
        target = buttons.nth(2).bounding_box()
        point("Move", target["x"]+target["width"]/2, y)
        point("End")
        expect(page.locator(".bubble:has(.chat-photo) .reaction-chip")).to_have_text("😂 1")
        assert len(posts) == before+1
        # A tall screenshot is cropped only in the thread, with no extra footer.
        portrait = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i",
            "color=s=320x720","-frames:v","1","-c:v","png","-threads","1","-f","image2pipe","pipe:1"])
        assert owner.post_multipart("/messages/tap_friend/attach",file_field="file",filename="tall.png",
                                    file_type="image/png",file_bytes=portrait)[0] == 201
        page.reload()
        thumb = page.locator(".mine .chat-photo")
        touch.send("Emulation.setSafeAreaInsetsOverride", {"insets":{"top":44,"bottom":24}})
        for width,height in ((320,568),(390,844),(844,390)):
            page.set_viewport_size({"width":width,"height":height})
            thumb.scroll_into_view_if_needed()
            thumb.evaluate("el => el.decode()")
            assert thumb.evaluate("""el => {
                const bubble = el.closest('.bubble'), photo = el.getBoundingClientRect();
                const bounds = bubble.getBoundingClientRect();
                const time = bubble.querySelector('.bubble-time').getBoundingClientRect();
                const target = Math.min(420,Math.max(204,innerHeight*.4));
                return Math.abs(photo.height-target)<2 && Math.abs(photo.height-bounds.height)<2 &&
                    Math.abs(photo.width-bounds.width)<2 && photo.width/photo.height >= .56 &&
                    time.bottom <= photo.bottom+1 && time.left >= photo.left;
            }"""), width
            hold(thumb)
            rect = sheet.bounding_box()
            assert 53 <= rect["y"] and rect["y"] + rect["height"] <= height-33
            sheet.locator(".dm-more").tap()
            expect(sheet.locator(".dm-extra")).to_be_visible()
            expect(sheet.locator(".dm-quick")).to_be_hidden()
            sheet.locator(".dm-back").tap()
            expect(buttons.first).to_be_visible()
            page.keyboard.press("Escape")
        thumb.tap()
        expect(page.locator(".chat-photo-viewer img")).to_have_js_property("naturalHeight",720)
        page.keyboard.press("Escape")
        page.set_viewport_size({"width":390,"height":844})
        # Consecutive 9:16 and 3:4 photos fill most of the thread. Both the
        # upper and last photo should stay in place with reactions beside them.
        # Leave the thread first so a read receipt cannot insert an unread
        # divider between these two messages while the fixtures are created.
        page.goto("about:blank")
        for size in ("360x640","480x640"):
            data = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i",
                "color=s="+size,"-frames:v","1","-c:v","png","-threads","1","-f","image2pipe","pipe:1"])
            assert peer.post_multipart(dest+"/attach",file_field="file",filename="portrait.png",
                                       file_type="image/png",file_bytes=data)[0] == 201
        page.goto(base+"/messages/tap_friend")
        pair = page.locator(".bubble-row:not(.mine) .chat-photo")
        expect(pair).to_have_count(3)
        pair.last.scroll_into_view_if_needed()
        for node in [pair.nth(1),pair.last]:
            node.evaluate("img => img.decode()")
        page.evaluate('scrollTo({top:document.body.scrollHeight,behavior:"instant"})')
        top, bottom = pair.nth(1).bounding_box(), pair.last.bounding_box()
        assert 1 <= bottom["y"]-top["y"]-top["height"] <= 5
        assert 665 < top["height"] + bottom["height"] < 685
        assert abs(top["width"]/top["height"] - 9/16) < .01
        assert abs(bottom["width"]/bottom["height"] - .75) < .01
        for index, node in enumerate([pair.nth(1),pair.last]):
            before = page.evaluate("scrollY")
            # Both centers are already visible. Avoid an automation scroll.
            hold(node, reveal=False)
            bounds = node.bounding_box()
            panel = sheet.bounding_box()
            assert abs(bounds["y"] - (top if index == 0 else bottom)["y"]) < 2
            gap = (panel["y"] - bounds["y"] - bounds["height"] if index == 0
                   else bounds["y"] - panel["y"] - panel["height"])
            assert 6 <= gap <= 10, (index, bounds, panel)
            page.keyboard.press("Escape")
            expect(sheet).to_have_count(0)
            assert abs(page.evaluate("scrollY")-before) < 2
        page.goto(base + f"/chats/{gid}")
        hold(page.locator(".bubble > p").first)
        sheet.locator(".dm-reactions button").nth(2).tap()
        expect(page.locator(".bubble-reactions")).to_contain_text("😂")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"gestures.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()

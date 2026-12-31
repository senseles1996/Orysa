"""Crop and publish an account photo, verify its surfaces and revoke the URL."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def run(server):
    port = server.server_port
    base = f"http://127.0.0.1:{port}"
    owner, guest = [register(port, name) for name in ("photo_owner", "photo_friend")]
    assert owner.post_json("/messages/photo_friend", {"body":"Привіт!"})[0] == 201
    assert owner.post_json("/posts", {"body":"Привіт Орися"})[0] == 201
    errors, uploads = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def view(client, width):
            page = browser.new_page(viewport={"width":width,"height":704},
                                    has_touch=True, is_mobile=True, locale="uk-UA",
                                    reduced_motion="reduce", service_workers="block")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in client.cookies.items()])
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_default_timeout(8000)
            return page

        a, b = view(owner, 390), view(guest, 320)
        a.on("request", lambda r: uploads.append(r) if r.url == base + "/settings/profile-photo" else None)
        a.goto(base + "/profile/photo_owner")
        button = a.locator(".profile-picture")
        editor = a.locator("dialog.picture-dialog")
        with a.expect_file_chooser() as chooser:
            button.tap()
        chooser.value.set_files(ROOT / "static/miso.webp")
        expect(editor.locator(".picture-crop")).to_be_visible()
        editor.locator(".picture-zoom").fill("155")
        crop = editor.locator(".picture-crop")
        before = crop.evaluate("canvas => canvas.toDataURL()")
        crop.press("ArrowRight")
        assert before != crop.evaluate("canvas => canvas.toDataURL()")
        assert not uploads
        a.set_viewport_size({"width":704,"height":320})
        assert editor.evaluate("dialog => dialog.scrollHeight <= dialog.clientHeight")
        a.set_viewport_size({"width":390,"height":704})
        editor.locator(".picture-save").tap()
        expect(editor).to_be_hidden()
        assert len(uploads) == 1
        assert uploads[0].headers.get("content-type") == "image/jpeg"
        current = button.locator("img")
        expect(current).to_be_visible()
        url = current.get_attribute("src")
        assert url.startswith("/profile-photo/")
        a.reload()
        expect(current).to_have_attribute("src",url)
        a.wait_for_function("() => document.querySelector('.profile-picture img')?.naturalWidth === 512")
        a.locator("[data-account]").tap()
        a.locator("[data-edit-profile]").tap()
        a.locator(".picture-edit").tap()
        expect(editor.locator(".picture-preview")).to_have_attribute("src",url)
        editor.locator(".picture-close").tap()
        assert len(uploads) == 1
        b.goto(base + "/messages")
        expect(b.locator('a.dialog[href="/messages/photo_owner"] .chat-face.face-ready img')).to_have_attribute("src",url)
        b.goto(base + "/messages/photo_owner")
        face = b.locator(".chat-portrait .chat-face.face-ready img")
        expect(face).to_have_attribute("src",url)
        b.locator(".chat-portrait").tap()
        b.wait_for_url(base + "/profile/photo_owner")
        expect(b.locator(".profile-picture img")).to_have_attribute("src",url)
        b.locator(".profile-picture").tap()
        expect(b.locator(".picture-preview")).to_be_visible()
        expect(b.locator(".picture-input")).to_have_count(0)
        b.goto(base + "/?feed=all")
        expect(b.locator('.post-head [data-person="photo_owner"]').first).to_have_attribute("data-picture",url)
        b.goto(base + "/search")
        expect(b.locator('.hero-person-photo [data-person="photo_owner"]').first).to_have_attribute("data-picture",url)
        a.goto(base + "/?feed=all")
        expect(a.locator('.comment-form [data-person="photo_owner"]').first).to_have_attribute("data-picture",url)
        a.goto(base + "/profile/photo_owner")
        button.tap()
        editor.locator(".picture-input").set_input_files(ROOT / "static/miso-aurora.webp")
        editor.locator(".picture-save").tap()
        expect(editor).to_be_hidden()
        new_url = current.get_attribute("src")
        assert url != new_url and b.request.get(base + url).status == 404
        assert b.request.get(base + new_url).status == 200
        button.tap()
        editor.locator(".picture-remove").tap()
        assert b.request.get(base + new_url).status == 200
        editor.locator(".picture-remove").tap()
        expect(editor).to_be_hidden()
        expect(current).to_have_count(0)
        assert b.request.get(base + new_url).status == 404
        assert not errors, errors
        browser.close()
        print("Profile photo crop, consent, chat, feed, replacement and removal verified")


def check_reader_dismissal(server):
    base = f"http://127.0.0.1:{server.server_port}"
    owner = register(server.server_port, "reader_owner")
    for word in ("First reader post", "Second reader post"):
        assert owner.post_json("/posts", {"body": word})[0] == 201

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for width, touch in ((900, False), (390, True)):
            page = browser.new_page(viewport={"width": width, "height": 844},
                                    has_touch=touch, is_mobile=touch, locale="uk-UA", reduced_motion="reduce",
                                    service_workers="block")
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in owner.cookies.items()])
            page.goto(base + "/profile/reader_owner")
            reader = page.locator("dialog.loft-reader")
            first = page.locator('#gallery .loft-tile[aria-label*="First reader post"]')
            second = page.locator('#gallery .loft-tile[aria-label*="Second reader post"]')

            origin = page.url
            first.focus()
            first.press("Enter")
            expect(reader).to_be_visible()
            expect(reader.locator("article.post:visible")).to_contain_text("First reader post")
            rect = reader.bounding_box()
            outside = (rect["x"] + rect["width"] / 2, rect["y"] / 2)
            assert rect["y"] > 4, rect
            inside = (rect["x"] + rect["width"] / 2, rect["y"] + 18)
            if touch:
                page.touchscreen.tap(*inside)
                cdp = page.context.new_cdp_session(page)
                for event, point in (("touchStart", inside), ("touchMove", outside), ("touchEnd", None)):
                    points = [] if point is None else [{"x": point[0], "y": point[1]}]
                    cdp.send("Input.dispatchTouchEvent", {"type": event, "touchPoints": points})
                cdp.detach()
            else:
                page.mouse.click(*inside)
                page.mouse.move(*inside)
                page.mouse.down()
                page.mouse.move(*outside, steps=4)
                page.mouse.up()
            expect(reader).to_be_visible()

            if touch:
                page.touchscreen.tap(*outside)
            else:
                page.mouse.click(*outside)
            expect(reader).to_be_hidden()
            expect(first).to_be_focused()
            expect(page).to_have_url(origin)

            second.focus()
            second.press("Enter")
            expect(reader.locator("article.post:visible")).to_have_count(1)
            expect(reader.locator("article.post:visible")).to_contain_text("Second reader post")
            page.keyboard.press("Escape")
            expect(reader).to_be_hidden()
            expect(second).to_be_focused()

            second.press("Enter")
            reader.locator(".loft-close").click()
            expect(reader).to_be_hidden()
            assert not errors, errors
            page.close()
        browser.close()
    print("Profile reader backdrop, inside interaction, focus return, Escape and close verified at 390px and 900px")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server)
            check_reader_dismissal(server)
        finally:
            server.shutdown()
            server.server_close()

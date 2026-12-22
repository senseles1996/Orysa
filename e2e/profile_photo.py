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
        expect(b.locator(".chat-portrait-card .face-ready img")).to_have_attribute("src",url)
        b.goto(base + "/profile/photo_owner")
        b.locator(".profile-picture").tap()
        expect(b.locator(".picture-preview")).to_be_visible()
        expect(b.locator(".picture-input")).to_have_count(0)
        b.goto(base + "/?feed=all")
        expect(b.locator('.post-head [data-person="photo_owner"]').first).to_have_attribute("data-picture",url)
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


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server)
        finally:
            server.shutdown()
            server.server_close()

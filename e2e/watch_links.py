"""Exercise public sharing and the loopback-only ticket trial with disposable accounts."""
from pathlib import Path
from shutil import which
import json
import os
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from watch_link_lab import enable


def check(server, root):
    port = server.server_port
    base = f"http://127.0.0.1:{port}"
    author = register(port, "video_owner")
    friend = register(port, "video_friend")
    for account, name in ((author, "video_friend"), (friend, "video_owner")):
        assert account.post_json(f"/users/{name}/follow")[0] == 200
    file = root / "clip.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=270x480:rate=12:duration=8", "-c:v", "libvpx",
                    "-threads", "1", str(file)], check=True)
    code, _, data = author.post_multipart("/posts", fields={"body":"Сонячний ранок"}, file_field="image",
                                          filename=file.name, file_bytes=file.read_bytes(), file_type="video/webm")
    assert code == 201
    pid = json.loads(data)["id"]
    url = f"{base}/watch?clip={pid}"
    errors, sends, requests = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def device(width, account=None):
            page = browser.new_page(viewport={"width":width, "height":720}, has_touch=True, is_mobile=True,
                                    reduced_motion="reduce", locale="uk-UA", service_workers="block")
            if account:
                page.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in account.cookies.items()])
            page.set_default_timeout(11000)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(base+"/") else route.abort())

            def observe(req):
                requests.append(req.url)
                if req.method == "POST" and req.url.endswith("/together"):
                    sends.append(req.post_data_json["action"])
            page.on("request", observe)
            return page

        owner = device(320, author)
        owner.context.grant_permissions(["clipboard-read","clipboard-write"], origin=base)
        owner.goto(base+"/watch?studio=1")
        share = owner.locator(f"#slide-{pid} .watch-together")
        share.tap()
        owner.locator(".wf-copy").tap()
        expect(owner.locator(".wf-share .wf-note")).to_contain_text("Скопійовано")
        assert owner.evaluate("navigator.clipboard.readText()") == url
        assert owner.locator(".wf-copy").count() == 1
        owner.locator(".wf-close").tap()

        visitor = device(390)
        media = []
        visitor.on("request", lambda r: media.append(r.url) if r.resource_type == "media" else None)
        visitor.goto(url)
        card = visitor.locator(".watch-link-card")
        expect(card).to_be_visible()
        for w,h in [(320,580),(430,800),(780,360),(390,750)]:
            visitor.set_viewport_size({"width":w, "height":h})
            assert card.evaluate("c=>c.scrollWidth<=c.clientWidth && document.documentElement.scrollWidth<=innerWidth")
        assert not media and not sends
        visitor.locator(".wl-start").tap()
        expect(visitor.locator(".return-info")).to_be_visible()
        visitor.locator("[name=username]").fill("video_friend")
        visitor.locator("[name=password]").fill("temporary123")
        visitor.locator("[data-testid=auth-submit]").tap()
        expect(visitor).to_have_url(url)
        visitor.locator(".wl-start").tap()
        expect(visitor.locator(".wf-friend")).to_contain_text("@video_owner")
        expect(visitor.locator(".wf-copy")).to_have_count(0)
        visitor.locator(".wf-close").tap()
        assert not sends

        enable(server)
        share.tap()
        owner.locator(".wf-copy").nth(1).tap()
        ticket = owner.locator(".wf-share input").input_value()
        assert ticket.startswith(url+"#ticket=")
        token = ticket.split("#ticket=")[1]
        new_user = device(320)
        with patch.dict(os.environ, {"REGISTRATION_MODE":"invite"}):
            new_user.goto(ticket)
            new_user.locator(".wl-start").tap()
            expect(new_user.locator(".return-info")).to_be_visible()
            new_user.locator('.auth-card a[href^="/register"]').tap()
            expect(new_user.locator("[name=invite_code]")).to_have_value("")
        new_user.reload()
        expect(new_user.locator("[name=invite_code]")).to_have_count(0)
        for name,value in (("username","new_viewer"),("display_name","Ранок"),
                           ("password","temporary123"),("date_of_birth","1990-01-01")):
            new_user.locator(f"[name={name}]").fill(value)
        new_user.locator("[name=rules_accepted]").check()
        new_user.locator("[data-testid=auth-submit]").tap()
        expect(new_user).to_have_url(ticket)
        expect(new_user.locator(".wl-hint")).to_contain_text("взаємна підписка")
        expect(new_user.locator(".wl-start")).to_be_hidden()
        expect(new_user.locator(".wl-solo")).to_have_attribute("href", f"/watch?clip={pid}&play=1")
        assert not sends and all(token not in r for r in requests)
        # A second mutual account still has to deliberately send the invitation.
        returning = device(430, friend)
        returning.goto(ticket)
        expect(returning.locator(".wl-start")).to_contain_text("@video_owner")
        assert not sends
        returning.locator(".wl-start").tap()
        expect(returning).to_have_url(base+"/messages/video_owner")
        expect(returning.locator(".together-clip")).to_be_visible()
        assert sends == ["invite"]
        owner.locator(".wf-copy").nth(2).tap()
        expect(owner.locator(".wf-share")).to_contain_text("відкликано")
        new_user.reload()
        expect(new_user.locator(".wl-hint")).to_contain_text("недоступне")
        new_user.locator(".wl-solo").tap()
        expect(new_user.locator("video.post-video")).to_be_visible()
        expect(new_user.locator(".slide")).to_have_count(1)
        expect(new_user.locator(f"#slide-{pid} .slide-body")).to_contain_text("Сонячний ранок")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"REGISTRATION_MODE":"open"}):
        server = social_app.make_server("127.0.0.1", 0, tmp+"/app.db", tmp+"/uploads")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server, Path(tmp))
            print("Copy, public landing, auth return, local tickets, consent and revocation passed")
        finally:
            server.shutdown()
            server.server_close()

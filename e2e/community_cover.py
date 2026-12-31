"""Community creation and owner controls against a local server with a private image."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def check(port, database):
    owner, peer = [register(port, name) for name in ("cover_owner", "cover_peer")]
    base = f"http://127.0.0.1:{port}"
    group = "/groups/music"
    image = ROOT / "static/arrival-wide.webp"
    assert owner.post_multipart("/groups", {"name": "Music"}, "cover",
                                file_bytes=b"invalid image")[0] == 400
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.goto(base + "/groups")
        form = page.locator(".create-community")
        form.locator(":scope > summary").tap()
        form.locator("input[name=name]").fill("Music")
        form.locator("input[name=cover]").set_input_files(image)
        form.locator("textarea[name=description]").fill("Улюблені пісні")
        form.locator("select[name=privacy]").select_option("private")
        form.locator("button[type=submit]").tap()
        page.wait_for_url(base + group)
        cover = page.locator("img.community-cover")
        cover.evaluate("img => img.decode()")
        old = cover.get_attribute("src")
        assert old.startswith(group + "/cover/")
        reply = page.request.get(base + old)
        assert reply.status == 200 and "no-store" in reply.headers["cache-control"]
        assert reply.headers["vary"] == "Cookie"
        assert social_app.inspect_image(reply.body()) == ("jpg", "image/jpeg", 960, 480)
        assert old not in peer.request("GET", group)[2]
        assert peer.request("GET", old)[0] == 404
        assert peer.post_json(group + "/join")[0] == 200
        assert peer.request("GET", old)[0] == 404
        page.reload()
        manage = page.locator(".community-manage")
        settings = manage.locator('form[action$="/settings"]')
        expect(settings).to_be_hidden()
        manage.locator(":scope > summary").tap()
        for width in (320, 390, 844):
            page.set_viewport_size({"width": width, "height": 750})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        page.set_viewport_size({"width": 390, "height": 844})
        approve = manage.locator('form[action$="/approve"]')
        manage.locator("details:has(form[action$='/approve']) > summary").tap()
        approve.locator("button").tap()
        expect(settings).to_be_hidden()
        assert peer.request("GET", old)[0] == 200
        assert "community-manage" not in peer.request("GET", group)[2]
        manage.locator(":scope > summary").tap()
        manage.locator(".community-roles summary").tap()
        manage.locator('form[action$="/promote"] button').tap()
        expect(settings).to_be_hidden()
        moderator = peer.request("GET", group)[2]
        assert "community-manage" in moderator and 'action="/groups/music/settings"' not in moderator
        assert peer.post_multipart(group + "/settings", {}, "cover", file_bytes=image.read_bytes())[0] == 403
        manage.locator(":scope > summary").tap()
        settings.locator("textarea[name=description]").fill("Музичний клуб")
        settings.locator("input[name=cover]").set_input_files(ROOT / "static/collection-dawn.jpg")
        settings.locator("select[name=privacy]").select_option("public")
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/settings")) as changed:
            settings.locator("button").tap()
        assert changed.value.status == 303, changed.value.status
        expect(page.locator(".community-intro")).to_contain_text("Музичний клуб", timeout=15000)
        new = cover.get_attribute("src")
        assert new != old and page.request.get(base + old).status == 404
        guest = browser.new_context().request
        assert guest.get(base + new).status == 200
        assert owner.post_json(group + "/settings", {"privacy": "private"})[0] == 200
        assert guest.get(base + new).status == 404
        assert peer.post_json(group + "/leave")[0] == 200
        assert peer.request("GET", new)[0] == 404
        manage.locator(":scope > summary").tap()
        manage.locator(".community-danger summary").tap()
        manage.locator(".community-danger button").tap()
        page.locator(".confirm-sheet .btn-secondary").tap()
        assert page.request.get(base + new).status == 200
        assert owner.post_json(group + "/delete")[0] == 200
        assert page.request.get(base + new).status == 404
        with social_app.connect(database) as conn:
            assert conn.execute("SELECT COUNT(*) FROM group_covers").fetchone()[0] == 0
        browser.close()
        print("Community cover creation, access, moderation, editing, replacement and deletion passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "groups.db")
        server = social_app.make_server("127.0.0.1", 0, db)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, db)
        finally:
            server.shutdown()
            server.server_close()

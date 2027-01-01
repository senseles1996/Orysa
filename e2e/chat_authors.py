"""Three isolated mobile sessions exercise author labels and private deletion."""
import json
import sqlite3
import subprocess
import tempfile
import threading
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def check(port, database):
    base = f"http://127.0.0.1:{port}"
    alice, bob, carol = [register(port, name) for name in ("alice", "bob", "carol")]
    # Carol has only a published Orysa character, no uploaded profile photo.
    db = sqlite3.connect(database)
    try:
        with db:
            model = dict(social_app.model_studio.DEFAULT, active=1, model=8)
            db.execute("INSERT INTO profile_models(user_id,settings,revision) "
                       "SELECT id,?,1 FROM users WHERE username='carol'", (json.dumps(model),))
    finally:
        db.close()
    original = json.loads(alice.post_json("/messages/bob", {"body": "Привіт"})[2])["id"]
    carol.post_json("/messages/bob", {"body": "Коли зустрінемось?"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        errors = []

        def session(user, target):
            page = browser.new_page(viewport={"width": 390, "height": 770}, has_touch=True, is_mobile=True,
                                    locale="uk-UA", service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(9500)
            page.goto(base + "/messages/" + target)
            return page

        a, b, c = session(alice, "bob"), session(bob, "alice"), session(carol, "bob")
        photo = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(ROOT / "static/miso.webp"), "-vf", "scale=512:512",
            "-frames:v", "1", "-threads", "1", "-f", "mjpeg", "pipe:1"])
        upload = a.request.post(base + "/settings/profile-photo", data=photo, headers={
            "X-CSRF-Token": alice.csrf(), "Content-Type": "image/jpeg", "X-Photo-Revision": "new"})
        assert upload.ok, upload.text()
        picture = f'/profile-photo/{upload.json()["revision"]}.jpg'

        def check_forward(page):
            label = page.locator(".forwarded-from")
            expect(label.locator(".forwarded-caption")).to_contain_text("alice", timeout=12000)
            avatar = label.locator(".forwarded-avatar")
            expect(avatar).to_have_text("A")
            expect(avatar).to_have_css("border-radius", "50%")
            expect(avatar).to_have_css("width", "22px")
            expect(avatar.locator("img")).to_have_attribute("src", picture)
            expect(avatar.locator("img")).to_have_js_property("naturalWidth", 512)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def command(row, name):
            row.locator(".bubble > p").tap()
            row.locator(".dm-more").tap()
            row.locator(f'[data-command="{name}"]').tap()

        # Reaction identities must remain correct across reload and both perspectives.
        assert bob.post_json(f"/messages/alice/{original}/react", {"emoji": "❤️"})[0] == 200
        a.reload()
        b.reload()
        expect(a.locator(f"#msg-{original} .reaction-chip .chat-face[data-side=peer]")).to_be_visible()
        expect(b.locator(f"#msg-{original} .reaction-chip .chat-face[data-side=self]")).to_be_visible()
        assert bob.post_json(f"/messages/alice/{original}/react", {"emoji": "❤️"})[0] == 200
        a.reload()
        b.reload()
        incoming = b.locator(f"#msg-{original}")
        incoming.locator(".bubble > p").tap()
        expect(b.locator(".dm-popover[open]")).to_be_visible()
        assert incoming.evaluate("""row => {
          const e=new Event('touchmove',{bubbles:true,cancelable:true});
          Object.defineProperty(e,'touches',{value:[{},{}]});
          row.dispatchEvent(e);
          return e.defaultPrevented;
        }"""), "a second touch must not move the background"
        b.keyboard.press("Escape")
        expect(b.locator(".dm-popover[open]")).to_have_count(0)
        assert incoming.evaluate("""row => {
          const e=new Event('touchmove',{bubbles:true,cancelable:true});
          Object.defineProperty(e,'touches',{value:[{},{}]});
          row.dispatchEvent(e);
          return !e.defaultPrevented;
        }"""), "touch scrolling must be restored after closing"
        incoming.locator(".bubble > p").tap()
        b.locator('.dm-quick a[href^="?reply="]').tap()
        expect(b.locator(".chat-reply a")).to_contain_text("alice")
        b.locator("#reply-box").fill("Вітаю!")
        b.locator(".message-form button[type=submit]").tap()
        for page in (b, a):
            expect(page.locator(".quote-author")).to_have_text("alice", timeout=12000)
            expect(page.locator(".bubble-quote a")).to_have_attribute("href", f"#msg-{original}")
        expect(b.locator(".quote-author .chat-face")).to_have_attribute("data-side", "peer")
        expect(a.locator(".quote-author .chat-face")).to_have_attribute("data-side", "self")
        b.reload()
        expect(b.locator(".quote-author")).to_have_text("alice")
        quote_face = b.locator(".quote-author .chat-face")
        expect(quote_face).to_have_css("border-radius", "50%")
        expect(quote_face.locator("img")).to_have_attribute("src", picture)
        expect(quote_face.locator("img")).to_have_js_property("naturalWidth", 512)

        # Poll, local tap and reload preserve both participants and the count.
        assert alice.post_json(f"/messages/bob/{original}/react", {"emoji": "🔥"})[0] == 200
        chip = incoming.locator(".reaction-chip")
        expect(chip).to_have_text("🔥 1", timeout=12000)
        expect(chip.locator(".chat-face")).to_have_attribute("data-side", "peer")
        expect(chip.locator("img")).to_have_attribute("src", picture)
        chip.tap()
        expect(chip).to_have_text("🔥 2")
        for page in (a, b):
            faces = page.locator(".reaction-chip .chat-face")
            expect(faces).to_have_count(2, timeout=12000)
            expect(faces.first).to_have_css("border-radius", "50%")
            expect(faces.nth(1)).to_have_attribute("data-side", "peer")
        b.reload()
        expect(chip.locator(".chat-face")).to_have_count(2)
        chip.tap()
        expect(chip).to_have_text("🔥 1")
        expect(chip.locator(".chat-face")).to_have_attribute("data-side", "peer")

        command(incoming, "forward")
        b.locator(".dm-sheet .dm-contact", has_text="carol").tap()
        b.locator(".confirm-sheet .btn-primary").tap()
        expect(b.locator(".dm-open-forward")).to_have_attribute("href", "/messages/carol")
        check_forward(c)
        c.reload()
        check_forward(c)

        for client, peer in ((bob, "carol"), (carol, "bob")):
            assert client.post_json(f"/users/{peer}/follow", {})[0] == 200
        status, _, raw = bob.post_json("/chats", {"title": "Зустріч", "usernames": "carol"})
        assert status == 201, raw
        group = "/chats/" + str(json.loads(raw)["id"])
        c.goto(base + group)
        assert bob.post_json(group + "/messages", {
            "body": "Привіт", "forward_from": {"kind": "direct", "id": original}})[0] == 201
        c.locator(".chat-refresh").tap()
        check_forward(c)
        c.reload()
        check_forward(c)
        c.route(base + picture, lambda route: route.abort())
        c.goto(base + "/messages/bob")
        expect(c.locator(".forwarded-avatar img")).to_have_count(0)
        expect(c.locator(".forwarded-avatar")).to_have_text("A")

        command(incoming, "delete-me")
        expect(b.locator('.dm-delete [data-scope="both"]')).to_have_count(0)
        b.locator('.dm-delete [data-scope="me"]').tap()
        expect(incoming).to_have_count(0)
        expect(b.locator(".quote-preview")).to_have_count(0)
        b.reload()
        expect(incoming).to_have_count(0)
        expect(b.locator(".quote-preview")).to_have_count(0)
        expect(a.locator(".quote-author")).to_have_text("alice")

        command(b.locator(".bubble-row.mine"), "delete")
        expect(b.locator('.dm-delete [data-scope="me"]')).to_be_visible()
        b.locator('.dm-delete [data-scope="both"]').tap()
        expect(b.locator(".bubble-row")).to_have_count(0)
        expect(a.locator(".bubble-row")).to_have_count(1, timeout=12000)
        expect(a.locator(f"#msg-{original}")).to_be_visible()
        expect(c.locator(".forwarded-from")).to_contain_text("alice")

        # A mixed selection offers only personal deletion and removes all selected rows.
        command(c.locator(".bubble-row").last, "select")
        c.locator(".bubble-row").first.tap()
        expect(c.locator(".msg-selected")).to_have_count(2)
        c.locator('.msg-select-bar [data-act="delete"]').tap()
        expect(c.locator('.dm-delete [data-scope="both"]')).to_have_count(0)
        c.locator('.dm-delete [data-scope="me"]').tap()
        expect(c.locator(".bubble-row")).to_have_count(0)
        b.goto(base + "/messages/carol")
        expect(b.locator(".bubble-row")).to_have_count(2)

        # Forward two different people's messages together, including a re-forward.
        assert alice.post_json("/messages/bob", {"body": "Що нового?"})[0] == 201
        command(b.locator(".bubble-row").last, "select")
        b.locator(".bubble-row").first.tap()
        expect(b.locator(".msg-selected")).to_have_count(2)
        b.locator('.msg-select-bar [data-act="forward"]').tap()
        b.locator(".dm-sheet .dm-contact", has_text="alice").tap()
        b.locator(".confirm-sheet .btn-primary").tap()
        b.locator(".dm-open-forward").tap()
        expect(b).to_have_url(base + "/messages/alice")
        for page in (a, b):
            labels = page.locator(".forwarded-from")
            expect(labels).to_have_count(2, timeout=12000)
            expect(labels.first).to_contain_text("carol")
            portrait = labels.first.locator("img")
            expect(portrait).to_have_attribute("src", "/static/portrait-15.webp")
            expect(portrait).to_be_visible()
            assert portrait.evaluate("img=>img.decode().then(()=>img.naturalWidth>0)")
            expect(labels.last).to_contain_text("alice")
            expect(labels.last.locator("img")).to_have_attribute("src", picture)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, tmp + "/test.db")
        finally:
            server.shutdown()
            server.server_close()

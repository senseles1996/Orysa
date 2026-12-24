"""Personal portraits never fall back to a private photo or a draft identity."""
import json
from pathlib import Path
from shutil import which
import sqlite3
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import ROOT, register, social_app


def run(port, db, media):
    base = f"http://127.0.0.1:{port}"
    me, friend = [register(port, name) for name in ("card_owner", "card_peer")]
    assert friend.post_json("/messages/card_owner", {"body": "Привіт!"})[0] == 201
    photo = "b" * 32 + ".webp"
    media.mkdir(exist_ok=True)
    (media / photo).write_bytes((ROOT / "static/miso-aurora.webp").read_bytes())
    with db:
        peer = db.execute("SELECT id FROM users WHERE username='card_peer'").fetchone()[0]
        db.execute("UPDATE users SET display_name=? WHERE id=?", ("Лілія Садова", peer))
        db.execute("INSERT INTO posts(author_id,image_name,pinned,created_at) VALUES(?,?,1,?)",
                   (peer, photo, social_app.now_iso()))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        p = browser.new_page(viewport={"width": 320, "height": 650}, locale="uk-UA",
                             has_touch=True, is_mobile=True, reduced_motion="reduce", service_workers="block")
        p.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in me.cookies.items()])
        errors = []
        p.on("pageerror", lambda error: errors.append(str(error)))
        p.set_default_timeout(9000)
        thread = "/messages/card_peer"
        inbox = p.locator(f'.dialog[href="{thread}"] .chat-face')
        face = p.locator(".chat-portrait .chat-face")
        p.goto(base + "/messages")
        expect(inbox.locator("img")).to_have_attribute("src", "/media/" + photo)
        expect(inbox).to_have_class("avatar-mini chat-face face-ready")
        p.goto(base + thread)
        expect(face.locator("img")).to_have_attribute("src", "/media/" + photo)
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        face.tap()
        card = p.locator("dialog.chat-portrait-card")
        expect(card).to_be_visible()
        expect(card.locator(".portrait-profile")).to_have_attribute("href", base + "/profile/card_peer")
        expect(card.locator(".portrait-name")).to_have_text("Лілія Садова")
        p.keyboard.press("Escape")
        expect(card).to_have_count(0)
        expect(p.locator(".chat-portrait")).to_be_focused()
        # A public-looking pin on a private profile must not appear for a non-follower.
        with db:
            db.execute("UPDATE users SET is_private=1 WHERE id=?", (peer,))
        for path in ("/messages", thread):
            assert photo not in me.request("GET", path)[2]
        p.reload()
        expect(face).to_have_attribute("data-initials", "ЛС")
        expect(face).to_have_attribute("data-face", "letters")
        with db:
            db.execute("UPDATE users SET is_private=0 WHERE id=?", (peer,))
            db.execute("UPDATE posts SET held=1 WHERE author_id=?", (peer,))
            public = dict(social_app.model_studio.DEFAULT, active=1, model=8)
            db.execute("INSERT INTO profile_models(user_id,settings,revision) VALUES(?,?,1)",
                       (peer, json.dumps(public)))
        p.reload()
        expect(face.locator("img")).to_have_attribute("src", "/static/portrait-15.webp")
        with db:
            db.execute("UPDATE profile_models SET settings=? WHERE user_id=?",
                       (json.dumps(dict(public, features=[1] * 8)), peer))
        p.reload()
        expect(face).to_have_attribute("data-face", "letters")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        database, uploads = Path(tmp) / "portraits.db", Path(tmp) / "uploads"
        server = social_app.make_server("127.0.0.1", 0, str(database), str(uploads))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        db = sqlite3.connect(database)
        try:
            run(server.server_port, db, uploads)
        finally:
            db.close()
            server.shutdown()
            server.server_close()

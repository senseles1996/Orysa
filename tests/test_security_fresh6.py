"""sec-fresh4 залишки: P0-5 (скарги й санкції для всіх типів),
P1-2 (блок-фільтр на API/картці/сповіщеннях), P1-3 (повне стирання
медіа: прострочені історії, видалення акаунта, TTL карантину)."""

import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

PW = "secret-password-1"


class SecurityFresh6Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "test.db")
        cls.uploads = Path(cls.tmp.name) / "uploads"
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def _register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": PW, "date_of_birth": dob, "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def _uid(self, username):
        with sqlite3.connect(self.db) as conn:
            return conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)).fetchone()[0]

    def _sql(self, query, params=()):
        with sqlite3.connect(self.db) as conn:
            rows = conn.execute(query, params).fetchall()
            conn.commit()
            return rows

    def _admin(self, username):
        client = self._register(username)
        self._sql("UPDATE users SET is_admin = 1 WHERE username = ?",
                  (username,))
        return client

    def _report(self, client, target_type, target_id, category="spam"):
        return client.request(
            "POST", f"/report/{target_type}/{target_id}", data={
                "csrf_token": client.csrf(), "category": category,
                "reason": "тестова скарга"})

    def _open_report_id(self, target_type, target_id):
        rows = self._sql(
            "SELECT id FROM reports WHERE target_type = ? AND target_id = ?"
            " AND status = 'open'", (target_type, target_id))
        self.assertTrue(rows, f"нема відкритої скарги {target_type}")
        return rows[0][0]

    # ---------- P0-5 ----------
    def test_comment_report_snapshot_and_sanctions(self):
        author = self._register("f6cauthor")
        commenter = self._register("f6commenter")
        admin = self._admin("f6admin1")
        status, _, body = author.request("POST", "/posts", data={
            "csrf_token": author.csrf(), "body": "допис для коментарів"})
        self.assertIn(status, (200, 303), body)
        post_id = self._sql("SELECT id FROM posts WHERE author_id = ?",
                            (self._uid("f6cauthor"),))[0][0]
        status, _, body = commenter.request(
            "POST", f"/posts/{post_id}/comments", data={
                "csrf_token": commenter.csrf(), "body": "поганий коментар"})
        self.assertIn(status, (200, 303), body)
        comment_id = self._sql(
            "SELECT id FROM comments WHERE author_id = ?",
            (self._uid("f6commenter"),))[0][0]
        status, _, body = self._report(author, "comment", comment_id)
        self.assertIn(status, (200, 303), body)
        snap = self._sql("SELECT snapshot FROM reports WHERE target_type"
                         " = 'comment' AND target_id = ?", (comment_id,))[0][0]
        self.assertIn("поганий коментар", snap)
        status, _, body = admin.request("GET", "/moderation")
        self.assertEqual(status, 200)
        self.assertIn("поганий коментар", body)
        self.assertIn("f6commenter", body)
        rid = self._open_report_id("comment", comment_id)
        status, _, body = admin.request(
            "POST", f"/moderation/reports/{rid}/warn",
            data={"csrf_token": admin.csrf()})
        self.assertIn(status, (200, 303), body)
        strikes = self._sql("SELECT COUNT(*) FROM strikes WHERE user_id = ?",
                            (self._uid("f6commenter"),))
        self.assertEqual(strikes[0][0], 1)
        # Видалення вмісту за скаргою на коментар
        status, _, body = commenter.request(
            "POST", f"/posts/{post_id}/comments", data={
                "csrf_token": commenter.csrf(), "body": "другий поганий"})
        comment2 = self._sql(
            "SELECT MAX(id) FROM comments WHERE author_id = ?",
            (self._uid("f6commenter"),))[0][0]
        self._report(author, "comment", comment2)
        rid2 = self._open_report_id("comment", comment2)
        status, _, body = admin.request(
            "POST", f"/moderation/reports/{rid2}/delete-post",
            data={"csrf_token": admin.csrf()})
        self.assertIn(status, (200, 303), body)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM comments WHERE id = ?", (comment2,))[0][0], 0)

    def test_message_story_group_live_sanctions(self):
        admin = self._admin("f6admin2")
        bad = self._register("f6bad")
        victim = self._register("f6victim")
        bad_id, victim_id = self._uid("f6bad"), self._uid("f6victim")
        # message: прямий рядок DM поганого → жертві
        self._sql(
            "INSERT INTO messages (sender_id, recipient_id, body, created_at)"
            " VALUES (?, ?, 'грумінг-повідомлення', '2026-12-01T00:00:00+00:00')",
            (bad_id, victim_id))
        msg_id = self._sql("SELECT MAX(id) FROM messages")[0][0]
        status, _, body = self._report(victim, "message", msg_id, "groom")
        self.assertIn(status, (200, 303), body)
        rid = self._open_report_id("message", msg_id)
        status, _, body = admin.request(
            "POST", f"/moderation/reports/{rid}/ban7",
            data={"csrf_token": admin.csrf()})
        self.assertIn(status, (200, 303), body)
        banned = self._sql("SELECT banned_until FROM users WHERE id = ?",
                           (bad_id,))[0][0]
        self.assertTrue(banned and banned > "2026-12-14", banned)
        # story
        self._sql(
            "INSERT INTO stories (user_id, body, created_at, expires_at)"
            " VALUES (?, 'погана історія', '2026-12-14T00:00:00+00:00',"
            " '2999-01-01T00:00:00+00:00')", (bad_id,))
        story_id = self._sql("SELECT MAX(id) FROM stories")[0][0]
        status, _, body = self._report(victim, "story", story_id)
        self.assertIn(status, (200, 303), body)
        rid = self._open_report_id("story", story_id)
        admin.request("POST", f"/moderation/reports/{rid}/delete-post",
                      data={"csrf_token": admin.csrf()})
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM stories WHERE id = ?", (story_id,))[0][0], 0)
        # group → санкція власнику
        self._sql(
            "INSERT INTO groups (slug, name, description, owner_id, privacy,"
            " created_at) VALUES ('f6grp', 'Погана група', 'опис', ?,"
            " 'public', '2026-12-01T00:00:00+00:00')", (bad_id,))
        group_id = self._sql("SELECT MAX(id) FROM groups")[0][0]
        status, _, body = self._report(victim, "group", group_id)
        self.assertIn(status, (200, 303), body)
        rid = self._open_report_id("group", group_id)
        admin.request("POST", f"/moderation/reports/{rid}/warn",
                      data={"csrf_token": admin.csrf()})
        self.assertGreaterEqual(self._sql(
            "SELECT COUNT(*) FROM strikes WHERE user_id = ?",
            (bad_id,))[0][0], 1)
        # live → restrict хосту + delete-post зупиняє ефір
        self._sql(
            "INSERT INTO live_sessions (host_id, title, started_at)"
            " VALUES (?, 'поганий ефір', '2026-12-14T00:00:00+00:00')",
            (bad_id,))
        live_id = self._sql("SELECT MAX(id) FROM live_sessions")[0][0]
        status, _, body = self._report(victim, "live", live_id)
        self.assertIn(status, (200, 303), body)
        rid = self._open_report_id("live", live_id)
        admin.request("POST", f"/moderation/reports/{rid}/delete-post",
                      data={"csrf_token": admin.csrf()})
        ended = self._sql("SELECT ended_at FROM live_sessions WHERE id = ?",
                          (live_id,))[0][0]
        self.assertTrue(ended)

    def test_report_oracle_and_own_content(self):
        a = self._register("f6ora")
        b = self._register("f6orb")
        c = self._register("f6orc")
        a_id, b_id, c_id = (self._uid(x) for x in ("f6ora", "f6orb", "f6orc"))
        # Чужий DM (b→c) для a не існує: 404, як і неіснуючий id.
        self._sql(
            "INSERT INTO messages (sender_id, recipient_id, body, created_at)"
            " VALUES (?, ?, 'чужий діалог', '2026-12-01T00:00:00+00:00')",
            (b_id, c_id))
        msg_id = self._sql("SELECT MAX(id) FROM messages")[0][0]
        status, _, _ = self._report(a, "message", msg_id)
        self.assertEqual(status, 404)
        status, _, _ = self._report(a, "message", 999999)
        self.assertEqual(status, 404)
        # Власна історія — не можна.
        self._sql(
            "INSERT INTO stories (user_id, body, created_at, expires_at)"
            " VALUES (?, 'моя', '2026-12-14T00:00:00+00:00',"
            " '2999-01-01T00:00:00+00:00')", (a_id,))
        own_story = self._sql("SELECT MAX(id) FROM stories")[0][0]
        status, _, _ = self._report(a, "story", own_story)
        self.assertEqual(status, 400)

    def test_report_forms_present(self):
        author = self._register("f6formauthor")
        guest = self._register("f6formguest")
        author.request("POST", "/posts", data={
            "csrf_token": author.csrf(), "body": "допис із формою"})
        post_id = self._sql("SELECT id FROM posts WHERE author_id = ?",
                            (self._uid("f6formauthor"),))[0][0]
        author_id = self._uid("f6formauthor")
        self._sql(
            "INSERT INTO stories (user_id, body, created_at, expires_at)"
            " VALUES (?, 'історія з формою', '2026-12-14T00:00:00+00:00',"
            " '2999-01-01T00:00:00+00:00')", (author_id,))
        story_id = self._sql("SELECT MAX(id) FROM stories")[0][0]
        status, _, body = guest.request("GET", f"/stories/f6formauthor")
        self.assertEqual(status, 200, body[:200])
        self.assertIn(f"/report/story/{story_id}", body)
        status, _, body = guest.request("GET", f"/posts/{post_id}/comments")
        self.assertEqual(status, 200)

    # ---------- P1-2 ----------
    def test_block_filter_api_card_notifications(self):
        author = self._register("f6blockauthor")
        blocker = self._register("f6blocker")
        author.request("POST", "/posts", data={
            "csrf_token": author.csrf(), "body": "публічний допис"})
        post_id = self._sql("SELECT id FROM posts WHERE author_id = ?",
                            (self._uid("f6blockauthor"),))[0][0]
        status, _, body = blocker.request("GET", f"/api/v1/posts/{post_id}")
        self.assertEqual(status, 200, body)
        self._sql(
            "INSERT INTO notifications (user_id, actor_id, kind, post_id,"
            " created_at) VALUES (?, ?, 'like', ?,"
            " '2026-12-14T00:00:00+00:00')",
            (self._uid("f6blocker"), self._uid("f6blockauthor"), post_id))
        status, _, body = blocker.request(
            "POST", "/users/f6blockauthor/block",
            data={"csrf_token": blocker.csrf()})
        self.assertIn(status, (200, 303), body)
        status, _, _ = blocker.request("GET", f"/api/v1/posts/{post_id}")
        self.assertEqual(status, 404)
        status, _, _ = blocker.request("GET", "/card/f6blockauthor")
        self.assertEqual(status, 404)
        status, _, body = blocker.request("GET", "/api/v1/notifications")
        self.assertEqual(status, 200)
        self.assertNotIn("f6blockauthor", body)
        status, _, body = blocker.request("GET", "/notifications")
        self.assertEqual(status, 200)
        self.assertNotIn("f6blockauthor", body)

    def test_minor_card_hidden(self):
        self._register("f6teen", dob="2011-01-01")  # 15 років
        guest = Client(self.port)
        status, _, _ = guest.request("GET", "/card/f6teen")
        self.assertEqual(status, 404)
        status, _, _ = guest.request("GET", "/card/f6teen.svg")
        self.assertEqual(status, 404)

    # ---------- P1-3 ----------
    def test_cleanup_expired_erases_story_family(self):
        stem = "a" * 32
        for name in (f"{stem}.mp4", f"{stem}-480p.mp4", f"{stem}.poster.jpg"):
            (self.uploads / name).write_bytes(b"x")
        hls = self.uploads / f"{stem}-hls"
        hls.mkdir(exist_ok=True)
        (hls / "seg000.ts").write_bytes(b"x")
        self._register("f6cleanup")
        uid = self._uid("f6cleanup")
        self._sql(
            "INSERT INTO stories (user_id, body, image_name, created_at,"
            " expires_at) VALUES (?, '', ?, '2020-01-01T00:00:00+00:00',"
            " '2020-01-02T00:00:00+00:00')", (uid, f"{stem}.mp4"))
        counts = social_app.cleanup_expired(self.db, str(self.uploads))
        self.assertGreaterEqual(counts["stories"], 1)
        self.assertFalse((self.uploads / f"{stem}.mp4").exists())
        self.assertFalse((self.uploads / f"{stem}-480p.mp4").exists())
        self.assertFalse((self.uploads / f"{stem}.poster.jpg").exists())
        self.assertFalse(hls.exists())

    def test_delete_account_erases_voice_and_product_photos(self):
        user = self._register("f6gone")
        other = self._register("f6stays")
        uid, oid = self._uid("f6gone"), self._uid("f6stays")
        voice = "b" * 32 + ".webm"
        photo = "c" * 32 + ".jpg"
        (self.uploads / voice).write_bytes(b"x")
        (self.uploads / photo).write_bytes(b"x")
        self._sql(
            "INSERT INTO messages (sender_id, recipient_id, body,"
            " voice_name, created_at) VALUES (?, ?, '', ?,"
            " '2026-12-01T00:00:00+00:00')", (uid, oid, voice))
        self._sql(
            "INSERT INTO product_submissions (brand_id, title, slot,"
            " photos_json, created_at, updated_at) VALUES (?, 'річ',"
            " 'top', ?, '2026-12-01T00:00:00+00:00',"
            " '2026-12-01T00:00:00+00:00')",
            (uid, json.dumps([photo])))
        status, _, body = user.post_json("/settings/delete-account", {
            "csrf_token": user.csrf(), "confirm_username": "f6gone",
            "password": PW})
        self.assertEqual(status, 200, body)
        self.assertFalse((self.uploads / voice).exists())
        self.assertFalse((self.uploads / photo).exists())


if __name__ == "__main__":
    unittest.main()

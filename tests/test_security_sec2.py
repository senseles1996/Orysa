"""Аудит audit-sec2: профіль/аватар/субтитри/бізнес/отримувач грошей."""
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class Sec2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_minor_profile_avatar_captions_business(self):
        kid = self.register("sec2kid", dob="2011-01-01")
        adult = self.register("sec2adult")
        conn = sqlite3.connect(self.db_path)
        kid_id = conn.execute(
            "SELECT id FROM users WHERE username='sec2kid'").fetchone()[0]
        conn.execute(
            "UPDATE users SET bio='СЕКРЕТНЕ БІО', is_business=1,"
            " business_name='FakeBrand' WHERE id=?", (kid_id,))
        cur = conn.execute(
            "INSERT INTO posts (author_id, body, captions, created_at)"
            " VALUES (?, 'відео', '[00:01] СЕКРЕТНІ СУБТИТРИ',"
            " '2026-12-14T00:00:00+00:00')", (kid_id,))
        post_id = cur.lastrowid
        conn.commit(); conn.close()

        guest = Client(self.port)
        for client in (guest, adult):
            status, _, body = client.request("GET", "/profile/sec2kid")
            self.assertEqual(status, 200)
            self.assertNotIn("СЕКРЕТНЕ БІО", body)
            self.assertNotIn("FakeBrand", body)
            status, _, _ = client.request("GET", "/api/avatar/sec2kid")
            self.assertEqual(status, 404)
            status, _, body = client.request(
                "GET", f"/posts/{post_id}/captions.vtt")
            self.assertEqual(status, 404)
            self.assertNotIn("СЕКРЕТНІ", body)

        # Свій профіль і субтитри дитині доступні.
        status, _, body = kid.request("GET", "/profile/sec2kid")
        self.assertIn("СЕКРЕТНЕ БІО", body)
        status, _, body = kid.request(
            "GET", f"/posts/{post_id}/captions.vtt")
        self.assertEqual(status, 200)
        self.assertIn("СЕКРЕТНІ", body)

        # Бізнес-налаштування неповнолітньому заборонені гейтом 18+.
        status, _, _ = kid.request("POST", "/settings/business", data={
            "business_name": "Nike Official", "business_category": "shop"})
        self.assertEqual(status, 403)

    def test_pay_split_minor_recipient_rejected(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        adult_id = conn.execute(
            "SELECT id FROM users WHERE username='sec2adult'").fetchone()[0]
        kid_id = conn.execute(
            "SELECT id FROM users WHERE username='sec2kid'").fetchone()[0]
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, 5000)"
            " ON CONFLICT(user_id) DO UPDATE SET balance=5000", (adult_id,))
        conn.commit()
        with self.assertRaises(social_app._RaceLost):
            social_app.pay_split(conn, adult_id, kid_id, 1000,
                                 "channel", 1)
        conn.rollback(); conn.close()


if __name__ == "__main__":
    unittest.main()

class Sec2GroupsDmTest(Sec2Test):
    def test_adult_cannot_join_minor_group_or_dm_kid(self):
        kid = self.register("sec2kid2", dob="2011-06-01")
        adult = self.register("sec2adult2")
        conn = sqlite3.connect(self.db_path)
        kid_id = conn.execute(
            "SELECT id FROM users WHERE username='sec2kid2'").fetchone()[0]
        adult_id = conn.execute(
            "SELECT id FROM users WHERE username='sec2adult2'").fetchone()[0]
        conn.execute(
            "INSERT INTO groups (slug, name, owner_id, privacy, created_at)"
            " VALUES ('kidclub', 'Дитячий клуб', ?, 'public',"
            " '2026-12-14T00:00:00+00:00')", (kid_id,))
        gid = conn.execute(
            "SELECT id FROM groups WHERE slug='kidclub'").fetchone()[0]
        conn.execute(
            "INSERT INTO group_members (group_id, user_id, role, joined_at)"
            " VALUES (?, ?, 'owner', '2026-12-14T00:00:00+00:00')",
            (gid, kid_id))
        conn.execute(
            "INSERT INTO group_channels (group_id, name, kind, created_by,"
            " created_at) VALUES (?, 'чат', 'chat', ?,"
            " '2026-12-14T00:00:00+00:00')", (gid, kid_id))
        ch = conn.execute(
            "SELECT id FROM group_channels WHERE group_id=?",
            (gid,)).fetchone()[0]
        conn.execute(
            "INSERT INTO channel_messages (channel_id, author_id, body,"
            " created_at) VALUES (?, ?, 'СЕКРЕТ КАНАЛУ',"
            " '2026-12-14T00:00:00+00:00')", (ch, kid_id))
        # mutual follows adult<->kid
        conn.execute("INSERT INTO follows (follower_id, following_id,"
                     " created_at) VALUES (?, ?, '2026-12-14')",
                     (adult_id, kid_id))
        conn.execute("INSERT INTO follows (follower_id, following_id,"
                     " created_at) VALUES (?, ?, '2026-12-14')",
                     (kid_id, adult_id))
        conn.commit(); conn.close()

        status, _, _ = adult.post_json("/groups/kidclub/join", {})
        self.assertEqual(status, 403)
        status, _, body = adult.request(
            "GET", f"/groups/kidclub/channels/{ch}")
        self.assertEqual(status, 403)
        self.assertNotIn("СЕКРЕТ КАНАЛУ", body)
        status, _, _ = adult.post_json(
            "/messages/sec2kid2", {"body": "привіт"})
        self.assertEqual(status, 403)
        status, _, _ = adult.post_json(
            "/calls", {"to": "sec2kid2", "mode": "video"})
        self.assertEqual(status, 403)
        # учасники дитячої групи дорослому не перераховуються
        status, _, body = adult.request("GET", "/groups/kidclub")
        self.assertNotIn("@sec2kid2", body)

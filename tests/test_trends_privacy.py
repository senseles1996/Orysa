"""Тренди й suggest: теги приватних/дитячих/групових дописів не витікають."""

import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class TrendsPrivacyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "test.db")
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

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_nagle_disabled(self):
        self.assertTrue(social_app.SocialHandler.disable_nagle_algorithm)

    def test_private_and_minor_tags_hidden(self):
        adult = self.register("trend_adult")
        self.register("trend_teen", dob="2012-01-01")
        self.register("trend_priv")
        status, _, body = adult.request(
            "POST", "/api/v1/posts",
            json_body={"body": "Публічно #відкритий"},
            headers={"X-CSRF-Token": adult.csrf()})
        self.assertEqual(status, 201, body)
        with social_app.connect(self.db) as conn:
            ids = {r["username"]: r["id"] for r in conn.execute(
                "SELECT id, username FROM users")}
            conn.execute("UPDATE users SET is_private = 1 WHERE id = ?",
                         (ids["trend_priv"],))
            now = social_app.now_iso()
            for author, tag, audience in (
                    (ids["trend_teen"], "дитячий", "public"),
                    (ids["trend_priv"], "приватний", "public"),
                    (ids["trend_adult"], "близький", "close")):
                cur = conn.execute(
                    "INSERT INTO posts (author_id, body, audience,"
                    " created_at) VALUES (?, ?, ?, ?)",
                    (author, f"пост #{tag}", audience, now))
                conn.execute(
                    "INSERT INTO post_tags (post_id, tag) VALUES (?, ?)",
                    (cur.lastrowid, tag))
            conn.commit()
            social_app.SocialHandler.refresh_trend_aggregates(conn)
            tags = {r["tag"] for r in conn.execute(
                "SELECT tag FROM trend_aggregates")}
        self.assertIn("відкритий", tags)
        self.assertNotIn("дитячий", tags)
        self.assertNotIn("приватний", tags)
        self.assertNotIn("близький", tags)
        guest = Client(self.port)
        for query in ("дитячий", "приватний", "близький"):
            from urllib.parse import quote
            status, _, body = guest.request(
                "GET", f"/api/search/suggest?q={quote(query)}")
            self.assertEqual(status, 200, body)
            self.assertNotIn(query, body)


if __name__ == "__main__":
    unittest.main()

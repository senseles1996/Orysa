"""QA P0: видимість дописів, групові чати дітей, подарунки, приватність."""
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class SecurityQa2Test(unittest.TestCase):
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

    def test_close_post_not_actionable_or_repostable(self):
        author = self.register("qa_author")
        stranger = self.register("qa_stranger")
        status, _, body = author.post_json("/posts", {
            "body": "CLOSE-ONLY", "audience": "close"})
        self.assertEqual(status, 201, body)
        post_id = json.loads(body)["id"]
        for path, payload in (
                (f"/posts/{post_id}/like", {}),
                (f"/posts/{post_id}/comments", {"body": "hi"}),
                (f"/posts/{post_id}/bookmark", {}),
                ("/posts", {"body": "", "repost_of": post_id})):
            status, _, _ = stranger.post_json(path, payload)
            self.assertIn(status, (403, 404), path)

    def test_minor_private_and_group_chat_and_gift(self):
        adult = self.register("qa_adult")
        kid = self.register("qa_kid", dob="2012-01-01")
        status, _, body = kid.post_json(
            "/settings/privacy", {"is_private": "0"})
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body)["is_private"])
        # Дитина не створює груповий чат із дорослим незнайомцем.
        status, _, _ = kid.post_json("/chats", {
            "title": "x", "usernames": ["qa_adult"]})
        self.assertEqual(status, 403)
        # Подарунок дитині заборонено.
        status, _, _ = adult.post_json(
            "/users/qa_kid/gift", {"gift_key": "rose"})
        self.assertEqual(status, 403)
        conn = sqlite3.connect(self.db_path)
        row = conn.execute(
            "SELECT is_private FROM users WHERE username='qa_kid'"
        ).fetchone()
        conn.close()
        self.assertEqual(row[0], 1)


if __name__ == "__main__":
    unittest.main()

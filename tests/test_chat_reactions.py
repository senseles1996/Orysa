"""Чати №84: typing, реакції, відповідь-цитата."""
import json
import os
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


class ChatReactionsTest(unittest.TestCase):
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_typing_reaction_reply(self):
        a = self.register("chata")
        b = self.register("chatb")
        status, _, body = a.post_json(
            "/messages/chatb", {"body": "Привіт!"})
        self.assertEqual(status, 201, body)
        msg_id = json.loads(body)["id"]
        status, _, _ = b.post_json("/messages/chata/typing")
        self.assertEqual(status, 200)
        status, _, body = a.request("GET", "/messages/chatb")
        self.assertIn("друкує…", body)
        status, _, _ = b.post_json(
            f"/messages/chata/{msg_id}/react", {"emoji": "🔥"})
        self.assertEqual(status, 200)
        status, _, body = b.post_json(
            "/messages/chata", {"body": "І тобі!", "reply_to": msg_id})
        self.assertEqual(status, 201, body)
        status, _, body = a.request("GET", "/messages/chatb")
        self.assertIn("bubble-quote", body)
        self.assertIn("🔥 1", body)
        # Чужа реакція на чуже повідомлення заборонена.
        c = self.register("chatc")
        status, _, _ = c.post_json(
            f"/messages/chata/{msg_id}/react", {"emoji": "🔥"})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()

"""Крайні випадки: величезні параметри, емодзі, порожні тіла."""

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


class EdgeCasesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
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

    def test_huge_page_params_do_not_500(self):
        guest = Client(self.port)
        for path in ("/?page=999999999999999999999", "/?page=-5",
                     "/?page=abc", "/?before=999999999999999999",
                     "/search?q=" + "%D1%8F" * 5000, "/watch?page=0"):
            status, _, _ = guest.request("GET", path)
            self.assertLess(status, 500, path)

    def test_malformed_paths_do_not_500_or_leak(self):
        guest = Client(self.port)
        for path in ("/posts/abc", "/posts/-1", "/posts/0",
                     "/posts/99999999999999999999", "/profile/%00",
                     "/api/v1/posts/abc", "/search?q=%00%00",
                     "/communities/%2e%2e%2f", "/static/../app.py",
                     "/static/%2e%2e/app.py", "/uploads/../app.py",
                     "/?lang=xx", "/card/%00",
                     "/verify/item?code=" + "x" * 5000):
            status, _, body = guest.request("GET", path)
            self.assertLess(status, 500, path)
            self.assertNotIn("PBKDF2", body)

    def test_bad_registration_inputs_rejected(self):
        base = {"display_name": "Edge", "password": "secret-password-1",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"}
        cases = [
            {**base, "username": "edge_future",
             "date_of_birth": "2999-01-01"},
            {**base, "username": "edge_baddob",
             "date_of_birth": "not-a-date"},
            {**base, "username": "edge_longname",
             "display_name": "я" * 5000},
            {**base, "username": "a" * 500},
        ]
        for data in cases:
            client = Client(self.port)
            status, _, _ = client.request("POST", "/register", data=data)
            self.assertEqual(status, 400, data["username"][:20])
            self.assertNotIn("session", client.cookies)

    def test_emoji_username_rejected(self):
        guest = Client(self.port)
        status, _, _ = guest.request("POST", "/register", data={
            "username": "😀😀😀", "display_name": "Емодзі",
            "password": "secret-password-1",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertNotEqual(status, 303)
        self.assertNotIn("session", guest.cookies)

    def test_empty_and_huge_post_rejected(self):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": "edgeuser", "display_name": "Edge",
            "password": "secret-password-1",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        csrf = client.csrf()
        for text in ("", "   ", "я" * 100000):
            status, _, _ = client.request(
                "POST", "/posts",
                data={"body": text, "csrf_token": csrf})
            self.assertLess(status, 500)
            self.assertNotEqual(status, 303)


if __name__ == "__main__":
    unittest.main()

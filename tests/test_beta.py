"""Закрита бета: заявки, інвайти з хешем коду, фідбек, бейдж."""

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


class BetaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_beta_flow(self):
        guest = Client(self.port)
        status, _, body = guest.request("GET", "/beta")
        self.assertEqual(status, 200)
        self.assertIn("Закрита бета", body)
        status, _, body = guest.post_json(
            "/beta/apply", {"name": "Тестер", "contact": "tester@example.com",
                            "language": "uk",
                            "device": "Android", "interest": "design",
                            "agree": "1"}, csrf=False)
        self.assertEqual(status, 201, body)
        status, _, _ = guest.post_json(
            "/beta/apply", {"name": "Без згоди"}, csrf=False)
        self.assertEqual(status, 400)

        admin = self.register("beta_admin")
        tester = self.register("beta_tester")
        other = self.register("beta_other")
        # Не-адмін інвайт не створює.
        status, _, _ = tester.post_json("/beta/invites", {"wave": 1})
        self.assertEqual(status, 403)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1"
                         " WHERE username = 'beta_admin'")
        status, _, body = admin.post_json(
            "/beta/invites", {"wave": 1, "max_uses": 1, "days": 30})
        self.assertEqual(status, 201, body)
        code = json.loads(body)["code"]
        with sqlite3.connect(self.db_path) as conn:
            stored = conn.execute(
                "SELECT code_hash FROM beta_invites").fetchone()[0]
        self.assertNotEqual(stored, code)  # у базі лише хеш

        status, _, _ = tester.post_json("/beta/redeem", {"code": "хибний"})
        self.assertEqual(status, 400)
        status, _, body = tester.post_json("/beta/redeem", {"code": code})
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body)["beta_tester"])
        # Код на одне використання вичерпаний.
        status, _, _ = other.post_json("/beta/redeem", {"code": code})
        self.assertEqual(status, 400)

        status, _, body = tester.request("GET", "/profile/beta_tester")
        self.assertEqual(status, 200)
        self.assertIn("Бета-тестер", body)

        status, _, body = tester.post_json(
            "/beta/feedback", {"kind": "bug", "rating": 4,
                               "page": "/avatar", "body": "Кнопка з'їхала"})
        self.assertEqual(status, 201, body)
        status, _, body = tester.request("GET", "/beta")
        self.assertIn("Ви бета-тестер", body)
        self.assertIn("bug", body)


if __name__ == "__main__":
    unittest.main()


class BootstrapSecretTest(unittest.TestCase):
    def test_first_account_requires_bootstrap_secret(self):
        tmp = tempfile.TemporaryDirectory()
        db_path = str(Path(tmp.name) / "boot.db")
        old = {k: os.environ.get(k) for k in
               ("REGISTRATION_MODE", "BOOTSTRAP_SECRET")}
        os.environ["REGISTRATION_MODE"] = "invite"
        os.environ["BOOTSTRAP_SECRET"] = "boot-secret-1234567890abcdefghij"
        server = social_app.make_server("127.0.0.1", 0, db_path)
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            guest = Client(port)
            data = {"username": "owner_one", "display_name": "Owner",
                    "password": "secret123",
                    "date_of_birth": "1990-01-01", "rules_accepted": "1"}
            status, _, _ = guest.request("POST", "/register", data=data)
            self.assertEqual(status, 400)
            status, _, body = guest.request(
                "POST", "/register",
                data={**data, "invite_code": "boot-secret-1234567890abcdefghij"})
            self.assertEqual(status, 303, body)
        finally:
            server.shutdown()
            server.server_close()
            tmp.cleanup()
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

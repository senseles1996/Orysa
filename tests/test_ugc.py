"""UGC-дизайнери: права, анти-копія, модерація, публікація видання."""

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


class UgcTest(unittest.TestCase):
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

    def submit(self, client, title="Світанкове худі", rights="1"):
        field, values = next(iter(social_app.ITEM_RARITY.items()))
        return client.request(
            "POST", "/designer/submit",
            data={"csrf_token": client.csrf(), "title": title,
                  "field": field, "value": next(iter(values)),
                  "edition_size": "50", "price_coins": "200",
                  "royalty_percent": "5", "rights_confirmed": rights})

    def test_designer_flow(self):
        designer = self.register("ugc_designer")
        status, _, body = designer.request("GET", "/designer")
        self.assertEqual(status, 200)
        self.assertIn("80%", body)

        status, _, _ = self.submit(designer, rights="")
        self.assertEqual(status, 400)  # без підтвердження прав — ні

        status, _, body = self.submit(designer)
        self.assertEqual(status, 303, body)

        # Копія чужої речі — конфлікт.
        copycat = self.register("ugc_copycat")
        status, _, _ = self.submit(copycat)
        self.assertEqual(status, 409)

        # Не модератор не публікує.
        with sqlite3.connect(self.db_path) as conn:
            sub_id = conn.execute(
                "SELECT id FROM ugc_submissions").fetchone()[0]
        status, _, _ = designer.request(
            "POST", f"/designer/review/{sub_id}/approve",
            data={"csrf_token": designer.csrf()})
        self.assertEqual(status, 403)

        admin = self.register("ugc_admin")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1"
                         " WHERE username = 'ugc_admin'")
            conn.commit()
        status, _, body = admin.request(
            "POST", f"/designer/review/{sub_id}/approve",
            data={"csrf_token": admin.csrf()})
        self.assertEqual(status, 303, body)
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT creator_type, title FROM limited_editions"
            ).fetchone()
        self.assertEqual(row, ("ugc", "Світанкове худі"))
        _, _, body = designer.request("GET", "/designer")
        self.assertIn("опубліковано", body)

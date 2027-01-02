"""Аудит shop-media F2: скасування Orysa+ не спалює оплачений період.

Скасування ставить status='cancelled', але бенефіти чинні до renews_at;
повторна підписка в межах оплаченого періоду поновлює той самий рядок
без повторного списання 500 монет. Після завершення періоду нова
підписка списує повну ціну й створює новий період — як раніше.

Запуск із кореня проєкту:  python3 -m unittest discover -s tests -v
"""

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


class PlusCancelAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, display_name=None):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username,
                  "display_name": display_name or username.title(),
                  "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def post_form(self, client, path, data=None):
        payload = dict(data or {})
        payload["csrf_token"] = client.csrf()
        return client.request("POST", path, data=payload)

    def db(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return conn.execute(sql, params).fetchall()

    def db_write(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(sql, params)
            conn.commit()

    def user_id(self, username):
        return self.db("SELECT id FROM users WHERE username = ?",
                       (username,))[0]["id"]

    def balance(self, uid):
        rows = self.db("SELECT balance FROM wallets WHERE user_id = ?",
                       (uid,))
        return rows[0]["balance"] if rows else 0

    def funded_user(self, username):
        client = self.register(username)
        uid = self.user_id(username)
        self.db_write(
            "INSERT INTO wallets (user_id, balance) VALUES (?, 2000)"
            " ON CONFLICT(user_id) DO UPDATE SET balance = 2000", (uid,))
        return client, uid

    def subs(self, uid):
        return self.db(
            "SELECT * FROM subscriptions WHERE user_id = ? ORDER BY id",
            (uid,))

    def test_cancel_keeps_paid_period_badge(self):
        user, uid = self.funded_user("plus_keeper")
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        status, _, _ = self.post_form(user, "/plus/cancel")
        self.assertEqual(status, 303)
        sub = self.subs(uid)[0]
        self.assertEqual(sub["status"], "cancelled")
        # Оплачений період не згорів: бейдж Orysa+ лишається в профілі
        _, _, profile = user.request("GET", "/profile/plus_keeper")
        self.assertIn("Orysa+", profile)

    def test_resume_after_cancel_no_double_charge(self):
        user, uid = self.funded_user("plus_resumer")
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        first = self.subs(uid)[0]
        self.assertEqual(self.balance(uid), 2000 - 500)
        status, _, _ = self.post_form(user, "/plus/cancel")
        self.assertEqual(status, 303)
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        # Жодного повторного списання, той самий рядок і той самий період
        self.assertEqual(self.balance(uid), 2000 - 500)
        rows = self.subs(uid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "active")
        self.assertIsNone(rows[0]["cancelled_at"])
        self.assertEqual(rows[0]["renews_at"], first["renews_at"])

    def test_resubscribe_after_period_expired_charges_again(self):
        user, uid = self.funded_user("plus_expired")
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        status, _, _ = self.post_form(user, "/plus/cancel")
        self.assertEqual(status, 303)
        # Оплачений період минув
        self.db_write(
            "UPDATE subscriptions SET renews_at = '2000-01-01T00:00:00'"
            " WHERE user_id = ?", (uid,))
        _, _, profile = user.request("GET", "/profile/plus_expired")
        self.assertNotIn("Orysa+", profile)
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        # Нова підписка — нове списання й новий рядок періоду
        self.assertEqual(self.balance(uid), 2000 - 1000)
        rows = self.subs(uid)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[-1]["status"], "active")
        self.assertGreater(rows[-1]["renews_at"], "2000-01-02")

    def test_pricing_offers_resume_after_cancel(self):
        user, uid = self.funded_user("plus_pricing")
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        status, _, _ = self.post_form(user, "/plus/cancel")
        self.assertEqual(status, 303)
        _, _, pricing = user.request("GET", "/pricing")
        self.assertIn("Поновити Orysa+", pricing)
        self.assertIn("оплачений період не згорає", pricing)
        self.assertNotIn("Спробувати Orysa+", pricing)


if __name__ == "__main__":
    unittest.main()

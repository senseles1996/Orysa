"""Монетизація №69: тарифи як дані, канали/квитки 90/10 у ledger."""

import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
import pricing  # noqa: E402
from test_app import Client  # noqa: E402


class MonetizationTest(unittest.TestCase):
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

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def grant(self, username, amount):
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username = ?",
                               (username,)).fetchone()[0]
            conn.execute(
                "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
                " ON CONFLICT(user_id) DO UPDATE SET"
                " balance = balance + excluded.balance", (uid, amount))
            conn.execute(
                "INSERT INTO coin_transactions (user_id, amount, reason,"
                " created_at) VALUES (?, ?, 'test_grant', ?)",
                (uid, amount, social_app.now_iso()))

    def balance(self, username):
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT w.balance FROM wallets w JOIN users u"
                " ON u.id = w.user_id WHERE u.username = ?",
                (username,)).fetchone()
        return row[0] if row else 0

    def test_tariffs_and_commissions(self):
        self.assertEqual(pricing.BUSINESS_PLANS["pro"]["price_usd_month"], 49)
        self.assertEqual(pricing.API_PLANS["growth"]["price_usd_month"], 99)
        self.assertEqual(
            pricing.COMMISSIONS["community_channel_percent"], 10)
        self.assertEqual(pricing.COMMISSIONS["event_ticket_percent"], 10)

        owner = self.register("money_owner")
        buyer = self.register("money_buyer")
        teen_dob = (datetime.now(timezone.utc)
                    - timedelta(days=365 * 15)).strftime("%Y-%m-%d")
        teen = self.register("money_teen", teen_dob)
        self.grant("money_buyer", 1000)
        self.grant("money_teen", 1000)

        status, _, body = owner.post_json(
            "/groups", {"name": "Гроші", "slug": "money-group"})
        self.assertEqual(status, 201, body)
        status, _, body = buyer.post_json(
            "/groups/money-group/join", {})
        self.assertIn(status, (200, 303), body)
        status, _, body = owner.post_json(
            "/groups/money-group/channels",
            {"name": "Преміум", "kind": "chat", "price_coins": 100})
        self.assertEqual(status, 201, body)
        channel_id = json.loads(body)["id"]

        # Paywall без доступу, неповнолітньому купівля заборонена (18+).
        status, _, body = buyer.request(
            "GET", f"/groups/money-group/channels/{channel_id}")
        self.assertIn("Власник спільноти отримає 90", body)
        status, _, _ = teen.post_json(
            f"/groups/money-group/channels/{channel_id}/buy", {})
        self.assertEqual(status, 403)

        before_owner = self.balance("money_owner")
        status, _, body = buyer.post_json(
            f"/groups/money-group/channels/{channel_id}/buy", {})
        self.assertEqual(status, 200, body)
        data = json.loads(body)
        self.assertEqual((data["owner_share"], data["platform_share"]),
                         (90, 10))
        self.assertEqual(self.balance("money_owner") - before_owner, 90)
        self.assertEqual(self.balance("money_buyer"), 900)
        status, _, _ = buyer.post_json(
            f"/groups/money-group/channels/{channel_id}/buy", {})
        self.assertEqual(status, 400)  # дубль не списує вдруге
        self.assertEqual(self.balance("money_buyer"), 900)

        # Квиток на подію міста.
        future = (datetime.now(timezone.utc)
                  + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        status, _, body = owner.post_json(
            "/city/events", {"city": "Київ", "title": "Зустріч",
                             "place": "Парк", "starts_at": future,
                             "price_coins": 50})
        self.assertEqual(status, 201, body)
        event_id = json.loads(body)["id"]
        # Безкоштовний RSVP на платну подію заборонено.
        status, _, _ = buyer.request(
            "POST", f"/city/events/{event_id}/rsvp",
            data={"csrf_token": buyer.csrf()})
        self.assertEqual(status, 403)
        status, _, body = buyer.post_json(
            f"/city/events/{event_id}/ticket", {})
        self.assertEqual(status, 200, body)
        data = json.loads(body)
        self.assertEqual((data["organizer_share"], data["platform_share"]),
                         (45, 5))

        with sqlite3.connect(self.db_path) as conn:
            ledger = dict(conn.execute(
                "SELECT stream, SUM(amount_coins) FROM platform_ledger"
                " GROUP BY stream").fetchall())
        self.assertEqual(ledger["community_channel_platform"], 10)
        self.assertEqual(ledger["event_ticket_platform"], 5)

        # Тарифи на /pricing, жодних текстів про токен у продукті.
        status, _, body = buyer.request("GET", "/pricing")
        self.assertEqual(status, 200)
        for marker in ("Тарифи бізнес-сторінок", "Pro", "$49",
                       "Тарифи API", "Growth", "$99"):
            self.assertIn(marker, body)
        self.assertNotIn("токен", body.lower().replace("токени доступу", ""))

        # Дохід за потоками у власника.
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1"
                         " WHERE username = 'money_owner'")
        status, _, body = owner.request("GET", "/owner/finance")
        self.assertEqual(status, 200)
        self.assertIn("Дохід за потоками", body)
        self.assertIn("Канали спільнот (10%)", body)
        self.assertIn("10 <svg class=\"icon coin-inline\"", body)


if __name__ == "__main__":
    unittest.main()

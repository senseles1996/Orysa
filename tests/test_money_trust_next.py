"""Наступні кроки dir-money і dir-moderation (2026-12-14):
єдине правило округлення комісій в одному місці (на користь
отримувача, консервація суми) і медіанний час рішення модерації
в публічних агрегатах /trust з порогом приватності 10.
"""
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class RoundingRuleTest(unittest.TestCase):
    def test_conservation_for_all_prices(self):
        for price in range(0, 1000):
            for commission in (5, 10, 15, 20, 30):
                recipient, platform = social_app.recipient_split(
                    price, commission)
                self.assertEqual(recipient + platform, price)
                self.assertEqual(platform,
                                 social_app.fee_share(price, commission))
                # Комісія — floor: платформа ніколи не округлює вгору.
                self.assertLessEqual(platform * 100,
                                     price * commission)
                if price:
                    self.assertGreater((platform + 1) * 100,
                                       price * commission)

    def test_creator_share_is_ceil_and_matches_split(self):
        for price in range(0, 1000):
            share = social_app.creator_share(price)
            # 70% авторові, округлення вгору на його користь.
            self.assertGreaterEqual(share * 100, price * 70)
            if price:
                self.assertLess((share - 1) * 100, price * 70)
            self.assertEqual(
                share, social_app.recipient_split(price, 30)[0])
            self.assertEqual(share + (price - share), price)

    def test_known_values(self):
        # Подарунок за 15: автор 11 (ceil 10.5), платформа 4.
        self.assertEqual(social_app.creator_share(15), 11)
        self.assertEqual(social_app.recipient_split(15, 30), (11, 4))
        # Дроп за 101, бренд 15%: автор 86, платформа 15.
        self.assertEqual(social_app.recipient_split(101, 15), (86, 15))
        # Перепродаж: роялті й комісія — floor, залишок продавцю.
        self.assertEqual(social_app.fee_share(101, 10), 10)
        self.assertEqual(social_app.fee_share(101, 5), 5)


class TrustDecisionTimeTest(unittest.TestCase):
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

    def _register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "Str0ng!Pass",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_median_hidden_below_threshold_then_shown(self):
        guest = Client(self.port)
        _, _, body = guest.request("GET", "/trust")
        self.assertIn("Медіанний час рішення за скаргою", body)
        self.assertIn("ще недостатньо даних", body)
        self._register("trust_reporter")
        now = datetime.now(timezone.utc)
        created = (now - timedelta(hours=2)).isoformat(timespec="seconds")
        resolved = (now - timedelta(hours=1)).isoformat(timespec="seconds")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'trust_reporter'"
            ).fetchone()[0]
            for i in range(12):
                conn.execute(
                    "INSERT INTO reports (reporter_id, target_type,"
                    " target_id, category, reason, status, created_at,"
                    " resolved_at) VALUES (?, 'post', ?, 'spam', 'x',"
                    " 'resolved', ?, ?)",
                    (uid, 1000 + i, created, resolved))
            conn.commit()
        _, _, body = guest.request("GET", "/trust")
        self.assertIn("Медіанний час рішення за скаргою: 60 хв", body)

    def test_gift_ledger_uses_creator_share(self):
        sender = self._register("round_sender")
        self._register("round_author")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'round_sender'"
            ).fetchone()[0]
            social_app.earn_coins(conn, uid, "season")  # +100
            conn.commit()
        status, _, body = sender.post_json(
            "/users/round_author/gift", {"gift_key": "sun"})
        self.assertEqual(status, 201, body)
        with social_app.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT coins, author_share, platform_share"
                " FROM gift_ledger ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(tuple(row), (15, 11, 4))


if __name__ == "__main__":
    unittest.main()

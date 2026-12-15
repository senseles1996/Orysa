"""Watchlist маркетплейсу, історія цін, ціна в доларах (№85)."""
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


class MarketWatchTest(unittest.TestCase):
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

    def test_watch_alert_and_price_history(self):
        seller = self.register("sellerw")
        watcher = self.register("watcherw")
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        seller_id = conn.execute(
            "SELECT id FROM users WHERE username='sellerw'").fetchone()[0]
        cur = conn.execute(
            "INSERT INTO limited_editions (creator_id, field, value, title,"
            " edition_size, price_coins, created_at)"
            " VALUES (?, 'top', 'hoodie', 'Худі світанку', 10, 1200,"
            " '2026-12-14T00:00:00+00:00')", (seller_id,))
        edition_id = cur.lastrowid
        cur = conn.execute(
            "INSERT INTO edition_items (edition_id, serial, owner_id,"
            " price_paid, acquired_at) VALUES (?, 1, ?, 1200,"
            " '2026-12-01T00:00:00+00:00')", (edition_id, seller_id))
        item_id = cur.lastrowid
        conn.execute(
            "INSERT INTO ownership_history (item_id, from_user_id,"
            " to_user_id, price_coins, kind, created_at)"
            " VALUES (?, NULL, ?, 1200, 'mint',"
            " '2026-12-01T00:00:00+00:00')", (item_id, seller_id))
        conn.commit()
        conn.close()

        status, _, body = watcher.request("GET", "/marketplace")
        self.assertEqual(status, 200)
        self.assertIn("≈ $12.00", body)          # ціна не лише в монетах
        self.assertIn("Угод: 1", body)           # історія цін
        self.assertIn("Стежити за річчю", body)

        status, _, _ = watcher.post_json(
            f"/marketplace/editions/{edition_id}/watch")
        self.assertIn(status, (200, 303))
        # Продавець виставляє річ — спостерігач отримує алерт watch.
        status, _, body = seller.post_json(
            f"/marketplace/items/{item_id}/list", {"price_coins": 1500})
        self.assertIn(status, (200, 201, 303), body)
        status, _, body = watcher.request("GET", "/notifications")
        self.assertEqual(status, 200)
        self.assertIn("виставив(ла) на продаж річ", body)
        # Кнопка купівлі перепродажу існує.
        status, _, body = watcher.request("GET", "/marketplace")
        self.assertIn("/marketplace/listings/", body)
        self.assertIn("≈ $15.00", body)
        # Повторний тап — вихід зі списку.
        watcher.post_json(f"/marketplace/editions/{edition_id}/watch")
        conn = sqlite3.connect(self.db_path)
        count = conn.execute(
            "SELECT COUNT(*) FROM edition_watchlist").fetchone()[0]
        conn.close()
        self.assertEqual(count, 0)

    def test_coins_usd(self):
        self.assertEqual(social_app.coins_usd(500), "≈ $5.00")
        self.assertEqual(social_app.coins_usd(99), "≈ $0.99")


if __name__ == "__main__":
    unittest.main()

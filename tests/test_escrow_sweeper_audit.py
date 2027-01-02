"""Аудит shop-media F3: фоновий свіпер escrow у cleanup_expired.

Прострочені пропозиції (72 год) раніше закінчувались лише «ліниво» —
при візиті на /wallet чи /marketplace. Якщо ніхто ці сторінки не
відкривав, ескроу покупця лишалось замороженим безстроково, а слот
відкритих пропозицій (макс. 10) — зайнятим. cleanup_expired (стартовий
свіп застосунку) пропозицій не торкався взагалі.
"""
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class EscrowSweeperAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.uploads = str(Path(cls.tmp.name) / "uploads")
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

    # -- helpers (за зразком test_market_offers) -------------------------
    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def sql(self, query, params=()):
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute(query, params).fetchall()
        conn.commit()
        conn.close()
        return rows

    def balance(self, username):
        rows = self.sql(
            "SELECT w.balance FROM wallets w JOIN users u"
            " ON u.id = w.user_id WHERE u.username = ?", (username,))
        return rows[0][0] if rows else 0

    def seed_listing(self, seller_name, price=1000):
        seller_id = self.sql(
            "SELECT id FROM users WHERE username = ?",
            (seller_name,))[0][0]
        conn = sqlite3.connect(self.db_path)
        cur = conn.execute(
            "INSERT INTO limited_editions (creator_id, field, value, title,"
            " edition_size, price_coins, royalty_percent, created_at)"
            " VALUES (?, 'top', 'hoodie', 'Худі свіпера', 10, 1000, 5,"
            " '2026-12-01T00:00:00+00:00')", (seller_id,))
        edition_id = cur.lastrowid
        cur = conn.execute(
            "INSERT INTO edition_items (edition_id, serial, owner_id,"
            " price_paid, acquired_at) VALUES (?, 1, ?, 1000,"
            " '2026-12-01T00:00:00+00:00')", (edition_id, seller_id))
        item_id = cur.lastrowid
        cur = conn.execute(
            "INSERT INTO marketplace_listings (item_id, seller_id,"
            " price_coins, created_at) VALUES (?, ?, ?,"
            " '2026-12-14T00:00:00+00:00')", (item_id, seller_id, price))
        listing_id = cur.lastrowid
        conn.commit()
        conn.close()
        return listing_id

    def fund(self, username, amount=5000):
        uid = self.sql("SELECT id FROM users WHERE username = ?",
                       (username,))[0][0]
        self.sql(
            "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET balance = ?",
            (uid, amount, amount))

    def make_offer(self, tag, price=700):
        seller = self.register(f"swseller{tag}")
        buyer = self.register(f"swbuyer{tag}")
        listing_id = self.seed_listing(f"swseller{tag}")
        self.fund(f"swbuyer{tag}")
        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": price})
        self.assertEqual(status, 201, body)
        return json.loads(body)["id"]

    def offer_status(self, offer_id):
        return self.sql(
            "SELECT status FROM marketplace_offers WHERE id = ?",
            (offer_id,))[0][0]

    # -- тести ------------------------------------------------------------
    def test_cleanup_expires_offer_and_refunds_escrow(self):
        offer_id = self.make_offer("a")
        self.assertEqual(self.balance("swbuyera"), 4300)  # ескроу
        # 72 години минули; ніхто не відкриває /wallet і /marketplace.
        self.sql("UPDATE marketplace_offers SET expires_at = ?"
                 " WHERE id = ?",
                 ("2020-01-01T00:00:00+00:00", offer_id))
        counts = social_app.cleanup_expired(self.db_path, self.uploads)
        self.assertEqual(counts["offers"], 1)
        self.assertEqual(self.offer_status(offer_id), "expired")
        self.assertEqual(self.balance("swbuyera"), 5000)  # повернення
        refunds = self.sql(
            "SELECT COUNT(*) FROM coin_transactions"
            " WHERE reason = 'offer_refund' AND ref_id = ?", (offer_id,))
        self.assertEqual(refunds[0][0], 1)

    def test_cleanup_keeps_fresh_offer(self):
        offer_id = self.make_offer("b")
        counts = social_app.cleanup_expired(self.db_path, self.uploads)
        self.assertEqual(counts["offers"], 0)
        self.assertEqual(self.offer_status(offer_id), "pending")
        self.assertEqual(self.balance("swbuyerb"), 4300)  # ескроу на місці

    def test_cleanup_idempotent_no_double_refund(self):
        offer_id = self.make_offer("c")
        self.sql("UPDATE marketplace_offers SET expires_at = ?"
                 " WHERE id = ?",
                 ("2020-01-01T00:00:00+00:00", offer_id))
        social_app.cleanup_expired(self.db_path, self.uploads)
        counts = social_app.cleanup_expired(self.db_path, self.uploads)
        self.assertEqual(counts["offers"], 0)
        self.assertEqual(self.balance("swbuyerc"), 5000)
        refunds = self.sql(
            "SELECT COUNT(*) FROM coin_transactions"
            " WHERE reason = 'offer_refund' AND ref_id = ?", (offer_id,))
        self.assertEqual(refunds[0][0], 1)


if __name__ == "__main__":
    unittest.main()

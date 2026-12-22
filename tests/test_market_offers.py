"""Пропозиції ціни з ескроу: offer/counter/accept/decline/withdraw."""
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


class MarketOffersTest(unittest.TestCase):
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

    def balance(self, username):
        conn = sqlite3.connect(self.db_path)
        row = conn.execute(
            "SELECT w.balance FROM wallets w JOIN users u"
            " ON u.id = w.user_id WHERE u.username = ?",
            (username,)).fetchone()
        conn.close()
        return row[0] if row else 0

    def seed_listing(self, seller_name, price=1000):
        conn = sqlite3.connect(self.db_path)
        seller_id = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (seller_name,)).fetchone()[0]
        cur = conn.execute(
            "INSERT INTO limited_editions (creator_id, field, value, title,"
            " edition_size, price_coins, royalty_percent, created_at)"
            " VALUES (?, 'top', 'hoodie', 'Худі пропозицій', 10, 1000, 5,"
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
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, 5000)"
            " ON CONFLICT(user_id) DO UPDATE SET balance = 5000",
            (seller_id,))
        conn.commit()
        conn.close()
        return listing_id, item_id

    def fund(self, username, amount=5000):
        conn = sqlite3.connect(self.db_path)
        uid = conn.execute("SELECT id FROM users WHERE username = ?",
                           (username,)).fetchone()[0]
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET balance = ?",
            (uid, amount, amount))
        conn.commit()
        conn.close()

    def test_offer_counter_accept_settles_escrow(self):
        seller = self.register("offerseller")
        buyer = self.register("offerbuyer")
        listing_id, item_id = self.seed_listing("offerseller")
        self.fund("offerbuyer")
        self.fund("offerseller")

        # Занизька пропозиція — спам, відмова без ескроу.
        status, _, _ = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 100})
        self.assertEqual(status, 400)
        self.assertEqual(self.balance("offerbuyer"), 5000)

        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 700})
        self.assertEqual(status, 201, body)
        offer_id = json.loads(body)["id"]
        self.assertEqual(self.balance("offerbuyer"), 4300)  # ескроу

        # Друга відкрита пропозиція того ж покупця заборонена.
        status, _, _ = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 800})
        self.assertEqual(status, 400)
        self.assertEqual(self.balance("offerbuyer"), 4300)

        # Продавець: зустрічна 850; покупець приймає, доплачує 150.
        status, _, body = seller.post_json(
            f"/marketplace/offers/{offer_id}/counter",
            {"price_coins": 850})
        self.assertEqual(status, 200, body)
        status, _, body = buyer.post_json(
            f"/marketplace/offers/{offer_id}/accept")
        self.assertEqual(status, 200, body)
        payload = json.loads(body)
        self.assertEqual(payload["price"], 850)
        self.assertEqual(self.balance("offerbuyer"), 4150)
        # Продавець: 850 - роялті 42 - комісія 42 = 766; творець він сам
        # отримує ще роялті 42.
        self.assertEqual(self.balance("offerseller"), 5000 + 766 + 42)
        conn = sqlite3.connect(self.db_path)
        owner = conn.execute(
            "SELECT u.username FROM edition_items i JOIN users u"
            " ON u.id = i.owner_id WHERE i.id = ?", (item_id,)).fetchone()[0]
        status_row = conn.execute(
            "SELECT status FROM marketplace_offers WHERE id = ?",
            (offer_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(owner, "offerbuyer")
        self.assertEqual(status_row, "accepted")

    def test_decline_withdraw_refund_and_minor_gate(self):
        seller = self.register("offerseller2")
        buyer = self.register("offerbuyer2")
        minor = self.register("offerminor", dob="2012-01-01")
        listing_id, _ = self.seed_listing("offerseller2")
        self.fund("offerbuyer2")
        self.fund("offerminor")

        status, _, _ = minor.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 700})
        self.assertEqual(status, 403)
        self.assertEqual(self.balance("offerminor"), 5000)

        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 600})
        offer_id = json.loads(body)["id"]
        self.assertEqual(self.balance("offerbuyer2"), 4400)
        status, _, _ = seller.post_json(
            f"/marketplace/offers/{offer_id}/decline")
        self.assertEqual(status, 200)
        self.assertEqual(self.balance("offerbuyer2"), 5000)  # повернення

        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 650})
        offer_id = json.loads(body)["id"]
        status, _, _ = buyer.post_json(
            f"/marketplace/offers/{offer_id}/withdraw")
        self.assertEqual(status, 200)
        self.assertEqual(self.balance("offerbuyer2"), 5000)

        # UI: форма пропозиції й розділ пропозицій дорослому.
        status, _, body = buyer.request("GET", "/marketplace")
        self.assertEqual(status, 200)
        self.assertIn("Запропонувати", body)


if __name__ == "__main__":
    unittest.main()


class CancelListingTest(MarketOffersTest):
    def test_retired_scene_refunds_existing_offer_without_reopening_sales(self):
        seller = self.register("roomseller")
        buyer = self.register("roombuyer")
        listing, item = self.seed_listing("roomseller")
        self.fund("roombuyer")
        endpoint = f"/marketplace/listings/{listing}"
        status, _, body = buyer.post_json(endpoint + "/offer", {"price_coins": 700})
        self.assertEqual(status, 201, body)
        offer = f'/marketplace/offers/{json.loads(body)["id"]}'
        self.assertEqual(self.balance("roombuyer"), 4300)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE limited_editions SET field='scene', value='space_station'"
                         " WHERE id=(SELECT edition_id FROM edition_items WHERE id=?)", (item,))
        for client, action in ((buyer, "/withdraw"), (seller, "/decline")):
            status, _, body = client.request("GET", "/marketplace")
            self.assertEqual(status, 200)
            self.assertTrue(offer + action in body)
            self.assertFalse(offer + "/accept" in body or offer + "/counter" in body)
        self.assertEqual(seller.post_json(offer + "/accept", {})[0], 403)
        self.assertEqual(buyer.post_json(endpoint + "/buy", {})[0], 404)
        self.assertEqual(buyer.post_json(offer + "/withdraw", {})[0], 200)
        self.assertEqual(self.balance("roombuyer"), 5000)

    def test_cancel_refunds_offers(self):
        seller = self.register("cancelseller")
        buyer = self.register("cancelbuyer")
        listing_id, _ = self.seed_listing("cancelseller")
        self.fund("cancelbuyer")
        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 700})
        self.assertEqual(status, 201, body)
        self.assertEqual(self.balance("cancelbuyer"), 4300)
        # Чужий скасувати не може.
        status, _, _ = buyer.post_json(
            f"/marketplace/listings/{listing_id}/cancel")
        self.assertEqual(status, 404)
        status, _, body = seller.post_json(
            f"/marketplace/listings/{listing_id}/cancel")
        self.assertEqual(status, 200, body)
        self.assertEqual(self.balance("cancelbuyer"), 5000)


class DeleteSellerEscrowTest(MarketOffersTest):
    def test_delete_seller_refunds_escrow_and_anonymizes_creator(self):
        seller = self.register("delseller")
        buyer = self.register("delbuyer")
        listing_id, _ = self.seed_listing("delseller")
        self.fund("delbuyer")
        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 700})
        self.assertEqual(status, 201, body)
        self.assertEqual(self.balance("delbuyer"), 4300)
        # Видалення продавця-творця: не 500, ескроу повернуто покупцю.
        status, _, body = seller.post_json(
            "/settings/delete-account",
            {"confirm_username": "delseller", "password": "password123"})
        self.assertEqual(status, 200, body)
        self.assertEqual(self.balance("delbuyer"), 5000)
        conn = sqlite3.connect(self.db_path)
        creator = conn.execute(
            "SELECT u.username FROM limited_editions e JOIN users u"
            " ON u.id = e.creator_id ORDER BY e.id DESC").fetchone()
        conn.close()
        self.assertEqual(creator[0], "orysa-deleted")


class OfferRefIdTest(MarketOffersTest):
    def test_escrow_and_refund_carry_offer_ref(self):
        self.register("refseller")
        buyer = self.register("refbuyer")
        listing_id, _ = self.seed_listing("refseller")
        self.fund("refbuyer")
        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/offer",
            {"price_coins": 700})
        self.assertEqual(status, 201, body)
        offer_id = json.loads(body)["id"]
        status, _, _ = buyer.post_json(
            f"/marketplace/offers/{offer_id}/withdraw")
        self.assertEqual(status, 200)
        conn = sqlite3.connect(self.db_path)
        refs = conn.execute(
            "SELECT reason, ref_id FROM coin_transactions"
            " WHERE reason IN ('offer_escrow','offer_refund')"
            " AND ref_id = ? ORDER BY id", (offer_id,)).fetchall()
        conn.close()
        self.assertEqual(refs, [("offer_escrow", offer_id),
                                ("offer_refund", offer_id)])

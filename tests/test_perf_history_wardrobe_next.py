"""Свіжий прохід координатора 12 (coord-fresh12, лише нові знахідки):
1) Історія володіння екземпляром тиражу (/verify/item/<id>) не мала
   LIMIT: кожен перепродаж додає рядок назавжди, сторінка рендерила
   всі. Тепер найновіші 100 підзапитом DESC LIMIT 100, зовні ASC —
   хронологія збережена. Функціональний тест: 105 записів історії —
   на сторінці рівно 100, найновіший присутній, 5 найстаріших немає,
   порядок у розмітці хронологічний.
2) Вітрина профілю (_profile_ratings): гардероб мав LIMIT 60, а
   лімітовані екземпляри власника — жодного, хоча обидва рендеряться
   картками .item-card в одну сітку. Тепер LIMIT 60 і там.
   Функціональний тест: 65 екземплярів — рівно 60 карток, найновіший
   (серія 65) присутній, найстаріший (серія 1) відсутній.
3) .contest-entry (роботи конкурсів спільноти, до 50 × до 20 подій,
   кожна з canvas) отримав content-visibility окремим правилом, як
   .look-card/.offer-row у попередніх проходах.
Свідомо не чіпано: учасників групових чатів (стеля 50), ШІ-персонажів
(стеля 3), експорт даних, стартовий бекфіл інвентаря, _brand_stats.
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

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "app.py").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class HistoryWardrobeCapsTest(unittest.TestCase):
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

    def _edition(self, conn, owner_id, title, size=100000):
        cur = conn.execute(
            "INSERT INTO limited_editions (creator_id, field, value,"
            " title, edition_size, minted, price_coins, created_at)"
            " VALUES (?, 'top', 'hoodie', ?, ?, 0, 100,"
            " '2026-01-01T00:00:00')", (owner_id, title, size))
        return cur.lastrowid

    def test_item_history_capped_at_100_newest_chronological(self):
        owner = Client(self.port)
        _register(owner, "caps12_owner")
        with sqlite3.connect(self.db_path) as conn:
            owner_id = conn.execute(
                "SELECT id FROM users WHERE username = 'caps12_owner'"
            ).fetchone()[0]
            edition_id = self._edition(conn, owner_id, "Історія річ")
            cur = conn.execute(
                "INSERT INTO edition_items (edition_id, serial,"
                " owner_id, acquired_at) VALUES (?, 1, ?,"
                " '2026-01-01T00:00:00')", (edition_id, owner_id))
            item_id = cur.lastrowid
            for i in range(1, 106):
                cur = conn.execute(
                    "INSERT INTO users (username, display_name,"
                    " password_hash, age_band, created_at)"
                    " VALUES (?, ?, 'x', '18+', '2026-01-01T00:00:00')",
                    (f"caps12_hist{i:03d}", f"Власник {i}"))
                conn.execute(
                    "INSERT INTO ownership_history (item_id,"
                    " from_user_id, to_user_id, price_coins, kind,"
                    " created_at) VALUES (?, NULL, ?, 10, 'resale', ?)",
                    (item_id, cur.lastrowid,
                     f"2026-01-02T00:{i // 60:02d}:{i % 60:02d}"))
        status, _, body = owner.request("GET", f"/verify/item/{item_id}")
        self.assertEqual(status, 200, body[:200])
        self.assertEqual(body.count("→ @caps12_hist"), 100)
        self.assertIn("@caps12_hist105", body)
        self.assertIn("@caps12_hist006", body)
        self.assertNotIn("@caps12_hist005", body)
        self.assertNotIn("@caps12_hist001", body)
        self.assertLess(body.index("@caps12_hist006"),
                        body.index("@caps12_hist105"))

    def test_profile_limited_items_capped_at_60(self):
        owner = Client(self.port)
        _register(owner, "caps12_collector")
        with sqlite3.connect(self.db_path) as conn:
            owner_id = conn.execute(
                "SELECT id FROM users WHERE username ="
                " 'caps12_collector'").fetchone()[0]
            edition_id = self._edition(conn, owner_id, "Колекція річ")
            for serial in range(1, 66):
                conn.execute(
                    "INSERT INTO edition_items (edition_id, serial,"
                    " owner_id, acquired_at) VALUES (?, ?, ?, ?)",
                    (edition_id, serial, owner_id,
                     f"2026-02-01T00:{serial // 60:02d}:"
                     f"{serial % 60:02d}"))
        status, _, body = owner.request(
            "GET", "/profile/caps12_collector")
        self.assertEqual(status, 200, body[:200])
        self.assertEqual(body.count("лімітований екземпляр"), 60)
        self.assertIn("#65/100000", body)
        self.assertNotIn("#1/100000", body)
        self.assertNotIn("#5/100000", body)

    def test_source_caps_and_contest_visibility(self):
        self.assertIn("ORDER BY h.id DESC LIMIT 100", SRC)
        self.assertIn('" LIMIT 60",\n                (uid,)).fetchall()', SRC)
        rule = CSS.rsplit(".contest-entry {", 1)[1].split("}", 1)[0]
        self.assertIn("content-visibility: auto", rule)


if __name__ == "__main__":
    unittest.main()

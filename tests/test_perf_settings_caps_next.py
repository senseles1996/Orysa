"""Свіжий прохід координатора 11 (coord-fresh11, лише нові знахідки):
сторінка /settings рендерила три списки без LIMIT, хоча сусіди на тій
самій сторінці обмежені (following_people — LIMIT 100; api_tokens і
passkeys — стеля створення 10):
1) follow_requests — кожен запит із 2 формами → LIMIT 100 (як заявки
   на вступ у fresh10); порядок ASC лишено (черга найстаріших першими).
   Функціональний тест: 105 запитів у базі — на сторінці рівно 100 форм
   схвалення, 105-й запитувач відсутній, 1-й присутній.
2) close_friends — без LIMIT і без стелі при додаванні → LIMIT 100.
3) sessions — без LIMIT → LIMIT 50 (прецедент: історія дзвінків).
Свідомо не чіпано: api_tokens/passkeys (стеля 10), експорт даних,
таблицю гаманця.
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


class SettingsFollowRequestsCapTest(unittest.TestCase):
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

    def test_settings_caps_follow_requests_at_100_oldest_first(self):
        target = Client(self.port)
        status, _, body = target.request(
            "POST", "/register",
            data={"username": "caps11_target", "display_name": "Ціль",
                  "password": "correct horse battery",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        with sqlite3.connect(self.db_path) as conn:
            target_id = conn.execute(
                "SELECT id FROM users WHERE username = 'caps11_target'"
            ).fetchone()[0]
            for i in range(1, 106):
                cur = conn.execute(
                    "INSERT INTO users (username, display_name,"
                    " password_hash, age_band, created_at)"
                    " VALUES (?, ?, 'x', '18+', '2026-01-01T00:00:00')",
                    (f"caps11_req{i:03d}", f"Запитувач {i}"))
                conn.execute(
                    "INSERT INTO follow_requests"
                    " (requester_id, target_id, created_at)"
                    " VALUES (?, ?, ?)",
                    (cur.lastrowid, target_id,
                     f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}"))
        _, _, body = target.request("GET", "/settings")
        self.assertEqual(body.count("/approve"), 100)
        self.assertIn("caps11_req001", body)
        self.assertNotIn("caps11_req105", body)


class SourceCapsTest(unittest.TestCase):
    def test_close_friends_capped(self):
        self.assertIn('" ORDER BY cf.created_at LIMIT 100"', SRC)

    def test_sessions_capped(self):
        self.assertIn('" ORDER BY last_seen_at DESC LIMIT 50"', SRC)


if __name__ == "__main__":
    unittest.main()

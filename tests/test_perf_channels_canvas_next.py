"""Свіжий прохід координатора 13 (coord-fresh13, лише нові знахідки):
1) Канали спільноти не мали жодної стелі: створення каналу не
   перевіряє кількість наявних, а page_group тягнув УСІ канали групи
   (кожен із корелюючим COUNT(*) по channel_messages) і рендерив усі
   в .channel-list — на відміну від сусідів (учасники LIMIT 50,
   дропи LIMIT 20, заявки LIMIT 100). Тепер LIMIT 100, порядок ASC
   збережено. Функціональний тест: 105 каналів — на сторінці рівно
   100 посилань, 100-й присутній, 101-й і 105-й відсутні.
2) Доступність: три підписані canvas не мали role="img", хоча патерн
   проєкту — role="img" + aria-label (профіль, образ, live, дзвінок,
   basic3d, _post_look) або aria-hidden для декоративних; без role
   скрінрідер підпис не озвучує: слайд Watch, крок онбордингу
   /welcome, превʼю /photo3d. Регресійний тест: жодного <canvas>
   у app.py без aria-hidden або пари role="img" + aria-label
   (як тест для <video> у fresh8).
Свідомо не чіпано: _brand_stats (рішення fresh12), учасників
групових чатів (стеля 50), власних ШІ-персонажів (стеля 3),
експорт даних, чернетки без LIMIT (рішення fresh7).
"""

import json
import os
import re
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


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class ChannelsCanvasNextTest(unittest.TestCase):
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

    def test_group_channels_capped_at_100(self):
        owner = Client(self.port)
        _register(owner, "caps13_owner")
        status, _, body = owner.post_json("/groups", {
            "name": "Канальна спільнота", "slug": "caps13-group"})
        self.assertEqual(status, 201, body)
        slug = json.loads(body)["slug"]
        with sqlite3.connect(self.db_path) as conn:
            group_id = conn.execute(
                "SELECT id FROM groups WHERE slug = ?",
                (slug,)).fetchone()[0]
            owner_id = conn.execute(
                "SELECT id FROM users WHERE username = 'caps13_owner'"
            ).fetchone()[0]
            for i in range(1, 106):
                conn.execute(
                    "INSERT INTO group_channels (group_id, name, kind,"
                    " created_by, price_coins, created_at)"
                    " VALUES (?, ?, 'chat', ?, 0,"
                    " '2026-01-01T00:00:00')",
                    (group_id, f"Канал {i:03d}", owner_id))
        status, _, body = owner.request("GET", f"/groups/{slug}")
        self.assertEqual(status, 200, body[:200])
        links = re.findall(rf"/groups/{slug}/channels/\d+", body)
        self.assertEqual(len(links), 100)
        self.assertIn("Канал 001", body)
        self.assertIn("Канал 100", body)
        self.assertNotIn("Канал 101", body)
        self.assertNotIn("Канал 105", body)

    def test_source_channel_limit(self):
        self.assertIn('" ORDER BY c.id ASC LIMIT 100", (group["id"],))',
                      SRC)

    def test_every_canvas_labelled_or_hidden(self):
        tags = re.findall(r"<canvas\b[^>]*>", SRC, re.S)
        self.assertGreater(len(tags), 10)
        for tag in tags:
            if 'aria-hidden="true"' in tag:
                continue
            self.assertIn('role="img"', tag, tag[:160])
            self.assertIn("aria-label", tag, tag[:160])


if __name__ == "__main__":
    unittest.main()

"""Свіжий прохід координатора 14 (coord-fresh14, лише нові знахідки):
1) Сторінка коментарів допису мала прямий `ORDER BY c.id ASC
   LIMIT 500` — після 500 коментарів нові не зʼявлялися ніколи (той
   самий баг, що fresh10 виправив у каналі спільноти; фід показує
   лише 3 останні, тож повна сторінка — єдине місце для нових).
   Тепер найновіші 500 підзапитом DESC, хронологія ASC збережена.
   Функціональний тест: 505 кореневих коментарів — рівно 500
   на сторінці, 505-й присутній, 1-й відсутній, порядок не зламано.
2) Історії автора не мали жодної стелі: page_stories тягнув усі
   активні історії (кожна — картка з медіа), створення стелі
   кількості не має, медіа-квота за замовчуванням вимкнена.
   Тепер найновіші 50 підзапитом DESC, хронологія збережена.
   Функціональний тест: 55 історій — рівно 50 карток, найновіша
   присутня, 5 найстаріших відсутні.
Свідомо не чіпано: FIFO-черги ASC зі стелями (модерація, заявки),
WebRTC signal poll (черга доставки), _brand_stats, експорт даних,
чернетки без LIMIT (рішення fresh7/fresh12/fresh13).
"""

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


class CommentsStoriesNextTest(unittest.TestCase):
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

    def test_comments_page_shows_newest_500(self):
        author = Client(self.port)
        _register(author, "caps14_author")
        status, _, body = author.post_json("/posts", {"body": "Допис"})
        self.assertEqual(status, 201, body)
        import json
        post_id = json.loads(body)["id"]
        with sqlite3.connect(self.db_path) as conn:
            author_id = conn.execute(
                "SELECT id FROM users WHERE username = 'caps14_author'"
            ).fetchone()[0]
            for i in range(1, 506):
                conn.execute(
                    "INSERT INTO comments (post_id, author_id, body,"
                    " created_at) VALUES (?, ?, ?,"
                    " '2026-01-01T00:00:00')",
                    (post_id, author_id, f"Коментар {i:03d}"))
        status, _, body = author.request(
            "GET", f"/posts/{post_id}/comments")
        self.assertEqual(status, 200, body[:200])
        found = re.findall(r"Коментар (\d{3})", body)
        self.assertEqual(len(found), 500)
        self.assertEqual(found[0], "006")
        self.assertEqual(found[-1], "505")
        self.assertNotIn("Коментар 001", body)
        self.assertIn("Коментар 505", body)

    def test_stories_page_capped_at_newest_50(self):
        author = Client(self.port)
        _register(author, "caps14_storyteller")
        with sqlite3.connect(self.db_path) as conn:
            author_id = conn.execute(
                "SELECT id FROM users"
                " WHERE username = 'caps14_storyteller'").fetchone()[0]
            for i in range(1, 56):
                conn.execute(
                    "INSERT INTO stories (user_id, body, audience,"
                    " created_at, expires_at) VALUES (?, ?, 'public',"
                    " ?, '2999-01-01T00:00:00')",
                    (author_id, f"Історія {i:03d}",
                     f"2026-01-01T00:{i:02d}:00"))
        status, _, body = author.request(
            "GET", "/stories/caps14_storyteller")
        self.assertEqual(status, 200, body[:200])
        cards = re.findall(r'class="card story-card"', body)
        self.assertEqual(len(cards), 50)
        self.assertIn("Історія 055", body)
        self.assertIn("Історія 006", body)
        self.assertNotIn("Історія 005", body)
        self.assertNotIn("Історія 001", body)
        self.assertLess(body.index("Історія 006"),
                        body.index("Історія 055"))

    def test_source_caps(self):
        self.assertIn("ORDER BY c.id DESC LIMIT 500", SRC)
        self.assertIn('" ORDER BY id DESC LIMIT 50)"', SRC)


if __name__ == "__main__":
    unittest.main()
